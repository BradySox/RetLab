"""§142 ATO timeline: planned times, and packages early into a known SAM ring."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from game.ato import timeline
from game.ato.flighttype import FlightType
from game.ato.flightwaypointtype import FlightWaypointType
from game.ato.package import Package
from game.ato.timeline import build_timeline, tot_moves
from game.db import Database
from game.flightplan.samdetour import SamRing

NOON = datetime(2000, 1, 1, 12)
MINUTE = timedelta(minutes=1)


class FakeFlight(SimpleNamespace):
    __hash__ = object.__hash__  # type: ignore[assignment]


class Plan:
    """Flies east along y = 0 at one unit a minute; the TOT is at the last point."""

    def __init__(self, package: Any, xs: Sequence[float], hold: float = 0) -> None:
        self.package = package
        self.hold = hold
        types = [FlightWaypointType.TAKEOFF]
        types += [FlightWaypointType.NAV] * (len(xs) - 2)
        types += [FlightWaypointType.LANDING_POINT]
        self.waypoints = [
            SimpleNamespace(
                position=SimpleNamespace(x=x, y=0),
                waypoint_type=kind,
                display_name=kind.name,
            )
            for x, kind in zip(xs, types)
        ]
        bullseye = SimpleNamespace(
            position=SimpleNamespace(x=50, y=0),
            waypoint_type=FlightWaypointType.BULLSEYE,
            display_name="BULLSEYE",
        )
        self.waypoints.append(bullseye)
        self.patrol: tuple[datetime, datetime] | None = None

    @property
    def tot(self) -> datetime:
        return self.package.time_over_target

    def travel_time_between_waypoints(self, a: Any, b: Any) -> timedelta:
        return abs(b.position.x - a.position.x) * MINUTE

    def total_time_between_waypoints(self, a: Any, b: Any) -> timedelta:
        wait = self.hold * MINUTE if a is self.waypoints[1] else timedelta()
        return self.travel_time_between_waypoints(a, b) + wait

    def takeoff_time(self) -> datetime:
        flown = self.waypoints[:-1]
        legs = zip(flown, flown[1:])
        total = sum(
            (self.total_time_between_waypoints(a, b) for a, b in legs), timedelta()
        )
        return self.tot - total

    def startup_time(self) -> datetime:
        return self.takeoff_time() - 10 * MINUTE

    def is_patrol(self, _plan: Any) -> bool:
        return False


def package(name: str, minute: int, x: float = 0) -> Any:
    target: Any = SimpleNamespace(name=name, position=SimpleNamespace(x=x, y=0))
    result = Package(target, Database())
    result.time_over_target = NOON + minute * MINUTE
    return result


def flight(
    owner: Any,
    role: FlightType,
    xs: Sequence[float],
    *,
    hold: float = 0,
    helo: bool = False,
    started: bool = False,
) -> Any:
    result: Any = FakeFlight(
        package=owner,
        id=uuid4(),
        flight_type=role,
        is_helo=helo,
        manually_timed=False,
        manual_takeoff_time=None,
        state=SimpleNamespace(is_waiting_for_start=not started),
        coalition=SimpleNamespace(
            doctrine=SimpleNamespace(task_display_names={}), ato=None
        ),
        flight_plan=Plan(owner, xs, hold),
    )
    owner.flights.append(result)
    owner._db.add(result.id, result)
    return result


@pytest.fixture
def ring(monkeypatch: pytest.MonkeyPatch) -> SamRing:
    site = SamRing(50, 0, 10, "MASTODON")
    monkeypatch.setattr(timeline, "sam_rings", lambda _coalition: [site])
    return site


def coalition(*packages: Any) -> Any:
    return SimpleNamespace(ato=SimpleNamespace(packages=list(packages)))


def test_a_package_in_the_ring_before_the_dead_is_early(ring: SamRing) -> None:
    dead = package("MASTODON", 60, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    bai = package("LYNX", 50)
    flight(bai, FlightType.BAI, [0, 100])
    # In the ring from x=40; x=100 at 12:50, so 40 at 11:50. The DEAD is at 13:00.
    first, second = build_timeline(coalition(dead, bai))
    assert (first.package, second.package) == (bai, dead)
    (early,) = first.early
    assert early.site == "MASTODON"
    assert early.entry == NOON - 10 * MINUTE
    assert early.suppressed_at == NOON + 60 * MINUTE
    assert not second.early
    assert first.fix_tot == NOON + 120 * MINUTE

    bai.time_over_target = first.fix_tot
    assert not any(bar.early for bar in build_timeline(coalition(dead, bai)))


def test_the_first_attack_on_the_site_clears_it(ring: SamRing) -> None:
    dead, sead = package("MASTODON", 200, x=50), package("MASTODON", 1, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    flight(sead, FlightType.SEAD, [0, 50])
    bai = package("LYNX", 70)
    flight(bai, FlightType.BAI, [0, 100])
    assert not any(bar.early for bar in build_timeline(coalition(dead, sead, bai)))


@pytest.mark.parametrize("case", ["helo", "based inside", "misses", "no attack"])
def test_no_warning(ring: SamRing, case: str) -> None:
    dead = package("ELSEWHERE" if case == "no attack" else "MASTODON", 60, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    bai = package("LYNX", 50)
    route: Sequence[float] = {"based inside": [45, 100], "misses": [0, 30]}.get(
        case, [0, 100]
    )
    flight(bai, FlightType.BAI, route, helo=case == "helo")
    assert not any(bar.early for bar in build_timeline(coalition(dead, bai)))


def test_time_in_the_hold_is_not_time_in_the_ring(ring: SamRing) -> None:
    dead = package("MASTODON", 60, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    bai = package("LYNX", 130)
    # Holds 30 minutes at x=20, then 80 units to go: x=40 at 13:10.
    flight(bai, FlightType.BAI, [0, 20, 100], hold=30)
    assert not any(bar.early for bar in build_timeline(coalition(dead, bai)))


def test_a_started_package_is_warned_about_but_not_moved(ring: SamRing) -> None:
    dead = package("MASTODON", 60, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    bai = package("LYNX", 50)
    flight(bai, FlightType.BAI, [0, 100], started=True)
    bar = build_timeline(coalition(dead, bai))[0]
    assert bar.early and bar.fix_tot is None
    with pytest.raises(ValueError, match="already started"):
        tot_moves([dead, bai], bai, NOON + 120 * MINUTE)


def test_bar_times_leave_out_the_bullseye_and_packages_without_a_tot(
    ring: SamRing,
) -> None:
    bai = package("LYNX", 50)
    flight(bai, FlightType.BAI, [0, 20])
    unset = package("UNSET", 0)
    flight(unset, FlightType.BAI, [0, 20])
    unset.time_over_target = datetime.min
    (bar,) = build_timeline(coalition(bai, unset))
    assert bar.start == NOON + 20 * MINUTE
    assert bar.end == bar.tot == NOON + 50 * MINUTE
    assert [m.name for m in bar.markers] == ["TAKEOFF", "LANDING_POINT"]


def test_moving_a_package_moves_the_one_that_waits_for_it() -> None:
    sead, strike = package("A", 10), package("B", 20)
    source = flight(sead, FlightType.SEAD, [0, 50])
    flight(strike, FlightType.STRIKE, [0, 50])
    strike.prerequisite_flights.append(source.id)
    moves = tot_moves([sead, strike], sead, NOON + 30 * MINUTE)
    assert moves == {sead: NOON + 30 * MINUTE, strike: NOON + 35 * MINUTE}
    assert sead.time_over_target == NOON + 10 * MINUTE
