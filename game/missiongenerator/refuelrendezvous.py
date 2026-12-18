"""Where a flight's REFUEL waypoint should actually send it.

The planner picks the refuel point purely geometrically -- 75 % of the way from
home to the join point (``RefuelZoneGeometry``) -- and never consults the tankers
that are flying. The tankers are placed by a different rule again: a theater
tanker stations ``tanker_threat_buffer_min_distance`` outside the threat ring of
its own package target. The two have no term in common, so the waypoint routinely
points at empty sky while the tanker orbits somewhere else entirely.

This resolves the waypoint against the tankers that exist in the generated .miz,
at generation time, so the plan and the planner are untouched.

Rationale and the flown evidence live in
``docs/dev/retlab-features.md`` §8.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Iterable, Optional, Sequence, TYPE_CHECKING, TypeVar, Union

from game.utils import nautical_miles
from game.dcs.aircrafttype import flight_can_refuel_from

if TYPE_CHECKING:
    from dcs import Point

    from game.ato.flight import Flight
    from game.ato.flightwaypoint import FlightWaypoint
    from game.dcs.aircrafttype import AircraftType
    from game.missiongenerator.missiondata import TankerInfo
    from game.theater.player import Player


@dataclass(frozen=True)
class PlannedTanker:
    """A tanker the ATO will fly, in the shape ``refuel_rendezvous`` reads.

    The generation-time ``TankerInfo`` is built from the same flights once they
    are in the .miz; this is the plan-time view of that set, so the Payload
    tab's fuel brief answers "is there a tanker for this jet" the way the
    kneeboard will.
    """

    blue: "Player"
    aircraft_type: "AircraftType"
    orbit_start: Optional["Point"]
    orbit_end: Optional["Point"]
    recovery: bool
    theater: bool = False


TankerLike = Union["TankerInfo", PlannedTanker]


def planned_tankers(flight: "Flight") -> Optional[list[PlannedTanker]]:
    """Every tanker on the flight's coalition ATO.

    None when there is no ATO to read (lightweight test doubles), which callers
    treat as "leave the planned point alone".
    """
    from game.ato.flighttype import FlightType
    from game.ato.flightplans.shiprecoverytanker import RecoveryTankerFlightPlan
    from game.ato.flightplans.theaterrefueling import TheaterRefuelingFlightPlan

    ato = getattr(getattr(flight, "coalition", None), "ato", None)
    if ato is None:
        return None
    tankers = []
    for package in ato.packages:
        for candidate in package.flights:
            if candidate.flight_type is not FlightType.REFUELING:
                continue
            plan = getattr(candidate, "flight_plan", None)
            layout = getattr(plan, "layout", None)
            start = getattr(layout, "patrol_start", None)
            end = getattr(layout, "patrol_end", None)
            tankers.append(
                PlannedTanker(
                    blue=candidate.blue,
                    aircraft_type=candidate.unit_type,
                    orbit_start=start.position if start is not None else None,
                    orbit_end=end.position if end is not None else None,
                    recovery=isinstance(plan, RecoveryTankerFlightPlan),
                    theater=isinstance(plan, TheaterRefuelingFlightPlan),
                )
            )
    return tankers


def nearest_point_on_leg(target: "Point", start: "Point", end: "Point") -> "Point":
    """The point on segment ``start``-``end`` closest to ``target``.

    A tanker orbit is a 40 nm racetrack, so treating it as its centre can be 20 nm
    out on its own. Clamped to the segment: the orbit's ends are where the tanker
    turns, not waypoints it flies past.
    """
    ax, ay = start.x, start.y
    dx, dy = end.x - ax, end.y - ay
    length_sq = dx * dx + dy * dy
    if length_sq <= 0.0:
        return start
    t = ((target.x - ax) * dx + (target.y - ay) * dy) / length_sq
    t = max(0.0, min(1.0, t))
    return start.new_in_same_map(ax + t * dx, ay + t * dy)


def refuel_rendezvous(
    receiver: "AircraftType",
    receiver_is_blue: bool,
    planned: "Point",
    tankers: Iterable[TankerLike],
    theater_only: bool = False,
    probe_adapter: bool = False,
) -> Optional["Point"]:
    """The orbit point to send ``receiver`` to, or None if no tanker can serve it.

    None means the waypoint has no rendezvous behind it and should be dropped --
    which subsumes the "no tanker flying at all" case, and additionally covers a
    probe-only receiver whose side is flying nothing but a boom tanker.

    ``theater_only`` is for a refuel before the push: a package's own tanker is
    timed to arrive after the strike, so only a theater tanker is up that early.
    """
    best: Optional["Point"] = None
    best_distance = 0.0
    for tanker in tankers:
        if not _serves(tanker, receiver, receiver_is_blue, probe_adapter):
            continue
        if theater_only and not getattr(tanker, "theater", False):
            continue
        start = getattr(tanker, "orbit_start", None)
        if start is None:
            # Registered before this data existed, or a plan with no patrol
            # layout. It is still a real tanker, so it must not read as "none
            # flying" -- fall back to leaving the planned point alone.
            return planned
        end = getattr(tanker, "orbit_end", None) or start
        candidate = nearest_point_on_leg(planned, start, end)
        distance = planned.distance_to_point(candidate)
        if best is None or distance < best_distance:
            best = candidate
            best_distance = distance
    return best


#: A stop after the strike that adds more than this to the way home is dropped.
#: Test 72: the nearest KC-135 sent a Vaziani F-4E on a 230 NM dogleg; it never got home.
MAX_POST_REFUEL_DETOUR = nautical_miles(40)


def too_far_off_route(
    points: Sequence["FlightWaypoint"], index: int, rendezvous: "Point"
) -> bool:
    """Whether going via ``rendezvous`` adds more than the cap to its leg."""
    if index == 0 or index + 1 >= len(points):
        return False
    before = getattr(points[index - 1], "position", None)
    after = getattr(points[index + 1], "position", None)
    if before is None or after is None:
        return False
    detour = (
        before.distance_to_point(rendezvous)
        + rendezvous.distance_to_point(after)
        - before.distance_to_point(after)
    )
    return detour > MAX_POST_REFUEL_DETOUR.meters


_Tanker = TypeVar("_Tanker", bound=TankerLike)


def serving_tanker(
    receiver: "AircraftType",
    receiver_is_blue: bool,
    near: Optional["Point"],
    tankers: Iterable[_Tanker],
    probe_adapter: bool = False,
) -> Optional[_Tanker]:
    """The tanker that can refuel ``receiver``: nearest ``near``, else the first."""
    serving = [
        t for t in tankers if _serves(t, receiver, receiver_is_blue, probe_adapter)
    ]
    if not serving or near is None:
        return serving[0] if serving else None

    def distance(tanker: _Tanker) -> float:
        start = getattr(tanker, "orbit_start", None)
        if start is None:
            return float("inf")
        end = getattr(tanker, "orbit_end", None) or start
        return near.distance_to_point(nearest_point_on_leg(near, start, end))

    return min(serving, key=distance)


def _serves(
    tanker: TankerLike,
    receiver: "AircraftType",
    receiver_is_blue: bool,
    probe_adapter: bool = False,
) -> bool:
    side = getattr(tanker, "blue", None)
    if side is not None and bool(getattr(side, "is_blue", side)) != receiver_is_blue:
        return False
    if getattr(tanker, "recovery", False):
        # A recovery tanker orbits astern of the boat to catch aircraft coming
        # aboard. Routing a passing striker to it is not a rendezvous, it is a
        # detour to the carrier.
        return False
    tanker_type = getattr(tanker, "aircraft_type", None)
    if tanker_type is not None and not flight_can_refuel_from(
        receiver, SimpleNamespace(probe_adapter=probe_adapter), tanker_type
    ):
        return False
    return True
