"""Air Assault helicopters prune detours that add exposure (dcs-escalation #646)."""

"""Helicopter assault detours must earn their distance through reduced exposure."""

from types import SimpleNamespace as NS
from typing import Any, cast

from dcs.mapping import Point
import pytest
from shapely.geometry import LineString, box
from shapely.geometry.base import BaseGeometry

from game.ato.flightplans.waypointbuilder import WaypointBuilder
from game.utils import feet


def point(x: float, y: float) -> Point:
    return Point(x, y, cast(Any, None))


def builder(path: list[Point], threats: BaseGeometry) -> WaypointBuilder:
    zones = NS(
        all=threats,
        path_threatened=lambda a, b: threats.intersects(
            LineString([(a.x, a.y), (b.x, b.y)])
        ),
    )
    coalition = NS(
        doctrine=NS(),
        opponent=NS(threat_zone=zones),
        nav_mesh=NS(shortest_path=lambda a, b: path),
        bullseye=None,
        game=NS(settings=NS()),
    )
    return WaypointBuilder(cast(Any, NS(coalition=coalition, is_helo=True)))


def test_prunes_a_long_detour_with_more_exposure_into_the_target_area() -> None:
    start, corner, target = point(0, 0), point(0, 100000), point(100000, 0)
    route = [start, corner, target]
    planner = builder(route, box(80000, -20000, 120000, 20000))
    assert list(planner.clean_nav_points(route)) == [corner]
    assert list(planner.clean_nav_points(route, prune_threatened_detours=True)) == []


def test_keeps_a_useful_short_detour_around_an_intervening_defence() -> None:
    start, corner, target = point(-10000, 0), point(0, 7000), point(10000, 0)
    route = [start, corner, target]
    planner = builder(route, box(-5000, -3000, 5000, 3000))
    assert list(planner.clean_nav_points(route, prune_threatened_detours=True)) == [
        corner
    ]


def test_prunes_small_exposure_saving_that_does_not_justify_a_huge_detour() -> None:
    start, corner, target = point(-10000, 0), point(0, 100000), point(10000, 0)
    route = [start, corner, target]
    planner = builder(route, box(-100, -100, 100, 100))
    assert list(planner.clean_nav_points(route, prune_threatened_detours=True)) == []


@pytest.mark.parametrize("reverse", [False, True])
def test_inbound_and_outbound_keep_endpoints_and_radio_altitude(reverse: bool) -> None:
    route = [point(0, 0), point(0, 100000), point(100000, 0)]
    if reverse:
        route.reverse()
    planner = builder(route, box(80000, -20000, 120000, 20000))
    nav = planner.nav_path(
        route[0], route[-1], feet(200), True, prune_threatened_detours=True
    )
    assert not nav
    assert len(route) == 3


def test_retained_detour_preserves_requested_radio_height(monkeypatch: Any) -> None:
    route = [point(-10000, 0), point(0, 7000), point(10000, 0)]
    planner = builder(route, box(-5000, -3000, 5000, 3000))
    monkeypatch.setattr(WaypointBuilder, "perturb", staticmethod(lambda p: p))
    nav = planner.nav_path(
        route[0], route[-1], feet(200), True, prune_threatened_detours=True
    )
    assert len(nav) == 1 and nav[0].position == route[1]
    assert nav[0].alt == feet(200) and nav[0].alt_type == "RADIO"


def test_other_flight_types_keep_the_existing_routing_policy() -> None:
    route = [point(0, 0), point(0, 100000), point(100000, 0)]
    planner = builder(route, box(80000, -20000, 120000, 20000))
    assert len(planner.nav_path(route[0], route[-1], feet(200))) == 1
