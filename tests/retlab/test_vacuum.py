"""Vacuum ELINT (§118): the planner rule. Its SkyEye calls went 2026-12-06."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from game.ato.flighttype import FlightType
from game.retlab.vacuum import has_vacuum, plan_vacuum
from game.theater.player import Player


def _package(primary: FlightType, *tasks: FlightType) -> Any:
    flights = [SimpleNamespace(flight_type=t) for t in (primary, *tasks)]
    return SimpleNamespace(
        primary_task=primary,
        primary_flight=SimpleNamespace(departure="Incirlik"),
        flights=flights,
        target=SimpleNamespace(is_carrier=False, is_fleet=False),
    )


def _coalition(packages: list[Any], on: bool = True, squadron: Any = None) -> Any:
    wing = SimpleNamespace(best_squadron_for=lambda *a, **k: squadron)
    game = SimpleNamespace(settings=SimpleNamespace(vacuum_elint=on))
    return SimpleNamespace(
        player=Player.BLUE,
        game=game,
        ato=SimpleNamespace(packages=packages),
        air_wing=wing,
    )


def test_no_vacuum_without_a_sead_flight() -> None:
    ato = [_package(FlightType.AEWC), _package(FlightType.BAI)]
    calls: list[Any] = []
    coalition = _coalition(ato)
    coalition.air_wing.best_squadron_for = lambda *a, **k: calls.append(a)
    assert plan_vacuum(coalition) is None
    assert calls == []


def test_no_vacuum_with_the_setting_off() -> None:
    ato = [_package(FlightType.AEWC), _package(FlightType.SEAD, FlightType.DEAD)]
    assert plan_vacuum(_coalition(ato, on=False)) is None


def test_one_dead_flight_asks_the_wing_for_a_vacuum() -> None:
    asked: list[Any] = []
    ato = [_package(FlightType.AEWC), _package(FlightType.DEAD)]
    coalition = _coalition(ato)

    def best(*args: Any, **kwargs: Any) -> None:
        asked.append(args)

    coalition.air_wing.best_squadron_for = best
    assert plan_vacuum(coalition) is None  # no squadron free
    assert asked == [("Incirlik", FlightType.ELINT, 1, False)]


def test_one_vacuum_a_turn() -> None:
    ato = [
        _package(FlightType.AEWC, FlightType.ELINT),
        _package(FlightType.SEAD, FlightType.DEAD),
    ]
    assert has_vacuum(SimpleNamespace(packages=ato))  # type: ignore[arg-type]
    assert plan_vacuum(_coalition(ato)) is None
