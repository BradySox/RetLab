"""Build ``resources/campaigns/marianas_air_cav_1968.miz``.

Air Cav 1968 on the Marianas WWII map. The NVA hold all of Guam: Agana, Orote and six
camps in the hills. Blue holds Saipan, Tinian and Rota. The jets fly from the old B-29
fields; the Hueys stage from Rota and take Guam back by air assault. Red has no aircraft
(the DM's call, 2026-12-11). Pagan stays out: the landmap has no Pagan island.

Units are placed by job on ground DCS has read (``tools/campaign_placement.py``): the
first run writes a check mission to run in DCS; run this again afterwards. Saipan and
Tinian roads and the three sea lanes are Forager 1944's, copied from its .miz.

Design note: docs/dev/design/retlab-air-cav-1968-campaign-notes.md

    python tools/build_air_cav_1968_miz.py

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
from dcs.statics import Fortification, Warehouse
from dcs.terrain import MarianaIslandsWWII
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

DEST = _REPO_ROOT / "resources/campaigns/marianas_air_cav_1968.miz"
FORAGER = _REPO_ROOT / "resources/campaigns/marianas_forager_1944.miz"
REVIEW_MAP = _REPO_ROOT / "tmp/air_cav_1968_placement.html"

BLUE_AIRFIELDS = (
    "Isley",
    "Kagman",
    "Marpi",
    "Charon Kanoa",
    "Ushi",
    "Airfield 3",
    "Gurguan Point",
    "Rota",
)
RED_AIRFIELDS = ("Agana", "Orote")

RED_AAA = AirDefence.ZSU_23_4_Shilka
BLUE_AAA = AirDefence.Vulcan
ARMOR = Armor.M_1_Abrams
FOB = Unarmed.SKP_11
ROAD = Armor.M_113
AMMO = Warehouse._Ammunition_depot
STRIKE = Fortification.Tech_combine

RED_BLOCK = "red"
BLUE_BLOCK = "blue"

#: The NVA camps on Guam: (name, lat, lon). Each sits on a real road so it joins the
#: road net; Lamlam is on Route 17, the cross-island road, below Mount Lamlam.
FOBS = (
    ("Agat", 13.390, 144.665),
    ("Umatac", 13.300, 144.665),
    ("Inarajan", 13.280, 144.745),
    ("Talofofo", 13.355, 144.745),
    ("Yona", 13.410, 144.775),
    ("Base Area Lamlam", 13.365, 144.700),
)


@dataclass(frozen=True)
class Item:
    name: str
    job: Job
    anchor: str
    unit_type: Any
    block: str


def _items(anchor: str, block: str, short: str, **counts: int) -> list[Item]:
    """Per-anchor marker set. Counts: garrison, aaa, ammo, cache."""
    aaa = BLUE_AAA if block == BLUE_BLOCK else RED_AAA
    kinds = (
        ("garrison", Job.GARRISON, ARMOR, "Garrison"),
        ("aaa", Job.AIR_DEFENSE, aaa, "AAA"),
        ("ammo", Job.DEPOT, AMMO, "Ammo"),
        ("cache", Job.DEPOT, STRIKE, "Cache"),
    )
    out = []
    for key, job, unit_type, label in kinds:
        for i in range(1, counts.get(key, 0) + 1):
            out.append(Item(f"AC-{short}-{label}-{i}", job, anchor, unit_type, block))
    return out


ITEMS: tuple[Item, ...] = tuple(
    # Guam, all red. No SAMs: the NVA in the South fought with guns.
    _items("Agana", RED_BLOCK, "Agana", garrison=2, aaa=2, ammo=1, cache=1)
    + _items("Orote", RED_BLOCK, "Orote", garrison=1, aaa=2, ammo=1)
    + _items("Agat", RED_BLOCK, "Agat", garrison=1, aaa=1)
    + _items("Umatac", RED_BLOCK, "Umatac", garrison=1, aaa=1, cache=1)
    + _items("Inarajan", RED_BLOCK, "Inarajan", garrison=1, aaa=1, cache=1)
    + _items("Talofofo", RED_BLOCK, "Talofofo", garrison=1, aaa=1, ammo=1)
    + _items("Yona", RED_BLOCK, "Yona", garrison=1, aaa=1)
    + _items("Base Area Lamlam", RED_BLOCK, "Lamlam", garrison=2, aaa=2, cache=1)
    # Blue's rear: point defense at the staging field and the two jet bases.
    + _items("Rota", BLUE_BLOCK, "Rota", aaa=1)
    + _items("Isley", BLUE_BLOCK, "Isley", aaa=1)
    # Ushi's runway approaches are over the sea, so its gun sits inland.
    + [Item("AC-Ushi-AAA-1", Job.SPOT, "Ushi inland", BLUE_AAA, BLUE_BLOCK)]
)

#: Guam's roads: (from, real road points (lat, lon), to). Route 2 down the west
#: coast, Route 4 round the south and up the east side, Route 17 across the middle.
ROADS = (
    ("Orote", ((13.4330, 144.6790), (13.4080, 144.6620)), "Agat"),
    ("Agat", ((13.3600, 144.6530), (13.3250, 144.6580)), "Umatac"),
    ("Umatac", ((13.2700, 144.6680), (13.2600, 144.7050)), "Inarajan"),
    ("Inarajan", ((13.3050, 144.7650), (13.3350, 144.7600)), "Talofofo"),
    ("Talofofo", ((13.3800, 144.7700),), "Yona"),
    ("Yona", ((13.4400, 144.7600), (13.4650, 144.7550)), "Agana"),
    ("Agat", ((13.3800, 144.6750),), "Base Area Lamlam"),
    ("Base Area Lamlam", ((13.3600, 144.7250),), "Talofofo"),
)

#: The carrier works off Guam's west coast. The Stennis is only the sentinel; the
#: hull generated is the faction's.
CARRIER = ("Naval-1", 13.45, 144.45)


def _xy(terrain: Any, lat: float, lon: float) -> Point:
    return Point.from_latlng(LatLng(lat, lon), terrain)


def _theater() -> Any:
    from game.theater.landmap import load_landmap

    return load_landmap(_REPO_ROOT / "resources/theaters/marianaswwii/landmap.p")


def _on_land(landmap: Any, terrain: Any) -> Any:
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
    for name, lat, lon in FOBS:
        anchors[name] = _xy(terrain, lat, lon)
    anchors["Ushi inland"] = _xy(terrain, 15.0724, 145.6387)
    return anchors


def _place(mission: Mission, landmap: Any, anchors: dict[str, Point]) -> Placer:
    terrain = mission.terrain
    placer = Placer(terrain, "air_cav_1968", on_land=_on_land(landmap, terrain))
    output = probe_output_path(placer.name)
    if output.exists():
        _, readings = parse_probe_output(output)
        placer.cache.add(readings)
        placer.cache.save()
    for name, _, _ in FOBS:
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


def _author(mission: Mission, placer: Placer, anchors: dict[str, Point]) -> list[str]:
    from dcs.unittype import StaticType

    terrain = mission.terrain
    unplaced = []
    print("\ncamps:")
    for name, _, _ in FOBS:
        pick = placer.placements[name]
        if pick.x is None or pick.y is None:
            unplaced.append(name)
            continue
        position = Point(pick.x, pick.y, terrain)
        anchors[name] = position
        mission.vehicle_group(
            country=_country(mission, RED_BLOCK),
            name=name,
            _type=FOB,
            position=position,
        )
        _report(name, position)
    print("\nmarkers:")
    for item in ITEMS:
        pick = placer.placements[item.name]
        if pick.x is None or pick.y is None:
            unplaced.append(item.name)
            continue
        position = Point(pick.x, pick.y, terrain)
        country = _country(mission, item.block)
        if issubclass(item.unit_type, StaticType):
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
        _report(item.name, position, item.anchor)
    return unplaced


def _copy_forager_routes(mission: Mission) -> int:
    """Saipan and Tinian roads and the three sea lanes, as Forager draws them."""
    forager = Mission()
    forager.load_file(str(FORAGER))
    copied = 0
    blue = _country(mission, BLUE_BLOCK)
    for country in forager.coalition["blue"].countries.values():
        for group in country.vehicle_group:
            if group.units[0].type != ROAD.id or "Orote" in group.name:
                continue
            new = mission.vehicle_group(
                blue, group.name, ROAD, group.points[0].position
            )
            new.points[0].action = group.points[0].action
            for point in group.points[1:]:
                new.add_waypoint(point.position, point.action)
            copied += 1
        for ship in country.ship_group:
            if ship.units[0].type != MizCampaignLoader.SHIPPING_LANE_UNIT_TYPE:
                continue
            lane = mission.ship_group(
                blue, ship.name, ships.HandyWind, ship.points[0].position
            )
            for point in ship.points[1:]:
                lane.add_waypoint(point.position)
            copied += 1
    return copied


def _author_roads(mission: Mission, anchors: dict[str, Point]) -> None:
    print("\nGuam roads:")
    for start, corridor, end in ROADS:
        points = (
            [anchors[start]]
            + [_xy(mission.terrain, lat, lon) for lat, lon in corridor]
            + [anchors[end]]
        )
        group = mission.vehicle_group(
            country=_country(mission, BLUE_BLOCK),
            name=f"{start}-{end} Route",
            _type=ROAD,
            position=points[0],
        )
        # Off-road ends: an On Road end the ME cannot route to crashes it on load.
        group.points[0].action = PointAction.OffRoad
        for point in points[1:-1]:
            group.add_waypoint(point, PointAction.OnRoad)
        group.add_waypoint(points[-1], PointAction.OffRoad)
        print(f"  {group.name} ({len(points)} waypoints)")


#: The real place each field plays, drawn on the map for reference (DM ask 2026-12-12).
FIELD_LABELS = {
    "Isley": "Bien Hoa",
    "Kagman": "Pleiku (FAC field)",
    "Marpi": "Chu Lai (Marines)",
    "Ushi": "Cam Ranh Bay",
    "Airfield 3": "Tan Son Nhut (airlift)",
    "Gurguan Point": "Udorn",
    "Rota": "An Khe (1st Cav)",
    "Agana": "NVA base",
    "Orote": "NVA base",
}

REGION_LABELS = [
    Region("NVA-HELD HIGHLANDS", 13.42, 145.12),
    Region("SOUTH VIETNAM", 15.08, 146.02),
    Region("1ST CAV STAGING", 14.08, 145.42),
]


def main() -> None:
    import dcs.countries as countries

    mission = Mission(MarianaIslandsWWII())
    mission.coalition["blue"].add_country(countries.CombinedJointTaskForcesBlue())
    mission.coalition["red"].add_country(countries.CombinedJointTaskForcesRed())
    landmap = _theater()

    for airport in mission.terrain.airport_list():
        if airport.name in BLUE_AIRFIELDS:
            airport.set_blue()
        elif airport.name in RED_AIRFIELDS:
            airport.set_red()
        else:
            # Pagan: off the landmap, so never a control point.
            airport.set_neutral()
            airport.dynamic_spawn = False

    anchors = _anchors(mission)
    placer = _place(mission, landmap, anchors)
    unplaced = _author(mission, placer, anchors)
    print(f"\ncopied {_copy_forager_routes(mission)} Forager routes and lanes")
    _author_roads(mission, anchors)
    draw_labels(mission, FIELD_LABELS, REGION_LABELS)

    name, lat, lon = CARRIER
    position = _xy(mission.terrain, lat, lon)
    mission.ship_group(_country(mission, BLUE_BLOCK), name, ships.Stennis, position)
    _report(name, position, "carrier")

    write_review_map(
        REVIEW_MAP,
        "Air Cav 1968 placement",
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
