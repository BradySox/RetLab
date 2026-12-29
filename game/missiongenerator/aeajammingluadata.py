"""Growler and Prowler jamming -> Lua bridge (``dcsRetribution.aeaJammers``), section 141.

Python knows the pods each aircraft was really given (after the date rules) and when its
flight joins and splits; ``resources/plugins/aeajamming`` does the jamming. Nothing is
emitted without a jammer, so the plugin is left out of any other mission.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, TYPE_CHECKING

from dcs.task import RunScript

from game.ato.flightstate import InFlight
from game.ato.flightwaypointtype import FlightWaypointType
from game.data.weapons import Weapon, WeaponType

if TYPE_CHECKING:
    from dcs.flyingunit import FlyingUnit
    from dcs.unitgroup import FlyingGroup

    from game.ato import Flight
    from .luagenerator import LuaData
    from .missiondata import MissionData

PLUGIN_ID = "aeajamming"

#: DM call: only the dedicated jamming aircraft, never a fighter with a pod.
JAMMER_AIRCRAFT = frozenset({"EA-18G", "EA_6B"})


@dataclass(frozen=True)
class AeaJammer:
    unit_name: str
    #: A LOADOUTS key in the Lua script.
    loadout: str
    ai: bool
    #: AI only: jams between JOIN and SPLIT alone.
    gated: bool
    #: Spawned in the air already between the two, so no waypoint will arm it.
    armed: bool


def loadout_key(alq99: int, alq249: int) -> Optional[str]:
    """The script's nearest loadout; None without a jamming pod."""
    alq249 = min(alq249, 2)
    alq99 = min(alq99, 3 - alq249)
    parts = []
    if alq249:
        parts.append(f"{alq249}xALQ249")
    if alq99:
        parts.append(f"{alq99}xALQ99")
    return "_".join(parts) or None


def _pods(unit: FlyingUnit) -> tuple[int, int]:
    alq99 = alq249 = 0
    for pylon in unit.pylons.values():
        weapon = Weapon.with_clsid(pylon["CLSID"])
        if weapon is None:
            continue
        group = weapon.weapon_group
        if group.type is not WeaponType.OFFENSIVE_JAMMER:
            continue
        if "249" in group.name:
            alq249 += 1
        else:
            alq99 += 1
    return alq99, alq249


def _window(flight: Flight) -> Optional[tuple[int, int]]:
    """Indexes of JOIN and SPLIT in the flight plan, or None without both."""
    types = [w.waypoint_type for w in flight.flight_plan.waypoints]
    if FlightWaypointType.JOIN not in types or FlightWaypointType.SPLIT not in types:
        return None
    return types.index(FlightWaypointType.JOIN), types.index(FlightWaypointType.SPLIT)


def _is_gated(flight: Flight) -> bool:
    # DCS never runs waypoint actions for a group with a player in it, so a player's AI
    # wingman would wait for ever. He jams whenever something threatens the flight.
    return flight.client_count == 0 and _window(flight) is not None


def jammers_in_group(flight: Flight, group: FlyingGroup[Any]) -> list[AeaJammer]:
    units = [u for u in group.units if u.type in JAMMER_AIRCRAFT]
    if not units or not flight.blue.is_blue:
        return []
    if not flight.squadron.coalition.game.settings.plugins.get(PLUGIN_ID, True):
        return []
    gated = _is_gated(flight)
    window = _window(flight)
    armed = (
        gated
        and window is not None
        and isinstance(flight.state, InFlight)
        and window[0] <= flight.state.waypoint_index < window[1]
    )
    jammers = []
    for unit in units:
        key = loadout_key(*_pods(unit))
        if key is None:
            continue
        ai = not unit.is_human()
        jammers.append(
            AeaJammer(str(unit.name), key, ai, gated=ai and gated, armed=ai and armed)
        )
    return jammers


def window_action(
    flight: Flight, group: FlyingGroup[Any], opening: bool
) -> Optional[RunScript]:
    """The JOIN or SPLIT action that opens or closes the AI jammers' window."""
    gated = [j for j in jammers_in_group(flight, group) if j.gated]
    if not gated:
        return None
    state = "true" if opening else "false"
    calls = " ".join(
        f'AEA_SetArmed("{_lua_string(j.unit_name)}", {state})' for j in gated
    )
    return RunScript(f"if AEA_SetArmed then {calls} end")


def _lua_string(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def populate_aea_jamming_lua(lua_data: LuaData, mission_data: MissionData) -> None:
    if not mission_data.aea_jammers:
        return
    root = lua_data.add_item("aeaJammers")
    for jammer in mission_data.aea_jammers:
        item = root.add_item()
        item.add_key_value("unitName", jammer.unit_name)
        item.add_key_value("loadout", jammer.loadout)
        item.add_key_value("ai", str(jammer.ai).lower())
        item.add_key_value("gated", str(jammer.gated).lower())
        item.add_key_value("armed", str(jammer.armed).lower())
