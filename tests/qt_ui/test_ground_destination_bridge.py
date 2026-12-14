"""The main-map destination picker's campaign side (§131, row B375)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import json
from types import SimpleNamespace
from typing import Any

import pytest
from dcs import Point
from PySide6.QtWidgets import QApplication

from game.groundmovement.journey import GroundPosition, GroundRoute, GroundSegment
from game.theater.theaterloader import TheaterLoader
from qt_ui.widgets.map.grounddestination import (
    GroundDestinationBridge,
    movement_mask_rings,
)


@pytest.fixture(scope="module")
def theater() -> Any:
    return TheaterLoader("caucasus").load()


def make_bridge(theater: Any, preview: Any) -> tuple[Any, GroundDestinationBridge]:
    _app = QApplication.instance() or QApplication([])
    game = SimpleNamespace(turn=3, theater=theater)
    origin = theater.terrain.airports["Kutaisi"].position
    picked: list[Any] = []
    cancelled: list[bool] = []
    bridge = GroundDestinationBridge(
        game,  # type: ignore[arg-type]
        Point(origin.x, origin.y, theater.terrain),
        "Armor Alpha",
        preview,
        picked.append,
        lambda: cancelled.append(True),
    )
    return SimpleNamespace(game=game, picked=picked, cancelled=cancelled), bridge


def route_preview(position: GroundPosition) -> Any:
    start = GroundPosition(position.x - 1000, position.z)
    middle = GroundPosition(position.x - 500, position.z)
    return SimpleNamespace(
        road_distance_m=500.0,
        offroad_distance_m=500.0,
        arrival_in_turns=1,
        route=GroundRoute(
            (
                GroundSegment(start, middle, True),
                GroundSegment(middle, position, False),
            )
        ),
    )


def test_initial_sends_origin_and_a_water_mask(theater: Any) -> None:
    _, bridge = make_bridge(theater, route_preview)
    data = json.loads(bridge.initial())
    assert data["name"] == "Armor Alpha"
    assert 41 < data["origin"]["lat"] < 43
    mask = data["movement_mask"]
    assert mask == movement_mask_rings(bridge.game)
    # The first ring frames the map; the rest are the drivable land's rings.
    assert len(mask[0]) == 4 and len(mask) > 1


def test_preview_returns_route_in_lat_lon(theater: Any) -> None:
    _, bridge = make_bridge(theater, route_preview)
    result = json.loads(bridge.preview(42.2, 42.5))
    assert result["valid"] and result["arrival_in_turns"] == 1
    assert [s["on_road"] for s in result["segments"]] == [True, False]
    end = result["segments"][-1]["end"]
    assert end["lat"] == pytest.approx(42.2, abs=1e-4)
    assert end["lng"] == pytest.approx(42.5, abs=1e-4)


def test_blocked_point_reports_reason_and_never_picks(theater: Any) -> None:
    def blocked(position: GroundPosition) -> Any:
        raise ValueError("that point is in the sea")

    state, bridge = make_bridge(theater, blocked)
    assert json.loads(bridge.pick(42.0, 41.0)) == {
        "valid": False,
        "error": "that point is in the sea",
    }
    assert state.picked == [] and not bridge.closed


def test_pick_closes_and_turn_change_blocks(theater: Any) -> None:
    state, bridge = make_bridge(theater, route_preview)
    assert json.loads(bridge.pick(42.2, 42.5))["valid"]
    assert len(state.picked) == 1 and bridge.closed
    assert not json.loads(bridge.preview(42.2, 42.5))["valid"]

    state, bridge = make_bridge(theater, route_preview)
    state.game.turn += 1
    assert "turn changed" in json.loads(bridge.preview(42.2, 42.5))["error"]


def test_dismiss_cancels_once(theater: Any) -> None:
    state, bridge = make_bridge(theater, route_preview)
    bridge.dismiss()
    bridge.dismiss()
    assert state.cancelled == [True]
