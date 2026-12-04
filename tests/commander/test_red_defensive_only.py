"""§134 Red flies air patrols only: red plans no offensive middle and no SEAD escort."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from game.commander.missionproposals import EscortType
from game.commander.packagefulfiller import PackageFulfiller
from game.commander.tasks.compound.defendbases import DefendBases
from game.commander.tasks.compound.nextaction import PlanNextAction
from game.commander.tasks.compound.protectairspace import ProtectAirSpace
from game.settings import Settings
from game.theater.player import Player


def test_the_setting_is_off_by_default() -> None:
    assert Settings().red_air_defensive_only is False


def _methods(
    monkeypatch: pytest.MonkeyPatch, player: Player, enabled: bool
) -> list[str]:
    monkeypatch.setattr(PlanNextAction, "_storm_holds_cas", lambda self, s: False)
    monkeypatch.setattr(
        PlanNextAction, "_offensive_tempo_exhausted", lambda self, s: False
    )
    monkeypatch.setattr(
        PlanNextAction,
        "_offensive_order",
        lambda self, s: list(PlanNextAction._OFFENSIVE_FACTORIES),
    )
    state = MagicMock()
    state.context.coalition.player = player
    state.context.settings.red_air_defensive_only = enabled
    task = PlanNextAction(aircraft_cold_start=False)
    return [type(m[0]).__name__ for m in task.each_valid_method(state)]


def test_red_plans_only_defense(monkeypatch: pytest.MonkeyPatch) -> None:
    names = _methods(monkeypatch, Player.RED, enabled=True)
    assert ProtectAirSpace.__name__ in names
    assert DefendBases.__name__ in names
    assert not set(names) & set(PlanNextAction._OFFENSIVE_FACTORIES)


@pytest.mark.parametrize("player, enabled", [(Player.BLUE, True), (Player.RED, False)])
def test_offense_stays_otherwise(
    monkeypatch: pytest.MonkeyPatch, player: Player, enabled: bool
) -> None:
    names = _methods(monkeypatch, player, enabled)
    assert set(PlanNextAction._OFFENSIVE_FACTORIES) <= set(names)


def _settings(enabled: bool) -> SimpleNamespace:
    return SimpleNamespace(
        auto_ato_player_missions_asap=False,
        default_start_type=None,
        single_sead_escort_flavour=False,
        front_line_sead_escort=False,
        red_air_defensive_only=enabled,
    )


@pytest.mark.parametrize(
    "player, enabled, dropped",
    [(Player.RED, True, True), (Player.BLUE, True, False), (Player.RED, False, False)],
)
def test_sead_escort_dropped_for_red_only(
    player: Player, enabled: bool, dropped: bool
) -> None:
    coalition = SimpleNamespace(player=player)
    fulfiller = PackageFulfiller(
        coalition, None, None, _settings(enabled)  # type: ignore[arg-type]
    )
    assert fulfiller.no_sead_escort is dropped


def test_fighter_escort_survives_the_drop() -> None:
    fulfiller = object.__new__(PackageFulfiller)
    fulfiller._threat_zones = MagicMock()
    fulfiller.front_line_sead_escort = False
    fulfiller.no_sead_escort = True
    fulfiller.coalition = MagicMock()
    fulfiller.coalition.doctrine.always_escort_strikes = False
    builder = MagicMock()
    builder.package.flights = [MagicMock()]
    threats = fulfiller.check_needed_escorts(builder)
    assert threats.get(EscortType.AirToAir) is True
    assert EscortType.Sead not in threats
