"""The Foothold zones a RetLab campaign becomes."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from game.servercampaign.laydown import base_kind, exported_bases, side_of
from game.theater.controlpoint import Airfield, ControlPoint

if TYPE_CHECKING:
    from game.game import Game

#: TGO categories that make a base pay income, as Foothold's factory zones do.
INCOME_CATEGORIES = {"factory", "power", "oil", "fuel", "derrick"}
SIDE_NUMBER = {"red": 1, "blue": 2, "neutral": 0}


def lua_key(name: str, taken: set[str]) -> str:
    base = "rl_" + (re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "zone")
    key, n = base, 2
    while key in taken:
        key, n = f"{base}_{n}", n + 1
    taken.add(key)
    return key


@dataclass
class FootholdZone:
    cp: ControlPoint
    key: str
    number: int
    fixed: list[str] = field(default_factory=list)
    statics: list[str] = field(default_factory=list)
    income: float = 0.0
    #: The side it starts on when the export's start differs from the campaign.
    start: str | None = None
    #: Blue's supply hub (Leka's LogisticCenter).
    hub: bool = False

    @property
    def name(self) -> str:
        return self.cp.name

    @property
    def owner(self) -> str:
        """Its side in the campaign; its units belong to this side."""
        return side_of(self.cp)

    @property
    def side(self) -> str:
        return self.start or self.owner

    @property
    def keeps_units(self) -> bool:
        """It starts with the campaign's units; otherwise with Leka's standard set."""
        return self.side == self.owner and self.side != "neutral"

    @property
    def facility(self) -> str:
        return "airbase" if isinstance(self.cp, Airfield) else "farp"

    @property
    def airbase_name(self) -> str | None:
        return self.cp.airport.name if isinstance(self.cp, Airfield) else None


@dataclass(frozen=True)
class FootholdLink:
    a: str
    b: str
    by_sea: bool


def _link(pair: Any, by_sea: bool) -> FootholdLink:
    a, b = sorted(pair)
    return FootholdLink(a, b, by_sea)


def foothold_zones(game: Game) -> list[FootholdZone]:
    """Every land base, numbered for the waypoint list. Carriers stay Leka's."""
    taken: set[str] = set()
    zones: list[FootholdZone] = []
    for cp in exported_bases(game):
        if base_kind(cp) not in ("airfield", "fob"):
            continue
        zones.append(FootholdZone(cp, lua_key(cp.name, taken), len(zones) + 1))
    return zones


def foothold_links(game: Game, zones: list[FootholdZone]) -> list[FootholdLink]:
    names = {z.name for z in zones}
    links: dict[frozenset[str], FootholdLink] = {}
    for zone in zones:
        cp = zone.cp
        for other in cp.connected_points:
            pair = frozenset((cp.name, other.name))
            if other.name in names and pair not in links:
                links[pair] = _link(pair, False)
        for other in cp.shipping_lanes:
            pair = frozenset((cp.name, other.name))
            if other.name in names and pair not in links:
                links[pair] = _link(pair, True)
    _join_islands(zones, links)
    return sorted(links.values(), key=lambda l: (l.a, l.b))


def _join_islands(
    zones: list[FootholdZone], links: dict[frozenset[str], FootholdLink]
) -> None:
    """Links each separate group of zones to its nearest neighbour group by sea.

    Foothold fights along links only. A campaign of islands (Noisy Cricket) has few
    road links, so without these most zones would never be attacked or supplied.
    """
    pos = {z.name: (z.cp.position.x, z.cp.position.y) for z in zones}
    while True:
        groups: list[set[str]] = []
        for name in pos:
            if any(name in g for g in groups):
                continue
            group, todo = {name}, [name]
            while todo:
                here = todo.pop()
                for pair in links:
                    if here in pair:
                        (other,) = pair - {here} or {here}
                        if other not in group:
                            group.add(other)
                            todo.append(other)
            groups.append(group)
        if len(groups) <= 1:
            return
        first = groups[0]
        best = min(
            ((a, b) for a in first for g in groups[1:] for b in g),
            key=lambda ab: math.dist(pos[ab[0]], pos[ab[1]]),
        )
        links[frozenset(best)] = _link(best, True)


def income_for(categories: list[str]) -> float:
    return 0.5 if any(c in INCOME_CATEGORIES for c in categories) else 0.0


def zone_by_name(zones: list[FootholdZone]) -> dict[str, FootholdZone]:
    return {z.name: z for z in zones}


def neighbours(zone: FootholdZone, links: list[FootholdLink]) -> list[tuple[str, bool]]:
    out = []
    for link in links:
        if link.a == zone.name:
            out.append((link.b, link.by_sea))
        elif link.b == zone.name:
            out.append((link.a, link.by_sea))
    return out


def as_lua_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def describe(zone: FootholdZone) -> str:
    kind = "airfield" if zone.facility == "airbase" else "forward base"
    return f"{zone.name}: a {kind} from the RetLab campaign."
