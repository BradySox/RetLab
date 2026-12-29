"""Germany - Central Front 1989 laydown guards.

The whole Cold War Germany map, summer 1989, Day 1 of the Pact attack. What these pin is
what fails silently:

* a red control point without the invert flag stays red in an inverted game;
* a road drawn to the wrong control point moves a front line;
* a SAM site binds to its nearest base, so one across the border changes sides;
* both factions are stock DCS, so the campaign needs no mod box ticked;
* DCS stands are nested, so a base's slot count is not the constraint.

Design note: docs/dev/design/retlab-central-front-1989-campaign-notes.md
"""

import copy
from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
import yaml
from dcs.mission import Mission

from game import persistency
from game.campaignloader.campaign import Campaign
from game.dcs.aircrafttype import AircraftType
from game.factions import FACTIONS
from game.theater import ConflictTheater
from game.theater.controlpoint import Airfield
from game.theater.start_generator import ModSettings

YAML = Path("resources/campaigns/central_front_1989.yaml")
MIZ = Path("resources/campaigns/central_front_1989.miz")

NATO = "NATO Central Front 1989"
PACT = "Warsaw Pact Germany 1989"
#: Between the bases that have squadrons (the DM's call, 2026-11-29): the North
#: German Plain, the Helmstedt autobahn, the Fulda Gap and the Meiningen road.
FRONTS = {
    frozenset(pair)
    for pair in (
        ("Ahlhorn", "Stendal"),
        ("Gutersloh", "Mahlwinkel"),
        ("Fulda", "Haina"),
        ("Schweinfurt", "Allstedt"),
    )
}


def _preset_types() -> dict[str, str]:
    """Squadron preset name -> aircraft type, the first file to claim a name."""
    presets: dict[str, str] = {}
    for path in Path("resources/squadrons").rglob("*.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        presets.setdefault(str(data["name"]), str(data["aircraft"]))
    return presets


def _miz() -> Mission:
    mission = Mission()
    mission.load_file(str(MIZ))
    return mission


@pytest.fixture(scope="module")
def loaded(tmp_path_factory: Any) -> tuple[Campaign, ConflictTheater]:
    persistency.setup(str(tmp_path_factory.mktemp("central-front-1989")), False, 0)
    campaign = Campaign.from_file(YAML)
    return campaign, campaign.load_theater(campaign.advanced_iads)


def test_the_date(loaded: tuple[Campaign, ConflictTheater]) -> None:
    campaign, _ = loaded
    start = campaign.recommended_start_date
    assert start is not None
    assert (start.year, start.month) == (1989, 8)


def test_both_factions_are_stock(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), False, 0)
    for name in (NATO, PACT):
        faction = copy.deepcopy(FACTIONS[name])
        before = {a.display_name for a in faction.aircraft}
        faction.apply_mod_settings(ModSettings.all_off())
        assert {a.display_name for a in faction.aircraft} == before, name


def test_the_whole_map_is_at_war(loaded: tuple[Campaign, ConflictTheater]) -> None:
    blue = {cp.name for cp in loaded[1].controlpoints if cp.starting_coalition.is_blue}
    red = {cp.name for cp in loaded[1].controlpoints if cp.starting_coalition.is_red}
    # Every base has squadrons (DM call, 2026-11-29): the empty ones went.
    campaign, _ = loaded
    with_squadrons = set(campaign.data["squadrons"])
    assert blue | red == with_squadrons
    # One unit per aircraft type per side, except at the front bases (2026-11-29).
    assert len(blue) == 13 and len(red) == 9
    assert not {"Tegel", "Kastrup", "Hannover", "Kluczewo"} & (blue | red)
    # Sweden stays out of it.
    assert not {"Sturup", "Revinge", "Tagra", "Sjobo"} & (blue | red)


def test_every_red_point_inverts_and_no_blue_one_does(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    _, theater = loaded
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


def test_only_two_rear_bases_have_no_road(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """The DM drew which roads stay (2026-12-28); aircraft still reach these two."""
    alone = {cp.name for cp in loaded[1].controlpoints if not cp.connected_points}
    assert alone == {"Kothen", "Baden-Soellingen"}


def test_the_next_base_behind_each_red_front_has_a_road(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """Without one a front ends when its red base falls."""
    links = {
        cp.name: {other.name for other in cp.connected_points}
        for cp in loaded[1].controlpoints
    }
    assert "Allstedt" in links["Haina"]
    assert "Merseburg" in links["Allstedt"]
    assert "Larz" in links["Stendal"]
    assert "Stendal" in links["Mahlwinkel"]


def test_every_road_leaves_its_bases_off_road() -> None:
    """An On Road first leg the editor cannot path crashes it (dcs.log, 2026-10-20)."""
    roads = [
        group
        for country in _miz().coalition["blue"].countries.values()
        for group in country.vehicle_group
        if group.units[0].type == "M-113"
    ]
    assert len(roads) == 20
    for group in roads:
        assert group.points[0].action.value == "Off Road", group.name
        assert group.points[-1].action.value == "Off Road", group.name


def test_the_editor_can_open_the_map() -> None:
    """It paths every On Road leg, and froze on 997 of them (2026-12-28)."""
    from tools.campaign_routes import MAX_ON_ROAD_POINTS
    from tools.redraw_supply_roads import mission_roads

    for name, group in mission_roads(_miz()).items():
        on_road = [p for p in group.points if p.action.value == "On Road"]
        assert len(on_road) <= MAX_ON_ROAD_POINTS, name


def test_no_zip_entry_is_repeated() -> None:
    import zipfile

    with zipfile.ZipFile(MIZ) as archive:
        names = archive.namelist()
    assert len(names) == len(set(names))


def test_the_roads_follow_dcs_roads() -> None:
    """A line within 100 ft of the road needs a point every mile or so."""
    from tools.redraw_supply_roads import MILE, mission_roads

    for name, group in mission_roads(_miz()).items():
        points = [p.position for p in group.points]
        for a, b in zip(points, points[1:]):
            assert a.distance_to_point(b) < 5 * MILE, name
        miles = sum(a.distance_to_point(b) for a, b in zip(points, points[1:])) / MILE
        assert len(points) > 1.5 * miles, name


def test_roads_on_the_same_pavement_share_one_line() -> None:
    from tools.redraw_supply_roads import mission_roads

    roads = {
        name: {(p.position.x, p.position.y) for p in group.points}
        for name, group in mission_roads(_miz()).items()
    }
    haina = roads["CF89 Road Allstedt - Haina"]
    schweinfurt = roads["CF89 Road Schweinfurt - Allstedt"]
    assert len(haina & schweinfurt) > 100


def test_the_long_range_sams(loaded: tuple[Campaign, ConflictTheater]) -> None:
    """One SA-5, at Badingen; SA-10s at Retschow, Sanitz and Magdeburg (2026-11-29)."""
    _, theater = loaded
    sites = {
        site.original_name: cp
        for cp in theater.controlpoints
        for site in cp.preset_locations.exact_air_defenses
    }
    sa5 = {n for n in sites if n.startswith("FIXED SA-5")}
    sa10 = {n for n in sites if n.startswith("FIXED SA-10")}
    assert sa5 == {"FIXED SA-5 Badingen"}
    assert sa10 == {
        "FIXED SA-10 Retschow",
        "FIXED SA-10 Sanitz",
        "FIXED SA-10 Magdeburg",
    }
    for name in sa5 | sa10:
        assert sites[name].starting_coalition.is_red, name
    assert "FIXED SA-2 Eckolstadt" in sites
    for site in (
        s
        for cp in theater.controlpoints
        for s in cp.preset_locations.exact_air_defenses
    ):
        if site.original_name in sa10:
            launchers = [u for u in site.units if u.type_id.startswith("S-300PS 5P85")]
            assert 6 <= len(launchers) <= 12, site.original_name


def test_every_sam_site_stays_on_its_own_side(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """NATO's systems bind to NATO bases, the Pact's to Pact bases."""
    _, theater = loaded
    nato = ("FIXED Hawk", "FIXED Patriot", "FIXED Roland", "FIXED Rapier")
    pact = ("FIXED SA-", "FIXED S-60", "FIXED AAA")
    count = 0
    for cp in theater.controlpoints:
        for site in cp.preset_locations.exact_air_defenses:
            name = site.original_name
            count += 1
            if name.startswith(nato):
                assert cp.starting_coalition.is_blue, (name, cp.name)
            elif name.startswith(pact):
                assert cp.starting_coalition.is_red, (name, cp.name)
    # Rear sites trimmed to about 100 (DM call, 2026-11-29: DCS ran slowly).
    assert 80 <= count <= 110


def test_no_base_oversubscribes_a_stand_class(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """Hall's condition over the nested stand classes (see test_iron_gate)."""
    campaign, theater = loaded
    config = campaign.load_air_wing_config(theater)
    presets = _preset_types()
    for cp, squadrons in config.by_location.items():
        assert isinstance(cp, Airfield), cp.name
        airport = cp.airport
        wanted: dict[int, int] = defaultdict(int)
        for squadron in squadrons:
            (named,) = squadron.aircraft
            aircraft = AircraftType.named(presets.get(named, named))
            fits = len(airport.free_parking_slots(aircraft.dcs_unit_type))
            assert fits > 0, f"{cp.name}: no stand takes a {aircraft.display_name}"
            wanted[fits] += squadron.max_size
        assert sum(wanted.values()) <= len(airport.parking_slots), cp.name
        for capacity in sorted(wanted):
            needed = sum(n for fits, n in wanted.items() if fits <= capacity)
            assert needed <= capacity, (
                f"{cp.name}: {needed} aircraft need a stand of class {capacity} "
                f"or smaller, but only {capacity} such stands exist"
            )


def test_every_squadron_flies_a_type_in_its_sides_faction(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    presets = _preset_types()
    campaign, theater = loaded
    config = campaign.load_air_wing_config(theater)
    rosters = {True: FACTIONS[NATO], False: FACTIONS[PACT]}
    for cp, squadrons in config.by_location.items():
        fielded = {
            a.display_name for a in rosters[cp.starting_coalition.is_blue].all_aircrafts
        }
        for squadron in squadrons:
            (named,) = squadron.aircraft
            assert named in presets, f"{cp.name}: no preset named {named}"
            kind = AircraftType.named(presets[named]).display_name
            assert kind in fielded, f"{cp.name}: the faction has no {kind}"


def test_half_strength(loaded: tuple[Campaign, ConflictTheater]) -> None:
    """Half-size units: DCS ran slowly at real strength (the DM's call, 2026-11-29)."""
    campaign, theater = loaded
    config = campaign.load_air_wing_config(theater)
    total = {True: 0, False: 0}
    for cp, squadrons in config.by_location.items():
        total[cp.starting_coalition.is_blue] += sum(s.max_size for s in squadrons)
    assert 130 <= total[True] <= 170
    assert 130 <= total[False] <= 170


def test_every_rail_line_runs_beside_a_road(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """A rail line between two bases with no road between them made the map's
    supply-route layer raise, and the new game never loaded (2026-11-29)."""
    _, theater = loaded
    rails = 0
    for cp in theater.controlpoints:
        for other in cp.rail_lines:
            rails += 1
            assert other in cp.connected_points, (cp.name, other.name)
    assert rails


def test_the_real_buildings_replaced_their_placeholders(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """A placeholder left beside its scenery twin is a second target of the same name."""
    from game.scenery_group import SceneryGroup
    from tools.build_central_front_1989_miz import REAL_BUILDINGS

    mission = _miz()
    placeholders = {
        str(group.name)
        for coalition in mission.coalition.values()
        for country in coalition.countries.values()
        for group in country.static_group
    }
    assert not placeholders & set(REAL_BUILDINGS)
    scenery = {
        str(group.zone_def.name): (group.category, len(list(group.zones)))
        for group in SceneryGroup.from_trigger_zones(mission.triggers._zones)
    }
    for name, (category, buildings) in REAL_BUILDINGS.items():
        assert scenery.get(name) == (category, len(buildings)), name
