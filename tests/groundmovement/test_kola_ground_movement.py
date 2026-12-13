"""Coastal and inland Kola access uses the movement mask, including in old saves."""

from typing import Any

import pytest
from dcs import Point

from game.groundmovement.base import formation
from game.groundmovement.journey import GroundSegment
from game.groundmovement.orders import GroundPosition as P
from game.groundmovement.routing import CampaignGroundRouter, GroundRouteError
from game.groundmovement.terrain import movement_landmap
from game.theater.player import Player
from game.theater.theaterloader import TheaterLoader
from tests.groundmovement.test_armor_movement_planning import world  # noqa: F401


@pytest.fixture
def kola(world: Any) -> Any:  # noqa: F811
    theater = TheaterLoader("kola").load()
    # Keep the fixture's control points and load the shipped terrain just
    # as a saved campaign does when reopening its existing landmap path.
    world.game.theater.landmap_path = theater.landmap_path
    world.game.theater.landmap = theater.landmap
    world.game.theater.terrain = theater.terrain
    for cp, name in (
        (world.a, "Kallax"),
        (world.b, "Bodo"),
        (world.enemy, "Kittila"),
    ):
        cp.position = theater.terrain.airports[name].position
        cp.convoy_routes.clear()
    world.source.position = Point(-68000, -330000, theater.terrain)
    return world


def test_stock_access_and_formation_use_the_same_mask(kola: Any) -> None:
    game = kola.game
    for name in (
        "Andoya",
        "Bardufoss",
        "Bodo",
        "Jokkmokk",
        "Kalixfors",
        "Kallax",
        "Kiruna",
        "Vidsel",
    ):
        airport = game.theater.terrain.airports[name]
        kola.b.position = airport.position
        router = CampaignGroundRouter.for_game(game, Player.BLUE)
        center = P(airport.position.x, airport.position.y)
        assert router.base_access_position(kola.b) == center
        for point in formation(game, center, 4):
            assert router.allowed(GroundSegment(center, point, False))


def test_islands_and_open_water_stay_disconnected(kola: Any) -> None:
    router = CampaignGroundRouter(movement_landmap(kola.game.theater), [])
    mainland = P(-274102.5, -10878.5)
    water = P(-300000, 0)
    with pytest.raises(GroundRouteError, match="Destination position is outside"):
        router.plan(mainland, water, 100000, 50000)
    with pytest.raises(GroundRouteError, match="Starting position is outside"):
        router.plan(water, mainland, 100000, 50000)
    with pytest.raises(GroundRouteError, match="off-road"):
        router.plan(P(151540, -254452), mainland, 100000, 50000)


def test_default_terrain_keeps_placement_exclusions(world: Any) -> None:  # noqa: F811
    assert movement_landmap(world.game.theater) is world.game.theater.landmap
