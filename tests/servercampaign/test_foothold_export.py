"""§133 Foothold export: a campaign rewrites a Foothold mission for its map.

Leka's own mission is GPL-3 and never in this tree, so these tests build a small
mission in his format: the same setup-file shapes (upgrades, zones, links inside and
outside a function, the bc:addZone loop with CRLF lines), a player template with a
route, his live statics and FARP pads, and his zone families of trigger zones.
"""

from __future__ import annotations

import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import lupa.lua51
import pytest
from dcs.lua import dumps

from game import persistency
from game.servercampaign.foothold.export import (
    NotAFootholdMission,
    export_foothold,
    find_leka_missions,
    fixed_name,
    save_base,
    set_red_awacs,
)
from game.servercampaign.foothold.luablocks import (
    remove_all_statements,
    statement_span,
)
from game.servercampaign.foothold.library import import_missions, stored_mission
from game.servercampaign.foothold.miz import MizArchive
from game.servercampaign.foothold.model import foothold_zones
from game.servercampaign.foothold.options import (
    AS_DRAWN,
    NEUTRAL_MIDDLE,
    FootholdOptions,
    apply_start,
    blue_airfields,
    era_for,
    load_options,
    save_options,
)
from game.servercampaign.foothold.setup import add_zone_loop, set_save_base
from game.servercampaign.foothold.transplant import route_through, zone_family
from game.servercampaign.laydown import side_of
from game.theater.controlpoint import Airfield
from tests.servercampaign.test_server_campaign_export import _new_game

CRLF = "\r\n"
SETUP = CRLF.join(
    [
        "upgrades = {",
        "\tairfield = { blue = {'blueInfantry'}, red = {'Red SAM AAA', '}'} },",
        "}",
        "flavor = { old = 'His -- not a comment' }",
        "WaypointList = { ['Old Base'] = ' (1)' }",
        "FootholdSaveBaseName = 'foothold_caucasus_Coldwar'",
        "local filepath = FootholdSaveBaseName .. '.lua'",
        "bc = BattleCommander:new(filepath, 10, 60)",
        "zones = {",
        "\told = ZoneCommander:new({facility='airbase', zone='Old Base', side=1, level=25, upgrades=upgrades.airfield}),",
        "}",
        "zones.old:addGroups({",
        "\tDirectorCapability:new({name='old-cap', mission='attack', targetzone='Old Base'}),",
        "})",
        "function SpawnFriendlyAssets()",
        "\tif zones.old.side == 2 then",
        "\t\tbc:addConnection('Old Base', 'Other')",
        "\tend",
        "\tlocal ready = bc:getZoneByName('Old Base').side == 2",
        "end",
        "zones.old.airbaseName = 'Old Base'",
        "for i,v in pairs(zones) do",
        "\tbc:addZone(v)",
        "end",
        "bc:addConnection('Old Base', 'Other')",
        "bc:addHiddenConnection('Old Base', 'Hidden')",
        "bc:BlockGroundConvoy('Old Base', 'Other')",
        "TheaterRegions = { { id = 'x', zones = { { name = 'Old Base' } } } }",
        "missions = { ['Old Base'] = { zone = 'Old Base' } }",
        "supplyZones = { 'Old Base' }",
        "redDirector = Director:new({ battleCommander = bc, side = coalition.side.RED })",
        "airbaseStatics = { ['Old Base'] = {'tent'} }",
        "",
    ]
)


def _group(name: str, gid: int, **extra: Any) -> dict[str, Any]:
    group = {
        "name": name,
        "groupId": gid,
        "units": {1: {"name": name, "unitId": gid, "type": "x", "x": 0, "y": 0}},
    }
    group.update(extra)
    return group


def _leka_mission(theatre: str) -> dict[str, Any]:
    route = {
        "points": {
            1: {"name": "start", "type": "TakeOffParking", "x": 1, "y": 1, "alt": 0},
            2: {"name": "Old", "type": "Turning Point", "x": 2, "y": 2, "alt": 0},
        }
    }
    player = _group("Viper template", 10, route=route, dynSpawnTemplate=True)
    player["units"][1]["skill"] = "Client"
    farp = _group("FARP Old", 11)
    farp["units"][1]["category"] = "Heliports"
    return {
        "theatre": theatre,
        "coalition": {
            "blue": {
                "country": {
                    1: {"id": 80, "name": "CJTF Blue", "plane": {"group": {1: player}}}
                }
            },
            "red": {
                "country": {
                    1: {
                        "id": 81,
                        "name": "CJTF Red",
                        "vehicle": {
                            "group": {1: _group("Red SAM AAA", 12, lateActivation=True)}
                        },
                        "static": {
                            "group": {
                                1: _group("Old Base tent", 13),
                                2: farp,
                                3: _group("Kept by config", 14),
                            }
                        },
                    }
                }
            },
            "neutrals": {"country": {}},
        },
        "triggers": {
            "zones": {
                1: {"name": "Old Base", "zoneId": 1, "x": 0, "y": 0, "radius": 3000},
                2: {"name": "Old Base-1", "zoneId": 2, "x": 0, "y": 0, "radius": 150},
                3: {
                    "name": "Old Base-Other-Supply-0",
                    "zoneId": 3,
                    "x": 0,
                    "y": 0,
                    "radius": 150,
                },
                4: {"name": "Scoot-1", "zoneId": 4, "x": 0, "y": 0, "radius": 150},
            }
        },
    }


def _leka_miz(path: Path, theatre: str) -> Path:
    with zipfile.ZipFile(path, "w") as miz:
        miz.writestr("mission", "mission = " + dumps(_leka_mission(theatre)))
        miz.writestr("theatre", theatre)
        # He starts every field red; most belong to no zone of his.
        airports: dict[int, Any] = {
            i: {"coalition": "RED", "dynamicSpawn": False} for i in range(1, 300)
        }
        # His one dynamic-spawn field, its slots linked to his templates.
        airports[299] = {
            "coalition": "BLUE",
            "dynamicSpawn": True,
            "aircrafts": {"planes": {"F-16C_50": {"linkDynTempl": 7}}},
        }
        miz.writestr(
            "warehouses",
            "warehouses = " + dumps({"airports": airports, "warehouses": {}}),
        )
        miz.writestr("l10n/DEFAULT/his setup.lua", SETUP)
        miz.writestr("l10n/DEFAULT/zoneCommanderv2.lua", "-- engine")
        miz.writestr(
            "l10n/DEFAULT/Foothold Config.lua",
            "x = {'Kept by config', 'FARP Old'}"
            + CRLF
            + 'Era = "Modern"'
            + CRLF
            + "--Era = 'Vietnam'"
            + CRLF
            + CRLF.join(
                [
                    "StartupFunds = {",
                    "    [1] = 1000, -- Red",
                    "    [2] = 1000, -- Blue",
                    "}",
                    "MaxRedGroundGroupsPerZone = 12",
                    "MaxBlueGroundGroupsPerZone = 4",
                    "",
                ]
            ),
        )
    return path


@pytest.fixture(scope="module")
def exported(tmp_path_factory: pytest.TempPathFactory) -> tuple[Any, MizArchive]:
    persistency.setup(str(tmp_path_factory.mktemp("saved_games")), False, 0)
    game = _new_game("slava_ukraini")
    tmp = tmp_path_factory.mktemp("foothold")
    leka = _leka_miz(tmp / "leka.miz", game.theater.terrain.name)
    out = tmp / "out.miz"
    report = export_foothold(game, leka, out)
    return report, MizArchive.load(out)


def _setup(miz: MizArchive) -> str:
    return miz.text("l10n/DEFAULT/his setup.lua")


def _names(miz: MizArchive, category: str) -> set[str]:
    names = set()
    for coalition in miz.mission["coalition"].values():
        for country in (coalition.get("country") or {}).values():
            for group in ((country.get(category) or {}).get("group") or {}).values():
                names.add(group["name"])
    return names


def test_the_setup_still_compiles(exported: tuple[Any, MizArchive]) -> None:
    _, miz = exported
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=True)
    ok, err = lua.eval("function(t) local f, e = loadstring(t) return f ~= nil, e end")(
        _setup(miz)
    )
    assert ok, err


def test_our_zones_replace_his(exported: tuple[Any, MizArchive]) -> None:
    report, miz = exported
    setup = _setup(miz)
    zones = setup[setup.index("zones = {") : setup.index("RETLAB_MISSING_ZONE end")]
    assert "Old Base" not in zones
    assert "zone='Anapa-Vityazevo'" in zones
    assert report.zones >= 4
    assert "'Old Base' ] = ' (1)'" not in setup
    assert "old-cap" not in setup and "rl-" in setup


def test_links_follow_the_zone_loop_at_top_level(
    exported: tuple[Any, MizArchive],
) -> None:
    _, miz = exported
    setup = _setup(miz)
    loop = setup.index("bc:addZone(v)")
    first_link = setup.index("bc:addConnection('")
    assert first_link > loop
    assert "bc:addConnection('Old Base'" not in setup
    assert "bc:addHiddenConnection" not in setup
    assert setup.index("airbaseName = 'Anapa-Vityazevo'") < loop


def test_blue_rear_airfield_is_the_supply_hub(exported: tuple[Any, MizArchive]) -> None:
    _, miz = exported
    setup = _setup(miz)
    assert setup.count(".LogisticCenter = true") == 1
    assert setup.index(".LogisticCenter = true") > setup.index("bc:addZone(v)")


def test_his_zone_lookups_and_tables_are_neutralized(
    exported: tuple[Any, MizArchive],
) -> None:
    _, miz = exported
    setup = _setup(miz)
    assert "retlabZoneByName('Old Base')" in setup
    for table in ("TheaterRegions", "missions", "airbaseStatics"):
        assert f"{table} = {{}}" in setup
    assert "'Old Base'" not in setup[setup.index("supplyZones = {") :][:400]
    assert "FootholdSaveBaseName = 'retlab_" in setup


def test_his_map_leaves_and_his_templates_stay(
    exported: tuple[Any, MizArchive],
) -> None:
    _, miz = exported
    statics = _names(miz, "static")
    assert "Old Base tent" not in statics
    assert "FARP Old" not in statics
    assert "Kept by config" in statics
    assert "Red SAM AAA" in _names(miz, "vehicle")
    zones = {z["name"] for z in miz.mission["triggers"]["zones"].values()}
    assert not {"Old Base", "Old Base-1", "Old Base-Other-Supply-0"} & zones
    assert "Scoot-1" in zones
    assert "Anapa-Vityazevo" in zones and "Anapa-Vityazevo-1" in zones


def test_our_sites_come_in_as_fixed_templates(exported: tuple[Any, MizArchive]) -> None:
    report, miz = exported
    vehicles = _names(miz, "vehicle")
    fixed = {n for n in vehicles if " Fixed " in n}
    assert len(fixed) == report.fixed_groups > 0
    assert any(n.startswith(("Red SAM", "Blue SAM")) for n in fixed)
    setup = _setup(miz)
    for name in list(fixed)[:5]:
        assert f"'{name}'" in setup
    ids = [
        g["groupId"]
        for c in miz.mission["coalition"].values()
        for country in (c.get("country") or {}).values()
        for cat in ("plane", "vehicle", "static")
        for g in ((country.get(cat) or {}).get("group") or {}).values()
    ]
    assert len(ids) == len(set(ids))


def test_player_templates_route_through_every_zone(
    exported: tuple[Any, MizArchive],
) -> None:
    report, miz = exported
    country = miz.mission["coalition"]["blue"]["country"][1]
    points = country["plane"]["group"][1]["route"]["points"]
    assert len(points) == report.zones + 1
    assert points[1]["name"] == "start"


def test_a_mission_for_another_map_is_refused(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), False, 0)
    game = _new_game("slava_ukraini")
    leka = _leka_miz(tmp_path / "leka.miz", "Syria")
    with pytest.raises(NotAFootholdMission):
        export_foothold(game, leka, tmp_path / "out.miz")


def test_block_finder_skips_brackets_in_strings_and_comments() -> None:
    text = "a = { '}', \"}\", [[}]] } -- }\nb = 1\n"
    span = statement_span(text, r"a\s*=\s*\{")
    assert span is not None
    assert text[span[1] :].strip().startswith("-- }")
    removed, first = remove_all_statements(
        "x:addGroups({ f({}) })\ny = 1\n", r"x:addGroups\("
    )
    assert first == 0 and removed.strip() == "y = 1"


def test_era_and_date_come_from_the_campaign(exported: tuple[Any, MizArchive]) -> None:
    report, miz = exported
    config = miz.text("l10n/DEFAULT/Foothold Config.lua")
    assert f'Era = "{report.era}"' in config
    assert "--Era = 'Vietnam'" in config
    assert miz.mission["date"]["Year"] >= 1900
    assert era_for(1968) == "Vietnam" and era_for(1991) == "Coldwar"
    assert era_for(2005) == "Modern"


def _airfield_sides(miz: MizArchive) -> dict[int, str]:
    return {int(k): v["coalition"] for k, v in miz.warehouses["airports"].items()}


def _campaign_airfields(game: Any) -> dict[str, int]:
    return {
        cp.name: cp.dcs_airport.id
        for cp in game.theater.controlpoints
        if isinstance(cp, Airfield) and cp.dcs_airport is not None
    }


def test_foothold_start_gives_blue_one_base_and_red_the_rest(
    exported: tuple[Any, MizArchive],
) -> None:
    """The default start: blue's rearmost airfield, everything else red."""
    _, miz = exported
    game = _new_game("slava_ukraini")
    ours = _campaign_airfields(game)
    hub = blue_airfields(foothold_zones(game))[0].name
    sides = _airfield_sides(miz)
    assert sides[ours[hub]] == "BLUE"
    assert all(sides[i] == "RED" for name, i in ours.items() if name != hub)
    others = set(sides) - set(ours.values())
    assert others and all(sides[i] == "NEUTRAL" for i in others)
    for i in ours.values():
        airport = miz.warehouses["airports"][i]
        assert airport["dynamicSpawn"]
        assert airport["aircrafts"]["planes"]["F-16C_50"]["linkDynTempl"] == 7
    setup = _setup(miz)
    assert f"zones.{lua_key_of(game, hub)}.LogisticCenter = true" in setup
    # A base that changed side starts with Leka's standard set, not our sites.
    names = _names(miz, "vehicle") | _names(miz, "static")
    for z in foothold_zones(game):
        if z.owner == "blue" and z.name != hub:
            assert not any(f"Fixed {z.name} " in n for n in names)


def lua_key_of(game: Any, name: str) -> str:
    return next(z.key for z in foothold_zones(game) if z.name == name)


def test_as_drawn_keeps_the_campaign_sides(tmp_path: Path) -> None:
    game = _new_game("slava_ukraini")
    leka = _leka_miz(tmp_path / "leka.miz", game.theater.terrain.name)
    options = FootholdOptions(start=AS_DRAWN, credits_blue=2500, max_red_groups=6)
    export_foothold(game, leka, tmp_path / "out.miz", options=options)
    miz = MizArchive.load(tmp_path / "out.miz")
    sides = _airfield_sides(miz)
    for cp in game.theater.controlpoints:
        if isinstance(cp, Airfield) and cp.dcs_airport is not None:
            assert sides[cp.dcs_airport.id] == side_of(cp).upper()
    config = miz.text("l10n/DEFAULT/Foothold Config.lua")
    assert "StartupFunds = { [1] = 1000, [2] = 2500 }" in config
    assert "MaxRedGroundGroupsPerZone = 6" in config
    assert "MaxBlueGroundGroupsPerZone = 4" in config


def test_neutral_middle_empties_only_blues_other_bases() -> None:
    zones = foothold_zones(_new_game("slava_ukraini"))
    hub = blue_airfields(zones)[-1]
    apply_start(zones, FootholdOptions(start=NEUTRAL_MIDDLE, blue_base=hub.name))
    for z in zones:
        if z is hub:
            assert z.side == "blue" and z.hub and z.keeps_units
        elif z.owner == "red":
            assert z.side == "red" and z.keeps_units
        else:
            assert z.side == "neutral" and not z.keeps_units


def test_export_choices_are_remembered_per_campaign(tmp_path: Path) -> None:
    start = datetime(1988, 6, 1)
    assert load_options(tmp_path, "A", start).era == "Coldwar"
    save_options(tmp_path, "A", FootholdOptions(start=AS_DRAWN, credits_red=50))
    assert load_options(tmp_path, "A", start).credits_red == 50
    assert load_options(tmp_path, "A", start).start == AS_DRAWN
    assert load_options(tmp_path, "B", start) == FootholdOptions(era="Coldwar")


def test_zone_family_and_names() -> None:
    belongs = zone_family({"Khasab"})
    assert belongs("Khasab") and belongs("Khasab-3") and belongs("Khasab-land-0")
    assert belongs("Lar-Khasab-Supply-2")
    assert not belongs("Scoot-4")
    assert (
        fixed_name("red", "0009 | MOLERAT (SAM)", "aa", "Kish", 3)
        == "Red SAM Fixed Kish 3"
    )
    assert fixed_name("red", "x (PD)", "aa", "Kish", 1) == "Red SAM SHORAD Fixed Kish 1"
    assert (
        fixed_name("blue", "x (Armor Group)", "armor", "Kish", 2)
        == "Blue Armor Fixed Kish 2"
    )
    assert (
        save_base("Persian Gulf - Noisy Cricket", datetime(2026, 11, 30, 1, 5))
        == "retlab_persian_gulf_noisy_cricket_20261130_0105"
    )


def test_route_through_keeps_the_start() -> None:
    group: dict[str, Any] = {
        "route": {
            "points": {
                1: {"name": "s", "airdromeId": 3},
                2: {"name": "w", "airdromeId": 4},
            }
        }
    }
    route_through(group, [("A", 1.0, 2.0), ("B", 3.0, 4.0)])
    points = group["route"]["points"]
    assert [p["name"] for p in points.values()] == ["s", "A", "B"]
    assert "airdromeId" not in points[2] and points[1]["airdromeId"] == 3


def test_his_mission_is_found_in_missions_and_in_his_release_zips(
    exported: tuple[Any, MizArchive], tmp_path: Path
) -> None:
    theatre = exported[1].text("theatre").strip()
    missions = tmp_path / "Missions"
    (missions / "Foothold").mkdir(parents=True)
    his = _leka_miz(missions / "Foothold" / "Foothold_X.miz", theatre)
    _leka_miz(missions / "other map.miz", "Syria")
    exported[1].save(missions / "our export.miz")
    (missions / "junk.miz").write_text("not a zip")
    downloads = tmp_path / "Downloads"
    downloads.mkdir()
    zipped = _leka_miz(tmp_path / "inner.miz", theatre)
    with zipfile.ZipFile(downloads / "Foothold_X_6.5.6.zip", "w") as release:
        release.write(zipped, "Foothold_X_6.5.6.miz")
        release.writestr("README.txt", "")
    found = find_leka_missions([(missions, True), (downloads, False)])
    assert {(t, s.path, s.member) for t, s in found} == {
        (theatre, his, None),
        (theatre, downloads / "Foothold_X_6.5.6.zip", "Foothold_X_6.5.6.miz"),
        ("Syria", missions / "other map.miz", None),
    }

    library = tmp_path / "Library"
    library.mkdir()
    imported = import_missions([(missions, True), (downloads, False)], library)
    assert sorted(i.theatre for i in imported) == sorted({theatre, "Syria"})
    stored = stored_mission(theatre, library)
    assert stored is not None and stored.path.parent == library
    assert MizArchive.from_bytes(stored.read()).text("theatre").strip() == theatre
    assert stored_mission("Nevada", library) is None
    extended = _leka_miz(missions / "Foothold_X_extended.miz", theatre)
    import_missions([(missions, True)], library)
    again = stored_mission(theatre, library)
    assert again is not None and again.path.name == extended.name
    # The export reads only the library: emptying the folders changes nothing.
    extended.unlink()
    assert stored_mission(theatre, library) == again


def test_every_form_of_his_save_name_becomes_ours() -> None:
    """PG sets it per era in an if; Germany in one and/or line (missed 2026-12-01)."""
    germany = (
        "FootholdSaveBaseName = (Era == 'Vietnam') and 'FootHold_Germany_Vietnam_V0.1'"
        " or 'FootHold_Germany_Modern_V0.1'\r\nlocal filepath = FootholdSaveBaseName"
    )
    out = set_save_base(germany, "retlab_x")
    assert out.startswith("FootholdSaveBaseName = 'retlab_x'\r\n")
    pg = "if a then\n\tFootholdSaveBaseName = 'foothold_pg'\nend\n"
    pg += "\tFootholdSaveBaseName = FootholdSaveBaseName .. 'Pvp'\n"
    assert (
        set_save_base(pg, "retlab_x").count("\tFootholdSaveBaseName = 'retlab_x'") == 2
    )
    with pytest.raises(ValueError):
        set_save_base("-- FootholdSaveBaseName = 'x'", "retlab_x")


def test_red_awacs_comes_from_the_red_faction() -> None:
    def country(name: str, group: str) -> dict[str, Any]:
        unit = {"type": "E-3A", "livery_id": "usaf"}
        return {
            "name": name,
            "plane": {"group": {1: {"name": group, "units": {1: unit}}}},
        }

    mission: dict[Any, Any] = {
        "coalition": {
            "red": {"country": {1: country("CJTF Red", "AWACS_RED")}},
            "blue": {"country": {1: country("USA", "AWACS_BLUE")}},
            "neutrals": {"country": {}},
        }
    }
    miz = MizArchive.__new__(MizArchive)
    miz.mission = mission
    assert set_red_awacs(miz, []) == 1
    units = {
        side: mission["coalition"][side]["country"][1]["plane"]["group"][1]["units"][1]
        for side in ("red", "blue")
    }
    assert units["red"]["type"] == "A-50" and "livery_id" not in units["red"]
    assert units["blue"]["type"] == "E-3A"


def test_zone_loop_found_with_checks_inside_it() -> None:
    """Caucasus checks PvP industry cores inside its loop (export failed 2026-12-01)."""
    text = (
        "local function f()\n\tfor i, v in pairs(zones) do\n\t\tbc:addZone(v)\n\tend\nend\n"
        "for i,v in pairs(zones) do\r\n\tif pvp then\r\n\t\tcheck(v)\r\n\tend\r\n"
        "\tbc:addZone(v)\r\nend\r\nmissions = {}\n"
    )
    loop = add_zone_loop(text)
    assert loop is not None
    found = text[loop[0] : loop[1]]
    assert found.startswith("for i,v in pairs(zones) do") and found.endswith("end\r")
    assert add_zone_loop("for i, v in pairs(zones) do\n\tprint(v)\nend\n") is None
