"""Redraw a campaign's supply roads along DCS's real roads.

    python tools/redraw_supply_roads.py <campaign stem> --dcs "<DCS folder>" [--draw]

Prints one line per road leg and what was kept as it was. ``--draw`` writes the new points
into the campaign .miz; a campaign with a build tool uses that tool's own flag instead.
``--thin`` only drops waypoints from the roads as drawn, and needs no DCS install.

The first and last waypoint of a road never move: they bind it to its two bases. Every
bend point moves onto the nearest road, and a point is added wherever the road bends, so
the line stays within 500 ft of it. Slip roads and junction loops are cut, and two roads on
the same pavement get the same line. A leg keeps its old straight drawing when DCS has no road for it, when the road is far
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
import numpy as np  # noqa: E402
import shapely  # noqa: E402
from dcs.point import PointAction  # noqa: E402
from shapely.geometry import LineString, Point, Polygon  # noqa: E402

from tools.campaign_routes import ROUTE_TYPE, redraw_in_miz  # noqa: E402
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
#: The drawn line stays this close to the road (500 ft): a point wherever it bends. At
#: 100 ft a mountain road had 919 points, too many to work with in the editor.
MAX_OFF = 500 * 0.3048
#: A line that comes back this close to itself within TRIM_WINDOW is a slip road, a
#: junction loop or a spur, not the way a convoy goes.
TRIM_GAP = 40.0
TRIM_WINDOW = 1.2 * MILE
#: Two roads this close for longer than MIN_SHARED run on the same pavement.
SAME_ROAD = 40.0
MIN_SHARED = 1000.0
SPUR_STEP = 100.0
#: The road starts this far from a base's reference point, which is its runway.
BASE_CLEARANCE = 1600.0
#: The same for a FOB, which has no runway to keep convoys off.
FOB_CLEARANCE = 300.0
#: A base this close to a DCS airfield is that airfield.
AT_AIRFIELD = 3000.0
#: A leg this many times longer than its straight line is a detour, not its road.
MAX_DETOUR = 1.8
DETOUR_SLACK = 3 * MILE
#: A base with no road at its edge joins one within this distance, off road.
FAR_GATE = 3 * MILE
#: A drawn bend with no road near it is skipped, up to MAX_SKIP in a row, when the road
#: past it stays this close to the drawn line.
MAX_SKIP = 5
CORRIDOR = 10 * MILE
#: The same for a whole road, which leaves the line only where the terrain makes it.
WIDE_CORRIDOR = 15 * MILE
#: A road this many times longer than the drawn line is checked against going through
#: the drawn bends, which wins when it is SHORTER and no more than MAX_GAPS is off road.
LONG_WAY = 1.2
SHORTER = 0.8
MAX_GAPS = 0.15
#: A road this close to a third base is in that base's area.
OTHER_BASE = 2.5 * MILE


@dataclass
class Leg:
    #: The drawn points it covers: two, or more where bends were skipped.
    drawn: list[XY]
    way: list[XY]
    #: Why the old straight drawing was kept; empty when the road was used.
    rejected: str = ""

    @property
    def start(self) -> XY:
        return self.drawn[0]

    @property
    def end(self) -> XY:
        return self.drawn[-1]


@dataclass
class Redraw:
    name: str
    old: list[XY]
    legs: list[Leg] = field(default_factory=list)
    #: The full road, vertex by vertex, and the waypoints picked from it.
    way: list[XY] = field(default_factory=list)
    new: list[XY] = field(default_factory=list)


#: Given the drawn points of a leg and the road found, says what is wrong with the road.
Check = Callable[[Sequence[XY], list[XY]], str]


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
    return list(found.values() or graph.nearest(base, FAR_GATE).values())


def trace(
    graph: RoadGraph,
    name: str,
    old: Sequence[XY],
    check: Check,
    loose: bool = False,
    used: Sequence[Sequence[XY]] = (),
    runways: Optional[Sequence[XY]] = None,
) -> Redraw:
    """Follow the roads through a drawn route's points.

    ``loose`` is for a line drawn by hand on the map, whose bends only show the way: the
    road goes from base to base near the line, and through the bends only if that fails.
    """
    if loose:
        whole = base_to_base(graph.along(old, used), name, old, check, runways)
        if whole and length(whole.way) <= LONG_WAY * length(old):
            return whole
        bends = trace(graph, name, old, check, runways=runways)
        gaps = sum(length(leg.drawn) for leg in bends.legs if leg.rejected)
        # A short gap in a carefully drawn road beats a long way round it.
        short = length(bends.way) < SHORTER * length(whole.way) if whole else True
        if not whole or (short and gaps <= MAX_GAPS * length(old)):
            return bends
        return whole
    result = Redraw(name, list(old))
    hits = [list(graph.nearest(p, SNAP, prefer_main=True).values()) for p in old]
    hits[0], hits[-1] = gates(graph, old[0]), gates(graph, old[-1])

    def leg(i: int, k: int) -> Leg:
        drawn = list(old[i : k + 1])
        way = graph.best_route(old[i], hits[i], old[k], hits[k])
        why = "DCS has no road link"
        if way:
            driven, straight = length(drop_overrun(way)), length(drawn)
            if driven > MAX_DETOUR * straight + DETOUR_SLACK:
                why = (
                    f"{driven / MILE:.0f} mi by road for a {straight / MILE:.0f} mi leg"
                )
            elif k > i + 1 and strays(way, drawn) > CORRIDOR:
                why = "the road is too far from the drawn line"
            else:
                why = check(drawn, way)
        return Leg(drawn, [] if why else way, why)

    spans = [(i, i + 1, leg(i, i + 1)) for i in range(len(old) - 1)]
    result.legs = [found for _, _, found in skip_bends(spans, leg)]
    return finish(result, runways)


def base_to_base(
    near: RoadGraph,
    name: str,
    old: Sequence[XY],
    check: Check,
    runways: Optional[Sequence[XY]] = None,
) -> Optional[Redraw]:
    """The best road near the drawn line, or None when there is no good one."""
    way = near.best_route(
        old[0], gates(near, old[0]), old[-1], gates(near, old[-1]), 6.0
    )
    if (
        not way
        or length(drop_overrun(way)) > MAX_DETOUR * length(old) + DETOUR_SLACK
        or strays(way, old) > WIDE_CORRIDOR
        or check(old, way)
    ):
        return None
    return finish(Redraw(name, list(old), [Leg(list(old), way)]), runways)


def finish(result: Redraw, runways: Optional[Sequence[XY]] = None) -> Redraw:
    """Join the legs into one line without loops, overruns or the road inside a base.

    ``runways`` are the map's airfields; without it every base counts as one.
    """
    old = result.old
    raw: list[XY] = [old[0]]
    for piece in result.legs:
        raw += piece.way or piece.drawn
    raw.append(old[-1])
    clear = [
        (
            BASE_CLEARANCE
            if runways is None or any(math.dist(at, r) < AT_AIRFIELD for r in runways)
            else FOB_CLEARANCE
        )
        for at in (old[0], old[-1])
    ]
    trimmed = trim_zigzags(drop_overrun(drop_loops(raw)))
    result.way = clear_of_bases(trimmed, clear[0], clear[1])
    return result


def strays(way: Sequence[XY], drawn: Sequence[XY]) -> float:
    """How far a road gets from the drawn line, in metres."""
    return float(shapely.distance(LineString(drawn), shapely.points(way)).max())


Span = tuple[int, int, Leg]


def skip_bends(spans: list[Span], leg: Callable[[int, int], Leg]) -> list[Span]:
    """Replace legs that found no road with one that skips the bends between them.

    A hand-placed bend can lie miles from any road, which fails the legs on both sides.
    """
    at = 0
    while at < len(spans):
        if not spans[at][2].rejected:
            at += 1
            continue
        for skipped in range(1, MAX_SKIP + 1):
            # Of the ways that skip this many, the one nearest the drawn line.
            best: Optional[tuple[float, int, Leg]] = None
            for low in range(max(0, at - skipped), at + 1):
                if low + skipped >= len(spans):
                    break
                joined = leg(spans[low][0], spans[low + skipped][1])
                if joined.rejected:
                    continue
                off = strays(joined.way, joined.drawn)
                if best is None or off < best[0]:
                    best = off, low, joined
            if best is not None:
                _, at, joined = best
                whole = (spans[at][0], spans[at + skipped][1], joined)
                spans[at : at + skipped + 1] = [whole]
                break
        at += 1
    return spans


def clear_of_bases(
    way: list[XY], at_first: float = BASE_CLEARANCE, at_last: float = BASE_CLEARANCE
) -> list[XY]:
    """Take out the road inside the two bases; the ends themselves stay."""
    first, last = way[0], way[-1]
    inner = way[1:-1]
    low = max(
        (i + 1 for i, p in enumerate(inner) if math.dist(p, first) < at_first),
        default=0,
    )
    high = min(
        (i for i, p in enumerate(inner) if math.dist(p, last) < at_last),
        default=len(inner),
    )
    if low >= high:
        return [first, last]
    # A long piece of road is cut where it leaves the base, not dropped whole.
    start = [_leaving(inner[low - 1], inner[low], first, at_first)] if low else []
    end = (
        [_leaving(inner[high], inner[high - 1], last, at_last)]
        if high < len(inner)
        else []
    )
    return [first, *start, *inner[low:high], *end, last]


def _leaving(inside: XY, outside: XY, base: XY, radius: float) -> XY:
    """Where the piece from ``inside`` to ``outside`` is ``radius`` from the base."""
    low, high = 0.0, 1.0
    for _ in range(30):
        mid = (low + high) / 2
        x = inside[0] + (outside[0] - inside[0]) * mid
        y = inside[1] + (outside[1] - inside[1]) * mid
        low, high = (mid, high) if math.dist((x, y), base) < radius else (low, mid)
    return (
        inside[0] + (outside[0] - inside[0]) * high,
        inside[1] + (outside[1] - inside[1]) * high,
    )


def _along(way: Sequence[XY]) -> list[float]:
    out = [0.0]
    for a, b in zip(way, way[1:]):
        out.append(out[-1] + math.dist(a, b))
    return out


def trim_zigzags(way: Sequence[XY]) -> list[XY]:
    """Cut the small detours at junctions, where the line returns to where it was."""
    along = _along(way)
    out: list[XY] = []
    i = 0
    while i < len(way):
        out.append(way[i])
        after = i + 1
        for j in range(i + 1, len(way)):
            driven = along[j] - along[i]
            if driven > TRIM_WINDOW:
                break
            gap = math.dist(way[i], way[j])
            if gap <= TRIM_GAP and driven > max(4 * gap, 150.0):
                after = j
        i = after
    return out


def cut_spurs(way: list[XY]) -> list[XY]:
    """Cut each stretch the line drives out and straight back, however long.

    On a divided road the two directions are separate lines some 20 m apart.
    """
    while True:
        line, along = LineString(way), np.array(_along(way))

        def apart(at: Any, step: Any) -> Any:
            out = shapely.line_interpolate_point(line, np.maximum(at - step, 0))
            back = shapely.line_interpolate_point(
                line, np.minimum(at + step, along[-1])
            )
            return shapely.distance(out, back) > SAME_ROAD

        inner = (along > SPUR_STEP) & (along < along[-1] - SPUR_STEP)
        turns = np.nonzero(inner & ~apart(along, SPUR_STEP))[0]
        if not len(turns):
            return way
        # The longest spur first; the turns inside it go with it.
        spans = []
        for turn in turns.tolist():
            most = min(along[turn], along[-1] - along[turn])
            steps = np.arange(SPUR_STEP, most, SPUR_STEP)
            gone = np.nonzero(apart(along[turn], steps))[0]
            arm = (int(gone[0]) if len(gone) else len(steps)) * SPUR_STEP
            spans.append((arm, turn))
        arm, turn = max(spans)
        low = int(np.searchsorted(along, along[turn] - arm, side="right")) - 1
        high = int(np.searchsorted(along, along[turn] + arm, side="left"))
        low, high = min(max(low, 0), turn - 1), max(min(high, len(way) - 1), turn + 1)
        way = way[: low + 1] + way[high:]


def follow(way: list[XY], other: Sequence[XY]) -> list[XY]:
    """Put a road on ``other``'s exact line wherever both use the same pavement."""
    line = LineString(other)
    measure = _along(other)
    along = _along(way)
    runs: list[list[int]] = []
    shapely.prepare(line)
    for i in shapely.dwithin(line, shapely.points(way), SAME_ROAD).nonzero()[0]:
        if runs and along[i] - along[runs[-1][1]] <= 500.0:
            runs[-1][1] = int(i)
        else:
            runs.append([int(i), int(i)])
    for low, high in reversed(runs):
        driven = along[high] - along[low]
        a, b = (line.project(Point(way[i])) for i in (low, high))
        if driven < MIN_SHARED or abs(abs(b - a) - driven) > 0.15 * driven:
            continue
        same = [
            p for p, at in zip(other, measure) if min(a, b) - 1 <= at <= max(a, b) + 1
        ]
        if len(same) >= 2:
            way = way[:low] + (same if a <= b else same[::-1]) + way[high + 1 :]
    return way


def pick_waypoints(way: Sequence[XY], fixed: set[XY]) -> list[XY]:
    """The fewest of a road's own points that keep the line within MAX_OFF of it.

    ``fixed`` are points another road shares; they stay, so the two roads still meet and
    draw the same line between them.
    """
    if len(way) <= 3:
        return list(way)
    # The base-to-road stubs at both ends are off road, so the picks lie between them.
    kept = [i for i in range(1, len(way) - 1) if way[i] in fixed]
    kept = sorted({1, len(way) - 2, *kept})
    out = [way[0], way[1]]
    for low, high in zip(kept, kept[1:]):
        piece = list(way[low : high + 1])
        # One direction for all: the answer can differ when a line is read backwards.
        backwards = piece[0] > piece[-1]
        line = LineString(piece[::-1] if backwards else piece)
        picks = [
            (x, y) for x, y in line.simplify(MAX_OFF, preserve_topology=False).coords
        ]
        out += (picks[::-1] if backwards else picks)[1:]
    return [*out, way[-1]]


def thin_drawn(roads: dict[str, list[XY]]) -> dict[str, list[XY]]:
    """The roads as they are drawn now, with fewer waypoints. Needs no DCS install."""
    drawn = [Redraw(name, way, [], way) for name, way in roads.items()]
    fixed = shared_points(drawn)
    return {road.name: pick_waypoints(road.way, fixed) for road in drawn}


def shared_points(roads: Sequence[Redraw]) -> set[XY]:
    """Where two roads join or part, so each keeps a waypoint on the same spot.

    Ground movement (features doc §131) treats roads as joined only at a shared point.
    """
    found: set[XY] = set()
    places = [{p: i for i, p in enumerate(road.way[1:-1], 1)} for road in roads]
    for a, road in enumerate(roads):
        along = _along(road.way)
        for other in places[a + 1 :]:
            run: list[int] = []
            for i in [*(i for p, i in places[a].items() if p in other), -1]:
                if run and (i < 0 or along[i] - along[run[-1]] > MIN_SHARED):
                    found |= {road.way[run[0]], road.way[run[-1]]}
                    run = []
                run.append(i)
    return found


def redraw(
    graph: RoadGraph,
    roads: dict[str, list[XY]],
    check: Check,
    loose: bool = False,
    runways: Optional[Sequence[XY]] = None,
) -> list[Redraw]:
    done = list[Redraw]()
    for name, points in roads.items():
        used = [road.way for road in done]
        done.append(trace(graph, name, points, check, loose, used, runways))
        if loose:
            done[-1].way = cut_spurs(done[-1].way)
    for i, road in enumerate(done):
        for other in done[:i]:
            road.way = follow(road.way, other.way)
            # Taking over the other road's line can take over its end too.
            if road.way[0] != road.old[0]:
                road.way.insert(0, road.old[0])
            if road.way[-1] != road.old[-1]:
                road.way.append(road.old[-1])
    fixed = shared_points(done)
    for road in done:
        road.new = pick_waypoints(road.way, fixed)
    return done


def campaign_check(bases: dict[str, XY], borders: dict[str, Any]) -> Check:
    """Reject a leg that passes a third base or enters a country the old line did not."""

    def check(drawn: Sequence[XY], way: list[XY]) -> str:
        line, straight = LineString(way), LineString(drawn)
        # On a small island every road passes within a few miles of every base.
        reach = min(OTHER_BASE, math.dist(drawn[0], drawn[-1]) / 4)
        for name, at in bases.items():
            base = Point(at)
            near = min(math.dist(at, drawn[0]), math.dist(at, drawn[-1]))
            if near < reach or straight.distance(base) < reach:
                continue
            if line.distance(base) < reach:
                return f"passes {name}"
        for country, shape in borders.items():
            inside = line.intersection(shape).length
            if inside > MILE and not straight.intersects(shape):
                return f"enters {country} for {inside / MILE:.0f} mi"
        return ""

    return check


def mission_roads(mission: dcs.Mission) -> dict[str, Any]:
    """The groups RetLab reads as roads. Another country's M-113s are just armor."""
    country = mission.country(dcs.countries.CombinedJointTaskForcesBlue.name)
    return {
        str(group.name): group
        for group in (country.vehicle_group if country else ())
        if group.units[0].type == ROUTE_TYPE
    }


def redraw_mission(
    mission: dcs.Mission, bases: dict[str, XY], root: Path, loose: bool = False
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
    runways = [(a.position.x, a.position.y) for a in mission.terrain.airport_list()]
    done = redraw(graph, drawn, campaign_check(bases, borders), loose, runways)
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
    parser.add_argument(
        "--loose", action="store_true", help="the drawn bends only show the way"
    )
    parser.add_argument("--cut", nargs="*", default=[], help="roads to remove")
    parser.add_argument("--keep", nargs="*", default=[], help="roads to leave as drawn")
    parser.add_argument(
        "--thin", action="store_true", help="only drop waypoints, keep every route"
    )
    args = parser.parse_args()
    folder = REPO / "resources" / "campaigns"
    data = yaml.safe_load((folder / f"{args.campaign}.yaml").read_text("utf-8"))
    mission = dcs.Mission()
    mission.load_file(str(folder / data["miz"]))
    roads = mission_roads(mission)
    if missing := {*args.cut, *args.keep} - set(roads):
        raise SystemExit(f"No such road: {sorted(missing)}. Roads: {sorted(roads)}")
    for country in mission.coalition["blue"].countries.values():
        country.vehicle_group = [
            group
            for group in country.vehicle_group
            if group.name not in {*args.cut, *args.keep}
        ]
    if args.thin:
        drawn = {
            name: [(p.position.x, p.position.y) for p in group.points]
            for name, group in roads.items()
            if name not in {*args.cut, *args.keep}
        }
        thinned = thin_drawn(drawn)
        for name, way in thinned.items():
            print(f"{name}: {len(drawn[name])} -> {len(way)} points")
        if args.draw:
            redraw_in_miz(folder / data["miz"], thinned, args.cut)
        return
    bases = campaign_bases(args.campaign)
    done = redraw_mission(mission, bases, dcs_root(args.dcs), args.loose)
    report(done)
    if args.draw:
        new = {road.name: road.new for road in done}
        redraw_in_miz(folder / data["miz"], new, args.cut)


if __name__ == "__main__":
    main()
