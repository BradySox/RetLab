"""Caucasus - Rolling Thunder 1967 keeps its shape.

The campaign's CI lock: it reads the miz and the yaml directly. Why each rule is here:
docs/dev/design/retlab-rolling-thunder-1967-campaign-notes.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dcs.mission import Mission

from game.campaignloader.mizcampaignloader import MizCampaignLoader
from tests.miz_routes import miz_paths

MIZ = Path("resources/campaigns/rolling_thunder_1967.miz")
YAML = Path("resources/campaigns/rolling_thunder_1967.yaml")

NORTH = {
    "Krasnodar-Center",
    "Krasnodar-Pashkovsky",
    "Krymsk",
    "Maykop-Khanskaya",
    "Anapa-Vityazevo",
    "Novorossiysk",
    "Gelendzhik",
}
LAOS = {"Mineralnye Vody", "Nalchik", "Beslan", "Mozdok"}
SOUTH = {
    "Sochi-Adler",
    "Gudauta",
    "Sukhumi-Babushara",
    "Senaki-Kolkhi",
    "Kutaisi",
    "Kobuleti",
    "Batumi",
}
THAILAND = {"Tbilisi-Lochini", "Vaziani", "Soganlug"}
RED_FOBS = {"FOB Vinh Linh", "FOB Tchepone", "FOB Ban Karai"}
BLUE_FOBS = {"FOB Con Thien", "FOB Khe Sanh", "FOB Lang Vei"}


def load_mission() -> Mission:
    mission = Mission()
    mission.load_file(str(MIZ))
    return mission


def load_campaign() -> dict[str, Any]:
    return yaml.safe_load(YAML.read_text(encoding="utf-8"))


def groups(mission: Mission, side: str, kind: str = "vehicle_group") -> list[Any]:
    return [
        g
        for country in mission.coalition[side].countries.values()
        for g in getattr(country, kind)
    ]


def test_north_is_red_and_south_is_blue() -> None:
    airports = list(load_mission().terrain.airport_list())
    assert {a.name for a in airports if a.is_red()} == NORTH | LAOS
    assert {a.name for a in airports if a.is_blue()} == SOUTH | THAILAND


def test_the_fobs() -> None:
    mission = load_mission()
    fob = MizCampaignLoader.FOB_UNIT_TYPE
    assert {g.name for g in groups(mission, "red") if g.units[0].type == fob} == (
        RED_FOBS
    )
    assert {g.name for g in groups(mission, "blue") if g.units[0].type == fob} == (
        BLUE_FOBS
    )


def test_every_red_base_has_a_garrison() -> None:
    """Without one the planner air-assaulted Phuc Yen with Hueys on turn 1."""
    mission = load_mission()
    garrisons = [
        g
        for g in groups(mission, "red")
        if g.units[0].type == MizCampaignLoader.ARMOR_GROUP_UNIT_TYPE
    ]
    anchors = {a.name: a.position for a in mission.terrain.airport_list()}
    for g in groups(mission, "red"):
        if g.units[0].type == MizCampaignLoader.FOB_UNIT_TYPE:
            anchors[g.name] = g.position
    for name in NORTH | LAOS | RED_FOBS:
        nearest = min(g.position.distance_to_point(anchors[name]) for g in garrisons)
        assert nearest < 3000, f"{name} has no garrison inside its capture zone"


def test_the_sa2_belt() -> None:
    sams = [
        g
        for g in groups(load_mission(), "red")
        if g.units[0].type in MizCampaignLoader.MEDIUM_RANGE_SAM_UNIT_TYPES
    ]
    assert len(sams) == 16


def test_every_squadron_fits_its_field() -> None:
    airports = {a.name: a for a in load_mission().terrain.airport_list()}
    for base, squadrons in load_campaign()["squadrons"].items():
        airport = airports.get(base)
        if airport is None:
            continue  # the carrier and Khe Sanh's pads
        wanted = sum(s["size"] for s in squadrons)
        stands = len(airport.parking_slots)
        assert wanted <= stands, f"{base}: {wanted} aircraft, {stands} stands"


def test_yankee_station_and_the_gun_line() -> None:
    mission = load_mission()
    ships = {g.name: g.units[0].type for g in groups(mission, "blue", "ship_group")}
    assert ships["Naval-1"] == MizCampaignLoader.CV_UNIT_TYPE
    assert ships["Gun Line"] == MizCampaignLoader.SHIP_UNIT_TYPE
    assert load_campaign()["ground_forces"] == {"Gun Line": "Vietnam Gun Line"}


def test_the_trail_reaches_the_south() -> None:
    roads, _ = miz_paths(load_campaign()["miz"])
    assert len(roads) == 27


def test_victory_needs_the_trail_cut_and_khe_sanh_held() -> None:
    victory = load_campaign()["victory"]
    trail = next(w for w in victory["win_when"] if "capture_cps" in w)
    assert set(trail["capture_cps"]) == {"FOB Tchepone", "FOB Ban Karai"}
    assert victory["lose_when"][0]["lose_cps"] == ["FOB Khe Sanh"]


def test_every_field_carries_its_vietnam_name_for_the_f10_map() -> None:
    from game.theater.maplabels import labels_from_mission

    texts = [label.text for label in labels_from_mission(load_mission())]
    assert len(texts) == 28
    assert "Hanoi / Gia Lam\n(Krasnodar-Center)" in texts
    assert "SOUTH VIETNAM" in texts
