"""A player F-4E starts with its TACAN on the home field or ship (Brady, 2026-12-17)."""

from pathlib import Path

from dcs.planes import F_16C_50, F_4E_45MC

from game import persistency
from game.dcs.aircraftproperties import home_tacan_preset
from game.dcs.aircrafttype import AircraftType


def test_channel_and_band_are_written() -> None:
    assert dict(home_tacan_preset(F_4E_45MC.properties, {}, 74, "X")) == {
        "TacanChannel": 74,
        "TacanBand": 0,
    }
    assert dict(home_tacan_preset(F_4E_45MC.properties, {}, 12, "Y")) == {
        "TacanChannel": 12,
        "TacanBand": 1,
    }


def test_a_flight_value_wins() -> None:
    props = F_4E_45MC.properties
    assert list(home_tacan_preset(props, {"TacanChannel": 5}, 74, "X")) == []


def test_a_jet_without_the_option_is_untouched() -> None:
    assert list(home_tacan_preset(F_16C_50.properties, {}, 74, "X")) == []


def test_only_the_f4e_opts_in(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=16884)
    opted = {a.dcs_id for a in AircraftType.iter_all() if a.preset_home_tacan}
    assert opted == {"F-4E-45MC"}
