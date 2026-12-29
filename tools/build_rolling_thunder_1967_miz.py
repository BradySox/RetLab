"""Build ``resources/campaigns/rolling_thunder_1967.miz``.

Rolling Thunder 1967 on the Caucasus, laid north-south (the DM's layout, 2026-12-11):

* North Vietnam, the Krasnodar plain: Hanoi/Gia Lam Krasnodar-Center, Phuc Yen
  Pashkovsky, Kep Krymsk, Yen Bai Maykop, Haiphong Anapa and Novorossiysk, Thanh Hoa
  Gelendzhik. The DMZ is the Tuapse coast, where the main ridge meets the sea.
* Laos: Mineralnye Vody, Nalchik, Beslan and Mozdok. The Trail runs from Beslan over
  the Mamison road to the Kutaisi highlands.
* South Vietnam, Sochi to Batumi. Khe Sanh is the Krasnaya Polyana valley above Sochi.
* Thailand: the three Tbilisi fields. The Navy's Yankee Station is off Sochi.

Yankee Station (1968) keeps its own, opposite layout. Units are placed by job on
ground DCS has read (``tools/campaign_placement.py``): the first run writes a check
mission to run in DCS; run this again afterwards.

Design note: docs/dev/design/retlab-rolling-thunder-1967-campaign-notes.md

    python tools/build_rolling_thunder_1967_miz.py

Never hand-edit the .miz -- re-run this.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dcs import ships
from dcs.mapping import LatLng, Point
from dcs.mission import Mission
from dcs.point import PointAction
from dcs.statics import Fortification, Heliport, Warehouse
from dcs.terrain import Caucasus
from dcs.vehicles import AirDefence, Armor, Unarmed

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from game.campaignloader.mizcampaignloader import MizCampaignLoader  # noqa: E402
from tools.campaign_labels import Region, draw_labels  # noqa: E402
from tools.campaign_placement import (  # noqa: E402
    Job,
    NeedsCheck,
    Placer,
    parse_probe_output,
    placement_markers,
    probe_output_path,
    write_review_map,
)
from tools.campaign_routes import carry_route_groups  # noqa: E402

DEST = _REPO_ROOT / "resources/campaigns/rolling_thunder_1967.miz"
REVIEW_MAP = _REPO_ROOT / "tmp/rolling_thunder_1967_placement.html"

RED_AIRFIELDS = (
    "Krasnodar-Center",
    "Krasnodar-Pashkovsky",
    "Krymsk",
    "Maykop-Khanskaya",
    "Anapa-Vityazevo",
    "Novorossiysk",
    "Gelendzhik",
    # Laos.
    "Mineralnye Vody",
    "Nalchik",
    "Beslan",
    "Mozdok",
)
BLUE_AIRFIELDS = (
    "Sochi-Adler",
    "Gudauta",
    "Sukhumi-Babushara",
    "Senaki-Kolkhi",
    "Kutaisi",
    "Kobuleti",
    "Batumi",
    # Thailand.
    "Tbilisi-Lochini",
    "Vaziani",
    "Soganlug",
)

# --- Marker vocabulary (MizCampaignLoader's *_UNIT_TYPE(S)) ---------------------
MERAD = AirDefence.Hawk_ln
RED_AAA = AirDefence.ZSU_23_4_Shilka
BLUE_AAA = AirDefence.Vulcan
EWR = AirDefence.x_1L13_EWR
ARMOR = Armor.M_1_Abrams
FOB = Unarmed.SKP_11
HELIPAD = Heliport.Invisible_FARP
FACTORY = Fortification.Workshop_A
AMMO = Warehouse._Ammunition_depot

RED_BLOCK = "red"
BLUE_BLOCK = "blue"

#: FOBs: (name, block, lat, lon). Each checked against the landmap's usable ground.
FOBS = (
    ("FOB Vinh Linh", RED_BLOCK, 44.0975, 39.0851),
    ("FOB Con Thien", BLUE_BLOCK, 43.95, 39.30),
    ("FOB Khe Sanh", BLUE_BLOCK, 43.6867, 40.2508),
    ("FOB Tchepone", RED_BLOCK, 43.04, 44.22),
    ("FOB Ban Karai", RED_BLOCK, 42.60, 43.45),
    ("FOB Lang Vei", BLUE_BLOCK, 42.52, 43.15),
)

#: Named spots (lat, lon) for the industrial targets and the outlying SAMs.
PLACES = {
    "Thai Nguyen steel works": (44.905, 38.835),
    "Hanoi power plant": (45.0635, 39.0957),
    "Haiphong north hills": (44.78, 37.72),
    "Haiphong west hills": (44.72, 37.62),
    "Haiphong fuel depot": (44.690, 37.800),
    "Nam Dinh textile mill": (44.770, 39.870),
}


@dataclass(frozen=True)
class Item:
    name: str
    job: Job
    anchor: str
    unit_type: Any
    block: str


def _items(anchor: str, block: str, short: str, **counts: int) -> list[Item]:
    """Per-anchor marker set. Counts: pads, garrison, aaa, sam, ammo, ewr, factory."""
    aaa = BLUE_AAA if block == BLUE_BLOCK else RED_AAA
    kinds = (
        ("pads", Job.DEPOT, HELIPAD, "Pad"),
        ("garrison", Job.GARRISON, ARMOR, "Garrison"),
        ("aaa", Job.AIR_DEFENSE, aaa, "AAA"),
        ("sam", Job.AIR_DEFENSE, MERAD, "SAM"),
        ("ammo", Job.DEPOT, AMMO, "Ammo"),
        ("ewr", Job.EWR, EWR, "EWR"),
        ("factory", Job.DEPOT, FACTORY, "Works"),
    )
    out = []
    for key, job, unit_type, label in kinds:
        for i in range(1, counts.get(key, 0) + 1):
            out.append(Item(f"RT-{short}-{label}-{i}", job, anchor, unit_type, block))
    return out


def _spot(name: str, place: str, unit_type: Any) -> Item:
    return Item(name, Job.SPOT, place, unit_type, RED_BLOCK)


ITEMS: tuple[Item, ...] = tuple(
    # North Vietnam: 16 SA-2 sites, thickest round Hanoi and Haiphong.
    _items(
        "Krasnodar-Center", RED_BLOCK, "Hanoi", sam=3, aaa=3, ewr=1, garrison=2, ammo=1
    )
    + _items("Krasnodar-Pashkovsky", RED_BLOCK, "PhucYen", sam=2, aaa=2, garrison=1)
    + _items("Krymsk", RED_BLOCK, "Kep", sam=2, aaa=2, garrison=1)
    + _items("Anapa-Vityazevo", RED_BLOCK, "CatBi", sam=1, aaa=2, garrison=1)
    + _items("Novorossiysk", RED_BLOCK, "Haiphong", aaa=2, ewr=1, ammo=1, garrison=1)
    + _items("Gelendzhik", RED_BLOCK, "ThanhHoa", sam=1, aaa=2, garrison=1)
    + _items("Maykop-Khanskaya", RED_BLOCK, "YenBai", sam=2, aaa=2, ewr=1, garrison=1)
    + [
        _spot("RT-ThaiNguyen-Works", "Thai Nguyen steel works", FACTORY),
        _spot("RT-ThaiNguyen-SAM", "Thai Nguyen steel works", MERAD),
        _spot("RT-Hanoi-Power", "Hanoi power plant", FACTORY),
        _spot("RT-Haiphong-Fuel", "Haiphong fuel depot", AMMO),
        # Novorossiysk's runway approaches are sea and mountain: its SA-2s sit on
        # the hills behind the port instead.
        _spot("RT-Haiphong-SAM-1", "Haiphong north hills", MERAD),
        _spot("RT-Haiphong-SAM-2", "Haiphong west hills", MERAD),
        _spot("RT-NamDinh-Mill", "Nam Dinh textile mill", FACTORY),
        _spot("RT-NamDinh-SAM", "Nam Dinh textile mill", MERAD),
    ]
    # The DMZ.
    + _items("FOB Vinh Linh", RED_BLOCK, "VinhLinh", sam=1, aaa=2, garrison=2, ammo=1)
    + _items("FOB Con Thien", BLUE_BLOCK, "ConThien", pads=2, garrison=2, aaa=1, ammo=1)
    + _items("FOB Khe Sanh", BLUE_BLOCK, "KheSanh", pads=6, garrison=2, aaa=2, ammo=1)
    # Laos and the Trail.
    # A red field with no garrison inside the capture zone is an air-assault target:
    # every one gets one, or Hueys fly at Phuc Yen.
    + _items("Beslan", RED_BLOCK, "TrailHead", aaa=2, ammo=1, garrison=1)
    + _items("Mineralnye Vody", RED_BLOCK, "PlainOfJars", aaa=1, garrison=1)
    + _items("Nalchik", RED_BLOCK, "Nalchik", aaa=1, garrison=1)
    + _items("Mozdok", RED_BLOCK, "Mozdok", aaa=1, garrison=1)
    + _items("FOB Tchepone", RED_BLOCK, "Tchepone", garrison=2, aaa=2, ammo=1)
    + _items("FOB Ban Karai", RED_BLOCK, "BanKarai", garrison=1, aaa=2, ammo=1)
    + _items("FOB Lang Vei", BLUE_BLOCK, "LangVei", pads=2, garrison=1, aaa=1)
    # South Vietnam and Thailand: point defense only.
    + _items("Sochi-Adler", BLUE_BLOCK, "DongHa", aaa=1)
    + _items("Sukhumi-Babushara", BLUE_BLOCK, "DaNang", aaa=1)
    + _items("Senaki-Kolkhi", BLUE_BLOCK, "PhuCat", aaa=1)
    + _items("Kutaisi", BLUE_BLOCK, "Pleiku", aaa=1, garrison=1)
)

#: Ships: (group name, block, unit type, lat, lon). Naval-1 is Yankee Station; the
#: yaml's carrier squadrons key on its name.
SHIPS = (
    ("Naval-1", BLUE_BLOCK, ships.Stennis, 43.30, 39.40),
    ("Gun Line", BLUE_BLOCK, ships.USS_Arleigh_Burke_IIa, 43.95, 39.15),
    ("Naval-3", RED_BLOCK, ships.USS_Arleigh_Burke_IIa, 44.55, 37.60),
)

#: CTLD pickup zones the loader binds by CP name ("<CP> CTLD").
CTLD_ZONE_RADIUS_M = 304.8
CTLD_FOBS = ("FOB Con Thien", "FOB Khe Sanh", "FOB Lang Vei")


def _xy(terrain: Any, lat: float, lon: float) -> Point:
    return Point.from_latlng(LatLng(lat, lon), terrain)


def _landmap() -> Any:
    from game.theater.landmap import load_landmap

    return load_landmap(_REPO_ROOT / "resources/theaters/caucasus/landmap.p")


def _on_land(landmap: Any) -> Any:
    from shapely.geometry import Point as ShapelyPoint

    def check(x: float, y: float) -> bool:
        p = ShapelyPoint(x, y)
        return bool(
            landmap.inclusion_zones.contains(p)
            and not landmap.exclusion_zones.contains(p)
        )

    return check


def _country(mission: Mission, block: str) -> Any:
    country = mission.country(
        MizCampaignLoader.BLUE_COUNTRY.name
        if block == BLUE_BLOCK
        else MizCampaignLoader.RED_COUNTRY.name
    )
    assert country is not None
    return country


def _anchors(mission: Mission) -> dict[str, Point]:
    terrain = mission.terrain
    anchors = {
        name: terrain.airports[name].position for name in BLUE_AIRFIELDS + RED_AIRFIELDS
    }
    for name, _, lat, lon in FOBS:
        anchors[name] = _xy(terrain, lat, lon)
    for name, (lat, lon) in PLACES.items():
        anchors[name] = _xy(terrain, lat, lon)
    return anchors


def _place(mission: Mission, landmap: Any, anchors: dict[str, Point]) -> Placer:
    terrain = mission.terrain
    placer = Placer(terrain, "rolling_thunder_1967", on_land=_on_land(landmap))
    output = probe_output_path(placer.name)
    if output.exists():
        _, readings = parse_probe_output(output)
        placer.cache.add(readings)
        placer.cache.save()
    for name, _, _, _ in FOBS:
        placer.request(name, Job.SPOT, anchors[name].x, anchors[name].y)
    for item in ITEMS:
        origin = anchors[item.anchor]
        placer.request(
            item.name,
            item.job,
            origin.x,
            origin.y,
            airport=terrain.airports.get(item.anchor),
        )
    try:
        placer.resolve()
    except NeedsCheck as check:
        raise SystemExit(str(check))
    return placer


def _report(name: str, position: Point, note: str = "") -> None:
    ll = position.latlng()
    print(f"  {name:<28} ({ll.lat:8.4f}, {ll.lng:8.4f})  {note}")


def _write_unit(mission: Mission, item: Item, position: Point) -> None:
    from dcs.unittype import StaticType

    country = _country(mission, item.block)
    if item.unit_type is HELIPAD:
        mission.farp(country, item.name, position, farp_type="Invisible FARP")
    elif isinstance(item.unit_type, type) and issubclass(item.unit_type, StaticType):
        mission.static_group(
            country=country, name=item.name, _type=item.unit_type, position=position
        )
    else:
        group = mission.vehicle_group(
            country=country, name=item.name, _type=item.unit_type, position=position
        )
        for point in group.points:
            point.action = PointAction.OffRoad
            point.speed = 0


def _author(mission: Mission, placer: Placer, anchors: dict[str, Point]) -> list[str]:
    terrain = mission.terrain
    unplaced = []
    print("\nFOBs:")
    for name, block, _, _ in FOBS:
        pick = placer.placements[name]
        if pick.x is None or pick.y is None:
            unplaced.append(name)
            continue
        position = Point(pick.x, pick.y, terrain)
        anchors[name] = position
        mission.vehicle_group(
            country=_country(mission, block), name=name, _type=FOB, position=position
        )
        if name in CTLD_FOBS:
            mission.triggers.add_triggerzone(
                position, CTLD_ZONE_RADIUS_M, name=f"CP_{name} CTLD"
            )
        _report(name, position, block)
    print("\nmarkers:")
    for item in ITEMS:
        pick = placer.placements[item.name]
        if pick.x is None or pick.y is None:
            unplaced.append(item.name)
            continue
        position = Point(pick.x, pick.y, terrain)
        _write_unit(mission, item, position)
        _report(item.name, position, item.anchor)
    return unplaced


def _author_sea(mission: Mission, landmap: Any) -> None:
    from shapely.geometry import Point as ShapelyPoint

    print("\nships:")
    for name, block, unit_type, lat, lon in SHIPS:
        position = _xy(mission.terrain, lat, lon)
        if landmap.inclusion_zones.contains(ShapelyPoint(position.x, position.y)):
            raise RuntimeError(f"{name} would be placed on land at {lat}, {lon}")
        mission.ship_group(_country(mission, block), name, unit_type, position)
        _report(name, position, block)


#: The real place each field plays, drawn on the map for reference (DM ask 2026-12-12).
FIELD_LABELS = {
    "Krasnodar-Center": "Hanoi / Gia Lam",
    "Krasnodar-Pashkovsky": "Phuc Yen",
    "Krymsk": "Kep",
    "Maykop-Khanskaya": "Yen Bai",
    "Anapa-Vityazevo": "Haiphong / Cat Bi",
    "Novorossiysk": "Haiphong / Kien An",
    "Gelendzhik": "Thanh Hoa",
    "Mineralnye Vody": "Vientiane",
    "Nalchik": "Plain of Jars",
    "Beslan": "Mu Gia Pass (Trail head)",
    "Mozdok": "Luang Prabang",
    "Sochi-Adler": "Dong Ha",
    "Gudauta": "Phu Bai",
    "Sukhumi-Babushara": "Da Nang",
    "Senaki-Kolkhi": "Phu Cat",
    "Kobuleti": "Tuy Hoa",
    "Kutaisi": "Pleiku",
    "Batumi": "Saigon / Tan Son Nhut",
    "Tbilisi-Lochini": "U-Tapao",
    "Vaziani": "Korat",
    "Soganlug": "Udorn",
}

REGION_LABELS = [
    Region("NORTH VIETNAM", 45.25, 39.60),
    Region("GULF OF TONKIN", 44.30, 37.60),
    Region("DMZ", 44.05, 39.45),
    Region("SOUTH VIETNAM", 42.45, 41.90),
    Region("LAOS", 43.85, 43.30),
    Region("HO CHI MINH TRAIL", 42.85, 43.75),
    Region("THAILAND", 41.55, 44.90),
]


def main() -> None:
    import dcs.countries as countries

    mission = Mission(Caucasus())
    mission.coalition["blue"].add_country(countries.CombinedJointTaskForcesBlue())
    mission.coalition["red"].add_country(countries.CombinedJointTaskForcesRed())
    landmap = _landmap()

    for airport in mission.terrain.airport_list():
        if airport.name in BLUE_AIRFIELDS:
            airport.set_blue()
        elif airport.name in RED_AIRFIELDS:
            airport.set_red()
        else:
            raise RuntimeError(f"{airport.name} has no side")

    anchors = _anchors(mission)
    placer = _place(mission, landmap, anchors)
    unplaced = _author(mission, placer, anchors)
    # The roads are drawn in the .miz (tools/redraw_supply_roads.py), so keep them.
    carry_route_groups(mission, DEST)
    _author_sea(mission, landmap)
    draw_labels(mission, FIELD_LABELS, REGION_LABELS)

    write_review_map(
        REVIEW_MAP,
        "Rolling Thunder 1967 placement",
        f"{len(placer.placements)} picks, {len(unplaced)} with no good ground",
        placement_markers(mission.terrain, placer),
    )
    print(f"\nreview map: {REVIEW_MAP.relative_to(_REPO_ROOT)}")
    if unplaced:
        print("\nno good ground in reach (left out):")
        for item_name in unplaced:
            print(f"  {item_name}")
    DEST.parent.mkdir(parents=True, exist_ok=True)
    mission.save(str(DEST))
    print(f"\nwrote {DEST.relative_to(_REPO_ROOT)}")


if __name__ == "__main__":
    main()
