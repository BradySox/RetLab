"""Builds a Foothold mission from Leka's mission for the map and a RetLab campaign."""

from __future__ import annotations

import copy
import io
import logging
import re
import tempfile
import zipfile
from datetime import datetime
from dataclasses import dataclass
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

from dcs import Point

from game.servercampaign.foothold.miz import MizArchive
from game.servercampaign.foothold.model import (
    foothold_links,
    foothold_zones,
    income_for,
)
from game.servercampaign.foothold.options import (
    FootholdOptions,
    apply_start,
)
from game.servercampaign.foothold.setup import rewrite_setup
from game.servercampaign.foothold.transplant import (
    Transplant,
    iter_groups,
    remove_groups,
    remove_zones,
    route_through,
    zone_family,
)
from game.servercampaign.foothold.zones import SpotPlanner
from game.servercampaign.generator import ServerCampaignGenerator
from game.theater.controlpoint import Airfield

if TYPE_CHECKING:
    from game.dcs.aircrafttype import AircraftType
    from game.game import Game

_ZONE_DEF = re.compile(r"ZoneCommander:new\(\{[^\n]*?zone\s*=\s*'([^']+)'")


class NotAFootholdMission(ValueError):
    pass


@dataclass
class FootholdExportReport:
    zones: int
    fixed_groups: int
    removed_groups: int
    removed_zones: int
    theater: str
    era: str = "Modern"


def find_setup(miz: MizArchive) -> str:
    """The l10n resource that defines the map's Foothold zones."""
    for name, data in miz.entries.items():
        if name.startswith("l10n/") and name.endswith(".lua"):
            text = data.decode("utf-8", "replace")
            if "ZoneCommander:new(" in text and "BattleCommander:new(" in text:
                return name
    raise NotAFootholdMission("no Foothold setup file in that mission")


@dataclass(frozen=True)
class FootholdSource:
    """One of his missions: a .miz on disk, or a .miz inside one of his release zips."""

    path: Path
    member: str | None = None

    @property
    def label(self) -> str:
        return Path(self.member).name if self.member else self.path.name

    def read(self) -> bytes:
        if self.member is None:
            return self.path.read_bytes()
        with zipfile.ZipFile(self.path) as archive:
            return archive.read(self.member)

    def opened(self) -> IO[bytes]:
        """A file object for the .miz; a mission on disk is never read whole to check it."""
        if self.member is None:
            return self.path.open("rb")
        return io.BytesIO(self.read())


def leka_theatre(data: IO[bytes]) -> str | None:
    """The map of one of his missions, or None: his engine, a setup file, not ours."""
    try:
        with zipfile.ZipFile(data) as miz:
            names = miz.namelist()
            if "theatre" not in names:
                return None
            if not any(n.endswith(".lua") and "zoneCommander" in n for n in names):
                return None
            for name in names:
                if name.startswith("l10n/") and name.endswith(".lua"):
                    text = miz.read(name).decode("utf-8", "replace")
                    if "ZoneCommander:new(" in text and "BattleCommander:new(" in text:
                        if "RETLAB_MISSING_ZONE" in text:
                            return None
                        return miz.read("theatre").decode().strip()
    except (OSError, zipfile.BadZipFile, KeyError, UnicodeDecodeError):
        return None
    return None


def _candidates(folder: Path, deep: bool) -> list[FootholdSource]:
    out: list[FootholdSource] = []
    if not folder.is_dir():
        return out
    paths = folder.rglob("*") if deep else [*folder.glob("*"), *folder.glob("*/*")]
    for path in paths:
        suffix = path.suffix.lower()
        if suffix == ".miz":
            out.append(FootholdSource(path))
        elif suffix == ".zip" and "foothold" in path.name.lower():
            # His release ships each map's mission inside a zip (Brady's Downloads).
            try:
                with zipfile.ZipFile(path) as archive:
                    out += [
                        FootholdSource(path, n)
                        for n in archive.namelist()
                        if n.lower().endswith(".miz")
                    ]
            except (OSError, zipfile.BadZipFile):
                continue
    return out


def find_leka_missions(
    folders: list[tuple[Path, bool]],
) -> list[tuple[str, FootholdSource]]:
    """(map, mission) for each of his missions in the folders, newest first.

    Each folder is (path, search every subfolder); Downloads is searched two levels deep.
    """
    found = []
    for folder, deep in folders:
        for source in _candidates(folder, deep):
            try:
                with source.opened() as data:
                    theatre = leka_theatre(data)
            except (OSError, zipfile.BadZipFile, KeyError):
                continue
            if theatre:
                found.append((theatre, source))
    return sorted(found, key=lambda t: t[1].path.stat().st_mtime, reverse=True)


def leka_zone_names(setup: str) -> set[str]:
    return set(_ZONE_DEF.findall(setup))


def generic_names(miz: MizArchive, setup_path: str) -> str:
    """Every script but the setup, as one text to search for names."""
    return "\n".join(
        data.decode("utf-8", "replace")
        for name, data in miz.entries.items()
        if name.endswith(".lua") and name != setup_path
    )


def _is_named_in(name: str, text: str) -> bool:
    return f"'{name}'" in text or f'"{name}"' in text


def _is_player_group(group: dict[Any, Any]) -> bool:
    return any(
        u.get("skill") in ("Client", "Player")
        for u in (group.get("units") or {}).values()
    )


def save_base(campaign_name: str | None, now: datetime | None = None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (campaign_name or "campaign").lower()).strip("_")
    return f"retlab_{slug}_{(now or datetime.now()):%Y%m%d_%H%M}"


_ERA_LINE = re.compile(r"""^(\s*Era\s*=\s*)(["'])\w+\2""", re.M)


_FUNDS_BLOCK = re.compile(r"^StartupFunds\s*=\s*\{[^}]*\}", re.M)


def _scalar(name: str) -> re.Pattern[str]:
    return re.compile(rf"^({name}\s*=\s*)\d+", re.M)


def set_config(miz: MizArchive, options: FootholdOptions) -> None:
    """Credits and garrison caps in his config, as his config tool would write them.

    A host's own Foothold Config.lua in Missions/Saves still overrides these.
    """
    funds = (
        f"StartupFunds = {{ [1] = {int(options.credits_red)}, "
        f"[2] = {int(options.credits_blue)} }} -- Red, Blue (RetLab export)"
    )
    for name in list(miz.entries):
        if not (name.startswith("l10n/") and name.endswith("Foothold Config.lua")):
            continue
        text = _FUNDS_BLOCK.sub(lambda _: funds, miz.text(name))
        for key, value in (
            ("MaxRedGroundGroupsPerZone", options.max_red_groups),
            ("MaxBlueGroundGroupsPerZone", options.max_blue_groups),
        ):
            text = _scalar(key).sub(lambda m: f"{m.group(1)}{int(value)}", text)
        miz.set_text(name, text)


def set_era_and_date(miz: MizArchive, era: str, start: datetime) -> None:
    """The campaign's era and start in his config and mission (Brady, 2026-11-30).

    A host's own Foothold Config.lua in Missions/Saves still overrides the era.
    """
    for name in list(miz.entries):
        if name.startswith("l10n/") and name.endswith("Foothold Config.lua"):
            text = miz.text(name)
            miz.set_text(name, _ERA_LINE.sub(lambda m: f'{m.group(1)}"{era}"', text))
    miz.mission["date"] = {"Day": start.day, "Month": start.month, "Year": start.year}
    miz.mission["start_time"] = start.hour * 3600 + start.minute * 60 + start.second


def _dynamic_links(airport: dict[Any, Any]) -> int:
    return sum(
        1
        for kind in (airport.get("aircrafts") or {}).values()
        for entry in kind.values()
        if "linkDynTempl" in entry
    )


def set_airport_sides(miz: MizArchive, sides: dict[int, str]) -> int:
    """Each airfield's side in the editor: ours by owner, every other one neutral.

    His missions start dozens of fields red or blue that his zones never name; with
    his zones gone they stayed red on the map (Brady's Germany export).
    Each of our airfields takes the warehouse of his best-stocked dynamic-spawn field:
    his slots link to his fields only, so a base he left out had none (2026-12-01).
    Returns how many fields changed side.
    """
    airports = miz.warehouses.get("airports") or {}
    donors = [a for a in airports.values() if a.get("dynamicSpawn")]
    donor = max(donors, key=_dynamic_links, default=None)
    changed = 0
    for key, airport in airports.items():
        side = sides.get(int(key), "neutral").upper()
        if int(key) in sides and donor is not None and airport is not donor:
            airport.clear()
            airport.update(copy.deepcopy(donor))
        if airport.get("coalition") != side:
            changed += 1
        airport["coalition"] = side
    return changed


def set_red_awacs(miz: MizArchive, aircraft: list[AircraftType]) -> int:
    """Red's AEW&C from the red faction; his templates are E-3As on most maps."""
    choice = sorted(aircraft, key=lambda a: a.display_name)
    type_id = choice[0].dcs_unit_type.id if choice else "A-50"
    fuel = choice[0].dcs_unit_type.fuel_max if choice else 70000
    changed = 0
    for side, _, category, group in iter_groups(miz.mission):
        if side != "red" or category != "plane" or "AWACS" not in group["name"]:
            continue
        for unit in (group.get("units") or {}).values():
            if unit.get("type") == type_id:
                continue
            unit["type"] = type_id
            unit.pop("livery_id", None)
            unit["payload"] = {
                "pylons": {},
                "fuel": fuel,
                "flare": 0,
                "chaff": 0,
                "gun": 100,
            }
            changed += 1
    return changed


def _is_heliport(group: dict[Any, Any]) -> bool:
    return any(
        u.get("category") == "Heliports" for u in (group.get("units") or {}).values()
    )


def fixed_name(side: str, label: str, category: str, zone: str, index: int) -> str:
    """A Foothold template name: its prefix sets MANTIS and the upgrade class."""
    red = side == "red"
    suffix = label[label.rfind("(") + 1 : label.rfind(")")] if "(" in label else ""
    if category in ("aa",):
        if "AAA" in suffix:
            kind = "SAM AAA"
        elif "SHORAD" in suffix or suffix == "PD":
            kind = "SAM SHORAD"
        else:
            kind = "SAM"
    elif category == "ewr":
        kind = "EWR"
    elif category == "armor":
        kind = "Armour" if red else "Armor"
    elif category == "missile":
        kind = "Arty"
    else:
        kind = "Ground"
    return f"{'Red' if red else 'Blue'} {kind} Fixed {zone} {index}"


def export_foothold(
    game: Game,
    leka_mission: Path | FootholdSource,
    output: Path,
    director_log: bool = False,
    options: FootholdOptions | None = None,
) -> FootholdExportReport:
    if options is None:
        options = FootholdOptions.defaults(game.conditions.start_time)
    if isinstance(leka_mission, Path):
        leka_mission = FootholdSource(leka_mission)
    leka = MizArchive.from_bytes(leka_mission.read())
    setup_path = find_setup(leka)
    theater = leka.text("theatre").strip()
    if theater != game.theater.terrain.name:
        raise NotAFootholdMission(
            f"that Foothold mission is for {theater}; this campaign is on "
            f"{game.theater.terrain.name}"
        )

    with tempfile.TemporaryDirectory() as tmp:
        ours_path = Path(tmp) / "laydown.miz"
        generator = ServerCampaignGenerator(game)
        generator.generate_miz(ours_path)
        ours = MizArchive.load(ours_path)
    laydown = generator.laydown

    setup = leka.text(setup_path)
    others = generic_names(leka, setup_path)

    def drop(side: str, category: str, group: dict[Any, Any]) -> bool:
        if _is_player_group(group) or group.get("lateActivation"):
            return False
        # His FARP pads are named in his CTLD lists, but with their zones gone they
        # stand alone on the map as red FARPs (first PG test).
        if category == "static" and _is_heliport(group):
            return True
        return not _is_named_in(group["name"], others)

    removed = remove_groups(leka.mission, drop)
    removed_zones = remove_zones(leka.mission, zone_family(leka_zone_names(setup)))

    zones = foothold_zones(game)
    apply_start(zones, options)
    by_base = {z.name: z for z in zones}
    group_base: dict[str, tuple[str, str]] = {}
    for base in laydown["bases"]:
        for g in base["groups"]:
            group_base[g["name"]] = (base["name"], g["category"])

    graft = Transplant(leka.mission)
    occupied: list[tuple[float, float]] = []
    counters: dict[str, int] = {}
    for side, _, category, group in iter_groups(ours.mission):
        entry = group_base.get(group["name"])
        if entry is None or entry[0] not in by_base or side == "neutrals":
            continue
        zone = by_base[entry[0]]
        if not zone.keeps_units:
            # A base that starts on another side gets Leka's standard set instead.
            continue
        for unit in (group.get("units") or {}).values():
            occupied.append((float(unit["x"]), float(unit["y"])))
        if category == "static":
            graft.add_group(side, category, group, group["name"])
            zone.statics.append(str(next(iter(group["units"].values()))["name"]))
            continue
        counters[zone.name] = counters.get(zone.name, 0) + 1
        name = fixed_name(side, group["name"], entry[1], zone.name, counters[zone.name])
        added = graft.add_group(side, category, group, name)
        added["lateActivation"] = True
        zone.fixed.append(name)
    for zone in zones:
        cats = [
            g["category"]
            for b in laydown["bases"]
            if b["name"] == zone.name
            for g in b["groups"]
        ]
        zone.income = income_for(cats)

    planner = SpotPlanner(
        lambda x, y: game.theater.is_on_land(Point(x, y, game.theater.terrain)),
        occupied,
    )
    for zone in zones:
        for spot in planner.spots(zone):
            graft.add_zone(spot.name, spot.x, spot.y, spot.radius)

    stops = [(z.name, z.cp.position.x, z.cp.position.y) for z in zones]
    for _, _, _, group in iter_groups(leka.mission):
        if _is_player_group(group):
            route_through(group, stops)

    links = foothold_links(game, zones)
    leka.set_text(
        setup_path,
        rewrite_setup(setup, zones, links, save_base(game.campaign_name), director_log),
    )
    set_airport_sides(
        leka,
        {
            z.cp.dcs_airport.id: z.side
            for z in zones
            if isinstance(z.cp, Airfield) and z.cp.dcs_airport is not None
        },
    )
    set_red_awacs(leka, list(game.red.faction.awacs))
    era = options.era
    set_era_and_date(leka, era, game.conditions.start_time)
    set_config(leka, options)
    leka.save(output)
    report = FootholdExportReport(
        zones=len(zones),
        fixed_groups=sum(len(z.fixed) for z in zones),
        removed_groups=len(removed),
        removed_zones=len(removed_zones),
        theater=theater,
        era=era,
    )
    logging.info("Foothold export: %s", report)
    return report
