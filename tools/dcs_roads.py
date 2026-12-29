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

XY = tuple[float, float]
Array = npt.NDArray[Any]

REPO = Path(__file__).resolve().parents[1]
CACHE = REPO / "tmp" / "dcs_roads"

_SIGNATURE = b"\x00\x00\x80\x3f\x06\x00\x00\x00\x02"
_NO_NODE = 0xFFFFFFFF
#: No real junction is wider than this, in metres.
MAX_JUNCTION_WIDTH = 800.0
#: A road network smaller than this many pieces is a farm track or an island pier.
MIN_NETWORK = 200
_CELL = 2000.0
_NOT_ROAD = re.compile(r"rail|tram|metro|taxi|vpp|stand_border|stopline", re.I)
#: Cost per metre by road type: main roads are preferred over farm tracks and ramps.
_COST = (("motorway", 1.0), ("primary", 1.0), ("secondary", 1.1), ("link", 1.2))
_TRACK_COST = 1.6
_CHEAPEST = 1.0


def is_road(name: str) -> bool:
    return _NOT_ROAD.search(name) is None


def type_cost(name: str) -> float:
    return next((cost for key, cost in _COST if key in name), _TRACK_COST)


def length(points: Sequence[XY]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def road_file(dcs_root: Path, terrain: str) -> Path:
    folder = dcs_root / "Mods" / "terrains" / terrain / "roads"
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
            1500 if prefer_main else 0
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
        if self.network[start.edge] != self.network[end.edge]:
            return []
        first, last = self._line(start.edge), self._line(end.edge)
        i = start.segment - int(self.offsets[start.edge])
        j = end.segment - int(self.offsets[end.edge])
        if start.edge == end.edge:
            forward = (i, math.dist(first[i], start.position)) <= (
                j,
                math.dist(first[j], end.position),
            )
            between = first[i + 1 : j + 1] if forward else first[j + 1 : i + 1][::-1]
            return [start.position, *between, end.position]
        tail, head = self._ends[start.edge].tolist()
        starts = {
            tail: [start.position, *first[: i + 1][::-1]],
            head: [start.position, *first[i + 1 :]],
        }
        tail, head = self._ends[end.edge].tolist()
        ends = {
            tail: [*last[: j + 1], end.position],
            head: [*last[j + 1 :][::-1], end.position],
        }
        first_cost = float(self._cost[start.edge])
        last_cost = float(self._cost[end.edge])
        goal = end.position
        limit = max_factor * math.dist(start.position, goal) + 3000
        best = {node: length(way) * first_cost for node, way in starts.items()}
        came: dict[int, tuple[int, int]] = {}
        heap = [
            (cost + _CHEAPEST * math.dist(starts[node][-1], goal), cost, node)
            for node, cost in best.items()
        ]
        heapq.heapify(heap)
        final, final_cost = None, math.inf
        while heap:
            estimate, cost, node = heapq.heappop(heap)
            if estimate >= final_cost or cost > limit * _TRACK_COST:
                break
            if cost > best[node]:
                continue
            if node in ends and cost + length(ends[node]) * last_cost < final_cost:
                final, final_cost = node, cost + length(ends[node]) * last_cost
            for k in range(int(self._start[node]), int(self._start[node + 1])):
                edge, other = int(self._edge[k]), int(self._next[k])
                new = cost + float(self._length[edge] * self._cost[edge])
                if new < best.get(other, math.inf):
                    best[other], came[other] = new, (node, edge)
                    forward = int(self._ends[edge, 1]) == other
                    x, y = self.points[
                        self.offsets[edge + 1] - 1 if forward else self.offsets[edge]
                    ].tolist()
                    left = _CHEAPEST * math.hypot(x - goal[0], y - goal[1])
                    heapq.heappush(heap, (new + left, new, other))
        if final is None:
            return []
        chain = []
        node = final
        while node in came:
            before, edge = came[node]
            line = self._line(edge)
            chain.append(line if int(self._ends[edge, 1]) == node else line[::-1])
            node = before
        way = list(starts[node])
        for line in reversed(chain):
            way += line
        return way + ends[final]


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
