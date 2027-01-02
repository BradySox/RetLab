"""Recon/KICAS search boxes (upstream #1004): geometry and the one role each takes."""

import pickle
from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs import Point
from dcs.mapping import LatLng
from dcs.terrain import Caucasus

from game.ato.flighttype import FlightType
from game.theater.player import Player
from game.theater.searcharea import (
    KICAS_SEARCH_AREA_SIZE,
    RECON_SEARCH_AREA_SIZE,
    SearchArea,
    manual_search_area,
)
from game.theater.theaterloader import ALL_TERRAINS
from game.utils import nautical_miles

TERRAIN = Caucasus()


class StubCoalition:
    name = "blue"


def _area(role: FlightType = FlightType.RECON) -> SearchArea:
    return SearchArea(
        "box",
        Point(1000, 2000, TERRAIN),
        nautical_miles(2),
        nautical_miles(4),
        cast(Any, StubCoalition()),
        role=role,
    )


def test_corners_run_clockwise_from_northeast() -> None:
    # DCS x is north, y is east. Width runs east-west, length north-south.
    area = _area()
    half_w = area.width.meters / 2
    half_l = area.length.meters / 2
    expected = [
        (half_l, half_w),
        (-half_l, half_w),
        (-half_l, -half_w),
        (half_l, -half_w),
    ]
    for corner, (dx, dy) in zip(area.corners(), expected):
        assert corner.x == pytest.approx(1000 + dx)
        assert corner.y == pytest.approx(2000 + dy)


@pytest.mark.parametrize("role", [FlightType.RECON, FlightType.KICAS])
def test_a_box_takes_only_its_own_role(role: FlightType) -> None:
    area = _area(role)
    assert list(area.mission_types(Player.BLUE)) == [role]
    assert not area.is_friendly(Player.BLUE)
    assert not area.is_friendly(Player.RED)


def test_manual_box_takes_the_role_size() -> None:
    theater = cast(Any, SimpleNamespace(terrain=TERRAIN))
    center = Point(0, 0, TERRAIN).latlng()
    recon = manual_search_area(theater, center, FlightType.RECON, cast(Any, None))
    kicas = manual_search_area(theater, center, FlightType.KICAS, cast(Any, None))
    assert recon is not None and kicas is not None
    assert recon.width == recon.length == RECON_SEARCH_AREA_SIZE
    assert kicas.width == kicas.length == KICAS_SEARCH_AREA_SIZE


@pytest.mark.parametrize("terrain", ALL_TERRAINS, ids=lambda terrain: terrain.name)
def test_every_map_takes_a_box_over_its_airfields(terrain: Any) -> None:
    theater = cast(Any, SimpleNamespace(terrain=terrain))
    refused = [
        airport.name
        for airport in terrain.airports.values()
        if manual_search_area(
            theater, airport.position.latlng(), FlightType.KICAS, cast(Any, None)
        )
        is None
    ]
    assert refused == []


def test_a_point_off_the_map_makes_no_box() -> None:
    theater = cast(Any, SimpleNamespace(terrain=TERRAIN))
    assert (
        manual_search_area(theater, LatLng(-60, -120), FlightType.KICAS, None)  # type: ignore[arg-type]
        is None
    )


def test_other_roles_are_refused() -> None:
    theater = cast(Any, SimpleNamespace(terrain=TERRAIN))
    with pytest.raises(ValueError):
        manual_search_area(theater, LatLng(42, 42), FlightType.STRIKE, cast(Any, None))


def test_a_box_survives_a_save() -> None:
    area = _area(FlightType.KICAS)
    loaded = pickle.loads(pickle.dumps(area))
    assert loaded.role is FlightType.KICAS
    assert [c.x for c in loaded.corners()] == [c.x for c in area.corners()]


def test_player_only_roles() -> None:
    assert {t for t in FlightType if t.requires_client} == {
        FlightType.RECON,
        FlightType.KICAS,
    }
