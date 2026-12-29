"""The recovery tanker's start choice picks the matching MOOSE takeoff call.

The branch is lifted out of the shipped airboss.lua and run on Lua 5.1.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import lupa.lua51
import pytest

PLUGIN = Path("resources/plugins/airboss")


def _takeoff_call(choice: str | None) -> str:
    source = (PLUGIN / "airboss.lua").read_text(encoding="utf-8")
    match = re.search(
        r"if airboss_options\.tankerTakeoffType ==.*?\n\s*end\n", source, re.DOTALL
    )
    assert match, "could not find the tanker takeoff branch in airboss.lua"
    lua = lupa.lua51.LuaRuntime()
    run = lua.eval(
        "function(choice) local called; airboss_options = {tankerTakeoffType = choice}\n"
        "local S3TED = {SetTakeoffAir = function() called = 'air' end,"
        " SetTakeoffHot = function() called = 'hot' end}\n"
        + match.group(0)
        + "return called end"
    )
    return str(run(choice))


@pytest.mark.parametrize(
    "choice, expected", [("Hot", "hot"), ("In Flight", "air"), (None, "hot")]
)
def test_tanker_start(choice: str | None, expected: str) -> None:
    assert _takeoff_call(choice) == expected


def test_choices_match_the_script() -> None:
    options = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    option = next(
        o for o in options["specificOptions"] if o["mnemonic"] == "tankerTakeoffType"
    )
    assert option["choices"] == ["Hot", "In Flight"]
    assert option["defaultValue"] == "Hot"
