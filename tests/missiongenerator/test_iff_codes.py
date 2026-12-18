"""Blue aircraft carry F-4E-readable IFF codes in their unit names (Brady, 2026-12-17)."""

from dcs.planes import F_16C_50, F_4E_45MC

from game.ato.flighttype import FlightType
from game.missiongenerator.aircraft.iffcodes import (
    iff_tag,
    mode1_for,
    mode2_for,
    mode2_properties,
    mode3_for,
)

OCTAL = set("01234567")


def test_mode1_by_task_is_valid_mode1() -> None:
    assert mode1_for(FlightType.BARCAP) == "10"
    assert mode1_for(FlightType.STRIKE) == "20"
    assert mode1_for(FlightType.SEAD) == "22"
    for task in FlightType:
        code = mode1_for(task)
        assert code[0] in OCTAL and code[1] in "0123"


def test_mode3_is_one_octal_code_per_flight() -> None:
    codes = [mode3_for(i) for i in range(511)]
    assert codes[0] == "4001"
    assert len(set(codes)) == 511
    assert all(set(c) <= OCTAL and len(c) == 4 for c in codes)
    assert not {"7500", "7600", "7700"} & set(codes)


def test_mode2_from_board_number() -> None:
    assert mode2_for("301") == "0301"
    assert mode2_for("1289") == "1277"
    assert mode2_for("") == "0000"


def test_tag_shape() -> None:
    assert iff_tag("10", "0301", "4001") == "#IFF:(10)[0301]4001FR"


def test_f4e_mode2_option_unless_set() -> None:
    props = F_4E_45MC.properties
    assert dict(mode2_properties(props, {}, "0301")) == {
        "IffMode2Digit1": 0,
        "IffMode2Digit2": 3,
        "IffMode2Digit3": 0,
        "IffMode2Digit4": 1,
    }
    assert list(mode2_properties(props, {"IffMode2Digit1": 5}, "0301")) == []
    assert list(mode2_properties(F_16C_50.properties, {}, "0301")) == []
