"""Flight plan generation.

Flights are first planned generically by either the player or by the
MissionPlanner. Those only plan basic information like the objective, aircraft
type, and the size of the flight. The FlightPlanBuilder is responsible for
generating the waypoints for the mission.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Generic, TYPE_CHECKING, TypeGuard, TypeVar

from game.typeguard import self_type_guard
from game.utils import Distance, Speed, feet, meters
from .planningerror import PlanningError
from ..runwayqueue import runway_queue_wait
from ..flightwaypointtype import FlightWaypointType
from ..starttype import StartType
from ..traveltime import GroundSpeed

if TYPE_CHECKING:
    from game.dcs.aircrafttype import FuelConsumption
    from game.theater import ControlPoint
    from ..flight import Flight
    from ..flightwaypoint import FlightWaypoint
    from ..package import Package
    from .formation import FormationFlightPlan
    from .loiter import LoiterFlightPlan
    from .patrolling import PatrollingFlightPlan


#: A leg with both ends planned below this is flown low for fuel purposes.
LOW_LEG_CEILING = feet(5000)


def _planned_low(a: FlightWaypoint, b: FlightWaypoint) -> bool:
    """Whether the leg is planned low end to end. Landing legs are approaches."""
    if b.waypoint_type is FlightWaypointType.LANDING_POINT:
        return False
    return all(
        getattr(point, "alt", None) is not None and point.alt < LOW_LEG_CEILING
        for point in (a, b)
    )


def cascade_waypoint_times(
    takeoff: datetime,
    legs: list[timedelta],
    offsets: list[timedelta],
) -> list[datetime]:
    """Compute the time at each waypoint for a manually-timed flight.

    ``legs[i]`` is the travel time from waypoint ``i`` to ``i + 1`` (length
    ``len(offsets) - 1``). ``offsets[i]`` is the per-waypoint manual shift. The result is
    a forward chain from ``takeoff`` with a cumulative (prefix-sum) of offsets, so adding to
    ``offsets[N]`` shifts waypoint ``N`` and every later waypoint by the same amount and
    leaves earlier waypoints unchanged.
    """
    times: list[datetime] = []
    cumulative_offset = timedelta()
    running = takeoff
    for i, offset in enumerate(offsets):
        if i > 0:
            running += legs[i - 1]
        cumulative_offset += offset
        times.append(running + cumulative_offset)
    return times


@dataclass
class Layout(ABC):
    departure: FlightWaypoint
    custom_waypoints: list[FlightWaypoint]
    # §137: made on first use, kept so an edited position survives a reload.
    prerequisite_wait: FlightWaypoint | None = field(default=None, kw_only=True)

    @property
    def waypoints(self) -> list[FlightWaypoint]:
        """A list of all waypoints in the flight plan, in order."""
        return list(self.iter_waypoints())

    def delete_waypoint(self, waypoint: FlightWaypoint) -> bool:
        return False

    def nav_sequences(self) -> list[list[FlightWaypoint]]:
        """The lists a new nav point may go in. See navinsert.py for how one is picked."""
        return [self.custom_waypoints]

    def move_waypoint(self, waypoint: FlightWaypoint, direction: int) -> bool:
        """Move ``waypoint`` one slot within its list. ``direction`` is -1 or +1.

        False at the edge of its list: going further would cross a fixed waypoint, which
        only a custom plan can do (the UI offers the conversion). By identity, since
        waypoints compare by value.
        """
        for sequence in self.nav_sequences():
            for index, candidate in enumerate(sequence):
                if candidate is waypoint:
                    target = index + direction
                    if not 0 <= target < len(sequence):
                        return False
                    sequence[index], sequence[target] = (
                        sequence[target],
                        sequence[index],
                    )
                    return True
        return False

    def iter_waypoints(self) -> Iterator[FlightWaypoint]:
        """Iterates over all waypoints in the flight plan, in order."""
        raise NotImplementedError


LayoutT = TypeVar("LayoutT", bound=Layout)


class FlightPlan(ABC, Generic[LayoutT]):
    def __init__(self, flight: Flight, layout: LayoutT) -> None:
        self.flight = flight
        self.layout = layout
        self.tot_offset = self.default_tot_offset()

    def __setstate__(self, state: dict[str, Any]) -> None:
        if "tot_offset" not in state:
            state["tot_offset"] = self.default_tot_offset()
        self.__dict__.update(state)

    @property
    def package(self) -> Package:
        return self.flight.package

    @property
    def waypoints(self) -> list[FlightWaypoint]:
        """A list of all waypoints in the flight plan, in order."""
        return list(self.iter_waypoints())

    def iter_waypoints(self) -> Iterator[FlightWaypoint]:
        """Iterates over all waypoints in the flight plan, in order."""
        from ..prerequisites import required_by

        flight = getattr(self, "flight", None)
        insert_wait = flight is not None and bool(required_by(flight))
        for waypoint in self.layout.iter_waypoints():
            if (
                insert_wait
                and waypoint is not self.layout.departure
                and not waypoint.only_for_player
            ):
                yield self.prerequisite_wait(waypoint)
                insert_wait = False
            yield waypoint

    def prerequisite_wait(self, first_leg: FlightWaypoint) -> FlightWaypoint:
        """§137: halfway from the departure to the first leg (Juan's #767)."""
        from ..flightwaypoint import FlightWaypoint
        from ..prerequisites import WAIT_NAME, WAIT_PRETTY_NAME

        wait = getattr(self.layout, "prerequisite_wait", None)
        if wait is None:
            departure = self.layout.departure
            wait = FlightWaypoint(
                name=WAIT_NAME,
                pretty_name=WAIT_PRETTY_NAME,
                waypoint_type=FlightWaypointType.PREREQUISITE_WAIT,
                position=departure.position.lerp(first_leg.position, 0.5),
                alt=(
                    first_leg.alt
                    if first_leg.alt.meters > 0
                    else self.flight.unit_type.preferred_patrol_altitude
                ),
                alt_type=first_leg.alt_type,
                description="Circle until the prerequisite flights succeed",
            )
            self.layout.prerequisite_wait = wait
        return wait

    def edges(
        self, until: FlightWaypoint | None = None
    ) -> Iterator[tuple[FlightWaypoint, FlightWaypoint]]:
        """A list of all paths between waypoints, in order."""
        waypoints = self.waypoints
        if until is None:
            last_index = len(waypoints)
        else:
            last_index = waypoints.index(until) + 1

        return zip(self.waypoints[:last_index], self.waypoints[1:last_index])

    def best_speed_between_waypoints(
        self, a: FlightWaypoint, b: FlightWaypoint
    ) -> Speed:
        """Desired ground speed between points a and b."""
        factor = 1.0
        if b.waypoint_type == FlightWaypointType.ASCEND_POINT:
            # Flights that start airborne already have some altitude and a good
            # amount of speed.
            factor = 0.5
        elif b.waypoint_type == FlightWaypointType.LOITER:
            # On the way to the hold point the AI won't climb unless they're in
            # formation, so slowing down the flight lead gives them more time to
            # form up and climb.
            # https://forums.eagle.ru/forum/english/digital-combat-simulator/dcs-world-2-5/dcs-wishlist-aa/7121300-ai-flights-will-not-climb-to-hold-point-because-wingman-not-joined
            #
            # Plus, it's a loiter point so there's no reason to hurry.
            factor = 0.75
        # TODO: Adjust if AGL.
        # We don't have an exact heightmap, but we should probably be performing
        # *some* adjustment for NTTR since the minimum altitude of the map is
        # near 2000 ft MSL.
        return GroundSpeed.for_flight(self.flight, min(a.alt, b.alt)) * factor

    def speed_between_waypoints(self, a: FlightWaypoint, b: FlightWaypoint) -> Speed:
        return self.best_speed_between_waypoints(a, b)

    @property
    def combat_speed_waypoints(self) -> set[FlightWaypoint]:
        return set()

    def fuel_burn_distance_between_points(
        self, a: FlightWaypoint, b: FlightWaypoint
    ) -> Distance:
        """Ground track flown between a and b for fuel purposes.

        The straight leg for ordinary waypoints. Plans that spend *time* between
        two points (a racetrack orbiting between its ends for the patrol
        duration) override this with the distance actually flown, so the fuel
        model charges the laps and not just one crossing of the track.
        """
        return meters(a.position.distance_to_point(b.position))

    def fuel_consumption_between_points(
        self,
        a: FlightWaypoint,
        b: FlightWaypoint,
        consumption: FuelConsumption | None = None,
    ) -> float | None:
        ppm = self.fuel_rate_to_between_points(a, b, consumption)
        if ppm is None:
            return None
        flown = self.fuel_burn_distance_between_points(a, b)
        return (flown.nautical_miles + self._loiter_miles(a, b, flown)) * ppm

    def _loiter_miles(
        self, a: FlightWaypoint, b: FlightWaypoint, flown: Distance
    ) -> float:
        """Miles flown while waiting on the leg: the hold before the push, time on target.

        A plan that already charges its laps as distance (a racetrack) is left alone.
        """
        if flown.meters > a.position.distance_to_point(b.position) + 1:
            return 0.0
        try:
            waiting = self.total_time_between_waypoints(
                a, b
            ) - self.travel_time_between_waypoints(a, b)
            speed = self.speed_between_waypoints(a, b)
        except (NotImplementedError, PlanningError):
            return 0.0
        if waiting <= timedelta():
            return 0.0
        return waiting.total_seconds() / 3600 * speed.knots

    def ground_fuel_lbs(self, consumption: FuelConsumption) -> float:
        """Fuel burned before takeoff: the planned start-up, taxi and runway wait.

        Airframes with no measured per-minute ground rate keep the flat ``taxi``.
        """
        if consumption.ground_ppmin is None:
            return consumption.taxi
        try:
            on_ground = self.takeoff_time() - self.startup_time()
        except (NotImplementedError, PlanningError):
            return consumption.taxi
        minutes = on_ground.total_seconds() / 60
        return max(float(consumption.taxi), minutes * consumption.ground_ppmin)

    def fuel_rate_to_between_points(
        self,
        a: FlightWaypoint,
        b: FlightWaypoint,
        consumption: FuelConsumption | None = None,
    ) -> float | None:
        # Callers may pass an explicit consumption (the kneeboard uses an *estimated*
        # one for airframes with no measured data); the planner / in-flight sim leave
        # it None and get measured data only.
        if consumption is None:
            consumption = self.flight.unit_type.fuel_consumption
        if consumption is None:
            return None
        if a.waypoint_type is FlightWaypointType.TAKEOFF:
            return consumption.climb
        if consumption.low is not None and _planned_low(a, b):
            return consumption.low
        if b in self.combat_speed_waypoints:
            return consumption.combat
        return consumption.cruise

    @property
    def tot_waypoint(self) -> FlightWaypoint:
        """The waypoint that is associated with the package TOT, or None.

        Note that the only flight plans that should have no target waypoints are
        user-planned missions without any useful waypoints and flight plans that
        failed to generate. Nevertheless, we have to defend against it.
        """
        raise NotImplementedError

    @property
    def tot(self) -> datetime:
        return self.package.time_over_target + self.tot_offset

    def max_distance_from(self, cp: ControlPoint) -> Distance:
        """Returns the farthest waypoint of the flight plan from a ControlPoint.
        :arg cp The ControlPoint to measure distance from.
        """
        if not self.waypoints:
            return meters(0)
        return max(
            [meters(cp.position.distance_to_point(w.position)) for w in self.waypoints]
        )

    def default_tot_offset(self) -> timedelta:
        """This flight's offset from the package's TOT.

        Positive values represent later TOTs. An offset of -2 minutes is used
        for a flight that has a TOT 2 minutes before the rest of the package.
        """
        return timedelta()

    def _travel_time_to_waypoint(self, destination: FlightWaypoint) -> timedelta:
        total = timedelta()

        if destination not in self.waypoints:
            raise PlanningError(
                f"Did not find destination waypoint {destination} in "
                f"waypoints for {self.flight}"
            )

        for previous_waypoint, waypoint in self.edges(until=destination):
            total += self.total_time_between_waypoints(previous_waypoint, waypoint)

        # Trim microseconds. Our simulation tick rate is 1 second, so anything that
        # takes 100.1 or 100.9 seconds will take 100 seconds. DCS doesn't handle
        # sub-second resolution for tasks anyway, nor are they interesting from a
        # mission planning perspective, so there's little value to keeping them in the
        # model.
        return timedelta(seconds=math.floor(total.total_seconds()))

    def total_time_between_waypoints(
        self, a: FlightWaypoint, b: FlightWaypoint
    ) -> timedelta:
        """Returns the total time spent between a and b.

        The total time between waypoints differs from the travel time in that it may
        include additional time for actions such as loitering.
        """
        return self.travel_time_between_waypoints(a, b)

    def travel_time_between_waypoints(
        self, a: FlightWaypoint, b: FlightWaypoint
    ) -> timedelta:
        error_factor = 1.05
        speed = self.speed_between_waypoints(a, b)
        distance = meters(a.position.distance_to_point(b.position))
        return timedelta(hours=distance.nautical_miles / speed.knots * error_factor)

    def tot_for_waypoint(self, waypoint: FlightWaypoint) -> datetime | None:
        raise NotImplementedError

    def depart_time_for_waypoint(self, waypoint: FlightWaypoint) -> datetime | None:
        raise NotImplementedError

    def request_escort_at(self) -> FlightWaypoint | None:
        return None

    def dismiss_escort_at(self) -> FlightWaypoint | None:
        return None

    def escorted_waypoints(self) -> Iterator[FlightWaypoint]:
        begin = self.request_escort_at()
        end = self.dismiss_escort_at()
        if begin is None or end is None:
            return
        escorting = False
        for waypoint in self.waypoints:
            if waypoint == begin:
                escorting = True
            if escorting:
                yield waypoint
            if waypoint == end:
                return

    def manual_waypoint_times(self) -> list[datetime]:
        """Forward-chained times for a manually-timed flight (decoupled from package)."""
        assert self.flight.manual_takeoff_time is not None
        waypoints = self.waypoints
        # Floor each leg to whole seconds, matching _travel_time_to_waypoint: DCS has no
        # sub-second task resolution, so cascaded ETAs must not carry a fractional remainder.
        legs = [
            timedelta(
                seconds=math.floor(
                    self.total_time_between_waypoints(a, b).total_seconds()
                )
            )
            for a, b in zip(waypoints, waypoints[1:])
        ]
        offsets = [wp.manual_tot_offset for wp in waypoints]
        return cascade_waypoint_times(self.flight.manual_takeoff_time, legs, offsets)

    def effective_tot_for_waypoint(self, waypoint: FlightWaypoint) -> datetime | None:
        """ToT used for display and mission generation.

        For manually-timed flights this is the cascaded time at every waypoint. For
        auto-timed flights this is exactly the structural ``tot_for_waypoint`` (unchanged
        behavior: non-structural waypoints return ``None``).
        """
        if self.flight.manually_timed and self.flight.manual_takeoff_time is not None:
            return self.manual_waypoint_times()[self.waypoints.index(waypoint)]
        return self.tot_for_waypoint(waypoint)

    def chained_tot_for_waypoint(self, waypoint: FlightWaypoint) -> datetime | None:
        """Forward-chained time at ``waypoint`` for display and mission generation.

        For manually-timed flights this is the manual cascade. For auto-timed flights it
        is the takeoff time plus the floored travel time of every preceding leg, so every
        waypoint (not just the structural ToT) carries a monotonic time. Returns ``None``
        only if ``waypoint`` is not part of this plan.
        """
        waypoints = self.waypoints
        if waypoint not in waypoints:
            return None
        index = waypoints.index(waypoint)
        if self.flight.manually_timed and self.flight.manual_takeoff_time is not None:
            return self.manual_waypoint_times()[index]
        running = self.takeoff_time()
        for a, b in zip(waypoints[:index], waypoints[1 : index + 1]):
            running += timedelta(
                seconds=math.floor(
                    self.total_time_between_waypoints(a, b).total_seconds()
                )
            )
        return running

    def would_invert_order(self, waypoint: FlightWaypoint, desired: datetime) -> bool:
        """True if ``desired`` is not strictly later than the previous waypoint's time.

        A desired time at or before the previous waypoint produces a non-monotonic
        schedule that DCS re-sorts by time, so the UI rejects it.
        """
        waypoints = self.waypoints
        if waypoint not in waypoints:
            return False
        index = waypoints.index(waypoint)
        if index == 0:
            return False
        previous = self.chained_tot_for_waypoint(waypoints[index - 1])
        return previous is not None and desired <= previous

    def set_waypoint_tot(self, waypoint: FlightWaypoint, desired: datetime) -> None:
        """Set a waypoint's ToT; shifts this waypoint and all later ones by the delta."""
        if not self.flight.manually_timed:
            self.flight.manual_takeoff_time = self.takeoff_time()
            self.flight.manually_timed = True
        times = self.manual_waypoint_times()
        index = self.waypoints.index(waypoint)
        waypoint.manual_tot_offset += desired - times[index]

    def clear_manual_timing(self) -> None:
        """Return the flight to automatic, package-driven timing."""
        for waypoint in self.waypoints:
            waypoint.manual_tot_offset = timedelta()
        self.flight.manually_timed = False
        self.flight.manual_takeoff_time = None

    def move_waypoint(self, waypoint: FlightWaypoint, direction: int) -> bool:
        """Reorder ``waypoint`` one slot (``direction`` is -1 up, +1 down).

        Manual per-waypoint offsets are position-relative, so a reorder would silently
        change every cascaded time. Rather than carry stale offsets into a new order, a
        successful move drops manual timing and reverts the flight to auto-calculated ToTs.
        """
        moved = self.layout.move_waypoint(waypoint, direction)
        if moved:
            self.clear_manual_timing()
        return moved

    def takeoff_time(self) -> datetime:
        if self.flight.manually_timed and self.flight.manual_takeoff_time is not None:
            return self.manual_waypoint_times()[0]
        return self.tot - self._travel_time_to_waypoint(self.tot_waypoint)

    def minimum_duration_from_start_to_tot(self) -> timedelta:
        return (
            self._travel_time_to_waypoint(self.tot_waypoint)
            + self.estimate_startup()
            + self.estimate_ground_ops()
            + self.estimate_takeoff_time()
        )

    def startup_time(self) -> datetime:
        return (
            self.takeoff_time()
            - self.estimate_startup()
            - self.estimate_ground_ops()
            - self.estimate_takeoff_time()
        )

    def estimate_startup(self) -> timedelta:
        if self.flight.start_type is StartType.COLD:
            if self.flight.client_count:
                # Per-airframe where somebody has sourced a number; the campaign-wide
                # allowance everywhere else. A Viper on a stored-heading alignment is
                # ready in a fraction of the time a Strike Eagle needs, and one
                # setting cannot be right for both.
                airframe = self.flight.unit_type.startup_minutes
                if airframe is not None:
                    return timedelta(minutes=airframe)
                return timedelta(
                    minutes=self.flight.coalition.game.settings.player_startup_time
                )
            else:
                # The AI doesn't seem to have a real startup procedure.
                return timedelta(minutes=2)
        return timedelta()

    def estimate_ground_ops(self) -> timedelta:
        if self.flight.start_type in {StartType.RUNWAY, StartType.IN_FLIGHT}:
            return timedelta()
        if self.flight.departure.is_fleet or self.flight.departure.is_fob:
            return timedelta(minutes=2)
        return timedelta(minutes=8) + runway_queue_wait(self.flight)

    def estimate_takeoff_time(self) -> timedelta:
        if self.flight.departure.is_offmap:
            return timedelta()
        return timedelta(seconds=30)

    @property
    def is_airassault(self) -> bool:
        return False

    @property
    @abstractmethod
    def mission_begin_on_station_time(self) -> datetime | None:
        """The time that the mission is first on-station."""
        ...

    @property
    def is_custom(self) -> bool:
        return False

    @property
    def mission_departure_time(self) -> datetime:
        """The time that the mission is complete and the flight RTBs."""
        raise NotImplementedError

    @property
    def landing_time(self) -> datetime:
        raise NotImplementedError

    @self_type_guard
    def is_loiter(self, flight_plan: FlightPlan[Any]) -> TypeGuard[LoiterFlightPlan]:
        return False

    @self_type_guard
    def is_patrol(
        self, flight_plan: FlightPlan[Any]
    ) -> TypeGuard[PatrollingFlightPlan[Any]]:
        return False

    @self_type_guard
    def is_formation(
        self, flight_plan: FlightPlan[Any]
    ) -> TypeGuard[FormationFlightPlan]:
        return False
