"""Nevada - Exercise Snake Eyes laydown guards.

Vegas Nerve run the other way: blue's fighters start at Laughlin. What these pin is what
fails silently:

* a red control point without the invert flag stays red in an inverted game;
* a road drawn to the wrong control point moves a front line;
* every squadron flies a stock DCS jet, so the campaign needs no mod box ticked;
* only four Nevada fields park a big jet, so a tanker or bomber elsewhere never spawns;
* a motor pool inside a base's capture zone blocks its capture.
* blue's jets start 50 miles out, not on top of a front.

Design note: docs/dev/design/retlab-snake-eyes-campaign-notes.md
"""

import copy
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
from dcs.mission import Mission

from game import persistency
from game.campaignloader.campaign import Campaign
from game.dcs.aircrafttype import AircraftType
from game.factions import FACTIONS
from game.theater import ConflictTheater
from game.theater.controlpoint import Airfield
from game.theater.start_generator import ModSettings

YAML = Path("resources/campaigns/exercise_snake_eyes.yaml")
MIZ = Path("resources/campaigns/exercise_snake_eyes.miz")

#: Fighters at Laughlin, helicopters at Jean, the big jets off the map (the DM's
#: calls, 2026-12-08).
BLUE = {"Laughlin", "Jean", "Colorado River"}
#: Boulder City and Henderson are red's forward fields, with no squadrons.
FORWARD = {"Boulder City", "Henderson Executive"}
RED = FORWARD | {
    "McCarran International",
    "North Las Vegas",
    "Nellis",
    "Creech",
    "Groom Lake",
    "Tonopah Test Range",
    "Tonopah",
}
#: US-95 through Searchlight, I-15 from Jean.
FRONTS = {
    frozenset(("Laughlin", "Boulder City")),
    frozenset(("Jean", "Henderson Executive")),
}


def _miz() -> Mission:
    mission = Mission()
    mission.load_file(str(MIZ))
    return mission


def _aircraft(name: str) -> AircraftType:
    for aircraft in AircraftType.iter_all():
        if name in (aircraft.display_name, aircraft.variant_id):
            return aircraft
    raise KeyError(name)


@pytest.fixture(scope="module")
def loaded(tmp_path_factory: Any) -> tuple[Campaign, ConflictTheater]:
    persistency.setup(str(tmp_path_factory.mktemp("snake-eyes")), False, 0)
    campaign = Campaign.from_file(YAML)
    return campaign, campaign.load_theater(campaign.advanced_iads)


def test_who_holds_what(loaded: tuple[Campaign, ConflictTheater]) -> None:
    campaign, theater = loaded
    blue = {cp.name for cp in theater.controlpoints if cp.starting_coalition.is_blue}
    red = {cp.name for cp in theater.controlpoints if cp.starting_coalition.is_red}
    assert (blue, red) == (BLUE, RED)
    assert set(campaign.data["squadrons"]) == BLUE | RED - FORWARD
    for cp in theater.controlpoints:
        assert cp.captured_invert is cp.starting_coalition.is_red, cp.name


def test_the_fronts(loaded: tuple[Campaign, ConflictTheater]) -> None:
    _, theater = loaded
    opposed = set()
    for cp in theater.controlpoints:
        for other in cp.connected_points:
            if cp.starting_coalition != other.starting_coalition:
                opposed.add(frozenset((cp.name, other.name)))
    assert opposed == FRONTS


def test_every_road_leaves_its_bases_off_road() -> None:
    """An On Road end the editor cannot path crashes it (dcs.log, 2026-10-20)."""
    roads = [
        group
        for country in _miz().coalition["blue"].countries.values()
        for group in country.vehicle_group
        if group.units[0].type == "M-113"
    ]
    assert len(roads) == 12
    for group in roads:
        assert group.points[0].action.value == "Off Road", group.name
        assert group.points[-1].action.value == "Off Road", group.name


def test_no_base_oversubscribes_a_stand_class(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """Hall's condition over the nested stand classes (see test_iron_gate)."""
    campaign, theater = loaded
    config = campaign.load_air_wing_config(theater)
    for cp, squadrons in config.by_location.items():
        if cp.name == "Colorado River":
            continue  # off-map spawn: no stands
        assert isinstance(cp, Airfield), cp.name
        airport = cp.airport
        wanted: dict[int, int] = defaultdict(int)
        for squadron in squadrons:
            (named,) = squadron.aircraft
            aircraft = _aircraft(named)
            fits = len(airport.free_parking_slots(aircraft.dcs_unit_type))
            assert fits > 0, f"{cp.name}: no stand takes a {aircraft.display_name}"
            wanted[fits] += squadron.max_size
        for capacity in sorted(wanted):
            needed = sum(n for fits, n in wanted.items() if fits <= capacity)
            assert needed <= capacity, (cp.name, capacity, needed)


def test_every_squadron_flies_a_stock_type_in_its_sides_faction(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """USA 2005 lists mod jets; with every mod box unticked each squadron still flies."""
    campaign, theater = loaded
    config = campaign.load_air_wing_config(theater)
    rosters = {
        True: copy.deepcopy(FACTIONS[campaign.recommended_player_faction]),
        False: copy.deepcopy(FACTIONS[campaign.recommended_enemy_faction]),
    }
    for faction in rosters.values():
        faction.apply_mod_settings(ModSettings.all_off())
    for cp, squadrons in config.by_location.items():
        fielded = {
            a.display_name for a in rosters[cp.starting_coalition.is_blue].all_aircrafts
        }
        for squadron in squadrons:
            (named,) = squadron.aircraft
            kind = _aircraft(named).display_name
            assert kind in fielded, f"{cp.name}: the faction has no {kind}"


def test_red_is_richer(loaded: tuple[Campaign, ConflictTheater]) -> None:
    """As in Vegas Nerve (the DM's call, 2026-12-08)."""
    campaign, theater = loaded
    assert campaign.recommended_enemy_money > campaign.recommended_player_money
    config = campaign.load_air_wing_config(theater)
    total = {True: 0, False: 0}
    for cp, squadrons in config.by_location.items():
        total[cp.starting_coalition.is_blue] += sum(s.max_size for s in squadrons)
    assert total[False] > 4 * total[True]


def test_motor_pools_sit_outside_the_capture_zone() -> None:
    mission = _miz()
    fields = {ap.name: ap.position for ap in mission.terrain.airport_list()}
    pools = [
        group
        for side in ("blue", "red")
        for country in mission.coalition[side].countries.values()
        for group in country.static_group
        if group.units[0].type == "Garage A"
    ]
    assert pools
    for group in pools:
        p = group.units[0].position
        nearest = min(math.hypot(p.x - f.x, p.y - f.y) for f in fields.values())
        assert nearest > 3000, group.name


def test_two_scud_sites(loaded: tuple[Campaign, ConflictTheater]) -> None:
    _, theater = loaded
    sites = [
        (cp, site)
        for cp in theater.controlpoints
        for site in cp.preset_locations.missile_sites
    ]
    assert len(sites) == 2
    assert all(cp.starting_coalition.is_red for cp, _ in sites)


def test_blue_jets_start_well_back(loaded: tuple[Campaign, ConflictTheater]) -> None:
    """Henderson, 7 miles from McCarran, started blue on top of the front (2026-12-08).

    Jean, the helicopter field, is meant to be near Vegas.
    """
    _, theater = loaded
    red = [cp for cp in theater.controlpoints if cp.starting_coalition.is_red]
    for cp in theater.controlpoints:
        if cp.name != "Laughlin":
            continue
        nearest = min(cp.position.distance_to_point(r.position) for r in red)
        assert nearest > 25 * 1852, cp.name
