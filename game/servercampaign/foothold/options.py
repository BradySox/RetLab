"""The choices on the Foothold export window, remembered per campaign."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from pathlib import Path

from game.servercampaign.foothold.model import FootholdZone

#: Leka's defaults (Foothold Config.lua, 6.5.6).
LEKA_CREDITS = 1000
LEKA_MAX_RED_GROUPS = 12
LEKA_MAX_BLUE_GROUPS = 4

FOOTHOLD_START = "foothold"
NEUTRAL_MIDDLE = "neutral"
AS_DRAWN = "as_drawn"
STARTS = {
    FOOTHOLD_START: "Foothold style: blue holds one base, every other base is red",
    NEUTRAL_MIDDLE: "Neutral middle: blue holds one base, its other bases start empty",
    AS_DRAWN: "As drawn: the campaign's own laydown",
}
ERAS = {"Vietnam": "Vietnam", "Coldwar": "Cold War", "Modern": "Modern"}


def era_for(year: int) -> str:
    """Leka's three eras: Vietnam, Cold War (his Gulf War era too) and Modern."""
    if year < 1975:
        return "Vietnam"
    if year < 2000:
        return "Coldwar"
    return "Modern"


@dataclass
class FootholdOptions:
    start: str = FOOTHOLD_START
    blue_base: str | None = None
    era: str = "Modern"
    credits_blue: int = LEKA_CREDITS
    credits_red: int = LEKA_CREDITS
    max_red_groups: int = LEKA_MAX_RED_GROUPS
    max_blue_groups: int = LEKA_MAX_BLUE_GROUPS

    @classmethod
    def defaults(cls, start_time: datetime) -> FootholdOptions:
        return cls(era=era_for(start_time.year))


def blue_airfields(zones: list[FootholdZone]) -> list[FootholdZone]:
    """Blue's airfields in the campaign, rearmost first (the default start)."""
    blue = [z for z in zones if z.owner == "blue" and z.airbase_name]
    others = [z for z in zones if z.owner != "blue"]

    def depth(z: FootholdZone) -> float:
        return min(
            (z.cp.position.distance_to_point(o.cp.position) for o in others),
            default=0.0,
        )

    return sorted(blue, key=depth, reverse=True)


def apply_start(zones: list[FootholdZone], options: FootholdOptions) -> None:
    """Sets each zone's starting side and blue's hub from the chosen start."""
    choices = blue_airfields(zones)
    if not choices:
        return
    names = [z.name for z in choices]
    hub = (
        choices[names.index(options.blue_base)]
        if options.blue_base in names
        else choices[0]
    )
    for z in zones:
        z.start, z.hub = None, z is hub
        if z is hub or options.start == AS_DRAWN:
            continue
        if options.start == FOOTHOLD_START:
            z.start = "red"
        elif z.owner != "red":
            z.start = "neutral"


def _store(folder: Path) -> Path:
    return folder / "export options.json"


def load_options(folder: Path, campaign: str, start_time: datetime) -> FootholdOptions:
    options = FootholdOptions.defaults(start_time)
    try:
        saved = json.loads(_store(folder).read_text(encoding="utf-8")).get(campaign)
    except (OSError, ValueError):
        return options
    if isinstance(saved, dict):
        known = {f.name for f in fields(FootholdOptions)}
        for key, value in saved.items():
            if key in known:
                setattr(options, key, value)
    if options.start not in STARTS:
        options.start = FOOTHOLD_START
    if options.era not in ERAS:
        options.era = era_for(start_time.year)
    return options


def save_options(folder: Path, campaign: str, options: FootholdOptions) -> None:
    path = _store(folder)
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        stored = {}
    stored[campaign] = asdict(options)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(stored, indent=2), encoding="utf-8")
    except OSError:
        logging.exception("Could not save the Foothold export options")
