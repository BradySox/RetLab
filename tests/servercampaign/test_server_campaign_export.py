"""§133: a campaign laydown exports as a server mission the war script can read."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import zipfile

import lupa.lua51
import pytest
from dcs.mission import Mission
from dcs.unitgroup import Group

from game import persistency
from game.campaignloader.campaign import Campaign
from game.factions import FACTIONS
from game.servercampaign.generator import (
    LAYDOWN_GLOBAL,
    ServerCampaignGenerator,
    laydown_script,
)
from game.servercampaign.laydown import ZONE_PREFIX, suggested_file_name
from game.settings import Settings
from game.theater.airfieldclearance import clear_of_field
from game.theater.start_generator import (
    GameGenerator,
    GeneratorSettings,
    ModSettings,
)

CAMPAIGNS = Path("resources/campaigns")


def _new_game(name: str) -> Any:
    campaign = Campaign.from_file(CAMPAIGNS / f"{name}.yaml")
    theater = campaign.load_theater(campaign.advanced_iads)
    settings = Settings()
    if campaign.settings:
        settings.__dict__.update(Settings.deserialize_state_dict(campaign.settings))
    game = GameGenerator(
        player=FACTIONS[campaign.recommended_player_faction],
        enemy=FACTIONS[campaign.recommended_enemy_faction],
        theater=theater,
        air_wing_config=campaign.load_air_wing_config(theater),
        settings=settings,
        generator_settings=GeneratorSettings(
            start_date=datetime(2000, 1, 1),
            start_time=campaign.recommended_start_time,
            player_budget=campaign.recommended_player_money,
            enemy_budget=campaign.recommended_enemy_money,
            inverted=False,
            advanced_iads=campaign.advanced_iads,
            no_carrier=False,
            no_lha=False,
            no_player_navy=False,
            no_enemy_navy=False,
            tgo_config=campaign.load_ground_forces_config(),
            carrier_config=campaign.load_carrier_config(),
            squadrons_start_full=True,
        ),
        mod_settings=ModSettings(),
        campaign_name=campaign.name,
    ).generate()
    game.begin_turn_0(squadrons_start_full=True)
    return game


@pytest.fixture(scope="module")
def export(tmp_path_factory: pytest.TempPathFactory) -> tuple[Any, Mission]:
    persistency.setup(str(tmp_path_factory.mktemp("saved_games")), False, 0)
    game = _new_game("slava_ukraini")
    out = tmp_path_factory.mktemp("server") / "server.miz"
    generator = ServerCampaignGenerator(game)
    generator.generate_miz(out)
    mission = Mission()
    mission.load_file(str(out))
    return generator.laydown, mission


def test_every_land_base_has_its_capture_zone(export: tuple[Any, Mission]) -> None:
    laydown, mission = export
    zones = {z.name for z in mission.triggers.zones()}
    land = [b for b in laydown["bases"] if b["kind"] in ("airfield", "fob")]
    assert land
    for base in land:
        assert base["zone"] == ZONE_PREFIX + base["name"]
        assert base["zone"] in zones
    for base in laydown["bases"]:
        if base["kind"] == "carrier":
            assert "zone" not in base


def test_laydown_groups_are_real_mission_groups(export: tuple[Any, Mission]) -> None:
    laydown, mission = export
    names = set()
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            groups: list[Group[Any, Any]] = [
                *country.vehicle_group,
                *country.ship_group,
                *country.static_group,
            ]
            for group in groups:
                names.add(str(group.name))
    listed = [g["name"] for b in laydown["bases"] for g in b["groups"]]
    assert listed
    assert set(listed) <= names
    assert any(g["category"] == "aa" for b in laydown["bases"] for g in b["groups"])


def test_links_fronts_and_squadrons_name_exported_bases(
    export: tuple[Any, Mission],
) -> None:
    laydown, _ = export
    bases = {b["name"] for b in laydown["bases"]}
    assert laydown["links"] and laydown["fronts"] and laydown["squadrons"]
    for a, b in laydown["links"]:
        assert {a, b} <= bases
    for front in laydown["fronts"]:
        assert {front["blue"], front["red"]} <= bases
    for squadron in laydown["squadrons"]:
        assert squadron["base"] in bases
        assert squadron["side"] in ("blue", "red")


def test_mission_carries_the_laydown_and_its_scripts(
    export: tuple[Any, Mission],
) -> None:
    _, mission = export
    assert mission.filename
    with zipfile.ZipFile(mission.filename) as miz:
        names = miz.namelist()
        text = "".join(miz.read(n).decode("utf-8", "replace") for n in names)
    assert f"{LAYDOWN_GLOBAL} = " in text
    assert any(n.endswith("Moose.lua") for n in names)
    assert any(n.endswith("servercampaign_war.lua") for n in names)


def _groups(mission: Mission) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            groups: list[Group[Any, Any]] = [
                *country.plane_group,
                *country.helicopter_group,
                *country.vehicle_group,
                *country.static_group,
            ]
            for group in groups:
                found[str(group.name)] = group
    return found


def test_every_aircraft_is_a_late_activation_template(
    export: tuple[Any, Mission],
) -> None:
    laydown, mission = export
    groups = _groups(mission)
    templates = {
        p["template"]
        for wing in laydown["airwings"]
        for sq in wing["squadrons"]
        for p in sq["payloads"]
    }
    assert templates
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            for group in [*country.plane_group, *country.helicopter_group]:
                assert group.late_activation
                assert str(group.name) in templates
    for wing in laydown["airwings"]:
        for sq in wing["squadrons"]:
            assert sq["template"] in groups
            assert sq["groups"] >= 1 and sq["grouping"] in (1, 2)


def test_legions_have_their_warehouses_and_platoons(
    export: tuple[Any, Mission],
) -> None:
    laydown, mission = export
    groups = _groups(mission)
    assert laydown["airwings"] and laydown["brigades"]
    for legion in [*laydown["airwings"], *laydown["brigades"]]:
        static = groups[legion["warehouse"]]
        assert str(static.units[0].name) == legion["warehouse"]
    for brigade in laydown["brigades"]:
        assert brigade["platoons"]
        for name in brigade["platoons"]:
            assert groups[name].late_activation


def test_airfield_warehouses_clear_the_runways_and_stands(
    export: tuple[Any, Mission],
) -> None:
    laydown, mission = export
    groups = _groups(mission)
    airports = {a.name: a for a in mission.terrain.airport_list()}
    bases = {b["name"]: b for b in laydown["bases"]}
    for legion in [*laydown["airwings"], *laydown["brigades"]]:
        airbase = bases[legion["base"]].get("airbase")
        if airbase is None:
            continue
        pos = groups[legion["warehouse"]].units[0].position
        assert clear_of_field(airports[airbase], pos.x, pos.y)


def test_each_side_has_cap_tanker_and_awacs_stations(
    export: tuple[Any, Mission],
) -> None:
    laydown, _ = export
    for side in ("blue", "red"):
        stations = laydown["stations"][side]
        assert stations["cap"]
        assert "tanker" in stations and "awacs" in stations


def test_suggested_file_name_is_safe() -> None:
    assert (
        suggested_file_name("Iraq: H-3 / Front?")
        == "RetLab Server - Iraq H-3  Front.miz"
    )
    assert suggested_file_name(None) == "RetLab Server - Campaign.miz"


def test_the_save_hooks_are_in_the_laydown(export: tuple[Any, Mission]) -> None:
    laydown, mission = export
    assert laydown["save_name"].startswith("Caucasus - Slava Ukraini ")
    assert set(laydown["countries"]) == {"blue", "red"}
    airports = {a.name: a for a in mission.terrain.airport_list()}
    for base in laydown["bases"]:
        for group in base["groups"]:
            assert group["units"]
        if base["kind"] == "airfield":
            depot = laydown["depots"][base["name"]]
            assert clear_of_field(airports[base["airbase"]], depot["x"], depot["y"])


def test_the_laydown_script_runs_in_lua_51(export: tuple[Any, Mission]) -> None:
    laydown, _ = export
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    lua.execute(laydown_script(laydown))
    table = lua.globals()[LAYDOWN_GLOBAL]
    wing = table["airwings"][1]
    payload = wing["squadrons"][1]["payloads"][1]
    assert payload["missions"][1]
    assert table["bases"][1]["name"] == laydown["bases"][0]["name"]


def test_players_can_join_at_every_base(export: tuple[Any, Mission]) -> None:
    _, mission = export
    assert mission.filename
    with zipfile.ZipFile(mission.filename) as miz:
        text = miz.read("warehouses").decode("utf-8")
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    lua.execute(text)
    airports = list(lua.globals().warehouses["airports"].values())
    assert airports
    # Dynamic slots are off by default; the export turns them on anyway.
    assert all(a["dynamicSpawn"] for a in airports)
