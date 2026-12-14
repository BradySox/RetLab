from __future__ import annotations

import logging
from collections import defaultdict
from copy import deepcopy
from datetime import datetime
from typing import Any, Dict, Optional, TYPE_CHECKING
from uuid import UUID

from game.db import Database
from game.utils import Speed
from .closestairfields import ObjectiveDistanceCache
from .flight import Flight
from .flightplans.formation import FormationFlightPlan
from .flighttype import FlightType
from .packagewaypoints import PackageWaypoints
from .traveltime import TotEstimator
from ..radio.RadioFrequencyContainer import RadioFrequencyContainer
from ..radio.radios import RadioFrequency

if TYPE_CHECKING:
    from game.theater import ControlPoint, MissionTarget


class Package(RadioFrequencyContainer):
    """A mission package."""

    def __init__(
        self,
        target: MissionTarget,
        db: Database[Flight],
        auto_asap: bool = False,
        custom_name: str | None = None,
        frequency: RadioFrequency | None = None,
    ) -> None:
        self.target = target
        self._db = db
        self.frequency = frequency
        self.custom_name = custom_name

        # True if the package ToT should be reset to ASAP whenever the player makes a
        # change. This is really a UI property rather than a game property, but we want
        # it to persist in the save.
        self.auto_asap = auto_asap
        # §137: flights of OTHER packages this package waits for in the mission.
        self.prerequisite_flights: list[UUID] = []
        self.flights: list[Flight] = []

        # Desired TOT as an offset from mission start. Obviously datetime.min is bogus,
        # but it's going to be replaced by whatever is scheduling the package very soon.
        # TODO: Constructor should maybe take the current time and use that to preserve
        # the old behavior?
        self.time_over_target: datetime = datetime.min
        self.waypoints: PackageWaypoints | None = None

    def __setstate__(self, state: dict[str, Any]) -> None:
        # §114's Coordinated TOT tick went with prerequisites (2026-12-13).
        state.pop("auto_coordinated", None)
        state.setdefault("prerequisite_flights", [])
        self.__dict__.update(state)

    def prerequisite_flight(self, key: UUID) -> Flight | None:
        return self._db.objects.get(key)

    def external_prerequisites(self) -> list[UUID]:
        """The links to other packages' flights; never one of this package's own."""
        if not self.prerequisite_flights:
            return []
        own = {flight.id for flight in self.flights}
        return [key for key in self.prerequisite_flights if key not in own]

    @property
    def has_players(self) -> bool:
        return any(flight.client_count for flight in self.flights)

    def formation_speed(self, is_helo: bool) -> Optional[Speed]:
        """The speed of the package when in formation.

        If none of the flights in the package will join a formation, this
        returns None. This is not uncommon, since only strike-like (strike,
        DEAD, anti-ship, BAI, etc.) flights and their escorts fly in formation.
        Others (CAP and CAS, currently) will coordinate in target timing but
        fly their own path to the target.
        """
        speeds = []
        primary = self.primary_flight
        for flight in self.flights:
            if flight.flight_type is FlightType.TARPS and flight is not primary:
                # The tag-along recon bird (a TARPS flight added to the package)
                # flies the package's route on its own role-aware ToT offset;
                # it never sets the shooters' pace. Counting it dragged a
                # Hornet DEAD package's whole formation to the MQ-9's ~170 kt,
                # which also inverted the hold/join schedule. A package whose
                # *primary* is TARPS (a recon package) still paces to it.
                continue
            if (
                isinstance(flight.flight_plan, FormationFlightPlan)
                and flight.is_helo == is_helo
            ):
                speeds.append(flight.flight_plan.best_flight_formation_speed)
        if not speeds:
            return None
        return min(speeds)

    # TODO: Should depend on the type of escort.
    # SEAD might be able to leave before CAP.
    @property
    def escort_start_time(self) -> datetime | None:
        times = []
        for flight in self.flights:
            waypoint = flight.flight_plan.request_escort_at()
            if waypoint is None:
                continue
            tot = flight.flight_plan.tot_for_waypoint(waypoint)
            if tot is None:
                logging.error(
                    f"{flight} requested escort at {waypoint} but that "
                    "waypoint has no TOT. It may not be escorted."
                )
                continue
            times.append(tot)
        if times:
            return min(times)
        return None

    @property
    def escort_end_time(self) -> datetime | None:
        times = []
        for flight in self.flights:
            waypoint = flight.flight_plan.dismiss_escort_at()
            if waypoint is None:
                continue
            tot = flight.flight_plan.tot_for_waypoint(waypoint)
            if tot is None:
                tot = flight.flight_plan.depart_time_for_waypoint(waypoint)
            if tot is None:
                logging.error(
                    f"{flight} dismissed escort at {waypoint} but that "
                    "waypoint has no TOT or departure time. It may not be "
                    "escorted."
                )
                continue
            times.append(tot)
        if times:
            return max(times)
        return None

    @property
    def mission_departure_time(self) -> datetime | None:
        times = []
        for flight in self.flights:
            times.append(flight.flight_plan.mission_departure_time)
        if times:
            return max(times)
        return None

    def set_tot_asap(self, now: datetime) -> None:
        self.time_over_target = TotEstimator(self).earliest_tot(now)

    def add_flight(self, flight: Flight) -> None:
        """Adds a flight to the package."""
        self.flights.append(flight)
        self._db.add(flight.id, flight)

    def remove_flight(self, flight: Flight) -> set[Package]:
        """Remove the flight; return the packages that lost it as a prerequisite."""
        self.flights.remove(flight)
        self._db.remove(flight.id)
        affected: set[Package] = set()
        coalition = getattr(flight, "coalition", None)
        if coalition is not None:
            for package in coalition.ato.packages:
                if flight.id in package.prerequisite_flights:
                    package.prerequisite_flights.remove(flight.id)
                    affected.add(package)
        flight.return_pilots_and_aircraft()
        if flight.cargo is not None:
            # A flight replaced by another (its squadron changed) has already
            # handed its cargo over; only drop a transport that is this flight.
            transport = flight.cargo.transport
            if transport is None or getattr(transport, "flight", flight) is flight:
                flight.cargo.transport = None
        if not self.flights:
            self.waypoints = None
        return affected

    @property
    def primary_flight(self) -> Optional[Flight]:
        task = self.primary_task
        if not task:
            return None
        primaries = [x for x in self.flights if x.flight_type == task]
        if len(primaries) > 0:
            return primaries[0]
        return None

    @property
    def primary_task(self) -> Optional[FlightType]:
        if not self.flights:
            return None

        flight_counts: Dict[FlightType, int] = defaultdict(lambda: 0)
        for flight in self.flights:
            flight_counts[flight.flight_type] += 1

        # The package will contain a mix of mission types, but in general we can
        # determine the goal of the mission because some mission types are more
        # likely to be the main task than others. For example, a package with
        # only CAP flights is a CAP package, a flight with CAP and strike is a
        # strike package, a flight with CAP and DEAD is a DEAD package, and a
        # flight with strike and SEAD is an OCA/Strike package. This list defines the
        # priority order for package task names. The package's primary task will be the
        # first task in this list that matches a flight in the package.
        tasks_by_priority = [
            FlightType.CAS,
            FlightType.STRIKE,
            FlightType.ANTISHIP,
            FlightType.OCA_AIRCRAFT,
            FlightType.OCA_RUNWAY,
            FlightType.BAI,
            FlightType.DEAD,
            FlightType.TRANSPORT,
            FlightType.AIR_ASSAULT,
            FlightType.CSAR,
            FlightType.SANDY,
            FlightType.ARMED_RECON,
            FlightType.RECON,
            FlightType.KICAS,
            FlightType.TARPS,
            FlightType.SEAD,
            FlightType.SEAD_SWEEP,
            FlightType.TARCAP,
            FlightType.BARCAP,
            FlightType.AEWC,
            # JAMMING ranks above ESCORT/SEAD_ESCORT so the C-130J EW aircraft
            # is always the primary flight in mixed packages. Other flights
            # plan their join/split timing around the C-130J's orbit position
            # and departure time. TotEstimator.earliest_tot() takes max() across
            # all flights, so the C-130J's slower transit already drives TOT.
            FlightType.JAMMING,
            FlightType.FERRY,
            FlightType.RECOVERY,
            FlightType.REFUELING,
            FlightType.SWEEP,
            FlightType.SEAD_ESCORT,
            FlightType.ESCORT,
        ]
        for task in tasks_by_priority:
            if flight_counts[task]:
                return task

        # If we get here, our task_priorities list above is incomplete. Log the
        # issue and return the type of *any* flight in the package.
        some_mission = next(iter(self.flights)).flight_type
        logging.warning(f"Unhandled mission type: {some_mission}")
        return some_mission

    @property
    def is_massed_strike(self) -> bool:
        """True when this package masses a real strike deck-load on its target.

        The only shape that earns the era "Alpha Strike" label: >= 2 coordinated
        STRIKE sections (the strike_flight_count fan) totalling >= 4 bombers. A
        lone section -- or a pair of single-ships on a trivial target -- keeps the
        plain canonical "Strike" name even under a doctrine that renames the task.
        """
        strike_flights = [f for f in self.flights if f.flight_type is FlightType.STRIKE]
        return len(strike_flights) >= 2 and sum(f.count for f in strike_flights) >= 4

    @property
    def package_description(self) -> str:
        """Generates a package description based on flight composition.

        Uses the planning coalition's doctrine display name when it renames the
        primary task (the Vietnam era layer: STRIKE -> "Alpha Strike", BARCAP ->
        "MiGCAP", OCA -> "Airfield Strike", ...). Every flight in a package shares a
        coalition, so the doctrine is read off one flight. When the doctrine has no
        override (every non-Vietnam doctrine), the canonical labelling is kept
        unchanged -- including the combined "OCA Strike" label. A STRIKE package
        only reads "Alpha Strike" when it actually masses (is_massed_strike); a
        single-section strike is labelled plain "Strike".
        """
        task = self.primary_task
        if task is None:
            return "No mission"
        doctrine = self.flights[0].coalition.doctrine if self.flights else None
        if doctrine is not None and task in doctrine.task_display_names:
            if task is not FlightType.STRIKE or self.is_massed_strike:
                return doctrine.display_name_for(task)
        oca_strike_types = {FlightType.OCA_AIRCRAFT, FlightType.OCA_RUNWAY}
        if task in oca_strike_types:
            return "OCA Strike"
        return str(task)

    def departure_closest_to_target(self) -> ControlPoint:
        # We'll always have a package, but if this is being planned via the UI
        # it could be the first flight in the package.
        if not self.flights:
            raise RuntimeError(
                "Cannot determine source airfield for package with no flights"
            )

        # The package airfield is either the flight's airfield (when there is no
        # package) or the closest airfield to the objective that is the
        # departure airfield for some flight in the package.
        cache = ObjectiveDistanceCache.get_closest_airfields(self.target)
        for airfield in cache.operational_airfields:
            for flight in self.flights:
                if flight.departure == airfield:
                    return airfield
        raise RuntimeError("Could not find any airfield assigned to this package")

    @staticmethod
    def clone_package(package: Package) -> Package:
        clone = Package(
            package.target,
            package._db,
            package.auto_asap,
        )
        clone.time_over_target = deepcopy(package.time_over_target)
        for f in package.flights:
            cf = Flight.clone_flight(f)
            cf.flight_plan.layout = deepcopy(f.flight_plan.layout)
            cf.package = clone
            clone.add_flight(cf)
        clone.prerequisite_flights = package.external_prerequisites()
        return clone

    def all_flights_waiting_for_start(self) -> bool:
        """Returns True if all flights in the package are waiting for start."""
        for flight in self.flights:
            if not flight.state.is_waiting_for_start:
                return False
        return True
