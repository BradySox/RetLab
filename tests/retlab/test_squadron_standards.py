"""Squadron standards: one set of comm-card values for every campaign (§138)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional
from uuid import uuid4

import pytest
from dcs.ships import CVN_71, CVN_73, Stennis

from game.ato.flighttype import FlightType
from game.dcs.aircrafttype import AirRefuelType
from game.lasercodes.lasercoderegistry import LaserCodeRegistry
from game.missiongenerator.aircraft import modex
from game.missiongenerator.aircraft.flightgroupconfigurator import (
    FlightGroupConfigurator,
)
from game.missiongenerator.aircraft.modex import ModexAllocator
from game.radio.radios import MHz, RadioRegistry
from game.radio.tacan import TacanChannel, TacanRegistry
from game.retlab import squadron_standards as ss
from game.retlab.squadron_standards import (
    SquadronStandards,
    StandardsRadioPlan,
    is_valid_laser_code,
    parse_frequency,
)
from game.theater import start_generator
from game.theater.start_generator import GenericCarrierGroundObjectGenerator


def _standards(**data: Any) -> SquadronStandards:
    return SquadronStandards.from_dict(data)


@pytest.fixture
def saved(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Any:
    """Point the store at a temp file; returns a function that saves standards."""
    path = tmp_path / "squadron_standards.json"
    monkeypatch.setattr(ss, "_store_path", lambda: path)
    monkeypatch.setattr(ss, "_cache", None)

    def save(**data: Any) -> SquadronStandards:
        standards = _standards(**data)
        ss.save(standards)
        return standards

    return save


# --- The file ------------------------------------------------------------------


def test_a_blank_store_changes_nothing() -> None:
    assert SquadronStandards().is_empty
    assert _standards().is_empty
    assert SquadronStandards.from_dict("not a dict").is_empty


def test_round_trip(saved: Any) -> None:
    standards = saved(
        awacs_callsign="Chainsaw",
        tanker_boom_callsign="Texaco",
        tanker_basket_callsign="Arco",
        jtac_callsign="Axeman",
        awacs_frequencies=["251"],
        tanker_frequencies=["277.0", "278.5"],
        jtac_frequencies=["133.000"],
        strike_frequencies=["264"],
        tanker_tacans=["51y"],
        carrier_hull="CVN-73 George Washington",
        first_laser_code=1511,
        first_modex_block=3,
        modex_every_squadron=True,
    )
    assert ss.load() == standards
    assert standards.to_dict()["tanker_frequencies"] == ["277.000", "278.500"]
    assert standards.tanker_tacans == [TacanChannel.parse("51Y")]


def test_bad_values_are_dropped_not_fatal() -> None:
    standards = _standards(
        awacs_callsign="",
        jtac_callsign="Chainsaw",  # not a DCS JTAC name
        awacs_frequencies=["500", "251"],
        tanker_frequencies=["abc", "277", "277"],
        tanker_tacans=["999X", "Q"],
        carrier_hull="CVN-99",
        first_laser_code=1599,
        first_modex_block=12,
    )
    assert standards.awacs_callsign is None
    assert standards.jtac_callsign is None
    assert standards.awacs_frequencies == [MHz(251)]
    assert standards.tanker_frequencies == [MHz(277)]
    assert standards.tanker_tacans == []
    assert standards.carrier_hull is None
    assert standards.first_laser_code is None
    assert standards.first_modex_block is None


def test_a_corrupt_file_loads_as_blank(saved: Any) -> None:
    ss._store_path().write_text("{not json", encoding="utf-8")
    assert ss.load().is_empty


def test_frequency_parsing() -> None:
    assert parse_frequency("133") == MHz(133)
    assert parse_frequency(" 251.25 ") == MHz(251, 250)
    assert parse_frequency("29.9") is None
    assert parse_frequency("400") is None
    assert parse_frequency(None) is None


@pytest.mark.parametrize("code", [1511, 1688, 1788, 1611])
def test_valid_laser_codes(code: int) -> None:
    assert is_valid_laser_code(code)


@pytest.mark.parametrize("code", [1499, 1599, 1810, 2511, 151])
def test_invalid_laser_codes(code: int) -> None:
    assert not is_valid_laser_code(code)


# --- Callsigns -----------------------------------------------------------------


def _tanker_squadron(*kinds: AirRefuelType) -> Any:
    return SimpleNamespace(aircraft=SimpleNamespace(tanker_refuel_types=set(kinds)))


def test_tankers_split_by_boom_and_basket() -> None:
    standards = _standards(tanker_boom_callsign="Texaco", tanker_basket_callsign="Arco")
    boom = _tanker_squadron(AirRefuelType.BOOM)
    basket = _tanker_squadron(AirRefuelType.PROBE)
    assert ss.support_callsign(standards, FlightType.REFUELING, boom) == "Texaco"
    assert ss.support_callsign(standards, FlightType.REFUELING, basket) == "Arco"
    assert ss.support_callsign(standards, FlightType.BARCAP, boom) is None


def _flight(flight_type: FlightType, blue: bool) -> Any:
    return SimpleNamespace(
        flight_type=flight_type,
        coalition=SimpleNamespace(player=SimpleNamespace(is_blue=blue)),
        squadron=_tanker_squadron(AirRefuelType.BOOM),
    )


def test_the_awacs_callsign_is_blue_only(saved: Any) -> None:
    saved(awacs_callsign="Chainsaw")
    assert ss.standard_callsign_for(_flight(FlightType.AEWC, blue=True)) == "Chainsaw"
    assert ss.standard_callsign_for(_flight(FlightType.AEWC, blue=False)) is None
    assert ss.standard_callsign_for(_flight(FlightType.BARCAP, blue=True)) is None


def test_no_saved_games_folder_means_no_callsign() -> None:
    # Headless: persistency was never set up, so the store cannot be found.
    assert ss.standard_callsign_for(_flight(FlightType.AEWC, blue=True)) is None


# --- Frequencies and TACANs ------------------------------------------------------


def test_the_plan_hands_out_numbers_in_order_then_runs_out() -> None:
    registry = RadioRegistry()
    plan = StandardsRadioPlan(
        _standards(tanker_frequencies=["277", "278"]), registry, TacanRegistry()
    )
    assert MHz(277) in registry.allocated_channels
    assert plan.next_frequency("tanker") == MHz(277)
    assert plan.next_frequency("tanker") == MHz(278)
    assert plan.next_frequency("tanker") is None
    assert plan.next_frequency("awacs") is None


def test_a_number_the_map_uses_is_skipped() -> None:
    registry = RadioRegistry()
    registry.reserve(MHz(251))  # a tower on this map
    plan = StandardsRadioPlan(
        _standards(awacs_frequencies=["251", "252"]), registry, TacanRegistry()
    )
    assert plan.next_frequency("awacs") == MHz(252)


def test_a_package_already_on_a_standard_number_keeps_it() -> None:
    registry = RadioRegistry()
    registry.reserve(MHz(264))  # reserve_ato_frequencies, from an earlier generation
    plan = StandardsRadioPlan(
        _standards(strike_frequencies=["264", "265"]),
        registry,
        TacanRegistry(),
        in_use={MHz(264)},
    )
    assert plan.next_frequency("strike") == MHz(265)


def test_tanker_tacans_are_reserved() -> None:
    tacans = TacanRegistry()
    plan = StandardsRadioPlan(
        _standards(tanker_tacans=["51Y", "52Y"]), RadioRegistry(), tacans
    )
    assert TacanChannel.parse("51Y") in tacans.allocated_channels
    assert plan.next_tanker_tacan() == TacanChannel.parse("51Y")
    assert plan.next_tanker_tacan() == TacanChannel.parse("52Y")
    assert plan.next_tanker_tacan() is None


class _Package:
    def __init__(self, *types: FlightType) -> None:
        self.flights = [SimpleNamespace(flight_type=t) for t in types]
        self.frequency = None


def _configurator(
    flight_type: FlightType,
    package: _Package,
    plan: Optional[StandardsRadioPlan],
    blue: bool = True,
) -> FlightGroupConfigurator:
    configurator = object.__new__(FlightGroupConfigurator)
    configurator.flight = SimpleNamespace(  # type: ignore[assignment]
        flight_type=flight_type,
        frequency=None,
        package=package,
        coalition=SimpleNamespace(player=SimpleNamespace(is_blue=blue)),
    )
    configurator.mission_data = SimpleNamespace(  # type: ignore[assignment]
        standards_plan=plan, tankers=[], awacs=[]
    )
    configurator.radio_registry = RadioRegistry()
    return configurator


def _plan() -> StandardsRadioPlan:
    return StandardsRadioPlan(
        _standards(
            awacs_frequencies=["251"],
            tanker_frequencies=["277"],
            strike_frequencies=["264"],
        ),
        RadioRegistry(),
        TacanRegistry(),
    )


def test_a_tanker_package_takes_the_tanker_net() -> None:
    configurator = _configurator(
        FlightType.REFUELING, _Package(FlightType.REFUELING), _plan()
    )
    assert configurator.package_role() == "tanker"


def test_a_strike_package_takes_strike() -> None:
    configurator = _configurator(
        FlightType.STRIKE, _Package(FlightType.STRIKE, FlightType.ESCORT), _plan()
    )
    assert configurator.package_role() == "strike"


def test_a_buddy_tanker_in_a_strike_package_gets_the_tanker_net() -> None:
    plan = _plan()
    package = _Package(FlightType.STRIKE, FlightType.REFUELING)
    configurator = _configurator(FlightType.REFUELING, package, plan)
    assert configurator.dedicated_support_frequency(MHz(264)) == MHz(277)


def test_red_ignores_the_standards() -> None:
    configurator = _configurator(
        FlightType.AEWC, _Package(FlightType.AEWC), _plan(), blue=False
    )
    assert configurator.standards_plan() is None


# --- Laser codes -----------------------------------------------------------------


def test_laser_codes_count_up_from_the_first_code() -> None:
    registry = LaserCodeRegistry()
    codes = [registry.alloc_laser_code_from(1511).code for _ in range(3)]
    assert codes == [1511, 1512, 1513]
    # 1518 is the last code of the 151x run; the next valid one is 1521.
    registry = LaserCodeRegistry()
    assert [registry.alloc_laser_code_from(1518).code for _ in range(2)] == [
        1518,
        1521,
    ]


def test_a_taken_code_is_skipped() -> None:
    registry = LaserCodeRegistry()
    first = registry.alloc_laser_code_from(1511)
    assert registry.alloc_laser_code_from(1511).code == 1512
    first.release()
    assert registry.alloc_laser_code_from(1511).code == 1511


# --- Modex -----------------------------------------------------------------------


def _squadron(dcs_id: str) -> Any:
    return SimpleNamespace(
        id=uuid4(), aircraft=SimpleNamespace(dcs_unit_type=SimpleNamespace(id=dcs_id))
    )


def _game(squadrons: list[Any], blue: bool) -> Any:
    coalition = SimpleNamespace(
        player=SimpleNamespace(is_blue=blue),
        air_wing=SimpleNamespace(iter_squadrons=lambda: iter(squadrons)),
        ato=SimpleNamespace(packages=[]),
    )
    return SimpleNamespace(coalitions=iter([coalition]))


def test_the_first_modex_block_moves(
    monkeypatch: pytest.MonkeyPatch, saved: Any
) -> None:
    saved(first_modex_block=3)
    hornet, viper = _squadron("FA-18C_hornet"), _squadron("F-16C_50")
    allocator = ModexAllocator(_game([hornet, viper], blue=True))
    assert allocator._blocks == {hornet.id: 300}


def test_every_squadron_can_take_a_block(saved: Any) -> None:
    saved(first_modex_block=8, modex_every_squadron=True)
    hornet, viper = _squadron("FA-18C_hornet"), _squadron("F-16C_50")
    allocator = ModexAllocator(_game([hornet, viper], blue=True))
    # Blocks wrap after 900, as they do from 100.
    assert allocator._blocks == {hornet.id: 800, viper.id: 900}


def test_red_modex_is_unchanged(saved: Any) -> None:
    saved(first_modex_block=3, modex_every_squadron=True)
    hornet, viper = _squadron("FA-18C_hornet"), _squadron("F-16C_50")
    allocator = ModexAllocator(_game([hornet, viper], blue=False))
    assert allocator._blocks == {hornet.id: 100}
    assert modex.MODEX_AIRCRAFT_IDS  # the Navy set itself is untouched


# --- Carrier ---------------------------------------------------------------------


def _carrier_generator(
    name: str, blue: bool, supercarrier: bool, others: tuple[str, ...] = ()
) -> Any:
    generator = object.__new__(GenericCarrierGroundObjectGenerator)
    control_point = SimpleNamespace(name=name, captured=SimpleNamespace(is_blue=blue))
    generator.control_point = control_point  # type: ignore[assignment]
    generator.game = SimpleNamespace(  # type: ignore[assignment]
        settings=SimpleNamespace(supercarrier=supercarrier),
        theater=SimpleNamespace(
            controlpoints=[control_point]
            + [SimpleNamespace(name=other) for other in others]
        ),
    )
    return generator


def test_a_supercarrier_game_sails_the_preferred_hull(saved: Any) -> None:
    saved(carrier_hull="CVN-73 George Washington")
    generator = _carrier_generator("CVN-71 Theodore Roosevelt", True, True)
    unit = SimpleNamespace(type=Stennis)
    generator.apply_preferred_hull(unit)
    # The name picks the hull a Stennis upgrades to.
    assert generator.control_point.name == "CVN-73 George Washington"
    assert unit.type is Stennis


def test_a_faction_supercarrier_takes_the_hull_type(saved: Any) -> None:
    saved(carrier_hull="CVN-73 George Washington")
    generator = _carrier_generator("CVN-71 Theodore Roosevelt", True, False)
    unit = SimpleNamespace(type=CVN_71)
    generator.apply_preferred_hull(unit)
    assert unit.type is CVN_73


def test_red_carriers_and_name_clashes_are_left_alone(saved: Any) -> None:
    saved(carrier_hull="CVN-73 George Washington")
    red = _carrier_generator("CVN-71 Theodore Roosevelt", False, True)
    red.apply_preferred_hull(SimpleNamespace(type=Stennis))
    assert red.control_point.name == "CVN-71 Theodore Roosevelt"
    second = _carrier_generator(
        "CVN-72 Abraham Lincoln", True, True, others=("CVN-73 George Washington",)
    )
    second.apply_preferred_hull(SimpleNamespace(type=Stennis))
    assert second.control_point.name == "CVN-72 Abraham Lincoln"


def test_hulls_the_setting_cannot_sail_are_skipped(saved: Any) -> None:
    saved(carrier_hull="CVN-74 John C. Stennis")
    generator = _carrier_generator("CVN-71 Theodore Roosevelt", True, True)
    generator.apply_preferred_hull(SimpleNamespace(type=Stennis))
    assert generator.control_point.name == "CVN-71 Theodore Roosevelt"
    saved(carrier_hull="CVN-73 George Washington")
    generator = _carrier_generator("CVN-74 John C. Stennis", True, False)
    generator.apply_preferred_hull(SimpleNamespace(type=Stennis))
    assert generator.control_point.name == "CVN-74 John C. Stennis"


def test_every_hull_name_has_a_type() -> None:
    assert set(start_generator.PREFERRED_HULL_TYPES) == set(ss.CARRIER_HULLS)
