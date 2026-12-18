"""The A-10C II's Pilot Gender option follows the seat's pilot (DCS 2.9.34)."""

from __future__ import annotations

from dcs.planes import A_10C_2, F_16C_50

from game.dcs.aircraftproperties import female_pilot_model
from game.squadrons.pilot import Pilot


def test_a10c2_gets_the_female_model() -> None:
    assert list(female_pilot_model(A_10C_2.properties, {})) == [("PilotGender", 1)]


def test_a_value_set_for_the_jet_is_kept() -> None:
    assert list(female_pilot_model(A_10C_2.properties, {"PilotGender": 0})) == []


def test_airframe_without_the_option_is_untouched() -> None:
    assert list(female_pilot_model(F_16C_50.properties, {})) == []


def test_old_save_pilot_loads_as_male() -> None:
    pilot = Pilot.__new__(Pilot)
    pilot.__setstate__({"name": "Old Save"})
    assert pilot.female is False
