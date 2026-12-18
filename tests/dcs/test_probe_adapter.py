"""The A-10C II's Probe Refueling Adapter (DCS 2.9.34): ticked on a flight, drogue
tankers serve it as well as boom tankers. Never ticked by the planner."""

from types import SimpleNamespace

from dcs.planes import A_10C_2

from game.ato.flight import PROBE_ADAPTER_PROPERTY, Flight
from game.dcs.aircrafttype import AircraftType, AirRefuelType, flight_can_refuel_from

BOOM = SimpleNamespace(
    tanker_refuel_types=frozenset({AirRefuelType.BOOM}),
    tanker_refuels_helicopters=False,
)
DROGUE = SimpleNamespace(
    tanker_refuel_types=frozenset({AirRefuelType.PROBE}),
    tanker_refuels_helicopters=False,
)


def _a10() -> SimpleNamespace:
    return SimpleNamespace(
        air_refuel_type=AirRefuelType.BOOM,
        helicopter=False,
        cannot_air_refuel=False,
        probe_liveries=frozenset(),
    )


def _can(receiver: object, tanker: object, adapter: bool) -> bool:
    return AircraftType.can_refuel_from(receiver, tanker, adapter)  # type: ignore[arg-type]


def test_the_property_id_is_dcs_own() -> None:
    assert PROBE_ADAPTER_PROPERTY in A_10C_2.properties


def test_without_the_adapter_a_drogue_tanker_does_not_serve() -> None:
    assert not _can(_a10(), DROGUE, False)
    assert _can(_a10(), BOOM, False)


def test_with_the_adapter_both_tankers_serve() -> None:
    assert _can(_a10(), DROGUE, True)
    assert _can(_a10(), BOOM, True)


def test_the_adapter_never_overrides_a_jet_that_cannot_refuel() -> None:
    receiver = _a10()
    receiver.cannot_air_refuel = True
    assert not _can(receiver, DROGUE, True)


def _flight(*ticks: bool) -> SimpleNamespace:
    members = [
        SimpleNamespace(properties={PROBE_ADAPTER_PROPERTY: t} if t else {})
        for t in ticks
    ]
    return SimpleNamespace(
        iter_members=lambda: iter(members),
        unit_type=SimpleNamespace(probe_liveries=frozenset()),
    )


def test_a_flight_has_the_adapter_when_any_jet_is_ticked() -> None:
    assert Flight.probe_adapter.fget(_flight(False, True)) is True  # type: ignore[attr-defined]
    assert Flight.probe_adapter.fget(_flight(False, False)) is False  # type: ignore[attr-defined]


def test_flight_can_refuel_from_reads_the_flights_adapter() -> None:
    a10 = _a10()

    class Receiver:
        def can_refuel_from(self, tanker: object, probe_adapter: bool = False) -> bool:
            return _can(a10, tanker, probe_adapter)

    receiver = Receiver()
    ticked = SimpleNamespace(probe_adapter=True)
    plain = SimpleNamespace()
    assert flight_can_refuel_from(receiver, ticked, DROGUE)  # type: ignore[arg-type]
    assert not flight_can_refuel_from(receiver, plain, DROGUE)  # type: ignore[arg-type]
