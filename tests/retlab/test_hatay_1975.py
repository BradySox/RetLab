"""Syria - Hatay 1975 laydown guards.

Turkey alone against Syria, October 1975. What these pin is what fails silently:

* a red control point without the invert flag stays red in an inverted game;
* a road drawn to the wrong control point moves a front line;
* a SAM site renamed in the .miz loses its pinned type;
* a squadron preset that cannot be found is swapped for another without an error;
* the short-legged jets sit forward because Turkey has no tankers.

Design note: docs/dev/design/retlab-hatay-1975-campaign-notes.md
"""

import copy
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

import pytest
import yaml
from dcs.mapping import LatLng, Point
from dcs.mission import Mission

from game import persistency
from game.ato.flighttype import FlightType
from game.campaignloader.campaign import Campaign
from game.dcs.aircrafttype import AircraftType
from game.factions import FACTIONS
from game.theater import ConflictTheater
from game.theater.controlpoint import Airfield
from game.theater.sectors import BLUE as BLUE_SIDE
from game.theater.sectors import RED as RED_SIDE
from game.theater.sectors import sector_map_for
from game.theater.sectorwar import _border_owners
from game.theater.start_generator import ModSettings

YAML = Path("resources/campaigns/hatay_1975.yaml")
MIZ = Path("resources/campaigns/hatay_1975.miz")

TURKEY = "Turkey 1975"
SYRIA = "Syria 1973"
BLUE = {
    "Incirlik",
    "Adana Sakirpasa",
    "Konya",
    "Kahramanmaras",
    "Gaziantep",
    "Hatay",
    "Sanliurfa",
    "Diyarbakir",
}
RED = {
    "Minakh",
    "Aleppo",
    "Kuweires",
    "Taftanaz",
    "Abu al-Duhur",
    "Hama",
    "Bassel Al-Assad",
    "Tabqa",
}
FRONTS = {frozenset(("Gaziantep", "Minakh")), frozenset(("Hatay", "Aleppo"))}


def _preset_types() -> dict[str, str]:
    presets: dict[str, str] = {}
    for path in Path("resources/squadrons").rglob("*.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        presets.setdefault(str(data["name"]), str(data["aircraft"]))
    return presets


@pytest.fixture(scope="module")
def loaded(tmp_path_factory: Any) -> tuple[Campaign, ConflictTheater]:
    persistency.setup(str(tmp_path_factory.mktemp("hatay-1975")), False, 0)
    campaign = Campaign.from_file(YAML)
    return campaign, campaign.load_theater(campaign.advanced_iads)


@pytest.fixture(scope="module")
def wing(
    loaded: tuple[Campaign, ConflictTheater],
) -> dict[str, list[tuple[AircraftType, int]]]:
    """Base -> its squadrons' aircraft type and size, first choice only."""
    campaign, theater = loaded
    presets = _preset_types()
    config = campaign.load_air_wing_config(theater)
    return {
        cp.name: [
            (AircraftType.named(presets.get(s.aircraft[0], s.aircraft[0])), s.max_size)
            for s in squadrons
        ]
        for cp, squadrons in config.by_location.items()
    }


def test_the_date(loaded: tuple[Campaign, ConflictTheater]) -> None:
    start = loaded[0].recommended_start_date
    assert start is not None
    assert (start.year, start.month) == (1975, 10)


def test_both_factions_are_stock(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), False, 0)
    for name in (TURKEY, SYRIA):
        faction = copy.deepcopy(FACTIONS[name])
        before = {a.display_name for a in faction.aircraft}
        faction.apply_mod_settings(ModSettings.all_off())
        assert {a.display_name for a in faction.aircraft} == before, name


def test_turkey_fights_alone() -> None:
    """No tankers and no AWACS (the DM's call, 2026-12-26)."""
    faction = FACTIONS[TURKEY]
    assert not faction.tankers
    assert not faction.awacs


def test_the_sides(loaded: tuple[Campaign, ConflictTheater]) -> None:
    points = loaded[1].controlpoints
    assert {cp.name for cp in points if cp.starting_coalition.is_blue} == BLUE
    assert {cp.name for cp in points if cp.starting_coalition.is_red} == RED
    for cp in points:
        assert cp.captured_invert is cp.starting_coalition.is_red, cp.name


def test_the_two_fronts(loaded: tuple[Campaign, ConflictTheater]) -> None:
    opposed = {
        frozenset((cp.name, other.name))
        for cp in loaded[1].controlpoints
        for other in cp.connected_points
        if cp.starting_coalition != other.starting_coalition
    }
    assert opposed == FRONTS


def test_the_front_starts_on_the_border(tmp_path: Path) -> None:
    """Syria held a pocket west of Gaziantep and Turkey held Afrin (2026-12-26)."""
    persistency.setup(str(tmp_path), False, 0)
    campaign = Campaign.from_file(YAML)
    theater = campaign.load_theater(campaign.advanced_iads)
    assert theater.front_on_border
    # A bare theater has no coalitions; the owners read only which side a base is on.
    game = SimpleNamespace(settings=SimpleNamespace(sector_war=False))
    for cp in theater.controlpoints:
        cp._coalition = SimpleNamespace(  # type: ignore[assignment]
            player=cp.starting_coalition, game=game
        )
    sector_map = sector_map_for(theater)
    owners = _border_owners(theater, sector_map)

    def side_at(lat: float, lon: float) -> Optional[int]:
        point = Point.from_latlng(LatLng(lat, lon), theater.terrain)
        sector = sector_map.sector_at(point.x, point.y)
        assert sector is not None
        return owners.get(sector.name)

    assert side_at(37.02, 36.63) == BLUE_SIDE  # Islahiye, Turkey
    assert side_at(36.51, 36.87) == RED_SIDE  # Afrin, Syria
    assert side_at(36.53, 37.95) == RED_SIDE  # Manbij, Syria


def test_the_motor_pools_clear_the_capture_zone(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    """Parked reserve vehicles inside it block a base capture."""
    mission = Mission()
    mission.load_file(str(MIZ))
    pools = [
        group
        for coalition in mission.coalition.values()
        for country in coalition.countries.values()
        for group in country.static_group
        if group.units[0].type == "Garage A"
    ]
    assert pools
    for pool in pools:
        nearest = min(
            cp.position.distance_to_point(pool.position)
            for cp in loaded[1].controlpoints
        )
        assert nearest > 3000, pool.name


def test_every_road_leaves_its_bases_off_road() -> None:
    """An On Road first leg the editor cannot path crashes it (dcs.log, 2026-10-20)."""
    mission = Mission()
    mission.load_file(str(MIZ))
    roads = [
        group
        for country in mission.coalition["blue"].countries.values()
        for group in country.vehicle_group
        if group.units[0].type == "M-113"
    ]
    assert roads
    for group in roads:
        assert group.points[0].action.value == "Off Road", group.name
        assert group.points[-1].action.value == "Off Road", group.name
        assert all(p.action.value == "On Road" for p in group.points[1:-1]), group.name


def test_every_pinned_sam_is_a_red_site(
    loaded: tuple[Campaign, ConflictTheater],
) -> None:
    campaign, theater = loaded
    owners = {
        site.original_name: cp
        for cp in theater.controlpoints
        for site in cp.preset_locations.medium_range_sams
    }
    pinned = campaign.data["ground_forces"]
    assert len(pinned) == 14
    for name in pinned:
        assert name in owners, name
        assert owners[name].starting_coalition.is_red, name


def test_every_squadron_is_in_its_sides_faction(
    loaded: tuple[Campaign, ConflictTheater],
    wing: dict[str, list[tuple[AircraftType, int]]],
) -> None:
    for base, squadrons in wing.items():
        faction = FACTIONS[TURKEY if base in BLUE else SYRIA]
        fielded = {a.display_name for a in faction.all_aircrafts}
        for aircraft, _ in squadrons:
            assert aircraft.display_name in fielded, (base, aircraft.display_name)


def test_the_short_legs_sit_forward(
    wing: dict[str, list[tuple[AircraftType, int]]],
) -> None:
    """F-100s, F-104s and F-5s forward, F-4Es at the rear (the DM's call)."""
    bases = defaultdict(set)
    for base, squadrons in wing.items():
        for aircraft, _ in squadrons:
            bases[aircraft.dcs_unit_type.id].add(base)
    assert bases["F-4E-45MC"] == {"Diyarbakir"}
    for short in ("F-100D", "F-104G", "F-5E-3"):
        assert bases[short]
        assert bases[short] <= {"Incirlik", "Gaziantep", "Hatay", "Sanliurfa"}, short


def test_the_sides_are_near_even(
    wing: dict[str, list[tuple[AircraftType, int]]],
) -> None:
    """About 65 Turkish fighters against 70 Syrian (the DM's call)."""
    total = {True: 0, False: 0}
    for base, squadrons in wing.items():
        for aircraft, size in squadrons:
            if aircraft.capable_of(FlightType.BARCAP) or aircraft.capable_of(
                FlightType.STRIKE
            ):
                total[base in BLUE] += size
    assert 60 <= total[True] <= 70
    assert 65 <= total[False] <= 75


def test_no_base_oversubscribes_a_stand_class(
    loaded: tuple[Campaign, ConflictTheater],
    wing: dict[str, list[tuple[AircraftType, int]]],
) -> None:
    """Hall's condition over the nested stand classes (see test_iron_gate)."""
    for cp in loaded[1].controlpoints:
        assert isinstance(cp, Airfield), cp.name
        wanted: dict[int, int] = defaultdict(int)
        for aircraft, size in wing.get(cp.name, []):
            if aircraft.dcs_unit_type.helicopter:
                continue
            wanted[len(cp.airport.free_parking_slots(aircraft.dcs_unit_type))] += size
        for capacity in wanted:
            needed = sum(n for fits, n in wanted.items() if fits <= capacity)
            assert needed <= capacity, f"{cp.name}: {needed} for {capacity} stands"
