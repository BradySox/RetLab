"""A tanker stop after the strike is dropped when it is far off the way home.

Test 72 (2026-12-12): FLOUNDER's split was near Vaziani, but its refuel stop was
moved onto the KC-135 track 115 NM west. #2 flew the 230 NM dogleg and never got
home.
"""

from __future__ import annotations

from types import SimpleNamespace

from dcs import Point
from dcs.terrain import Caucasus

from game.missiongenerator.refuelrendezvous import (
    MAX_POST_REFUEL_DETOUR,
    too_far_off_route,
)
from game.utils import nautical_miles

TERRAIN = Caucasus()


def _route(*xy: tuple[float, float]) -> list[SimpleNamespace]:
    return [SimpleNamespace(position=Point(x, y, TERRAIN)) for x, y in xy]


def test_the_test_72_dogleg_is_dropped() -> None:
    # SPLIT, REFUEL (planned), LANDING from the test 72 mission.
    route = _route((-264308, 869754), (-270000, 880000), (-319065, 903149))
    tanker = Point(-254384, 655945, TERRAIN)
    assert too_far_off_route(route, 1, tanker)  # type: ignore[arg-type]


def test_a_tanker_near_the_way_home_is_kept() -> None:
    # ORCA's stop from the same mission adds about 32 NM.
    route = _route((-244575, 729994), (-250000, 700000), (-284887, 683859))
    tanker = Point(-254384, 655945, TERRAIN)
    assert not too_far_off_route(route, 1, tanker)  # type: ignore[arg-type]


def test_the_cap_is_40_nm_of_extra_flying() -> None:
    leg = nautical_miles(100).meters
    route = _route((0, 0), (0, leg / 2), (0, leg))
    # Straight out to the side: the extra distance is 2*hypot - leg.
    just_inside = Point(nautical_miles(47).meters, leg / 2, TERRAIN)
    just_outside = Point(nautical_miles(51).meters, leg / 2, TERRAIN)
    assert MAX_POST_REFUEL_DETOUR == nautical_miles(40)
    assert not too_far_off_route(route, 1, just_inside)  # type: ignore[arg-type]
    assert too_far_off_route(route, 1, just_outside)  # type: ignore[arg-type]


def test_a_stop_with_no_leg_around_it_is_kept() -> None:
    far = Point(1e6, 1e6, TERRAIN)
    route = _route((0, 0), (10, 10))
    assert not too_far_off_route(route, 0, far)  # type: ignore[arg-type]
    assert not too_far_off_route(route, 1, far)  # type: ignore[arg-type]
