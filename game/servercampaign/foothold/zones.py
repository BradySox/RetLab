"""The trigger zones one Foothold zone needs, placed for a RetLab base.

Sizes follow Leka's own airbase zones (measured on his PG mission, 2026-11-29): the
zone 3,000 m (a FARP about 1,000 m), spawn spots `Name-N` of 152 m within the zone,
SAM spots `Name-sam-N`, helicopter spots `Name-land-N` and the warehouse `Name-wh`.
Every spot clears the runway bands and stands (§1) and the campaign's own units.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Iterator

from game.servercampaign.foothold.model import FootholdZone
from game.theater.airfieldclearance import clear_of_field
from game.theater.controlpoint import Airfield

AIRFIELD_RADIUS_M = 3000.0
FARP_RADIUS_M = 1000.0
SPAWN_SPOTS = 12
SPAWN_RADIUS_M = 152.0
SAM_SPOTS = 3
SAM_RADIUS_M = 15.0
LAND_SPOTS = 2
LAND_RADIUS_M = 50.0
WAREHOUSE_RADIUS_M = 15.0
UNIT_CLEARANCE_M = 120.0


@dataclass(frozen=True)
class Spot:
    name: str
    x: float
    y: float
    radius: float


def _rings(
    x: float, y: float, radii: tuple[float, ...]
) -> Iterator[tuple[float, float]]:
    for radius in radii:
        for step in range(16):
            bearing = math.radians(step * 22.5 + radius % 22.5)
            yield x + radius * math.cos(bearing), y + radius * math.sin(bearing)


class SpotPlanner:
    def __init__(
        self,
        is_on_land: Callable[[float, float], bool],
        occupied: list[tuple[float, float]],
    ) -> None:
        self.is_on_land = is_on_land
        self.taken = list(occupied)

    def _clear(self, zone: FootholdZone, x: float, y: float, spacing: float) -> bool:
        cp = zone.cp
        if isinstance(cp, Airfield) and not clear_of_field(cp.airport, x, y):
            return False
        if any(math.hypot(x - tx, y - ty) < spacing for tx, ty in self.taken):
            return False
        return self.is_on_land(x, y)

    def _pick(
        self, zone: FootholdZone, radii: tuple[float, ...], count: int, spacing: float
    ) -> list[tuple[float, float]]:
        found: list[tuple[float, float]] = []
        for x, y in _rings(zone.cp.position.x, zone.cp.position.y, radii):
            if len(found) == count:
                break
            if self._clear(zone, x, y, spacing):
                found.append((x, y))
                self.taken.append((x, y))
        return found

    def spots(self, zone: FootholdZone) -> list[Spot]:
        airfield = isinstance(zone.cp, Airfield)
        scale = 1.0 if airfield else FARP_RADIUS_M / AIRFIELD_RADIUS_M
        cx, cy = zone.cp.position.x, zone.cp.position.y
        out = [
            Spot(
                zone.name,
                cx,
                cy,
                AIRFIELD_RADIUS_M if airfield else FARP_RADIUS_M,
            )
        ]
        spawn = self._pick(
            zone,
            tuple(r * scale for r in (700.0, 1200.0, 1700.0, 2200.0, 2700.0)),
            SPAWN_SPOTS,
            UNIT_CLEARANCE_M * 2,
        )
        out += [
            Spot(f"{zone.name}-{i}", x, y, SPAWN_RADIUS_M)
            for i, (x, y) in enumerate(spawn, 1)
        ]
        sams = self._pick(
            zone, tuple(r * scale for r in (1800.0, 2400.0, 2900.0)), SAM_SPOTS, 400.0
        )
        out += [
            Spot(f"{zone.name}-sam-{i}", x, y, SAM_RADIUS_M)
            for i, (x, y) in enumerate(sams)
        ]
        land = self._pick(
            zone,
            tuple(r * scale for r in (400.0, 650.0, 900.0)),
            LAND_SPOTS,
            UNIT_CLEARANCE_M,
        )
        out += [
            Spot(f"{zone.name}-land-{i}", x, y, LAND_RADIUS_M)
            for i, (x, y) in enumerate(land)
        ]
        wh = self._pick(
            zone, tuple(r * scale for r in (500.0, 800.0, 1100.0)), 1, UNIT_CLEARANCE_M
        )
        out += [Spot(f"{zone.name}-wh", x, y, WAREHOUSE_RADIUS_M) for x, y in wh]
        return out
