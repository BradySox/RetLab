"""Moving a map out of a Foothold mission table and ours into it.

Works on the plain mission table (`MizArchive.mission`). Leka's late-activated
templates stay: they spawn only when his scripts name them, and his config names
the generic ones every map needs. What goes is what stands on his map at start
(statics, live groups) and the trigger zones of his zones.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterator

GROUP_CATEGORIES = ("plane", "helicopter", "vehicle", "ship", "static")
SIDES = ("blue", "red", "neutrals")

Group = dict[str, Any]


def _ordered(table: dict[Any, Any]) -> list[Any]:
    return [table[k] for k in sorted(table)] if table else []


def _renumber(items: list[Any]) -> dict[int, Any]:
    return {i: item for i, item in enumerate(items, start=1)}


def iter_groups(
    mission: dict[Any, Any],
) -> Iterator[tuple[str, dict[Any, Any], str, Group]]:
    for side in SIDES:
        for country in _ordered(mission["coalition"][side].get("country") or {}):
            for category in GROUP_CATEGORIES:
                block = country.get(category)
                if not block:
                    continue
                for group in _ordered(block.get("group") or {}):
                    yield side, country, category, group


def remove_groups(
    mission: dict[Any, Any], drop: Callable[[str, str, Group], bool]
) -> list[str]:
    removed = []
    for side in SIDES:
        for country in _ordered(mission["coalition"][side].get("country") or {}):
            for category in GROUP_CATEGORIES:
                block = country.get(category)
                if not block:
                    continue
                kept = []
                for group in _ordered(block.get("group") or {}):
                    if drop(side, category, group):
                        removed.append(group["name"])
                    else:
                        kept.append(group)
                block["group"] = _renumber(kept)
    return removed


def remove_zones(mission: dict[Any, Any], drop: Callable[[str], bool]) -> list[str]:
    zones = _ordered(mission["triggers"].get("zones") or {})
    kept = [z for z in zones if not drop(z["name"])]
    mission["triggers"]["zones"] = _renumber(kept)
    return [z["name"] for z in zones if drop(z["name"])]


def max_ids(mission: dict[Any, Any]) -> tuple[int, int, int]:
    group_id = unit_id = 0
    for _, _, _, group in iter_groups(mission):
        group_id = max(group_id, int(group.get("groupId") or 0))
        for unit in _ordered(group.get("units") or {}):
            unit_id = max(unit_id, int(unit.get("unitId") or 0))
    zone_id = max(
        (
            int(z.get("zoneId") or 0)
            for z in _ordered(mission["triggers"].get("zones") or {})
        ),
        default=0,
    )
    return group_id, unit_id, zone_id


class Transplant:
    """Adds groups and zones to a mission table with ids that never collide."""

    def __init__(self, mission: dict[Any, Any]) -> None:
        self.mission = mission
        self.group_id, self.unit_id, self.zone_id = max_ids(mission)

    def country(self, side: str) -> dict[Any, Any]:
        """The side's first country: Leka puts his templates under CJTF Blue/Red."""
        countries = _ordered(self.mission["coalition"][side].get("country") or {})
        if not countries:
            raise ValueError(f"the mission has no {side} country")
        return countries[0]

    def add_group(self, side: str, category: str, group: Group, name: str) -> Group:
        self.group_id += 1
        group = dict(group)
        group["name"] = name
        group["groupId"] = self.group_id
        units = []
        for i, unit in enumerate(_ordered(group.get("units") or {}), start=1):
            self.unit_id += 1
            unit = dict(unit)
            unit["unitId"] = self.unit_id
            if category != "static":
                unit["name"] = f"{name}-{i}"
            units.append(unit)
        group["units"] = _renumber(units)
        country = self.country(side)
        block = country.setdefault(category, {"group": {}})
        groups = _ordered(block.get("group") or {})
        groups.append(group)
        block["group"] = _renumber(groups)
        return group

    def add_zone(self, name: str, x: float, y: float, radius: float) -> None:
        self.zone_id += 1
        zones = _ordered(self.mission["triggers"].get("zones") or {})
        zones.append(
            {
                "zoneId": self.zone_id,
                "name": name,
                "x": x,
                "y": y,
                "radius": radius,
                "hidden": True,
                "heading": 0,
                "type": 0,
                "color": {1: 1, 2: 1, 3: 1, 4: 0.15},
                "properties": {},
            }
        )
        self.mission["triggers"]["zones"] = _renumber(zones)


def zone_family(zone_names: set[str]) -> Callable[[str], bool]:
    """True for a trigger zone that belongs to one of these Foothold zones.

    The zone itself, its numbered and named sub-zones (`Name-1`, `Name-sam-2`,
    `Name-land-0`, `Name-wh`) and every helicopter supply route touching it.
    """
    prefixes = tuple(f"{name}-" for name in zone_names)

    def belongs(name: str) -> bool:
        if name in zone_names or name.startswith(prefixes):
            return True
        route = re.match(r"^(.*)-Supply-(\d+|Landing)$", name)
        return bool(route and any(z in route.group(1) for z in zone_names))

    return belongs


def route_through(group: Group, stops: list[tuple[str, float, float]]) -> None:
    """Rewrites a player template's route: its start, then one waypoint per stop.

    Leka gives every dynamic-slot template a waypoint for each zone, in the order of
    his waypoint list, so waypoint N is the same zone in every jet.
    """
    points = _ordered((group.get("route") or {}).get("points") or {})
    if not points:
        return
    proto = dict(points[1] if len(points) > 1 else points[0])
    for key in ("airdromeId", "helipadId", "linkUnit", "linkOffset"):
        proto.pop(key, None)
    proto.update(
        type="Turning Point", action="Turning Point", alt=500, alt_type="RADIO"
    )
    route = [points[0]]
    for name, x, y in stops:
        point = dict(proto)
        point.update(name=name, x=x, y=y)
        route.append(point)
    group["route"]["points"] = _renumber(route)
