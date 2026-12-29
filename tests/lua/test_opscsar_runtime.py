"""Headless runtime check for what OpsCSAR.lua changes in MOOSE Ops.CSAR.

The CSAR and FIFO methods are lifted out of the shipped Moose.lua and run on Lua
5.1 against thin stand-ins for the MOOSE classes they call, so a bundle bump that
renames or reshapes a wrapped method fails here. No DCS behavior is modelled.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tests.lua.harness import DcsPluginHarness

BASE = "resources/plugins/base/dcs_retribution.lua"
PLUGIN = "resources/plugins/opscsar/OpsCSAR.lua"
MOOSE = Path("resources/plugins/base/Moose.lua")

BLUE = 2
RED = 1
HELICOPTER = 1
GROUND = 2
EJECTION = 6
CHUTE_LANDED = 31

_PRELUDE = """
os = nil
lfs = nil
state = nil
json = { encode = function(_, t) state = t return "{}" end }
trigger.action.radioTransmission = function() end
trigger.action.stopRadioTransmission = function() end

local quiet = {}
for _, name in ipairs({ "T", "E", "I", "F" }) do quiet[name] = function() end end
BASE = { Inherit = function(_, child) return setmetatable({}, {
    __index = function(_, key) return child[key] or quiet[key] end }) end }
function BASE:New() return {} end

EVENTS = { Takeoff = 3, Land = 4, Ejection = 6, LandingAfterEjection = 31,
    PlayerEnterAircraft = 20, PlayerEnterUnit = 20, PilotDead = 9 }
land.SurfaceType = land.SurfaceType or { LAND = 1, WATER = 3 }
_SETTINGS = { IsImperial = function() return true end,
    IsA2G_MGRS = function() return false end, IsA2G_LL_DMS = function() return false end,
    IsA2G_LL_DDM = function() return false end, IsA2G_BR = function() return true end }
_DATABASE = {
    GetPlayerSettings = function() return nil end,
    Templates = { Groups = {
        PILOT = { Template = { hidden = true, hiddenOnMFD = true } } } } }
UTILS = { MetersToNM = function(m) return m / 1852 end,
    MGRSStringToSRSFriendly = function(t) return t end }

Coord = {}
Coord.__index = Coord
function Coord:GetSurfaceType() return land.SurfaceType.LAND end
function Coord:IsSurfaceTypeWater() return false end
function Coord:Get2DDistance(o) return math.sqrt((self.x-o.x)^2 + (self.z-o.z)^2) end
function Coord:DistanceFromPointVec2(o) return self:Get2DDistance(o) end
function Coord:ToStringMGRS() return "MGRS" end
function Coord:ToStringBR(from)
    return string.format("BR 090° for %d miles", self:Get2DDistance(from) / 1852)
end
COORDINATE = {}
function COORDINATE:NewFromVec3(p)
    return setmetatable({ x = p.x, y = p.y, z = p.z }, Coord)
end

W = {}
local U, G = {}, {}
U.__index, G.__index = U, G
function U:GetDCSObject() return self.dcs end
function U:IsAlive() return self.dcs:isExist() end
function U:GetName() return self.dcs:getName() end
function U:GetTypeName() return self.dcs:getTypeName() end
function U:GetPlayerName() return self.dcs:getPlayerName() end
function U:GetCallsign() return "Colt" .. string.match(self:GetName(), "%d+$") end
function U:GetGroup() return GROUP:FindByName(self.dcs:getGroup():getName()) end
function U:GetCountry() return 2 end
function U:GetVec3() return self.dcs:getPoint() end
function U:GetCoordinate() return COORDINATE:NewFromVec3(self.dcs:getPoint()) end
function G:GetName() return self.dcs:getName() end
function G:GetCoalition() return self.dcs:getCoalition() end
function G:IsAlive() return self.dcs:isExist() end
function G:IsAirborne() return self.dcs:getUnit(1):inAir() end
function G:GetUnit(i) return W.unit(self.dcs:getUnit(i)) end
function G:GetUnits()
    local units = {}
    for _, unit in ipairs(self.dcs:getUnits()) do table.insert(units, W.unit(unit)) end
    return units
end
function G:GetCoordinate() return self:GetUnit(1):GetCoordinate() end
function G:SetCommand() end
function G:OptionAlarmStateGreen() end
function G:OptionROEHoldFire() end
function G:Destroy() self.dcs:destroy() end
function W.unit(dcs) return dcs and setmetatable({ dcs = dcs }, U) end
function GROUP.FindByName(_, name)
    if name == "PILOT" then return {} end
    local dcs = Group.getByName(name)
    return dcs and dcs:isExist() and setmetatable({ dcs = dcs }, G) or nil
end
function UNIT.FindByName(_, name) return W.unit(Unit.getByName(name)) end

SPAWN = {}
spawned = {}
function SPAWN:NewWithAlias(template, alias)
    local flags = _DATABASE.Templates.Groups[template].Template
    local spawn = { hidden = flags.hidden, mfd = flags.hiddenOnMFD, alias = alias }
    for _, name in ipairs({ "InitCoalition", "InitCountry", "InitDelayOff" }) do
        spawn[name] = function(self) return self end
    end
    function spawn:SpawnFromCoordinate(point)
        local name = self.alias .. "#001"
        DcsHarness.addGroup({ name = name, side = 2, category = 2, units = {
            { name = name .. "-01", type = "Soldier M4", x = point.x, z = point.z } } })
        table.insert(spawned, { name = name, x = point.x, z = point.z,
            hidden = self.hidden, mfd = self.mfd })
        return GROUP:FindByName(name)
    end
    return spawn
end

-- MOOSE's handler and the plugin's own both see an ejection, as in DCS. The target
-- is where stock MOOSE would put a pilot who climbed out on the ground.
function fire_ejection(name, player)
    local unit = Unit.getByName(name)
    unit.getCountry = function() return 2 end
    unit.getPosition = function(self) return { p = self:getPoint() } end
    DcsHarness.fireEvent({ id = 6, initiator = unit })
    local target = not unit:inAir()
        and { getPoint = function() return { x = 125000, y = 0, z = 0 } end } or nil
    instance:_EventHandler({ id = 6, initiator = unit, IniDCSUnit = unit,
        IniUnit = UNIT:FindByName(name), IniUnitName = name, IniPlayerName = player,
        IniGroup = GROUP:FindByName(name .. " group"), TgtDCSUnit = target })
end

-- Menus: a tree the tests read, with each command's arguments.
root_menus = {}
MENU_GROUP = {}
function MENU_GROUP:New(group, text, parent)
    local menu = { text = text, items = {} }
    function menu:Remove() self.removed = true end
    if parent then table.insert(parent.items, menu)
    else table.insert(root_menus, menu) end
    return menu
end
MENU_GROUP_COMMAND = {}
function MENU_GROUP_COMMAND:New(group, text, parent, fn, instance, unit_name)
    table.insert(parent.items, { text = text, unit = unit_name })
end

messages = {}
helicopters = {}
CSAR = { lid = "", locale = "en" }
"""

_CSAR_NEW = """
function CSAR:New(side, template)
    local my = setmetatable({}, { __index = function(_, key)
        local method = string.match(key, "^__(%a+)$")
        if method then
            return function(self, delay, ...)
                local args = { ... }
                timer.scheduleFunction(function()
                    local hook = self["OnAfter" .. method]
                    if hook then hook(self, "", method, "", unpack(args)) end
                end, nil, timer.getTime() + math.abs(delay))
            end
        end
        return CSAR[key]
    end })
    for _, name in ipairs({ "T", "E", "I" }) do my[name] = function() end end
    for _, name in ipairs({ "addedTo", "csarUnits", "inTransitGroups", "lastCrash",
        "takenOff", "paraEjections", "UsedVHFFrequencies", "FreeVHFFrequencies" }) do
        my[name] = {}
    end
    my.coalition, my.template, my.coordtype, my.messageTime = side, template, 2, 15
    my.downedpilotcounter, my.verbose, my.max_units = 1, 0, 6
    my.csarUsePara, my.csarOncrash, my.suppressmessages = false, false, false
    my.AircraftType = { ["UH-1H"] = 8, ["AH-64D"] = 0 }
    my.downedPilots = FIFO:New()
    my.gettext = { GetEntry = function(_, key) return TEXTS[key] end }
    my.allheligroupset = { GetSetObjects = function()
        local groups = {}
        for _, name in ipairs(helicopters) do
            local group = GROUP:FindByName(name)
            if group then table.insert(groups, group) end
        end
        return groups
    end }
    my._DisplayToAllSAR = function(_, text) table.insert(messages, text) end
    my._DisplayMessageToSAR = function(_, _, text) table.insert(messages, text) end
    my._GetCustomCallSign = function(_, name) return name end
    my._UpdateUnitCargoMass = function() end
    instance = my
    return my
end
"""


def _moose_methods() -> str:
    text = MOOSE.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    fifo = text[text.index("\nFIFO={") : text.index("\nfunction FIFO:Flush()")]
    csar = text[
        text.index("\nfunction CSAR:_CreateDownedPilotTrack(") : text.index(
            "\nfunction CSAR:onafterStart("
        )
    ]
    english = text[text.index('\nMAYDAY="MAYDAY MAYDAY! %s is down.') - 3000 :]
    entries = re.findall(r'\n([A-Z]+)=("(?:[^"\\]|\\.)*"),', english[:6000])
    # The first occurrence of a key is the English one.
    texts = "TEXTS = {}\n" + "".join(
        f"TEXTS.{k} = TEXTS.{k} or {v}\n" for k, v in entries
    )
    return fifo + csar + "\n" + texts


def _assert_no_errors(h: DcsPluginHarness) -> None:
    # With os and lfs gone the base plugin logs this on each state write.
    errors = [e for e in h.records("errors") if "Unable to find where" not in e]
    assert not errors, errors


def _unit(name: str, player: str | None = None, **fields: Any) -> dict[str, Any]:
    return {
        "name": name,
        "type": "UH-1H",
        "x": 0.0,
        "z": 0.0,
        "playerName": player,
        **fields,
    }


def _load(groups: tuple[dict[str, Any], ...] = (), **csar: Any) -> DcsPluginHarness:
    h = DcsPluginHarness()
    for group in groups:
        h.add_group(group)
    h.lua.execute(_PRELUDE)
    h.lua.execute(_moose_methods())
    h.lua.execute(_CSAR_NEW)
    h.load_plugin_script(BASE)
    config = {
        "blueEnabled": "true",
        "blueTemplate": "PILOT",
        "beaconHz": "260000",
        "rescueAI": "true",
        **csar,
    }
    h.lua.globals().dcsRetribution = h.to_lua({"plugins": {}, "CSAR": config})
    h.load_plugin_script(PLUGIN)
    assert h.lua.globals().instance is not None, h.records("warnings")
    _assert_no_errors(h)
    return h


def _flight(h: DcsPluginHarness, name: str, units: list[dict[str, Any]]) -> None:
    h.add_group({"name": name, "side": BLUE, "category": HELICOPTER, "units": units})
    h.lua.globals().helicopters[len(h.lua.globals().helicopters) + 1] = name


def _menus(h: DcsPluginHarness) -> list[dict[str, Any]]:
    h.lua.execute("instance:_AddMedevacMenuItem()")
    menus = h.to_python(h.lua.globals().root_menus)
    return [m for m in menus or [] if not m.get("removed")]


def _eject(
    h: DcsPluginHarness,
    unit: str,
    x: float,
    z: float,
    airborne: bool = True,
    player: str | None = None,
) -> None:
    h.add_group(
        {
            "name": unit + " group",
            "side": BLUE,
            "category": 0,
            "units": [_unit(unit, player, x=x, z=z, airborne=airborne)],
        }
    )
    h.lua.globals().fire_ejection(unit, player)
    _assert_no_errors(h)


def _touch_down(h: DcsPluginHarness, x: float, z: float, side: int = BLUE) -> None:
    h.lua.execute(f"""
        DcsHarness.fireEvent({{ id = {CHUTE_LANDED}, initiator = {{
            getPoint = function() return {{ x = {x}, y = 0, z = {z} }} end,
            getCoalition = function() return {side} end }} }})
        """)
    _assert_no_errors(h)
    assert not [w for w in h.records("warnings") if "bookkeeping" in str(w)]


def _survivors(h: DcsPluginHarness) -> list[tuple[float, float]]:
    """Where the survivors MOOSE is tracking stand."""
    h.lua.execute("""
        standing = {}
        for _, pilot in ipairs(instance.downedPilots:GetDataTable()) do
            if pilot.group:IsAlive() then
                local p = pilot.group:GetCoordinate()
                table.insert(standing, { x = p.x, z = p.z })
            end
        end
        """)
    return [(p["x"], p["z"]) for p in h.to_python(h.lua.globals().standing) or []]


def _pick_up(h: DcsPluginHarness, helicopter: str) -> None:
    h.lua.execute(f"""
        local pilot = instance.downedPilots:GetDataTable()[1]
        instance:_PickupUnit(UNIT:FindByName({helicopter!r}), pilot.desc,
            pilot.group, pilot.name)
        """)


def _deliver(h: DcsPluginHarness, helicopter: str) -> list[str]:
    h.lua.execute(f"instance:_RescuePilots(UNIT:FindByName({helicopter!r}))")
    details = h.to_python(h.lua.globals().csar_rescued_details) or []
    return [d["ejectee"] for d in details]


# -- two-player flights -------------------------------------------------------


def test_one_crew_keeps_the_plain_menu() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash"), _unit("Jolly-2")])
    (menu,) = _menus(h)
    assert [item["text"] for item in menu["items"]] == [
        "List Active CSAR",
        "Check Onboard",
        "Request Signal Flare",
        "Request Smoke",
    ]
    assert {item["unit"] for item in menu["items"]} == {"Jolly-1"}
    assert h.to_python(h.lua.globals().instance.csarUnits) == {"Jolly-1": "Jolly-1"}


def test_every_crew_of_a_flight_gets_its_own_page_and_can_pick_up() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash"), _unit("Jolly-2", "Viper")])
    (menu,) = _menus(h)
    assert [page["text"] for page in menu["items"]] == [
        "Colt1 (Flash)",
        "Colt2 (Viper)",
    ]
    for page, unit in zip(menu["items"], ("Jolly-1", "Jolly-2")):
        assert len(page["items"]) == 4
        assert {item["unit"] for item in page["items"]} == {unit}
    # csarUnits is what MOOSE's boarding loop walks.
    assert set(h.to_python(h.lua.globals().instance.csarUnits)) == {
        "Jolly-1",
        "Jolly-2",
    }


def test_the_menu_follows_who_is_aboard() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash"), _unit("Jolly-2")])
    _menus(h)
    _menus(h)
    assert len(h.to_python(h.lua.globals().root_menus)) == 1  # nothing rebuilt
    h.update_unit("Jolly", {"playerName": "Viper"}, unit_index=2)
    (menu,) = _menus(h)
    assert len(menu["items"]) == 2
    # MOOSE drops addedTo when a player takes a seat; the menu must come back.
    h.lua.execute("instance.addedTo.Jolly:Remove() instance.addedTo.Jolly = nil")
    assert len(_menus(h)) == 1


def test_an_aircraft_with_no_cabin_gets_no_menu() -> None:
    h = _load()
    _flight(h, "Apache", [_unit("Apache-1", "Flash", type="AH-64D")])
    assert _menus(h) == []


# -- rescue credit ------------------------------------------------------------


def test_a_pilot_flown_home_the_same_mission_is_reported() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash")])
    _eject(h, "Hornet-1", 1000.0, 0.0)
    _pick_up(h, "Jolly-1")
    assert not h.to_python(h.lua.globals().csar_rescued_details)  # not at pickup
    assert _deliver(h, "Jolly-1") == ["Hornet-1"]
    assert h.lua.globals().dirty_state is True


def test_a_respawned_helicopter_does_not_deliver_the_lost_ones_passengers() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash")])
    _eject(h, "Hornet-1", 1000.0, 0.0)
    _pick_up(h, "Jolly-1")
    h.fire_birth("Jolly")
    assert _deliver(h, "Jolly-1") == []


# -- survivor position --------------------------------------------------------


def test_the_survivor_moves_to_where_the_parachute_lands() -> None:
    h = _load()
    _eject(h, "Hornet-1", 1000.0, 0.0)
    assert _survivors(h) == [(1000.0, 0.0)]
    _touch_down(h, 4000.0, 500.0)
    assert _survivors(h) == [(4000.0, 500.0)]


@pytest.mark.parametrize(
    "x, side", [(1000.0 + 6000.0, BLUE), (1500.0, RED)], ids=["too far", "red chute"]
)
def test_someone_elses_parachute_moves_nobody(x: float, side: int) -> None:
    h = _load()
    _eject(h, "Hornet-1", 1000.0, 0.0)
    _touch_down(h, x, 0.0, side)
    assert _survivors(h) == [(1000.0, 0.0)]


def test_an_old_ejection_no_longer_claims_a_parachute() -> None:
    h = _load()
    _eject(h, "Hornet-1", 1000.0, 0.0)
    h.advance_to(16 * 60)
    _touch_down(h, 1500.0, 0.0)
    assert _survivors(h) == [(1000.0, 0.0)]


def test_a_pilot_already_picked_up_is_not_spawned_again() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash")])
    _eject(h, "Hornet-1", 1000.0, 0.0)
    _pick_up(h, "Jolly-1")
    _touch_down(h, 1500.0, 0.0)
    assert _survivors(h) == []


def test_a_moved_survivor_still_counts_when_flown_home() -> None:
    h = _load()
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash")])
    _eject(h, "Hornet-1", 1000.0, 0.0)
    _touch_down(h, 1500.0, 0.0)
    _pick_up(h, "Jolly-1")
    assert _deliver(h, "Jolly-1") == ["Hornet-1"]


def test_climbing_out_on_the_ground_leaves_the_pilot_at_his_aircraft() -> None:
    h = _load()
    _eject(h, "Huey-1", 1000.0, 0.0, airborne=False)
    assert _survivors(h) == [(1000.0, 0.0)]


def test_survivors_show_on_the_map_and_the_template_stays_hidden() -> None:
    h = _load()
    _eject(h, "Hornet-1", 1000.0, 0.0)
    (spawn,) = h.to_python(h.lua.globals().spawned)
    assert spawn["hidden"] is False and spawn["mfd"] is False
    template = h.lua.eval("_DATABASE.Templates.Groups.PILOT.Template")
    assert template.hidden is True and template.hiddenOnMFD is True


# -- readable names -----------------------------------------------------------


def test_an_ai_pilot_is_named_in_the_calls_and_the_list() -> None:
    h = _load(aiPilots=[{"unitName": "Hornet-1", "pilot": "Ivan Doe"}])
    _flight(h, "Jolly", [_unit("Jolly-1", "Flash")])
    _eject(h, "Hornet-1", 18520.0, 0.0)
    calls = h.to_python(h.lua.globals().messages)
    assert calls[0].startswith("MAYDAY MAYDAY! Ivan Doe is down")
    assert calls[1].startswith("Ivan Doe requests SAR at")

    h.lua.execute("instance:_DisplayActiveSAR('Jolly-1')")
    listing = h.to_python(h.lua.globals().messages)[-1]
    assert "Ivan Doe at BR 090°" in listing
    # The bearing-and-range position used to repeat the distance.
    assert listing.count("10") == 1 and "miles" not in listing


def test_a_human_is_named_and_an_unknown_aircraft_keeps_its_own_name() -> None:
    h = _load()
    _eject(h, "Hornet-1", 1000.0, 0.0, player="Flash")
    _eject(h, "Bandit-1", 90000.0, 0.0)
    calls = h.to_python(h.lua.globals().messages)
    assert calls[1].startswith("Flash requests SAR at")
    # Each request is said twice: once on screen, once for SRS.
    assert calls[4].startswith("Bandit-1 requests SAR at")


# -- empty player seats -------------------------------------------------------


@pytest.mark.parametrize("listed, credited", [(True, False), (False, True)])
def test_an_empty_player_helicopter_is_not_a_rescuer(
    listed: bool, credited: bool
) -> None:
    """The control case is an AI flight in the same place, which does count."""
    survivor = {
        "name": "CSAR Ivan",
        "side": BLUE,
        "category": GROUND,
        "units": [_unit("CSAR Ivan-1", type="Soldier M4")],
    }
    h = _load(
        (survivor,),
        downedPilots=[
            {
                "id": "pilot-1",
                "groupName": "CSAR Ivan",
                "unitName": "CSAR Ivan-1",
                "coalition": "blue",
                "description": "Ivan Doe",
            }
        ],
        clientFlights=[{"groupName": "Jolly"}] if listed else [],
    )
    assert h.to_python(h.lua.globals().messages)[0].startswith("Ivan Doe requests SAR")
    _flight(h, "Jolly", [_unit("Jolly-1", x=50.0)])
    h.advance_to(6)
    h.lua.execute("Group.getByName('CSAR Ivan'):destroy()")
    h.advance_to(20)
    _assert_no_errors(h)
    rescued = h.to_python(h.lua.globals().csar_rescued) or []
    assert rescued == (["pilot-1"] if credited else [])
