"""The ATO timeline: one bar per package, and packages early into a SAM ring (§142).

Planned times only, read from the flight plans. Blue sees only the sites it knows,
because the rings come from ``samdetour.sam_rings``. The window is
``qt_ui/widgets/atotimeline.py``. Details: docs/dev/retlab-features.md section 142.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from game.flightplan.samdetour import SamRing, sam_rings
from . import prerequisites
from .flightplans.planningerror import PlanningError
from .flighttype import FlightType
from .flightwaypointtype import FlightWaypointType

if TYPE_CHECKING:
    from dcs.mapping import Point

    from game.coalition import Coalition
    from .flight import Flight
    from .flightwaypoint import FlightWaypoint
    from .package import Package


#: On station for hours, so they must not set the length of the time axis.
SUPPORT = {
    FlightType.AEWC,
    FlightType.JAMMING,
    FlightType.RECOVERY,
    FlightType.REFUELING,
}

SUPPRESSORS = {FlightType.DEAD, FlightType.SEAD}

_NOT_FLOWN = {FlightWaypointType.BULLSEYE, FlightWaypointType.DIVERT}

type TimedRoute = list[tuple[FlightWaypoint, datetime]]


@dataclass(frozen=True)
class Marker:
    name: str
    time: datetime


@dataclass(frozen=True)
class EarlyEntry:
    """A package inside a known SAM ring before the SEAD or DEAD on that site."""

    package: Package
    site: str
    entry: datetime
    suppressor: Flight
    suppressed_at: datetime

    @property
    def text(self) -> str:
        task = self.suppressor.flight_type.value
        return (
            f"{self.package.package_description} "
            f"{prerequisites.package_name(self.package)} enters the SAM ring at "
            f"{self.site} at {self.entry:%H:%M}, before the {task} on it at "
            f"{self.suppressed_at:%H:%M}."
        )


@dataclass(frozen=True)
class PackageBar:
    package: Package
    start: datetime
    tot: datetime
    end: datetime
    markers: tuple[Marker, ...]
    on_station: tuple[datetime, datetime] | None
    early: tuple[EarlyEntry, ...]
    #: The TOT that clears every early entry, or None when a new TOT cannot.
    fix_tot: datetime | None

    @property
    def movable(self) -> bool:
        return is_movable(self.package)

    @property
    def is_support(self) -> bool:
        return self.package.primary_task in SUPPORT


def is_movable(package: Package) -> bool:
    """A new package TOT would move it: not started, no takeoff time of its own."""
    return package.all_flights_waiting_for_start() and not any(
        flight.manually_timed for flight in package.flights
    )


def timed_route(flight: Flight) -> TimedRoute:
    """Every point the flight flies, takeoff to landing, with its planned time."""
    plan = flight.flight_plan
    if flight.manually_timed and flight.manual_takeoff_time is not None:
        timed = list(zip(plan.waypoints, plan.manual_waypoint_times()))
    else:
        timed = []
        running = plan.takeoff_time()
        previous = None
        for waypoint in plan.waypoints:
            if previous is not None:
                leg = plan.total_time_between_waypoints(previous, waypoint)
                running += timedelta(seconds=math.floor(leg.total_seconds()))
            timed.append((waypoint, running))
            previous = waypoint
    landings = [
        index
        for index, (waypoint, _) in enumerate(timed)
        if waypoint.waypoint_type is FlightWaypointType.LANDING_POINT
    ]
    if landings:
        timed = timed[: landings[-1] + 1]
    return [(w, t) for w, t in timed if w.waypoint_type not in _NOT_FLOWN]


def on_station(flight: Flight) -> tuple[datetime, datetime] | None:
    plan = flight.flight_plan
    if plan.is_patrol(plan):
        return plan.patrol_start_time, plan.patrol_end_time
    return None


def _inside(point: Point, ring: SamRing) -> bool:
    return math.hypot(point.x - ring.center.x, point.y - ring.center.y) < ring.radius


def _entry_fraction(a: Point, b: Point, ring: SamRing) -> float | None:
    """How far along a -> b the ring begins, 0 to 1. None when it is missed."""
    if _inside(a, ring):
        return 0.0
    dx, dy = b.x - a.x, b.y - a.y
    fx, fy = a.x - ring.center.x, a.y - ring.center.y
    length_sq = dx * dx + dy * dy
    if length_sq == 0:
        return None
    half_b = fx * dx + fy * dy
    root = half_b * half_b - length_sq * (fx * fx + fy * fy - ring.radius**2)
    if root < 0:
        return None
    fraction = (-half_b - math.sqrt(root)) / length_sq
    return fraction if 0 <= fraction <= 1 else None


def ring_entry_time(
    flight: Flight, route: TimedRoute, ring: SamRing
) -> datetime | None:
    """When the flight is first inside ``ring``. None if never, or based inside it."""
    if not route or _inside(route[0][0].position, ring):
        return None
    station = on_station(flight)
    for (a, left), (b, reached) in zip(route, route[1:]):
        fraction = _entry_fraction(a.position, b.position, ring)
        if fraction is None:
            continue
        travel = flight.flight_plan.travel_time_between_waypoints(a, b)
        if station is not None and station[0] <= left and reached <= station[1]:
            return left + travel * fraction
        # Any wait on a leg (the hold, the tanker, time on target) is spent at its
        # start, so the crossing is measured back from the far end.
        return max(left, reached - travel * (1 - fraction))
    return None


def _suppression(
    packages: list[Package], rings: list[SamRing]
) -> list[tuple[SamRing, Flight, datetime]]:
    """Each ring whose site has a SEAD or DEAD flight on it, with the first of them."""
    found = []
    for ring in rings:
        attacks = [
            (max(package.time_over_target, flight.flight_plan.tot), flight)
            for package in packages
            if _is_on_site(package, ring)
            for flight in package.flights
            if flight.flight_type in SUPPRESSORS
        ]
        if attacks:
            when, flight = min(attacks, key=lambda attack: attack[0])
            found.append((ring, flight, when))
    return found


def _is_on_site(package: Package, ring: SamRing) -> bool:
    position = package.target.position
    return (
        package.target.name == ring.name
        and (round(position.x), round(position.y)) == ring.key[:2]
    )


def _early_entries(
    package: Package,
    routes: list[tuple[Flight, TimedRoute]],
    suppression: list[tuple[SamRing, Flight, datetime]],
) -> tuple[EarlyEntry, ...]:
    early = []
    for ring, suppressor, when in suppression:
        if _is_on_site(package, ring) and any(
            flight.flight_type in SUPPRESSORS for flight in package.flights
        ):
            continue
        entries = [
            entry
            for flight, route in routes
            if not flight.is_helo
            and (entry := ring_entry_time(flight, route, ring)) is not None
        ]
        if entries and min(entries) < when:
            early.append(EarlyEntry(package, ring.name, min(entries), suppressor, when))
    return tuple(sorted(early, key=lambda e: e.entry))


def _fix_tot(package: Package, early: tuple[EarlyEntry, ...]) -> datetime | None:
    if not early or not is_movable(package):
        return None
    tot = package.time_over_target + max(e.suppressed_at - e.entry for e in early)
    minute = tot.replace(second=0, microsecond=0)
    return minute if minute == tot else minute + timedelta(minutes=1)


def build_timeline(coalition: Coalition) -> list[PackageBar]:
    """The coalition's packages by TOT. One without a TOT or a usable plan is left out."""
    packages = [
        package
        for package in coalition.ato.packages
        if package.flights and package.time_over_target != datetime.min
    ]
    suppression = _suppression(packages, sam_rings(coalition))
    bars = []
    for package in packages:
        try:
            bars.append(_bar(package, suppression))
        except (NotImplementedError, PlanningError):
            logging.exception("No timeline bar for %s", package.target.name)
    return sorted(bars, key=lambda bar: bar.tot)


def _bar(
    package: Package, suppression: list[tuple[SamRing, Flight, datetime]]
) -> PackageBar:
    lead = package.primary_flight or package.flights[0]
    routes = [(flight, timed_route(flight)) for flight in package.flights]
    lead_route = next(route for flight, route in routes if flight is lead)
    early = _early_entries(package, routes, suppression)
    return PackageBar(
        package=package,
        start=min(flight.flight_plan.startup_time() for flight in package.flights),
        tot=package.time_over_target,
        end=max(route[-1][1] for _, route in routes),
        markers=tuple(Marker(w.display_name, t) for w, t in lead_route),
        on_station=on_station(lead),
        early=early,
        fix_tot=_fix_tot(package, early),
    )


def tot_moves(
    packages: list[Package], package: Package, when: datetime
) -> dict[Package, datetime]:
    """Every TOT that changes when ``package`` moves to ``when``.

    Packages that wait for it (§137) move too. ValueError when one cannot.
    """
    before = package.time_over_target
    moves = {package: when}
    package.time_over_target = when
    try:
        prerequisites.validate(packages)
    except prerequisites.TimingConflict as conflict:
        moves.update(conflict.adjustments)
    finally:
        package.time_over_target = before
    for moved in moves:
        if not moved.all_flights_waiting_for_start():
            raise ValueError(
                f"{prerequisites.package_name(moved)} has already started and its "
                "TOT is locked."
            )
    return moves


def apply_tot_moves(moves: dict[Package, datetime]) -> None:
    for package, when in moves.items():
        package.time_over_target = when
        package.auto_asap = False
