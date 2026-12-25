"""The F-111C presets fit the stations of the supported mod version (v2.261223).

DCS leaves a store off when the station does not take it, so a station list or
preset from an older mod version sends the jet out unarmed.
"""

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from dcs.lua.parse import loads

from game import persistency
from game.ato.loadouts import Loadout
from game.data.weapons import Pylon, Weapon
from game.dcs.aircrafttype import AircraftType
from pydcs_extensions.f111c.f111c import F111C

PODS = {1, 10, 11}


@pytest.fixture(scope="module", autouse=True)
def _persistency(tmp_path_factory: pytest.TempPathFactory) -> None:
    persistency.setup(
        str(tmp_path_factory.mktemp("saved_games")),
        prefer_liberation_payloads=False,
        port=16889,
    )


def _aircraft() -> AircraftType:
    return next(AircraftType.for_dcs_type(F111C))


def _presets() -> dict[str, dict[int, str]]:
    text = Path("resources/customized_payloads/F111C.lua").read_text(encoding="utf-8")
    body = text.replace("local unitPayloads", "unitPayloads")
    data: Any = loads(body.split("return unitPayloads")[0])["unitPayloads"]
    return {
        payload["name"]: {p["num"]: p["CLSID"] for p in payload["pylons"].values()}
        for payload in data["payloads"].values()
    }


def test_every_preset_store_fits_its_station() -> None:
    aircraft = _aircraft()
    presets = _presets()
    assert len(presets) == 11
    for name, stores in presets.items():
        for number, clsid in stores.items():
            allowed = {w.clsid for w in Pylon.for_aircraft(aircraft, number).allowed}
            assert clsid in allowed, f"{name}: {clsid} on station {number}"


def test_every_preset_carries_the_elint_pod_on_station_1() -> None:
    # The mod's notes: the player's HARM needs it.
    for name, stores in _presets().items():
        assert stores.get(1) == "{F111C_ELINT}", name


def test_anti_ship_is_three_stock_harpoons() -> None:
    stores = _presets()["Retribution Anti-ship"]
    assert {n: c for n, c in stores.items() if n not in PODS} == {
        5: "{AGM_84D}",
        8: "{AGM_84D}",
        9: "{AGM_84D}",
    }


def test_shrike_is_the_stock_one_not_the_a4_mods() -> None:
    for number in (4, 5, 8, 9):
        allowed = {w.clsid for w in Pylon.for_aircraft(_aircraft(), number).allowed}
        assert "{LAU_34_AGM_45B}" in allowed
        assert "{C_A4E_AGM-45B_LAU34}" not in allowed


def test_removed_mod_harpoon_loads_as_the_stock_one() -> None:
    weapon = Weapon.with_clsid("{F111C_AGM_84_ARM}")
    assert weapon is not None
    assert weapon.clsid == "{AGM_84D}"


@pytest.mark.parametrize("year", [1970, 1980, 1990, 2005])
def test_presets_stay_armed_and_legal_in_every_era(year: int) -> None:
    aircraft = _aircraft()
    faction: Any = type("F", (), {"weapons_introduction_year_overrides": {}})()
    for name, stores in _presets().items():
        loadout = Loadout(
            name, {n: Weapon.with_clsid(c) for n, c in stores.items()}, date=None
        ).degrade_for_date(aircraft, date(year, 6, 1), faction)
        for number, weapon in loadout.pylons.items():
            assert weapon is not None
            assert Pylon.for_aircraft(aircraft, number).can_equip(weapon)
        armed = [w for n, w in loadout.pylons.items() if n not in PODS]
        if name != "Retribution Anti-ship":
            assert armed, f"{name} flies unarmed in {year}"
