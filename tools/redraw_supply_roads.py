"""Redraw a campaign's supply roads along DCS's real roads.

    python tools/redraw_supply_roads.py <campaign stem> --dcs "<DCS folder>" [--draw]

Prints one line per road leg and what was kept as it was. ``--draw`` writes the new points
into the campaign .miz; a campaign with a build tool uses that tool's own flag instead.

The first and last waypoint of a road never move: they bind it to its two bases. Every
bend point moves onto the nearest road, and points are added along the road between them.
A leg keeps its old straight drawing when DCS has no road for it, when the road is far
longer than the leg, or when it passes another base or crosses into a country the drawn
line did not. Needs a DCS install. Design note:
docs/dev/design/retlab-supply-road-redraw-notes.md
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, Sequence

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import dcs  # noqa: E402
from dcs.point import PointAction  # noqa: E402
from shapely.geometry import LineString, Point, Polygon  # noqa: E402

from tools.campaign_routes import ROUTE_TYPE, save_mission  # noqa: E402
from tools.dcs_roads import (  # noqa: E402
    Hit,
    RoadGraph,
    XY,
    dcs_root,
    drop_loops,
    drop_overrun,
    length,
)

MILE = 1609.344
SNAP = 3000.0
#: One waypoint about every this many metres, and never a drawn line farther than
#: MAX_OFF from the road.
SPACING = 2.75 * MILE
MAX_OFF = 0.5 * MILE
MIN_SPACING = 0.75 * MILE
#: The road starts this far from a base's reference point, which is its runway.
BASE_CLEARANCE = 1600.0
#: A leg this many times longer than its straight line is a detour, not its road.
MAX_DETOUR = 1.8
DETOUR_SLACK = 3 * MILE
#: A road this close to a third base is in that base's area.
OTHER_BASE = 2.5 * MILE


@dataclass
class Leg:
    start: XY
    end: XY
    way: list[XY]
    #: Why the old straight drawing was kept; empty when the road was used.
    rejected: str = ""


@dataclass
class Redraw:
    name: str
    old: list[XY]
    legs: list[Leg] = field(default_factory=list)
    #: The full road, vertex by vertex, and the waypoints picked from it.
    way: list[XY] = field(default_factory=list)
    new: list[XY] = field(default_factory=list)


Check = Callable[[XY, XY, list[XY]], str]


def gates(graph: RoadGraph, base: XY) -> list[Hit]:
    """Roads around a base. The one nearest the runway is often a cut-off farm track."""
    found: dict[int, Hit] = {}
    for radius in (0, 1500, 2500):
        for heading in range(0, 360 if radius else 1, 45):
            angle = math.radians(heading)
            at = (
                base[0] + radius * math.cos(angle),
                base[1] + radius * math.sin(angle),
            )
            for hit in graph.nearest(at, BASE_CLEARANCE).values():
                found.setdefault(hit.edge, hit)
    return list(found.values())


def best_leg(
    graph: RoadGraph, start: XY, starts: list[Hit], end: XY, ends: list[Hit]
) -> list[XY]:
    """The shortest road between any of the starts and any of the ends."""
    best: list[XY] = []
    shortest = math.inf
    for a in starts:
        for b in ends:
            stubs = math.dist(start, a.position) + math.dist(end, b.position)
            if stubs + math.dist(a.position, b.position) >= shortest:
                continue
            way = graph.route(a, b)
            if way and stubs + length(way) < shortest:
                best, shortest = way, stubs + length(way)
    return best


def trace(graph: RoadGraph, name: str, old: Sequence[XY], check: Check) -> Redraw:
    """Follow the roads through a drawn route's points."""
    result = Redraw(name, list(old))
    hits = [list(graph.nearest(p, SNAP, prefer_main=True).values()) for p in old]
    hits[0], hits[-1] = gates(graph, old[0]), gates(graph, old[-1])
    for i in range(len(old) - 1):
        way = best_leg(graph, old[i], hits[i], old[i + 1], hits[i + 1])
        straight = math.dist(old[i], old[i + 1])
        why = ""
        if not way:
            why = "DCS has no road link"
        else:
            driven = length(drop_overrun(way))
            if driven > MAX_DETOUR * straight + DETOUR_SLACK:
                why = (
                    f"{driven / MILE:.0f} mi by road for a {straight / MILE:.0f} mi leg"
                )
            else:
                why = check(old[i], old[i + 1], way)
        result.legs.append(Leg(old[i], old[i + 1], [] if why else way, why))
    raw: list[XY] = [old[0]]
    for leg in result.legs:
        raw += leg.way or [leg.start, leg.end]
    raw.append(old[-1])
    result.way = clear_of_bases(drop_overrun(drop_loops(raw)))
    return result


def clear_of_bases(way: list[XY]) -> list[XY]:
    """Take out the road inside the two bases; the ends themselves stay."""
    first, last = way[0], way[-1]
    inner = way[1:-1]
    low = max(
        (i + 1 for i, p in enumerate(inner) if math.dist(p, first) < BASE_CLEARANCE),
        default=0,
    )
    high = min(
        (i for i, p in enumerate(inner) if math.dist(p, last) < BASE_CLEARANCE),
        default=len(inner),
    )
    return [first, *inner[low:high], last] if low < high else [first, last]


def _along(way: Sequence[XY]) -> list[float]:
    out = [0.0]
    for a, b in zip(way, way[1:]):
        out.append(out[-1] + math.dist(a, b))
    return out


def _farthest(way: Sequence[XY], low: int, high: int) -> tuple[float, int]:
    line = LineString([way[low], way[high]])
    return max(
        ((line.distance(Point(way[i])), i) for i in range(low + 1, high)),
        default=(0.0, low),
    )


def pick_waypoints(way: Sequence[XY], fixed: set[XY]) -> list[XY]:
    """Waypoints from a road's own vertices: evenly spaced, plus where it bends away.

    ``fixed`` are points another road shares; they stay, so the two roads still meet.
    """
    if len(way) <= 3:
        return list(way)
    along = _along(way)
    # The base-to-road stubs at both ends are off road, so the picks lie between them.
    kept = [0, 1]
    for i in range(2, len(way) - 2):
        if way[i] in fixed and along[i] - along[kept[-1]] >= MIN_SPACING / 2:
            kept.append(i)
    kept += [len(way) - 2, len(way) - 1]
    picks = {0, len(way) - 1}
    for low, high in zip(kept[1:-2], kept[2:-1]):
        picks |= {low, high}
        pieces = max(1, round((along[high] - along[low]) / SPACING))
        for k in range(1, pieces):
            want = along[low] + (along[high] - along[low]) * k / pieces
            picks.add(min(range(low, high + 1), key=lambda i: abs(along[i] - want)))
    ordered = sorted(picks)
    todo = list(zip(ordered, ordered[1:]))
    while todo:
        low, high = todo.pop()
        off, i = _farthest(way, low, high)
        if off > MAX_OFF:
            picks.add(i)
            todo += [(low, i), (i, high)]
    return [way[i] for i in sorted(picks)]


def shared_points(roads: Sequence[Redraw]) -> dict[str, set[XY]]:
    """Where two roads join or part, so each keeps a waypoint on the same spot.

    Ground movement (features doc §131) treats roads as joined only at a shared point.
    """
    found: dict[str, set[XY]] = {road.name: set() for road in roads}
    places = [{p: i for i, p in enumerate(road.way[1:-1], 1)} for road in roads]
    for a, road in enumerate(roads):
        for b in range(a + 1, len(roads)):
            common = [i for p, i in places[a].items() if p in places[b]]
            along = _along(road.way)
            run: list[int] = []
            for i in [*common, -1]:
                if run and (i < 0 or along[i] - along[run[-1]] > 2 * MILE):
                    if along[run[-1]] - along[run[0]] > MIN_SPACING:
                        ends = {road.way[run[0]], road.way[run[-1]]}
                    else:
                        ends = {road.way[run[len(run) // 2]]}
                    found[road.name] |= ends
                    found[roads[b].name] |= ends
                    run = []
                run.append(i)
    return found


def redraw(graph: RoadGraph, roads: dict[str, list[XY]], check: Check) -> list[Redraw]:
    done = [trace(graph, name, points, check) for name, points in roads.items()]
    fixed = shared_points(done)
    for road in done:
        road.new = pick_waypoints(road.way, fixed[road.name])
    return done


def campaign_check(bases: dict[str, XY], borders: dict[str, Any]) -> Check:
    """Reject a leg that passes a third base or enters a country the old line did not."""

    def check(start: XY, end: XY, way: list[XY]) -> str:
        line, straight = LineString(way), LineString([start, end])
        for name, at in bases.items():
            base = Point(at)
            near = min(math.dist(at, start), math.dist(at, end))
            if near < OTHER_BASE or straight.distance(base) < OTHER_BASE:
                continue
            if line.distance(base) < OTHER_BASE:
                return f"passes {name}"
        for country, shape in borders.items():
            inside = line.intersection(shape).length
            if inside > MILE and not straight.intersects(shape):
                return f"enters {country} for {inside / MILE:.0f} mi"
        return ""

    return check


def mission_roads(mission: dcs.Mission) -> dict[str, Any]:
    return {
        str(group.name): group
        for country in mission.coalition["blue"].countries.values()
        for group in country.vehicle_group
        if group.units[0].type == ROUTE_TYPE
    }


def redraw_mission(
    mission: dcs.Mission, bases: dict[str, XY], root: Path
) -> list[Redraw]:
    """Redraw every supply road of a loaded campaign mission in place."""
    from game.theater.terrainborders import load_terrain_borders

    borders: dict[str, Any] = {}
    for entry in load_terrain_borders(mission.terrain.name):
        shape = Polygon(entry["border"]).buffer(0)
        country = str(entry["country"])
        borders[country] = shape.union(borders.get(country, shape))
    groups = mission_roads(mission)
    drawn = {
        name: [(p.position.x, p.position.y) for p in group.points]
        for name, group in groups.items()
    }
    graph = RoadGraph.load(type(mission.terrain).__name__, root)
    done = redraw(graph, drawn, campaign_check(bases, borders))
    for road in done:
        group = groups[road.name]
        last = group.points[-1]
        del group.points[1:]
        for x, y in road.new[1:-1]:
            group.add_waypoint(
                # Off Road: the editor froze pathing this many On Road legs.
                dcs.mapping.Point(x, y, mission.terrain),
                PointAction.OffRoad,
            )
        group.points.append(last)
    return done


def report(done: Sequence[Redraw]) -> None:
    for road in done:
        print(
            f"{road.name}: {len(road.old)} -> {len(road.new)} points,"
            f" {length(road.old) / MILE:.0f} -> {length(road.new) / MILE:.0f} mi"
        )
        for number, leg in enumerate(road.legs, 1):
            if leg.rejected:
                print(f"   leg {number} kept as drawn: {leg.rejected}")


def campaign_bases(stem: str) -> dict[str, XY]:
    import tempfile

    from game import persistency
    from game.campaignloader.campaign import Campaign

    with tempfile.TemporaryDirectory() as saved_games:
        persistency.setup(saved_games, False, 0)
        campaign = Campaign.from_file(REPO / "resources/campaigns" / f"{stem}.yaml")
        theater = campaign.load_theater(campaign.advanced_iads)
    return {
        cp.name: (cp.position.x, cp.position.y)
        for cp in theater.controlpoints
        if not cp.is_fleet
    }


def main() -> None:
    import yaml

    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("campaign")
    parser.add_argument("--dcs", type=Path)
    parser.add_argument("--draw", action="store_true")
    args = parser.parse_args()
    folder = REPO / "resources" / "campaigns"
    data = yaml.safe_load((folder / f"{args.campaign}.yaml").read_text("utf-8"))
    mission = dcs.Mission()
    mission.load_file(str(folder / data["miz"]))
    done = redraw_mission(mission, campaign_bases(args.campaign), dcs_root(args.dcs))
    report(done)
    if args.draw:
        save_mission(mission, folder / data["miz"])


if __name__ == "__main__":
    main()
