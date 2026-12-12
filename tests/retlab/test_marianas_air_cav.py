"""Marianas - Air Cav 1968 keeps its shape.

The campaign's CI lock: it reads the miz and the yaml directly. Why each rule is here:
docs/dev/design/retlab-air-cav-1968-campaign-notes.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dcs.mission import Mission

from game.campaignloader.mizcampaignloader import MizCampaignLoader
from tests.miz_routes import miz_paths

MIZ = Path("resources/campaigns/marianas_air_cav_1968.miz")
YAML = Path("resources/campaigns/marianas_air_cav_1968.yaml")

RED_AIRFIELDS = {"Agana", "Orote"}
BLUE_AIRFIELDS = {
    "Isley",
    "Kagman",
    "Marpi",
    "Charon Kanoa",
    "Ushi",
    "Airfield 3",
    "Gurguan Point",
    "Rota",
}
CAMPS = {"Agat", "Umatac", "Inarajan", "Talofofo", "Yona", "Base Area Lamlam"}


def load_mission() -> Mission:
    mission = Mission()
    mission.load_file(str(MIZ))
    return mission


def load_campaign() -> dict[str, Any]:
    return yaml.safe_load(YAML.read_text(encoding="utf-8"))


def vehicle_groups(mission: Mission, side: str) -> list[Any]:
    return [
        g
        for country in mission.coalition[side].countries.values()
        for g in country.vehicle_group
    ]


def test_red_holds_guam_and_nothing_else() -> None:
    airports = list(load_mission().terrain.airport_list())
    assert {a.name for a in airports if a.is_red()} == RED_AIRFIELDS
    assert {a.name for a in airports if a.is_blue()} == BLUE_AIRFIELDS


def test_pagan_is_not_a_control_point() -> None:
    """Pagan is off the landmap; it is excluded by being NEUTRAL without dynamic
    spawn, the predicate the loader uses."""
    pagan = load_mission().terrain.airports["Pagan"]
    assert not pagan.is_blue() and not pagan.is_red() and not pagan.is_neutral()


def test_the_camps_are_red_fobs() -> None:
    fobs = {
        g.name
        for g in vehicle_groups(load_mission(), "red")
        if g.units[0].type == MizCampaignLoader.FOB_UNIT_TYPE
    }
    assert fobs == CAMPS


def test_red_has_no_squadrons() -> None:
    """The DM's call: the NVA fly nothing here."""
    squadrons = load_campaign()["squadrons"]
    assert not set(squadrons) & (RED_AIRFIELDS | CAMPS)


def test_every_red_base_has_a_garrison() -> None:
    """A red base with no garrison is an air-assault target from turn 1."""
    mission = load_mission()
    garrisons = [
        g
        for g in vehicle_groups(mission, "red")
        if g.units[0].type == MizCampaignLoader.ARMOR_GROUP_UNIT_TYPE
    ]
    anchors = {a.name: a.position for a in mission.terrain.airport_list()}
    for g in vehicle_groups(mission, "red"):
        if g.units[0].type == MizCampaignLoader.FOB_UNIT_TYPE:
            anchors[g.name] = g.position
    for name in RED_AIRFIELDS | CAMPS:
        nearest = min(g.position.distance_to_point(anchors[name]) for g in garrisons)
        assert nearest < 3000, f"{name} has no garrison inside its capture zone"


def test_every_squadron_fits_its_field() -> None:
    airports = {a.name: a for a in load_mission().terrain.airport_list()}
    for base, squadrons in load_campaign()["squadrons"].items():
        airport = airports.get(base)
        if airport is None:
            continue  # the carrier
        wanted = sum(s["size"] for s in squadrons)
        stands = len(airport.parking_slots)
        assert wanted <= stands, f"{base}: {wanted} aircraft, {stands} stands"


def test_the_carrier_marker_is_present() -> None:
    carriers = [
        g
        for country in load_mission().coalition["blue"].countries.values()
        for g in country.ship_group
        if g.units[0].type == MizCampaignLoader.CV_UNIT_TYPE
    ]
    assert [g.name for g in carriers] == ["Naval-1"]


def test_the_islands_are_joined_by_sea_and_guam_by_road() -> None:
    roads, lanes = miz_paths(load_campaign()["miz"])
    # Saipan 3 and Tinian 2 from Forager, plus Guam's 8.
    assert len(roads) == 13
    assert len(lanes) == 3


def test_it_points_at_the_wwii_theater() -> None:
    campaign = load_campaign()
    assert campaign["theater"] == "MarianasWWII"
    assert campaign["recommended_enemy_faction"] == "NVA 1970"


def test_every_field_carries_its_vietnam_name_for_the_f10_map() -> None:
    from game.theater.maplabels import labels_from_mission

    texts = [label.text for label in labels_from_mission(load_mission())]
    assert len(texts) == 12
    assert "Bien Hoa\n(Isley)" in texts
    assert "NVA-HELD HIGHLANDS" in texts
