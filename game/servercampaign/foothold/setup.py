"""Rewrites Leka's setup file for a RetLab campaign's zones.

His setup file is a map's data (zones, upgrades, links, AI groups per zone, regions)
followed by Foothold's generic logic (shop, director, missions). The map data is
replaced from the campaign; the generic logic is kept as he ships it. Scattered
lines of that logic name his own zones; they read a stand-in that absorbs every use,
so a scripted event for a zone this campaign lacks simply never fires.
"""

from __future__ import annotations

import re

from game.servercampaign.foothold.luablocks import (
    remove_all_statements,
    remove_between,
    remove_lines,
    replace_statement,
    statement_span,
)
from game.servercampaign.foothold.model import (
    SIDE_NUMBER,
    FootholdLink,
    FootholdZone,
    as_lua_string,
    describe,
    neighbours,
    zone_by_name,
)

#: Leka's generic templates for a side that captures a zone it did not start with.
CAPTURE_UPGRADES = {
    "blue": ["blueInfantry", "Blue Armor Modern", "Blue SAM NASAMS"],
    "red": [
        "Enemy ground forces",
        "Red SAM AAA",
        "Red Armour Group 2",
        "Red SAM SHORAD SA-8",
    ],
}

STUB_PRELUDE = """-- RetLab: a campaign zone list replaces this map's. Logic below that names one of
-- the map's own zones reads this stand-in, which absorbs every use.
do
	local stub
	stub = setmetatable({}, {
		__index = function() return stub end,
		__newindex = function() end,
		__call = function() return nil end,
		__concat = function(a, b) return tostring(a == stub and "" or a) .. tostring(b == stub and "" or b) end,
		__tostring = function() return "" end,
		__len = function() return 0 end,
		__lt = function() return false end,
		__le = function() return false end,
		__add = function() return 0 end,
		__sub = function() return 0 end,
		__mul = function() return 0 end,
		__div = function() return 0 end,
		__unm = function() return 0 end,
	})
	RETLAB_MISSING_ZONE = stub
	function retlabZoneByName(name)
		return bc:getZoneByName(name) or stub
	end
end
"""

MISSING_ZONE_STUB = """
setmetatable(zones, { __index = function() return RETLAB_MISSING_ZONE end })
"""


def _list(names: list[str]) -> str:
    return "{" + ", ".join(as_lua_string(n) for n in names) + "}"


def upgrades_block(zones: list[FootholdZone]) -> str:
    lines = ["upgrades = {"]
    for z in zones:
        own = [*z.fixed, *z.statics]
        red = own if z.keeps_units and z.side == "red" else CAPTURE_UPGRADES["red"]
        blue = own if z.keeps_units and z.side == "blue" else CAPTURE_UPGRADES["blue"]
        lines.append(f"\t{z.key} = {{ blue = {_list(blue)}, red = {_list(red)} }},")
    lines.append("}")
    return "\n".join(lines)


def flavor_block(zones: list[FootholdZone]) -> str:
    body = "\n".join(f"\t{z.key} = {as_lua_string(describe(z))}," for z in zones)
    return f"flavor = {{\n{body}\n}}"


def waypoint_block(zones: list[FootholdZone]) -> str:
    body = "\n".join(
        f"\t[{as_lua_string(z.name)}] = {as_lua_string(f' ({z.number})')},"
        for z in zones
    )
    return f"WaypointList = {{\n{body}\n}}"


def zones_block(zones: list[FootholdZone]) -> str:
    lines = ["zones = {"]
    for z in zones:
        spawn = (
            "isPlaneSpawn=true, isHeloSpawn=true"
            if z.airbase_name
            else "isHeloSpawn=true"
        )
        size = "big" if z.facility == "airbase" else "medium"
        income = f", income={z.income}" if z.income else ""
        lines.append(
            f"\t{z.key} = ZoneCommander:new({{facility='{z.facility}', {spawn}, "
            f"zone={as_lua_string(z.name)}, size='{size}', side={SIDE_NUMBER[z.side]}, "
            f"level=25, upgrades=upgrades.{z.key}, crates={{}}, "
            f"flavorText=flavor.{z.key}{income}}}),"
        )
    lines.append("}")
    return "\n".join(lines) + "\n" + MISSING_ZONE_STUB


def _capability(name: str, body: str) -> str:
    return f"\tDirectorCapability:new({{name={as_lua_string(name)}, {body}}}),"


def groups_block(zones: list[FootholdZone], links: list[FootholdLink]) -> str:
    """AI missions per zone toward each linked zone, in Leka's own patterns."""
    by_name = zone_by_name(zones)
    out = []
    for z in zones:
        caps = [
            _capability(
                f"rl-{z.key}-patrol-own",
                f"mission='patrol', template='CapPlaneTemplate', MissionType='CAP', "
                f"targetzone={as_lua_string(z.name)}, Altitude = CapAltitude()",
            )
        ]
        for other_name, by_sea in neighbours(z, links):
            other = by_name[other_name]
            target = as_lua_string(other.name)
            tag = f"rl-{z.key}-{other.key}"
            caps += [
                _capability(
                    f"{tag}-cap",
                    f"mission='attack', template='CapPlaneTemplate', MissionType='CAP', "
                    f"targetzone={target}, Altitude = CapAltitude()",
                ),
                _capability(
                    f"{tag}-cas",
                    f"mission='attack', template='CasPlaneTemplate', MissionType='CAS', "
                    f"targetzone={target}, Altitude = CasAltitude()",
                ),
                _capability(
                    f"{tag}-patrol",
                    f"mission='patrol', template='CapPlaneTemplate', MissionType='CAP', "
                    f"targetzone={target}, Altitude = CapAltitude()",
                ),
                _capability(
                    f"{tag}-supply",
                    f"mission='supply', template='HeloSupplyTemplate', targetzone={target}",
                ),
            ]
            if other.airbase_name:
                caps.append(
                    _capability(
                        f"{tag}-runway",
                        f"mission='attack', template='RunwayStrikePlaneTemplate', "
                        f"MissionType='RUNWAYSTRIKE', targetzone={target}, "
                        f"Altitude = RunwayStrikeAltitude()",
                    )
                )
            if not by_sea:
                caps.append(
                    _capability(
                        f"{tag}-convoy",
                        f"template='AttackConvoy', mission='attack', targetzone={target}, "
                        f"type='surface'",
                    )
                )
        out.append(f"zones.{z.key}:addGroups({{\n" + "\n".join(caps) + "\n})")
    return "\n\n".join(out) + "\n"


def airbase_names_block(zones: list[FootholdZone]) -> str:
    return "\n".join(
        f"zones.{z.key}.airbaseName = {as_lua_string(z.airbase_name)}"
        for z in zones
        if z.airbase_name
    )


def logistic_center(zones: list[FootholdZone]) -> FootholdZone | None:
    """The chosen starting base, else blue's rearmost airfield (Leka's supply hub)."""
    blue = [z for z in zones if z.side == "blue" and z.airbase_name]
    chosen = [z for z in blue if z.hub]
    if chosen:
        return chosen[0]
    others = [z for z in zones if z.side != "blue"]
    if not blue:
        return None

    def depth(z: FootholdZone) -> float:
        return min(
            (z.cp.position.distance_to_point(o.cp.position) for o in others),
            default=0.0,
        )

    return max(blue, key=depth)


def connections_block(links: list[FootholdLink]) -> str:
    lines = [
        f"bc:addConnection({as_lua_string(l.a)},{as_lua_string(l.b)})" for l in links
    ]
    lines += [
        f"bc:BlockGroundConvoy({as_lua_string(l.a)},{as_lua_string(l.b)})"
        for l in links
        if l.by_sea
    ]
    return "\n".join(lines)


def supply_zones_block(zones: list[FootholdZone]) -> str:
    body = "\n".join(f"\t{as_lua_string(z.name)}," for z in zones)
    return f"supplyZones = {{\n{body}\n}}"


_ZONE_LOOP_START = re.compile(
    r"^for\s+\w+\s*,\s*(\w+)\s+in\s+pairs\(zones\)\s+do[ \t\r]*$", re.M
)
_TOP_LEVEL_END = re.compile(r"^end[ \t\r]*$", re.M)


def add_zone_loop(text: str) -> tuple[int, int] | None:
    """The top-level loop that registers every zone, as (start, end).

    PG's is three lines; Caucasus checks PvP industry cores inside it first.
    """
    for start in _ZONE_LOOP_START.finditer(text):
        end = _TOP_LEVEL_END.search(text, start.end())
        if end is None:
            return None
        body = text[start.end() : end.start()]
        if re.search(rf"\bbc:addZone\({start.group(1)}\)", body):
            return start.start(), end.end()
    return None


def _insert_at(text: str, at: int, block: str) -> str:
    return text[:at] + block + "\n" + text[at:]


_SAVE_NAME_LINE = re.compile(r"^([ \t]*)FootholdSaveBaseName\s*=[^\r\n]*", re.M)


def set_save_base(text: str, save_base: str) -> str:
    """Every assignment of his save name becomes ours, whatever its form.

    Each map writes it differently (PG per era in an if, Germany in one and/or line);
    Germany's form was missed and its export loaded an old Germany save (2026-12-01).
    """
    text, count = _SAVE_NAME_LINE.subn(
        lambda m: f"{m.group(1)}FootholdSaveBaseName = {as_lua_string(save_base)}",
        text,
    )
    if not count:
        raise ValueError("no FootholdSaveBaseName in the setup file")
    return text


def rewrite_setup(
    text: str,
    zones: list[FootholdZone],
    links: list[FootholdLink],
    save_base: str,
    director_log: bool = False,
) -> str:
    if director_log:
        text = text.replace(
            "Director:new({ battleCommander",
            "Director:new({ config = { log = true }, battleCommander",
        )
    # His save files are named per map; each export gets its own so a save from
    # another export (or his own PG mission) never loads zones this one lacks.
    text = set_save_base(text, save_base)
    # The map's logic looks zones up by name (87 calls on PG); a missing one reads the stub.
    text = STUB_PRELUDE + text.replace("bc:getZoneByName(", "retlabZoneByName(")
    text, _ = remove_lines(text, r"bc:addHiddenConnection\(")
    text = replace_statement(text, r"upgrades\s*=\s*\{", upgrades_block(zones))
    text = replace_statement(text, r"flavor\s*=\s*\{", flavor_block(zones))
    text = replace_statement(text, r"WaypointList\s*=\s*\{", waypoint_block(zones))
    text = replace_statement(text, r"zones\s*=\s*\{", zones_block(zones))

    text, first = remove_all_statements(text, r"zones\.\w+:addGroups\(")
    if first >= 0:
        text = _insert_at(text, first, groups_block(zones, links))

    text, _ = remove_lines(text, r"zones\.\w+\.airbaseName\s*=")

    text, _ = remove_lines(text, r"AirbaseBelonging\[")
    text = remove_between(
        text, "-- National industrial cores.", "-- End national industrial cores."
    )

    text, _ = remove_lines(text, r"bc:BlockGroundConvoy\(")
    text, _ = remove_lines(text, r"bc:addConnection\(")
    # Top level, around the zone registration. The first addConnection line of his
    # file can sit inside a function, where ours would never run (first PG test).
    center = logistic_center(zones)
    # His blue supply hub (Al Dhafra on PG) is set in a block that now reads the stub.
    hub = f"zones.{center.key}.LogisticCenter = true\n" if center else ""
    loop = add_zone_loop(text)
    if loop is None:
        raise ValueError("no bc:addZone loop in the setup file")
    start, end = loop
    text = (
        text[:start]
        + airbase_names_block(zones)
        + "\n\n"
        + text[start:end]
        + "\n"
        + connections_block(links)
        + "\n"
        + hub
        + text[end:]
    )

    # airbaseStatics lists the map's FARP dressing (tents, ammo) per airbase.
    for name in (
        "TheaterInfrastructure",
        "TheaterRegions",
        "TheaterAreas",
        "missions",
        "airbaseStatics",
    ):
        if statement_span(text, name + r"\s*=\s*\{") is not None:
            text = replace_statement(text, name + r"\s*=\s*\{", f"{name} = {{}}")
    text = replace_statement(text, r"supplyZones\s*=\s*\{", supply_zones_block(zones))
    return text
