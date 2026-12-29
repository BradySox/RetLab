"""Read DCS's own road graph and route along it. Build time only: it needs a DCS install.

The file format, the index and the A* are ported from ``rn4.py`` in Magman102's
RetroCampaign (https://github.com/Magman102/RetroCampaign, LGPL-3.0), with two fixes:

* Every map has one junction id shared by hundreds of road ends that are miles apart
  (14672 on Germany, 5004 on Syria). Routing through it jumps across the map, so an id
  whose ends are farther apart than a junction can be is ignored, as is the "none" id.
* A road piece runs past the junction where the next one starts, so a joined line doubles
  back on itself there. ``drop_overrun`` takes that out.

The index is written under ``tmp/dcs_roads`` (gitignored). Never commit it: it is DCS map
data. Design note: docs/dev/design/retlab-supply-road-redraw-notes.md
"""

from __future__ import annotations

import copy
import heapq
import math
import mmap
import os
import re
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

import numpy as np
import numpy.typing as npt
import shapely
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import nearest_points, substring

XY = tuple[float, float]
Array = npt.NDArray[Any]

REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / "tmp" / "dcs_roads"

_SIGNATURE = b"\x00\x00\x80\x3f\x06\x00\x00\x00\x02"
_NO_NODE = 0xFFFFFFFF
#: No real junction is wider than this, in metres.
MAX_JUNCTION_WIDTH = 800.0
#: Two joined pieces farther apart than this do not really meet, in metres. The line
#: across a smaller gap is never more than 100 ft from one of them.
MAX_JOIN_GAP = 60.0
#: Ends closer than this simply follow on.
_TOUCHING = 20.0
MAX_REROUTES = 12
#: ``along``: a road this near the drawn line costs no extra, and one STRAY_SCALE beyond
#: that costs double, in metres.
FREE_PLAY = 1600.0
STRAY_SCALE = 5000.0
#: ``along``: cost of the cross-country stretch between a base and its road.
OFF_ROAD_COST = 3.0
#: The same past OFF_ROAD_REACH: a long hop cut across a bay instead of round it.
FAR_OFF_ROAD_COST = 12.0
OFF_ROAD_REACH = 1600.0
#: ``along``: cost of a road no other route uses yet, so near routes share one.
NEW_ROAD_COST = 1.2
#: Maps whose pydcs name is not their folder's name.
_FOLDERS = {"MarianaIslandsWWII": "MarianasWWII"}
BAD_JOIN_COST = 2400.0
#: A road network smaller than this many pieces is a farm track or an island pier.
MIN_NETWORK = 200
_CELL = 2000.0
_NOT_ROAD = re.compile(r"rail|tram|metro|taxi|vpp|stand_border|stopline", re.I)
#: Cost per metre by road type: main roads are preferred over farm tracks and ramps.
_COST = (("motorway", 1.0), ("primary", 1.0), ("secondary", 1.04), ("link", 1.08))
_TRACK_COST = 1.25
_CHEAPEST = 1.0


def is_road(name: str) -> bool:
    return _NOT_ROAD.search(name) is None


def type_cost(name: str) -> float:
    return next((cost for key, cost in _COST if key in name), _TRACK_COST)


def length(points: Sequence[XY]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def road_file(dcs_root: Path, terrain: str) -> Path:
    folder = dcs_root / "Mods" / "terrains" / _FOLDERS.get(terrain, terrain) / "roads"
    files = sorted(folder.glob("*.rn4"), key=lambda f: f.stat().st_size)
    if not files:
        raise SystemExit(f"No road graph (*.rn4) in {folder}")
    return files[-1]


def dcs_root(given: Optional[Path] = None) -> Path:
    root = given or (Path(os.environ["DCS_PATH"]) if "DCS_PATH" in os.environ else None)
    if root is None:
        raise SystemExit("Pass --dcs <DCS folder> or set DCS_PATH.")
    return root


def _type_names(head: bytes) -> list[str]:
    """The map's own road type names, length-prefixed at the head of the file."""
    at = head.find(b"lRoadNetwork") + 12
    names: list[str] = []
    while True:
        for q in range(at, min(at + 3000, len(head) - 4)):
            size = struct.unpack_from("<I", head, q)[0]
            text = head[q + 4 : q + 4 + size] if 3 <= size <= 40 else b""
            if re.fullmatch(rb"[A-Za-z][A-Za-z_0-9]*", text):
                names.append(text.decode())
                at = q + 4 + size
                break
        else:
            return names


def _scan(path: Path) -> dict[str, Array]:
    """Every road piece of an .rn4 file: its line, its two junction ids and its type.

    Record: signature | type u8 | node a u32 | node b u32 | n u32 | n (key, value)
    strings | count u32 | count x (x, height, z) f64.
    """
    a_ids, b_ids, kinds, offsets, chunks = [], [], [], [0], []
    with open(path, "rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            names = _type_names(mm[:400000])
            at, size = mm.find(_SIGNATURE), len(mm)
            while at >= 0 and at + 22 < size:
                kind = mm[at + 9]
                a, b, attributes = struct.unpack_from("<III", mm, at + 10)
                q = at + 22
                if attributes <= 8:
                    for _ in range(2 * attributes):
                        q += 4 + struct.unpack_from("<I", mm, q)[0]
                    count = struct.unpack_from("<I", mm, q)[0]
                    q += 4
                    if 2 <= count <= 20000 and q + 24 * count <= size:
                        line = np.frombuffer(mm, "<f8", count * 3, q).reshape(-1, 3)
                        flat = line[:, [0, 2]].copy()
                        del line
                        if np.isfinite(flat).all() and np.abs(flat).max() < 5e6:
                            chunks.append(flat.astype(np.float32))
                            a_ids.append(a)
                            b_ids.append(b)
                            kinds.append(kind)
                            offsets.append(offsets[-1] + count)
                            at = q + 24 * count - 1
                at = mm.find(_SIGNATURE, at + 1)
    if not chunks:
        raise SystemExit(f"No roads read from {path}; DCS may have changed the format")
    return {
        "points": np.concatenate(chunks),
        "offsets": np.array(offsets, np.int64),
        "a": np.array(a_ids, np.int64),
        "b": np.array(b_ids, np.int64),
        "kind": np.array(kinds, np.int64),
        "names": np.array(names),
        "size": np.array(size),
    }


@dataclass(frozen=True)
class Hit:
    """The nearest place on a road."""

    distance: float
    position: XY
    edge: int
    segment: int


class RoadGraph:
    def __init__(
        self,
        points: Array,
        offsets: Array,
        a: Array,
        b: Array,
        kind: Array,
        names: Sequence[str],
        min_network: int = MIN_NETWORK,
    ) -> None:
        self.points, self.offsets = points.astype(np.float64), offsets
        self.names = [str(n) for n in names]
        self.kind = kind
        road = np.array([is_road(n) for n in self.names] + [False] * 256)[kind]
        self.shared_ids = self._shared_ids(a, b, road)
        usable = (
            road
            & (a != b)
            & ~np.isin(a, self.shared_ids)
            & ~np.isin(b, self.shared_ids)
        )
        edges = np.nonzero(usable)[0]
        ids, index = np.unique(np.r_[a[edges], b[edges]], return_inverse=True)
        tail, head = index[: len(edges)], index[len(edges) :]
        self._ends = np.full((len(a), 2), -1, np.int64)
        self._ends[edges, 0], self._ends[edges, 1] = tail, head
        order = np.argsort(np.r_[tail, head], kind="stable")
        self._start = np.searchsorted(np.r_[tail, head][order], np.arange(len(ids) + 1))
        self._edge = np.r_[edges, edges][order]
        self._next = np.r_[head, tail][order]

        network = self._networks(len(ids), tail, head)
        sizes = np.bincount(network[tail], minlength=len(ids))
        self.network = np.full(len(a), -1, np.int64)
        self.network[edges] = np.where(
            sizes[network[tail]] >= min_network, network[tail], -1
        )
        steps = np.hypot(*np.diff(self.points, axis=0).T)
        along = np.r_[0.0, np.cumsum(steps)]
        self._length = along[offsets[1:] - 1] - along[offsets[:-1]]
        self._off_road = (1.0, 1.0)
        self._cost = np.array([type_cost(n) for n in self.names] + [_TRACK_COST] * 256)[
            kind
        ]

        last = np.zeros(len(points), bool)
        last[offsets[1:] - 1] = True
        segments = np.nonzero(~last)[0]
        owner = np.searchsorted(offsets, segments, side="right") - 1
        keep = self.network[owner] >= 0
        self._segments, self._owner = segments[keep], owner[keep]
        middle = (self.points[self._segments] + self.points[self._segments + 1]) / 2
        cell = np.floor(middle / _CELL).astype(np.int64)
        key = cell[:, 0] * 100000 + cell[:, 1]
        self._order = np.argsort(key, kind="stable")
        self._keys = key[self._order]

    @classmethod
    def load(cls, terrain: str, root: Path) -> RoadGraph:
        source = road_file(root, terrain)
        cache = CACHE / f"{terrain}.npz"
        data: Optional[dict[str, Array]] = None
        if cache.is_file():
            with np.load(cache) as z:
                if int(z["size"]) == source.stat().st_size:
                    data = {name: z[name] for name in z.files}
        if data is None:
            data = _scan(source)
            CACHE.mkdir(parents=True, exist_ok=True)
            np.savez(cache, **data)
        return cls(
            data["points"],
            data["offsets"],
            data["a"],
            data["b"],
            data["kind"],
            list(data["names"]),
        )

    def along(
        self, drawn: Sequence[XY], used: Sequence[Sequence[XY]] = ()
    ) -> RoadGraph:
        """The same roads, dearer the farther they are from a drawn line.

        A road in ``used``, which another route already follows, is a little cheaper.
        """
        middle = self.points[(self.offsets[:-1] + self.offsets[1:] - 1) // 2]
        off = shapely.distance(LineString(drawn), shapely.points(middle))
        graph = copy.copy(self)
        # On a short road a mile to the side is another road, not the same one.
        free = min(FREE_PLAY, length(drawn) / 10)
        scale = min(STRAY_SCALE, length(drawn) / 4)
        cost = self._cost * (1 + np.maximum(off - free, 0) / scale)
        graph._off_road = (OFF_ROAD_COST, FAR_OFF_ROAD_COST)
        if used:
            # Dearer elsewhere, not cheaper here: the search needs costs of 1 or more.
            lines = MultiLineString([LineString(line) for line in used])
            shapely.prepare(lines)
            fresh = ~shapely.dwithin(lines, shapely.points(middle), 40.0)
            cost = cost * np.where(fresh, NEW_ROAD_COST, 1.0)
        graph._cost = cost
        return graph

    def _shared_ids(self, a: Array, b: Array, road: Array) -> Array:
        """Junction ids whose road ends are too far apart to be one junction."""
        ends = np.r_[
            self.points[self.offsets[:-1]][road],
            self.points[self.offsets[1:] - 1][road],
        ]
        ids, index = np.unique(np.r_[a[road], b[road]], return_inverse=True)
        low, high = np.full((len(ids), 2), np.inf), np.full((len(ids), 2), -np.inf)
        np.minimum.at(low, index, ends)
        np.maximum.at(high, index, ends)
        width = np.hypot(*(high - low).T)
        return np.append(ids[width > MAX_JUNCTION_WIDTH], _NO_NODE)

    @staticmethod
    def _networks(count: int, tail: Array, head: Array) -> Array:
        parent = list(range(count))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for p, q in zip(tail.tolist(), head.tolist()):
            parent[find(p)] = find(q)
        return np.array([find(i) for i in range(count)], np.int64)

    def nearest(
        self, at: XY, within: float = 3000.0, prefer_main: bool = False
    ) -> dict[int, Hit]:
        """The nearest road of each network near ``at``.

        ``prefer_main`` picks a main road up to a few hundred metres farther off over a
        side street, for a point that only names a town.
        """
        reach = within + _CELL / 2
        found = []
        for cx in range(
            math.floor((at[0] - reach) / _CELL), math.floor((at[0] + reach) / _CELL) + 1
        ):
            for cy in range(
                math.floor((at[1] - reach) / _CELL),
                math.floor((at[1] + reach) / _CELL) + 1,
            ):
                key = cx * 100000 + cy
                low, high = np.searchsorted(self._keys, [key, key + 1])
                found.append(self._order[low:high])
        near = np.concatenate(found)
        if not len(near):
            return {}
        p = self.points[self._segments[near]]
        d = self.points[self._segments[near] + 1] - p
        square = np.maximum((d * d).sum(1), 1e-9)
        t = np.clip(((np.array(at) - p) * d).sum(1) / square, 0, 1)
        on = p + t[:, None] * d
        distance = np.hypot(*(on - np.array(at)).T)
        owner = self._owner[near]
        score = distance + (self._cost[owner] - _CHEAPEST) * (
            3600 if prefer_main else 0
        )
        hits: dict[int, Hit] = {}
        for i in np.argsort(score, kind="stable").tolist():
            network = int(self.network[owner[i]])
            if distance[i] <= within and network not in hits:
                hits[network] = Hit(
                    float(distance[i]),
                    (float(on[i][0]), float(on[i][1])),
                    int(owner[i]),
                    int(self._segments[near[i]]),
                )
        return hits

    def _line(self, edge: int) -> list[XY]:
        block = self.points[self.offsets[edge] : self.offsets[edge + 1]]
        return [(x, y) for x, y in block.tolist()]

    def kind_at(self, edge: int) -> str:
        return self.names[int(self.kind[edge])]

    def route(self, start: Hit, end: Hit, max_factor: float = 3.0) -> list[XY]:
        """The best way along the roads between two hits, or [] when there is none."""
        return self.best_route(start.position, [start], end.position, [end], max_factor)

    def best_route(
        self,
        origin: XY,
        starts: Sequence[Hit],
        goal: XY,
        ends: Sequence[Hit],
        max_factor: float = 3.0,
    ) -> list[XY]:
        """The best way from any of ``starts`` to any of ``ends``, in one search.

        Some junction ids join roads that do not touch. The way goes round such a join
        when that costs less than BAD_JOIN_COST.
        """
        best: list[XY] = []
        best_score = limit = math.inf
        avoid: set[tuple[int, int]] = set()
        for _ in range(MAX_REROUTES):
            cost, way, broken = self._search(
                origin, starts, goal, ends, max_factor, avoid
            )
            if not way or cost > limit:
                break
            limit = min(limit, cost * 1.1 + BAD_JOIN_COST)
            # Pieces overrun each other, so the miles driven are less than the cost.
            driven = length(drop_overrun(drop_loops(way)))
            score = driven + BAD_JOIN_COST * len(broken)
            if score < best_score:
                best, best_score = way, score
            if not broken:
                break
            avoid.update(broken)
        return best

    def _broken(self, a: int, b: int) -> bool:
        """Whether two pieces the data joins are really apart."""
        gap = LineString(self._line(a)).distance(LineString(self._line(b)))
        return bool(gap > MAX_JOIN_GAP)

    def _stub(self, base: XY, hit: Hit) -> float:
        """Cost of the cross-country stretch between a base and its road."""
        far = max(math.dist(base, hit.position) - OFF_ROAD_REACH, 0.0)
        close = math.dist(base, hit.position) - far
        return close * self._off_road[0] + far * self._off_road[1]

    def _search(
        self,
        origin: XY,
        starts: Sequence[Hit],
        goal: XY,
        ends: Sequence[Hit],
        max_factor: float,
        avoid: set[tuple[int, int]],
    ) -> tuple[float, list[XY], list[tuple[int, int]]]:
        """Cost, points, and the joins on the way whose two roads do not touch."""
        final_cost, direct = math.inf, list[XY]()
        # Per junction: the cost to it from a start, the way there and its piece.
        first: dict[int, tuple[float, list[XY], int]] = {}
        last: dict[int, list[tuple[float, list[XY], int]]] = {}
        for hit in starts:
            line = self._line(hit.edge)
            i = hit.segment - int(self.offsets[hit.edge])
            stub = self._stub(origin, hit)
            rate = float(self._cost[hit.edge])
            for node, way in zip(
                self._ends[hit.edge].tolist(),
                (
                    [hit.position, *line[: i + 1][::-1]],
                    [hit.position, *line[i + 1 :]],
                ),
            ):
                cost = stub + length(way) * rate
                if node not in first or cost < first[node][0]:
                    first[node] = (cost, way, hit.edge)
        for hit in ends:
            line = self._line(hit.edge)
            j = hit.segment - int(self.offsets[hit.edge])
            stub = self._stub(goal, hit)
            rate = float(self._cost[hit.edge])
            for node, way in zip(
                self._ends[hit.edge].tolist(),
                (
                    [*line[: j + 1], hit.position],
                    [*line[j + 1 :][::-1], hit.position],
                ),
            ):
                last.setdefault(node, []).append(
                    (stub + length(way) * rate, way, hit.edge)
                )
            for start in starts:
                if start.edge != hit.edge:
                    continue
                i = start.segment - int(self.offsets[hit.edge])
                forward = (i, math.dist(line[i], start.position)) <= (
                    j,
                    math.dist(line[j], hit.position),
                )
                between = line[i + 1 : j + 1] if forward else line[j + 1 : i + 1][::-1]
                way = [start.position, *between, hit.position]
                cost = self._stub(origin, start) + stub + length(way) * rate
                if cost < final_cost:
                    final_cost, direct = cost, way
        if not {self.network[h.edge] for h in starts} & {
            self.network[h.edge] for h in ends
        }:
            return math.inf, [], []

        limit = (max_factor * math.dist(origin, goal) + 3000) * _TRACK_COST
        best = {node: cost for node, (cost, _, _) in first.items()}
        arrived = {node: edge for node, (_, _, edge) in first.items()}
        came: dict[int, tuple[int, int]] = {}
        heap = [
            (cost + _CHEAPEST * math.dist(first[node][1][-1], goal), cost, node)
            for node, cost in best.items()
        ]
        heapq.heapify(heap)
        final: Optional[tuple[int, list[XY], int]] = None
        while heap:
            estimate, cost, node = heapq.heappop(heap)
            if estimate >= final_cost or cost > limit:
                break
            if cost > best[node]:
                continue
            for extra, way, edge in last.get(node, ()):
                if (arrived[node], edge) in avoid:
                    continue
                if cost + extra < final_cost:
                    final, final_cost = (node, way, edge), cost + extra
            for k in range(int(self._start[node]), int(self._start[node + 1])):
                edge, other = int(self._edge[k]), int(self._next[k])
                if (arrived[node], edge) in avoid:
                    continue
                new = cost + float(self._length[edge] * self._cost[edge])
                if new < best.get(other, math.inf):
                    best[other], came[other] = new, (node, edge)
                    arrived[other] = edge
                    forward = int(self._ends[edge, 1]) == other
                    x, y = self.points[
                        self.offsets[edge + 1] - 1 if forward else self.offsets[edge]
                    ].tolist()
                    left = _CHEAPEST * math.hypot(x - goal[0], y - goal[1])
                    heapq.heappush(heap, (new + left, new, other))
        if final is None:
            return final_cost, direct, []
        node, tail, last_edge = final
        chain, pieces = [tail], [last_edge]
        while node in came:
            before, edge = came[node]
            line = self._line(edge)
            chain.append(line if int(self._ends[edge, 1]) == node else line[::-1])
            pieces.append(edge)
            node = before
        chain.append(first[node][1])
        pieces.append(first[node][2])
        pieces.reverse()
        way = list[XY]()
        for line in reversed(chain):
            way = join(way, line)
        joins = [p for p in zip(pieces, pieces[1:]) if p[0] != p[1]]
        return final_cost, way, [p for p in joins if self._broken(*p)]


def join(way: list[XY], piece: list[XY]) -> list[XY]:
    """Add the next road piece, from where the two touch when their ends do not meet."""
    if not way or math.dist(way[-1], piece[0]) <= _TOUCHING or len(piece) < 2:
        return way + piece
    # The last stretch of the way is enough: a piece never joins far behind its end.
    back = len(way) - 1
    driven = 0.0
    while back > 0 and driven < 2 * MAX_JUNCTION_WIDTH:
        driven += math.dist(way[back], way[back - 1])
        back -= 1
    if back >= len(way) - 1:
        return way + piece
    a, b = LineString(way[back:]), LineString(piece)
    leave, enter = Point(way[-1]), Point(piece[0])
    if b.distance(leave) <= _TOUCHING:
        enter = leave
    elif a.distance(enter) <= _TOUCHING:
        leave = enter
    else:
        leave, enter = nearest_points(a, b)
    before = substring(a, 0.0, a.project(leave))
    after = substring(b, b.project(enter), b.length)
    return [
        *way[:back],
        *((x, y) for x, y in before.coords),
        *((x, y) for x, y in after.coords),
    ]


def drop_loops(points: Iterable[XY]) -> list[XY]:
    """Cut out-and-back spurs: a line that returns to a point it passed skips the rest."""
    out: list[XY] = []
    seen: dict[XY, int] = {}
    for point in points:
        if point in seen:
            for gone in out[seen[point] + 1 :]:
                del seen[gone]
            del out[seen[point] + 1 :]
        else:
            seen[point] = len(out)
            out.append(point)
    return out


def drop_overrun(points: Sequence[XY], window: float = 600.0) -> list[XY]:
    """Remove the doubling back where one road piece overruns the next one's start.

    When the line returns to a stretch driven in the last ``window`` metres, it is cut to
    where it rejoins. A bend is never cut.
    """
    out = [points[0]]
    for q in points[1:]:
        cut, back = None, 0.0
        for j in range(len(out) - 1, 0, -1):
            (ax, ay), (bx, by) = out[j - 1], out[j]
            dx, dy = bx - ax, by - ay
            square = dx * dx + dy * dy
            if square > 0:
                t = ((q[0] - ax) * dx + (q[1] - ay) * dy) / square
                if (
                    0 <= t < 1
                    and math.hypot(ax + t * dx - q[0], ay + t * dy - q[1]) < 6
                ):
                    cut = j
            back += math.sqrt(square)
            if back > window:
                break
        if cut:
            del out[cut:]
        out.append(q)
    return out
