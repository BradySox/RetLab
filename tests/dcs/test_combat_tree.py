"""The campaign's F-4E Combat-Tree setting reaches each F-4E (DCS option)."""

from dcs.planes import F_16C_50, F_4E_45MC

from game.dcs.aircraftproperties import COMBAT_TREE_PROPERTY, combat_tree_override
from game.settings.enums import CombatTreeSpoofable


def test_every_setting_matches_a_dcs_label() -> None:
    values = F_4E_45MC.properties[COMBAT_TREE_PROPERTY].values
    assert values is not None
    assert {v.value for v in CombatTreeSpoofable} == set(values.values())


def test_historical_and_none_are_written() -> None:
    props = F_4E_45MC.properties
    assert list(combat_tree_override(props, {}, "Historical")) == [
        (COMBAT_TREE_PROPERTY, 1)
    ]
    assert list(combat_tree_override(props, {}, "None")) == [(COMBAT_TREE_PROPERTY, 2)]


def test_all_is_dcs_default_and_writes_nothing() -> None:
    assert list(combat_tree_override(F_4E_45MC.properties, {}, "All")) == []


def test_a_flight_value_wins() -> None:
    props = F_4E_45MC.properties
    assert list(combat_tree_override(props, {COMBAT_TREE_PROPERTY: 0}, "None")) == []


def test_other_jets_are_untouched() -> None:
    assert list(combat_tree_override(F_16C_50.properties, {}, "None")) == []
