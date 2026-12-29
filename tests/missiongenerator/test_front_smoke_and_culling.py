"""Smoke rises, and nothing is culled, where a front's battles are (§111)."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from dcs.mapping import Point

from game.game import Game
from game.missiongenerator import visualsgenerator
from game.missiongenerator.frontlineconflictdescription import (
    FrontLineBounds,
    FrontLineConflictDescription,
)
from game.missiongenerator.visualsgenerator import VisualsGenerator
from game.theater import frontbattles
from game.theater.frontbattles import BattleSite, FrontBattles


def _point(x: float, y: float) -> Point:
    return Point(x, y, None)  # type: ignore[arg-type]


def _site(x: float, width: float) -> BattleSite:
    trace = ((x, 0.0), (x, width))
    return BattleSite(x, width / 2, 90.0, width, "Sector", 0.0, trace)


def _smoke(battles: Any, monkeypatch: pytest.MonkeyPatch, spacing: int) -> list[Point]:
    monkeypatch.setattr(visualsgenerator, "battles_for", lambda theater, front: battles)
    bounds = FrontLineBounds(_point(0, 0), _point(0, 4000))
    monkeypatch.setattr(
        FrontLineConflictDescription,
        "frontline_bounds",
        staticmethod(lambda front, theater: bounds),
    )
    generator = VisualsGenerator.__new__(VisualsGenerator)
    settings = SimpleNamespace(perf_smoke_spacing=spacing, max_frontline_width=10)
    generator.game = cast(
        Any, SimpleNamespace(settings=settings, theater=SimpleNamespace(terrain=None))
    )
    return list(generator._smoke_positions(cast(Any, None)))


def test_smoke_follows_the_battles(monkeypatch: pytest.MonkeyPatch) -> None:
    battles = FrontBattles((), (_site(50_000, 3000), _site(60_000, 3000)))
    points = _smoke(battles, monkeypatch, 1000)
    assert [(p.x, p.y) for p in points] == [
        (x, y) for x in (50_000, 60_000) for y in (0, 1000, 2000)
    ]


def test_long_battles_do_not_add_smoke(monkeypatch: pytest.MonkeyPatch) -> None:
    battles = FrontBattles((), (_site(0, 10_000), _site(5000, 10_000)))
    # 20 km of battles on a 10 km front: 10 columns, not 20.
    assert len(_smoke(battles, monkeypatch, 1000)) == 10


def test_a_front_without_battles_keeps_its_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert len(_smoke(None, monkeypatch, 1000)) == 4


@pytest.mark.parametrize("fought", [True, False])
def test_culling_keeps_the_battles_and_the_old_line(
    monkeypatch: pytest.MonkeyPatch, fought: bool
) -> None:
    battles = FrontBattles((), (_site(50_000, 2000),)) if fought else None
    monkeypatch.setattr(frontbattles, "battles_for", lambda theater, front: battles)
    monkeypatch.setattr(
        FrontLineConflictDescription,
        "frontline_position",
        classmethod(lambda cls, front, theater, settings: (_point(1, 1), None)),
    )
    front = SimpleNamespace(
        blue_cp=SimpleNamespace(position=_point(2, 2)),
        red_cp=SimpleNamespace(position=_point(3, 3)),
    )
    seen: list[Point] = []
    game = SimpleNamespace(
        theater=SimpleNamespace(
            conflicts=lambda: [front], controlpoints=[], terrain=None
        ),
        settings=SimpleNamespace(cruise_missile_strikes=False),
        blue=SimpleNamespace(ato=SimpleNamespace(packages=[])),
        red=SimpleNamespace(ato=SimpleNamespace(packages=[])),
    )
    events = SimpleNamespace(update_unculled_zones=seen.extend)
    Game.compute_unculled_zones(cast(Any, game), cast(Any, events))
    old = [(1, 1), (2, 2), (3, 3)]
    assert [(p.x, p.y) for p in seen] == old + ([(50_000, 1000)] if fought else [])
