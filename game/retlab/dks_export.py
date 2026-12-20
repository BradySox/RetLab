"""A copy of the generated mission for Digital Kneeboard Simulator (RetLab, §139).

DKS imports a ``.miz`` as a kneeboard, a package or a campaign turn. The hosted
mission is the wrong file to give it: it holds every enemy site, and its leg speeds
disagree with its leg times. This writes a second file and never touches the first.

Constraints (see the features doc §139):

* The copy is for importing only. Its scripts, triggers and kneeboard pages are gone,
  because RetLab's script data lists every enemy site too.
* An enemy site is kept only when the game says blue knows it. A site the game cannot
  match is dropped, so a mismatch hides something instead of leaking it.
* DKS fixes both the time and the speed of every waypoint whatever the lock flags say,
  so the speeds are rewritten to agree with the times.
"""

from __future__ import annotations

import math
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, Optional, TYPE_CHECKING

import dcs.lua

from game.persistency import mission_archive_dir
from game.retlab.mission_archive import archived_missions_for_turn
from game.theater.fogofwar import fog_intact
from game.theater.player import Player

if TYPE_CHECKING:
    from game import Game

#: "0040 | PETRAL (SAM)": how TheaterGroup and TheaterUnit name a site's groups.
_SITE_NAME = re.compile(r"^\d{4,} \| ")

#: NeutralBorderGenerator's hidden templates (§98).
_NEUTRAL_BORDER_PREFIX = "NeutralBorder|"

#: The parts of a .miz DKS needs. Everything else is scripts, sounds and images.
_KEPT_FILES = ("theatre", "options", "warehouses", "l10n/DEFAULT/dictionary")

_AIR = ("plane", "helicopter")
_SURFACE = ("vehicle", "ship", "static")
_DEPOT = " Depot"


class NotThisCampaignError(ValueError):
    """The mission's sites are not this campaign's."""


@dataclass
class DksExportReport:
    sites_kept: int = 0
    sites_removed: int = 0
    border_groups_removed: int = 0
    enemy_flights_removed: int = 0
    player_flights: int = 0


def latest_mission(game: Game) -> Optional[Path]:
    """The newest archived mission for the turn being played, if there is one."""
    missions = archived_missions_for_turn(game, mission_archive_dir())
    return missions[-1] if missions else None


def suggested_name(mission: Path) -> str:
    return f"DKS - {mission.name}"


def export_for_dks(game: Game, source: Path, target: Path) -> DksExportReport:
    """Write the cleaned copy of ``source`` to ``target``."""
    if source.resolve() == target.resolve():
        raise ValueError("The DKS copy cannot replace the mission itself")
    with zipfile.ZipFile(source) as miz:
        present = set(miz.namelist())
        kept = {name: miz.read(name) for name in _KEPT_FILES if name in present}
    mission, report = cleaned_mission(game, source)

    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as out:
        for name, content in kept.items():
            out.writestr(name, content)
        out.writestr(
            "l10n/DEFAULT/mapResource", dcs.lua.dumps({}, "mapResource", 1).encode()
        )
        out.writestr("mission", dcs.lua.dumps(mission, "mission", 1).encode("utf-8"))
    return report


def cleaned_mission(
    game: Game, source: Path, rewrite_flights: bool = True
) -> tuple[dict[str, Any], DksExportReport]:
    """The mission table with everything blue should not see taken out."""
    all_names, known_names = _site_names(game)
    with zipfile.ZipFile(source) as miz:
        mission = dcs.lua.loads(miz.read("mission").decode("utf-8"))["mission"]
    report = clean_mission(mission, all_names, known_names, rewrite_flights)
    return mission, report


def _site_names(game: Game) -> tuple[set[str], set[str]]:
    """Every group and unit name at a site, and those at sites blue knows."""
    everything: set[str] = set()
    known: set[str] = set()
    # The overview toggle must not decide what goes into a shared file.
    with fog_intact():
        for tgo in game.theater.ground_objects:
            names = {group.group_name for group in tgo.groups}
            names |= {unit.unit_name for unit in tgo.units}
            # A motor pool's garages, named by MotorpoolGenerator.
            names.add(f"{tgo.name}{_DEPOT}")
            everything |= names
            if tgo.known_for(Player.BLUE):
                known |= names
    return everything, known


def clean_mission(
    mission: dict[str, Any],
    all_names: set[str],
    known_names: set[str],
    rewrite_flights: bool = True,
) -> DksExportReport:
    """Clean the parsed mission table in place."""
    _check_campaign(mission, all_names)
    report = DksExportReport()
    for side in ("red", "neutrals"):
        for country in _countries(mission, side):
            for category in _SURFACE:
                _filter_groups(
                    country,
                    category,
                    lambda group: _keep_surface_group(group, known_names, report),
                )
            for category in _AIR:
                _filter_groups(
                    country,
                    category,
                    lambda group: _keep_air_group(group, side, report),
                )
    if rewrite_flights:
        _clean_player_flights(mission, report)
    _drop_triggers(mission)
    return report


def _countries(mission: dict[str, Any], side: str) -> Iterator[dict[str, Any]]:
    coalition = mission["coalition"].get(side) or {}
    yield from (coalition.get("country") or {}).values()


def _groups(country: dict[str, Any], category: str) -> list[dict[str, Any]]:
    return list(((country.get(category) or {}).get("group") or {}).values())


def _filter_groups(country: dict[str, Any], category: str, keep: Any) -> None:
    groups = _groups(country, category)
    if not groups:
        return
    kept = [group for group in groups if keep(group)]
    if kept:
        country[category]["group"] = {i: g for i, g in enumerate(kept, start=1)}
    else:
        del country[category]


def _check_campaign(mission: dict[str, Any], all_names: set[str]) -> None:
    sites = [
        group["name"]
        for side in ("blue", "red")
        for country in _countries(mission, side)
        for category in _SURFACE
        for group in _groups(country, category)
        if _SITE_NAME.match(group["name"])
    ]
    matched = sum(name in all_names for name in sites)
    if matched * 2 < len(sites):
        raise NotThisCampaignError("The mission's sites are not this campaign's")


def _keep_surface_group(
    group: dict[str, Any], known_names: set[str], report: DksExportReport
) -> bool:
    name = group["name"]
    if name.startswith(_NEUTRAL_BORDER_PREFIX):
        report.border_groups_removed += 1
        return False
    if not _SITE_NAME.match(name) and not name.endswith(_DEPOT):
        return True
    if name in known_names:
        report.sites_kept += 1
        return True
    report.sites_removed += 1
    return False


def _keep_air_group(group: dict[str, Any], side: str, report: DksExportReport) -> bool:
    if side == "red":
        report.enemy_flights_removed += 1
        return False
    if group["name"].startswith(_NEUTRAL_BORDER_PREFIX):
        report.border_groups_removed += 1
        return False
    return True


def _clean_player_flights(mission: dict[str, Any], report: DksExportReport) -> None:
    used = {
        unit["name"]
        for country in _countries(mission, "blue")
        for category in _AIR
        for group in _groups(country, category)
        for unit in group["units"].values()
    }
    for country in _countries(mission, "blue"):
        for category in _AIR:
            for group in _groups(country, category):
                players = [
                    unit
                    for unit in group["units"].values()
                    if unit.get("skill") in ("Client", "Player")
                ]
                if not players:
                    continue
                report.player_flights += 1
                _match_speeds_to_times(group["route"]["points"])
                for unit in players:
                    name = spoken_callsign(unit.get("callsign"))
                    if name is not None and name not in used:
                        used.add(name)
                        unit["name"] = name


def spoken_callsign(callsign: Any) -> Optional[str]:
    """Turn DCS's {1: 3, 2: 8, 3: 1, "name": "Uzi81"} into "Uzi 8-1".

    None for the plain numbers eastern jets use.
    """
    if not isinstance(callsign, dict):
        return None
    name = str(callsign.get("name", ""))
    flight, ship = callsign.get(2), callsign.get(3)
    stem = name.removesuffix(f"{flight}{ship}").strip()
    if not stem or stem == name:
        return None
    return f"{stem} {flight}-{ship}"


def _match_speeds_to_times(points: dict[int, dict[str, Any]]) -> None:
    """Set each leg's speed to the one its two times ask for.

    The first leg keeps its speed: it starts at engine start, not at takeoff. An
    escort's SPLIT can be timed after its landing; the later points then move back,
    at their own speed, so the route never runs backward.
    """
    route = [points[index] for index in sorted(points)]
    for start, end in zip(route[1:], route[2:]):
        seconds = end["ETA"] - start["ETA"]
        meters = math.hypot(end["x"] - start["x"], end["y"] - start["y"])
        if meters <= 0:
            continue
        if seconds > 0:
            end["speed"] = meters / seconds
        elif end["speed"] > 0:
            end["ETA"] = start["ETA"] + meters / end["speed"]


def _drop_triggers(mission: dict[str, Any]) -> None:
    """Drop what points at files the copy lacks, and the zones that name sites."""
    for picture in ("pictureFileNameB", "pictureFileNameN", "pictureFileNameR"):
        mission[picture] = {}
    mission.setdefault("triggers", {})["zones"] = {}
    mission["trigrules"] = {}
    mission["trig"] = {
        key: {}
        for key in (
            "actions",
            "conditions",
            "customStartup",
            "events",
            "flag",
            "func",
            "funcStartup",
        )
    }
