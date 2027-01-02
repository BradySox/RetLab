"""Who wins a front each turn: the quiet, retreating and outnumbered cases."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from game.ground_forces.combat_stance import CombatStance as S
from game.sim.missionresultsprocessor import MissionResultsProcessor

MINOR, WIN, STRONG = 0.1, 0.3, 0.5


def _result(
    monkeypatch: pytest.MonkeyPatch,
    units: tuple[int, int],
    losses: tuple[int, int],
    stances: tuple[S, S],
) -> float:
    """The verdict as blue sees it: positive is a win, 0 a stalemate."""
    front = SimpleNamespace(update_position=lambda: None)
    blue: Any = SimpleNamespace(
        id=1, name="blue", captured=SimpleNamespace(is_red=False)
    )
    red: Any = SimpleNamespace(id=2, name="red", captured=SimpleNamespace(is_red=True))
    blue.base = SimpleNamespace(total_frontline_units=units[0])
    red.base = SimpleNamespace(total_frontline_units=units[1])
    blue.stances, red.stances = {2: stances[0]}, {1: stances[1]}
    blue.connected_points = [red]
    blue.front_line_with = lambda _other: front

    messages: list[str] = []
    game: Any = SimpleNamespace(
        theater=SimpleNamespace(player_points=lambda: [blue]),
        message=lambda _title, text: messages.append(text),
    )
    debriefing: Any = SimpleNamespace(
        casualty_count=lambda cp: losses[0] if cp is blue else losses[1]
    )
    events: Any = SimpleNamespace(update_front_line=lambda _front: None)
    processor = MissionResultsProcessor(game)
    applied: list[float] = []

    def apply(winner: Any, loser: Any, delta: float, winner_attacked: bool) -> None:
        applied.append(delta if winner is blue else -delta)

    monkeypatch.setattr(processor, "apply_battle_result", apply)
    processor.commit_front_line_battle_impact(debriefing, events)
    assert len(messages) == 1
    return applied[0] if applied else 0.0


@pytest.mark.parametrize(
    "units, losses, stances, expected",
    [
        # Even losses are a stalemate, dug in or not.
        ((10, 10), (0, 0), (S.DEFENSIVE, S.DEFENSIVE), 0),
        ((2, 10), (0, 0), (S.DEFENSIVE, S.BREAKTHROUGH), 0),
        ((10, 10), (3, 3), (S.AMBUSH, S.AGGRESSIVE), 0),
        ((20, 10), (0, 0), (S.AGGRESSIVE, S.DEFENSIVE), 0),
        # An enemy that retreats gives up ground, whatever the losses were.
        ((30, 1), (0, 0), (S.AGGRESSIVE, S.RETREAT), WIN),
        ((30, 12), (3, 0), (S.AGGRESSIVE, S.RETREAT), WIN),
        ((30, 12), (5, 6), (S.AGGRESSIVE, S.RETREAT), WIN),
        ((30, 12), (0, 5), (S.AGGRESSIVE, S.RETREAT), STRONG),
        ((30, 12), (0, 0), (S.DEFENSIVE, S.RETREAT), MINOR),
        # Losses taken while heavily outnumbering them.
        ((31, 10), (3, 0), (S.AGGRESSIVE, S.DEFENSIVE), STRONG),
        ((25, 10), (3, 0), (S.AGGRESSIVE, S.DEFENSIVE), MINOR),
        ((31, 10), (3, 0), (S.DEFENSIVE, S.DEFENSIVE), -WIN),
        # Unchanged.
        ((10, 10), (0, 3), (S.AGGRESSIVE, S.DEFENSIVE), STRONG),
        ((10, 10), (5, 6), (S.AGGRESSIVE, S.DEFENSIVE), MINOR),
        ((10, 10), (0, 3), (S.DEFENSIVE, S.DEFENSIVE), MINOR),
        ((10, 10), (3, 0), (S.AGGRESSIVE, S.DEFENSIVE), -WIN),
        ((30, 10), (0, 0), (S.RETREAT, S.DEFENSIVE), -STRONG),
        ((0, 10), (0, 0), (S.DEFENSIVE, S.DEFENSIVE), -STRONG),
        ((10, 0), (0, 0), (S.DEFENSIVE, S.DEFENSIVE), STRONG),
    ],
)
def test_front_line_result(
    monkeypatch: pytest.MonkeyPatch,
    units: tuple[int, int],
    losses: tuple[int, int],
    stances: tuple[S, S],
    expected: float,
) -> None:
    assert _result(monkeypatch, units, losses, stances) == expected
