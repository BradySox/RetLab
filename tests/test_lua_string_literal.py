"""Names written for the scripts must match the names DCS gives the units."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import lupa.lua51
import pytest
from dcs.mapping import LatLng
from dcs.terrain import Syria

from game.ato.flighttype import FlightType
from game.missiongenerator.luagenerator import LuaValue
from game.naming import NameGenerator
from game.theater.searcharea import manual_search_area


def read_back(value: LuaValue) -> Any:
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    return lua.execute(f"local t = {{ {value.serialize()} }} return t.name")


def test_a_recon_flights_name_reaches_the_script_unchanged() -> None:
    area = manual_search_area(
        SimpleNamespace(terrain=Syria()),  # type: ignore[arg-type]
        LatLng(32.887, 36.6129),
        FlightType.RECON,
        None,  # type: ignore[arg-type]
    )
    assert area is not None
    flight = SimpleNamespace(
        custom_name=None,
        package=SimpleNamespace(target=area),
        flight_type=FlightType.RECON,
        unit_type=SimpleNamespace(dcs_id="F-16C_50"),
    )
    name = NameGenerator.next_aircraft_name(None, flight)  # type: ignore[arg-type]

    assert '"' in name
    assert read_back(LuaValue("name", name)) == name


@pytest.mark.parametrize(
    "text", ["Wild 3", "a \"b\" 'c'", "C:\\DCS\\new", "two\nlines\tand\ra tab"]
)
def test_any_text_reads_back_unchanged(text: str) -> None:
    assert read_back(LuaValue("name", text)) == text


def test_lists_read_back_unchanged() -> None:
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    literal = LuaValue(None, ["32°53'13\"N", "plain"]).serialize()
    assert list(lua.execute(f"return {literal}").values()) == ["32°53'13\"N", "plain"]
