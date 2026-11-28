"""Red drops attack packages that cannot arrive before the mission ends (2026-11-28).

Far escorts and busy takeoff queues left about one red attack package in eight with
an earliest TOT past the end of the mission; it never reached its target. Blue, the
outside AI's packages, CAP and ASAP support are never dropped.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from game.ato.flighttype import FlightType
from game.commander.packagefulfiller import PackageFulfiller
from game.theater import Player

NOW = datetime(2000, 1, 1, 12)
MISSION = timedelta(minutes=45)


def _fulfiller(player: Player, drop: bool = True) -> PackageFulfiller:
    fulfiller = PackageFulfiller.__new__(PackageFulfiller)
    fulfiller.coalition = SimpleNamespace(player=player)  # type: ignore[assignment]
    fulfiller.mission_duration = MISSION
    fulfiller.drop_late_red = drop
    return fulfiller


def _package(task: FlightType, players: bool = False, asap: bool = False) -> Any:
    return SimpleNamespace(primary_task=task, has_players=players, auto_asap=asap)


@pytest.fixture
def earliest(monkeypatch: pytest.MonkeyPatch) -> Any:
    holder = SimpleNamespace(minutes=60)

    class _Estimator:
        def __init__(self, package: Any) -> None:
            pass

        def earliest_tot(self, now: datetime) -> datetime:
            return now + timedelta(minutes=holder.minutes)

    monkeypatch.setattr("game.ato.traveltime.TotEstimator", _Estimator)
    return holder


def test_a_red_strike_that_lands_after_the_end_is_dropped(earliest: Any) -> None:
    assert _fulfiller(Player.RED).arrives_after_mission_end(
        _package(FlightType.STRIKE), NOW
    )


def test_one_that_makes_it_is_kept(earliest: Any) -> None:
    earliest.minutes = 40
    assert not _fulfiller(Player.RED).arrives_after_mission_end(
        _package(FlightType.STRIKE), NOW
    )


def test_blue_cap_asap_players_and_the_outside_ai_are_never_dropped(
    earliest: Any,
) -> None:
    red = _fulfiller(Player.RED)
    assert not _fulfiller(Player.BLUE).arrives_after_mission_end(
        _package(FlightType.STRIKE), NOW
    )
    assert not _fulfiller(Player.RED, drop=False).arrives_after_mission_end(
        _package(FlightType.STRIKE), NOW
    )
    for package in (
        _package(FlightType.BARCAP),
        _package(FlightType.STRIKE, players=True),
        _package(FlightType.STRIKE, asap=True),
    ):
        assert not red.arrives_after_mission_end(package, NOW)


def test_the_final_schedule_drops_a_late_red_package(earliest: Any) -> None:
    from game.coalition import Coalition

    late, on_time, cap = (
        _package(FlightType.BAI),
        _package(FlightType.CAS),
        _package(FlightType.BARCAP),
    )
    for package in (late, on_time, cap):
        package.target = SimpleNamespace(name="target")
    removed: list[Any] = []
    times = {id(late): 60, id(on_time): 30, id(cap): 90}

    class _Estimator:
        def __init__(self, package: Any) -> None:
            self.package = package

        def earliest_tot(self, now: datetime) -> datetime:
            return now + timedelta(minutes=times[id(self.package)])

    import game.ato.traveltime

    game.ato.traveltime.TotEstimator = _Estimator  # type: ignore[misc,assignment]
    coalition: Any = Coalition.__new__(Coalition)
    coalition.game = SimpleNamespace(
        settings=SimpleNamespace(desired_player_mission_duration=MISSION)
    )
    coalition.ato = SimpleNamespace(
        packages=[late, on_time, cap], remove_package=removed.append
    )
    coalition._drop_late_attacks(NOW)
    assert removed == [late]
