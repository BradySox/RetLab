"""Recon/KICAS (upstream #1004) fly the edge of their box and close the loop."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs import Point
from dcs.terrain import Caucasus

import game.ato.flightplans.searcharea as searcharea
from game.ato.flightplans.flightplanbuildertypes import FlightPlanBuilderTypes
from game.ato.flightplans.invalidobjectivelocation import InvalidObjectiveLocation
from game.ato.flightplans.searcharea import Builder
from game.ato.flighttype import FlightType
from game.theater.searcharea import SearchArea
from game.utils import Distance, feet, nautical_miles

TERRAIN = Caucasus()


def _point(x: float, y: float) -> Point:
    return Point(x, y, TERRAIN)


class _FakeWaypointBuilder:
    def __init__(self, flight: Any) -> None:
        self.get_patrol_altitude = feet(20000)

    @staticmethod
    def _wp(name: str, position: Point) -> SimpleNamespace:
        return SimpleNamespace(name=name, position=position, alt=feet(20000))

    def takeoff(self, departure: Any) -> SimpleNamespace:
        return self._wp("TAKEOFF", departure.position)

    def land(self, arrival: Any) -> SimpleNamespace:
        return self._wp("LAND", arrival.position)

    def divert(self, divert: Any) -> None:
        return None

    def bullseye(self) -> SimpleNamespace:
        return self._wp("BULLSEYE", _point(0, 0))

    def nav_path(self, a: Point, b: Point, altitude: Distance) -> list[Any]:
        return []

    def search_area_corner(self, position: Point, altitude: Distance) -> Any:
        return self._wp("SEARCH AREA", position)


def _box(role: FlightType = FlightType.KICAS) -> SearchArea:
    return SearchArea(
        "box",
        _point(200_000, 0),
        nautical_miles(50),
        nautical_miles(50),
        cast(Any, None),
        role=role,
    )


def _flight(target: Any, role: FlightType = FlightType.KICAS) -> Any:
    return SimpleNamespace(
        flight_type=role,
        departure=SimpleNamespace(position=_point(0, 0)),
        arrival=SimpleNamespace(position=_point(0, 0)),
        divert=None,
        package=SimpleNamespace(target=target),
        coalition=SimpleNamespace(game=SimpleNamespace(settings=SimpleNamespace())),
    )


def _layout(flight: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(searcharea, "WaypointBuilder", _FakeWaypointBuilder)
    return Builder(cast(Any, flight)).layout()


@pytest.mark.parametrize("role", [FlightType.RECON, FlightType.KICAS])
def test_both_roles_get_the_search_plan(role: FlightType) -> None:
    assert (
        FlightPlanBuilderTypes.for_flight(cast(Any, _flight(_box(), role))) is Builder
    )


def test_the_route_tours_every_corner_and_closes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box = _box()
    layout = _layout(_flight(box), monkeypatch)
    flown = [
        layout.patrol_start.position,
        *(wp.position for wp in layout.patrol_corners),
        layout.patrol_end.position,
    ]
    assert flown[:4] == box.corners()
    assert flown[-1] == flown[0]


def test_a_box_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    flight = _flight(SimpleNamespace(name="site", position=_point(0, 0)))
    with pytest.raises(InvalidObjectiveLocation):
        _layout(flight, monkeypatch)
