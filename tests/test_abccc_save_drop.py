"""§117's ABCCC (2026-12-06) and §118's Vacuum ELINT (2026-12-08): an old save's
flight of either is dropped on load."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from game.ato.flighttype import FlightType
from game.migrator import Migrator


def test_a_saved_abccc_unpickles_as_a_transport() -> None:
    assert FlightType("ABCCC") is FlightType.TRANSPORT


def test_a_saved_vacuum_elint_unpickles_as_a_transport() -> None:
    assert FlightType("ELINT") is FlightType.TRANSPORT


class _Package:
    def __init__(self, primary: FlightType, *types: FlightType) -> None:
        self.primary_task = primary
        self.flights = [SimpleNamespace(flight_type=t) for t in types]
        self.removed: list[Any] = []

    def remove_flight(self, flight: Any) -> None:
        self.flights.remove(flight)
        self.removed.append(flight)


def test_the_migrator_drops_a_transport_from_an_awacs_package() -> None:
    awacs = _Package(
        FlightType.AEWC, FlightType.AEWC, FlightType.TRANSPORT, FlightType.ESCORT
    )
    airlift = _Package(FlightType.TRANSPORT, FlightType.TRANSPORT)
    migrator = Migrator.__new__(Migrator)
    migrator.game = SimpleNamespace(  # type: ignore[assignment]
        coalitions=[SimpleNamespace(ato=SimpleNamespace(packages=[awacs, airlift]))]
    )
    migrator._drop_abccc_flights()
    assert [f.flight_type for f in awacs.flights] == [
        FlightType.AEWC,
        FlightType.ESCORT,
    ]
    assert len(airlift.flights) == 1
