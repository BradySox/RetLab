"""The laydown table a server campaign mission carries for its war script."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from dcs.mission import Mission
from dcs.unitgroup import Group

from game.theater.controlpoint import (
    TRIGGER_RADIUS_CAPTURE,
    Airfield,
    ControlPoint,
    Fob,
    OffMapSpawn,
)
from game.unitmap import UnitMap

if TYPE_CHECKING:
    from game.game import Game

LAYDOWN_VERSION = 1
ZONE_PREFIX = "Zone: "
_UNSAFE = set(r'<>:"/\|?*')


def save_name(campaign_name: str | None, exported: datetime) -> str:
    """The server's save file stem: one file per export, so two exports never mix."""
    name = "".join(c for c in (campaign_name or "Campaign") if c not in _UNSAFE)
    return f"{name.strip() or 'Campaign'} {exported:%Y-%m-%d %H%M}"


def suggested_file_name(campaign_name: str | None) -> str:
    name = "".join(c for c in (campaign_name or "Campaign") if c not in _UNSAFE)
    return f"RetLab Server - {name.strip() or 'Campaign'}.miz"


def side_of(cp: ControlPoint) -> str:
    if cp.captured.is_blue:
        return "blue"
    if cp.captured.is_red:
        return "red"
    return "neutral"


def base_kind(cp: ControlPoint) -> str:
    if cp.is_carrier or cp.is_lha:
        return "carrier"
    if isinstance(cp, Airfield):
        return "airfield"
    if isinstance(cp, Fob):
        return "fob"
    return "other"


def exported_bases(game: Game) -> list[ControlPoint]:
    """Every base the war is fought over; off-map spawns are not on the map."""
    return [
        cp
        for cp in game.theater.controlpoints
        if not isinstance(cp, OffMapSpawn) and base_kind(cp) != "other"
    ]


def is_capturable(cp: ControlPoint) -> bool:
    return base_kind(cp) in ("airfield", "fob")


def zone_name(cp: ControlPoint) -> str:
    return f"{ZONE_PREFIX}{cp.name}"


def _groups_by_base(
    mission: Mission, unit_map: UnitMap
) -> dict[str, list[dict[str, Any]]]:
    """DCS group names per base, read back from the generated mission."""
    found: dict[str, list[dict[str, Any]]] = {}
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            groups: list[Group[Any, Any]] = [
                *country.vehicle_group,
                *country.ship_group,
                *country.static_group,
            ]
            for group in groups:
                for unit in group.units:
                    mapping = unit_map.theater_units(str(unit.name))
                    if mapping is None:
                        continue
                    tgo = mapping.theater_unit.ground_object
                    found.setdefault(tgo.control_point.name, []).append(
                        {
                            "name": str(group.name),
                            "category": tgo.category,
                            "static": group in country.static_group,
                            "units": [str(u.name) for u in group.units],
                        }
                    )
                    break
    return found


def build_laydown(game: Game, mission: Mission, unit_map: UnitMap) -> dict[str, Any]:
    groups = _groups_by_base(mission, unit_map)
    bases = []
    for cp in exported_bases(game):
        base: dict[str, Any] = {
            "name": cp.name,
            "kind": base_kind(cp),
            "side": side_of(cp),
            "x": round(cp.position.x),
            "y": round(cp.position.y),
            "groups": groups.get(cp.name, []),
        }
        if is_capturable(cp):
            base["zone"] = zone_name(cp)
            base["radius"] = TRIGGER_RADIUS_CAPTURE
        if isinstance(cp, Airfield):
            base["airbase"] = cp.airport.name
        bases.append(base)

    names = {cp.name for cp in exported_bases(game)}
    links: list[list[str]] = []
    seen: set[frozenset[str]] = set()
    for cp in exported_bases(game):
        for other in cp.connected_points:
            pair = frozenset((cp.name, other.name))
            if other.name in names and pair not in seen:
                seen.add(pair)
                links.append(sorted(pair))

    fronts = [
        {"blue": front.blue_cp.name, "red": front.red_cp.name}
        for front in game.theater.conflicts()
    ]

    squadrons = []
    for coalition in (game.blue, game.red):
        side = "blue" if coalition.player.is_blue else "red"
        for squadron in coalition.air_wing.iter_squadrons():
            if squadron.location.name not in names:
                continue
            squadrons.append(
                {
                    "name": squadron.name,
                    "side": side,
                    "base": squadron.location.name,
                    "type": squadron.aircraft.dcs_unit_type.id,
                    "aircraft": squadron.owned_aircraft,
                    "tasks": sorted(
                        t.value for t in squadron.auto_assignable_mission_types
                    ),
                }
            )

    return {
        "version": LAYDOWN_VERSION,
        "save_name": save_name(game.campaign_name, datetime.now()),
        "theater": game.theater.terrain.name,
        "bases": bases,
        "links": links,
        "fronts": fronts,
        "squadrons": squadrons,
    }
