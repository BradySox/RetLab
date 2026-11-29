"""Headless runtime check for servercampaign_war.lua (features doc §133).

MOOSE is faked: every class records the calls the script makes, so the test pins
what the war script builds from the laydown, not how MOOSE flies it.
"""

from __future__ import annotations

from typing import Any

from tests.lua.harness import DcsPluginHarness

SCRIPT = "resources/plugins/base/servercampaign_war.lua"

_FAKE_MOOSE = """
calls = {}
local function record(class, method, args)
    table.insert(calls, { class = class, method = method, args = args })
end
local function fake(class)
    local Instance = {}
    Instance.__index = function(self, key)
        return function(obj, ...)
            record(class, key, { ... })
            return obj
        end
    end
    return setmetatable({}, { __index = function(_, key)
        return function(_, ...)
            record(class, key, { ... })
            local obj = setmetatable({ class = class }, Instance)
            if class == "CHIEF" then
                obj.commander = setmetatable({ missionqueue = {} }, Instance)
            end
            return obj
        end
    end })
end
for _, name in ipairs({ "CHIEF", "AIRWING", "SQUADRON", "BRIGADE", "PLATOON",
                        "OPSZONE", "ZONE_RADIUS", "SET_GROUP" }) do
    _G[name] = fake(name)
end
ZONE = { FindByName = function(_, name)
    record("ZONE", "FindByName", { name })
    if name == "Zone: Ghost" then return nil end
    return { name = name }
end }
CHIEF.Strategy = { TOTALWAR = "Total War" }
AUFTRAG = { Type = {
    GCICAP = "Ground Controlled CAP", CAP = "CAP", INTERCEPT = "Intercept",
    ESCORT = "Escort", CAS = "CAS", CASENHANCED = "CAS Enhanced", BAI = "BAI",
    GROUNDATTACK = "Ground Attack", STRIKE = "Strike", BOMBING = "Bombing",
    BOMBRUNWAY = "Bomb Runway", SEAD = "SEAD", TANKER = "Tanker", AWACS = "AWACS",
    ONGUARD = "On Guard", ARMOREDGUARD = "Armored Guard",
    CAPTUREZONE = "Capture Zone",
} }
"""

LAYDOWN: dict[str, Any] = {
    "version": 1,
    "bases": [
        {"name": "Anapa", "side": "blue", "kind": "airfield", "zone": "Zone: Anapa"},
        {"name": "Maykop", "side": "red", "kind": "airfield", "zone": "Zone: Maykop"},
        {"name": "FARP K", "side": "neutral", "kind": "fob", "zone": "Zone: FARP K"},
        {"name": "Ghost", "side": "red", "kind": "fob", "zone": "Zone: Ghost"},
        {"name": "CVN", "side": "blue", "kind": "carrier"},
    ],
    "links": [["Anapa", "Maykop"], ["Anapa", "FARP K"]],
    "airwings": [
        {
            "base": "Anapa",
            "side": "blue",
            "warehouse": "Air Wing Anapa",
            "squadrons": [
                {
                    "name": "VF-1 (1)",
                    "template": "SC 1 BARCAP",
                    "groups": 6,
                    "grouping": 2,
                    "missions": ["CAP", "ESCORT", "STRIKE", "NOT_A_TYPE"],
                    "payloads": [
                        {"template": "SC 1 BARCAP", "missions": ["CAP", "ESCORT"]},
                        {"template": "SC 1 STRIKE", "missions": ["STRIKE"]},
                    ],
                }
            ],
        }
    ],
    "brigades": [
        {
            "base": "Maykop",
            "side": "red",
            "warehouse": "Brigade Maykop",
            "platoons": ["SC Platoon red 1", "SC Platoon red 2"],
        }
    ],
    "stations": {
        "blue": {
            "cap": [{"x": 1, "y": 2, "heading": 90}],
            "tanker": {"x": 3, "y": 4, "heading": 0},
            "awacs": {"x": 5, "y": 6, "heading": 0},
        },
        "red": {"cap": []},
    },
}


def _run(laydown: dict[str, Any] | None = LAYDOWN) -> DcsPluginHarness:
    harness = DcsPluginHarness()
    harness.lua.execute(_FAKE_MOOSE)
    if laydown is not None:
        harness.lua.globals().RETLAB_SERVER_LAYDOWN = harness.to_lua(laydown)
    harness.load_plugin_script(SCRIPT)
    harness.assert_no_lua_errors()
    return harness


def _calls(harness: DcsPluginHarness, cls: str, method: str) -> list[list[Any]]:
    found = []
    for call in harness.to_python(harness.lua.eval("calls")) or []:
        if call["class"] == cls and call["method"] == method:
            found.append(call.get("args") or [])
    return found


def test_a_chief_per_side_in_total_war() -> None:
    harness = _run()
    assert len(_calls(harness, "CHIEF", "New")) == 2
    assert [a[0] for a in _calls(harness, "CHIEF", "SetStrategy")] == ["Total War"] * 2


def test_every_zone_that_exists_becomes_an_opszone() -> None:
    harness = _run()
    assert len(_calls(harness, "OPSZONE", "New")) == 3
    # Three zones, two chiefs: every chief fights for every zone.
    assert len(_calls(harness, "CHIEF", "AddStrategicZone")) == 6


def test_air_wing_squadrons_and_payloads_come_from_the_laydown() -> None:
    harness = _run()
    assert _calls(harness, "AIRWING", "New")[0][0] == "Air Wing Anapa"
    assert _calls(harness, "SQUADRON", "New")[0][:3] == ["SC 1 BARCAP", 6, "VF-1 (1)"]
    payloads = _calls(harness, "AIRWING", "NewPayload")
    assert [p[0] for p in payloads] == ["SC 1 BARCAP", "SC 1 STRIKE"]
    assert payloads[1][2] == ["Strike"]
    capability = _calls(harness, "SQUADRON", "AddMissionCapability")[0][0]
    assert sorted(capability) == ["CAP", "Escort", "Strike"]


def test_brigade_platoons_are_endless_faction_armor() -> None:
    harness = _run()
    assert _calls(harness, "BRIGADE", "New")[0][0] == "Brigade Maykop"
    platoons = _calls(harness, "PLATOON", "New")
    assert [p[0] for p in platoons] == ["SC Platoon red 1", "SC Platoon red 2"]
    assert all(p[1] == 99 for p in platoons)


def test_stations_become_cap_tanker_and_awacs_zones() -> None:
    harness = _run()
    assert len(_calls(harness, "CHIEF", "AddCapZone")) == 1
    assert len(_calls(harness, "CHIEF", "AddTankerZone")) == 1
    assert len(_calls(harness, "CHIEF", "AddAwacsZone")) == 1


_LIMIT = """
local chief = RETLAB_SERVER_CHIEFS.blue
local function m(t, over) return { type = t, IsOver = function() return over end } end
chief.commander.missionqueue = {
    m("Strike", false), m("CAS", false), m("SEAD", false), m("BAI", false),
    m("Bombing", false), m("CAP", false), m("Tanker", false), m("Strike", true),
}
limit_five_strike = chief:_CheckMissionLimit("Strike")
table.insert(chief.commander.missionqueue, m("Intercept", false))
limit_six_strike = chief:_CheckMissionLimit("Strike")
limit_six_cap = chief:_CheckMissionLimit("CAP")
"""


def test_attack_flight_cap_counts_only_live_attack_missions() -> None:
    harness = _run()
    harness.lua.execute(_LIMIT)
    g = harness.lua.globals()
    assert g.limit_five_strike is True
    assert g.limit_six_strike is False
    assert g.limit_six_cap is True


_ESCORT = """
local chief = RETLAB_SERVER_CHIEFS.blue
escort_calls = {}
local function mission(t)
    return {
        type = t, name = t, assets = {},
        SetRequiredEscorts = function(self, a, b) table.insert(escort_calls, t) end,
    }
end
chief.commander.RecruitAssetsForEscort = function(self, m, a)
    table.insert(escort_calls, "recruit " .. m.type)
end
local strike = mission("Strike")
chief:OnAfterMissionAssign("a", "b", "c", strike, {})
chief:OnAfterMissionAssign("a", "b", "c", strike, {})
chief:OnAfterMissionAssign("a", "b", "c", mission("Tanker"), {})
"""


def test_strikes_get_one_escort_request_and_tankers_none() -> None:
    harness = _run()
    harness.lua.execute(_ESCORT)
    calls = harness.to_python(harness.lua.eval("escort_calls"))
    assert calls == ["Strike", "recruit Strike"]


def test_no_laydown_is_a_no_op() -> None:
    harness = _run(None)
    assert not _calls(harness, "CHIEF", "New")


_WORLD = """
static_spawns = {}
airbase_owner = {}
destroyed = {}
files = {}
coalition.addStaticObject = function(country, data)
    table.insert(static_spawns, { country = country, name = data.name, x = data.x })
end
StaticObject.getByName = function(name) return nil end
local function unit(name)
    return { isExist = function() return true end,
             destroy = function() table.insert(destroyed, name) end }
end
Unit.getByName = function(name)
    if name == "gone" then return nil end
    return unit(name)
end
Airbase = Airbase or {}
Airbase.getByName = function(name)
    return { setCoalition = function(self, side) airbase_owner[name] = side end }
end
lfs = { writedir = function() return "C:/SG/" end, mkdir = function() end }
io = { open = function(path, mode)
    if mode == "r" then
        local text = files[path]
        if not text then return nil end
        return { read = function() return text end, close = function() end }
    end
    local chunks = {}
    return { write = function(_, s) table.insert(chunks, s) end,
             close = function() files[path] = table.concat(chunks) end }
end }
"""

SAVE_PATH = "C:/SG/Missions/Saves/RetLab Server/Test 2026.lua"

PERSISTENT: dict[str, Any] = {
    **LAYDOWN,
    "save_name": "Test 2026",
    "countries": {"blue": 0, "red": 81},
    "depots": {"Maykop": {"x": 100, "y": 200}},
    "bases": [
        {
            "name": "Anapa",
            "side": "blue",
            "kind": "airfield",
            "zone": "Zone: Anapa",
            "airbase": "Anapa-Vityazevo",
            "x": 0,
            "y": 0,
            "groups": [{"name": "SAM", "static": False, "units": ["u1", "gone"]}],
        },
        {
            "name": "Maykop",
            "side": "red",
            "kind": "airfield",
            "zone": "Zone: Maykop",
            "airbase": "Maykop-Khanskaya",
            "x": 1000,
            "y": 0,
            "groups": [],
        },
    ],
}


def _run_persistent(save: str | None = None) -> DcsPluginHarness:
    harness = DcsPluginHarness()
    harness.lua.execute(_FAKE_MOOSE)
    harness.lua.execute(_WORLD)
    if save is not None:
        harness.lua.globals().files[SAVE_PATH] = save
    harness.lua.globals().RETLAB_SERVER_LAYDOWN = harness.to_lua(PERSISTENT)
    harness.load_plugin_script(SCRIPT)
    harness.assert_no_lua_errors()
    return harness


def test_the_war_saves_every_five_minutes() -> None:
    harness = _run_persistent()
    files = harness.lua.globals().files
    assert files[SAVE_PATH] is None
    harness.lua.execute(
        "for _, e in pairs(RETLAB_SERVER.squadrons) do"
        " e.cohort.CountAssets = function() return 4 end end"
        " RETLAB_SERVER.opszones.Anapa.GetOwner = function() return 2 end"
        " RETLAB_SERVER.opszones.Maykop.GetOwner = function() return 1 end"
    )
    harness.advance_to(301)
    saved = harness.to_python(
        harness.lua.eval(f'loadstring("return " .. files["{SAVE_PATH}"])()')
    )
    assert saved["owners"] == {"Anapa": "blue", "Maykop": "red"}
    assert saved["squadrons"] == {"VF-1 (1)": {"base": "Anapa", "assets": 4}}
    assert saved["dead"] == ["gone"]


def test_a_restart_restores_owners_jets_and_the_dead() -> None:
    save = """{
        owners = { Anapa = "blue", Maykop = "blue" },
        squadrons = { ["VF-1 (1)"] = { base = "Maykop", assets = 2 } },
        dead = { "u1" },
    }"""
    harness = _run_persistent(save)
    g = harness.lua.globals()
    assert harness.to_python(g.destroyed) == ["u1"]
    opszones = _calls(harness, "OPSZONE", "New")
    assert [z[1] for z in opszones] == [2, 2]
    # Maykop is blue now: its airfield is handed over and the squadron lives there.
    assert harness.to_python(g.airbase_owner) == {"Maykop-Khanskaya": 2}
    assert _calls(harness, "SQUADRON", "New")[0][1] == 2
    spawns = harness.to_python(g.static_spawns)
    assert spawns == [{"country": 0, "name": "Air Wing Maykop blue", "x": 100}]
    # Red lost its only base, so its brigade there is not rebuilt.
    assert not _calls(harness, "BRIGADE", "New")


def test_a_captured_airfield_gets_the_nearest_squadron() -> None:
    harness = _run_persistent()
    harness.lua.execute("""
        relocated = {}
        for _, e in pairs(RETLAB_SERVER.squadrons) do
            e.cohort.CountAssets = function() return 3 end
        end
        RETLAB_SERVER.airwings.blue.Anapa.RelocateCohort = function(self, cohort, wing)
            table.insert(relocated, "moved")
        end
        local zone = { GetName = function() return "Zone: Maykop" end }
        RETLAB_SERVER.chiefs.blue:OnAfterZoneCaptured("a", "b", "c", zone)
        """)
    g = harness.lua.globals()
    assert harness.to_python(g.relocated) == ["moved"]
    assert g.RETLAB_SERVER.squadrons["VF-1 (1)"].base == "Maykop"
    assert harness.to_python(g.airbase_owner) == {"Maykop-Khanskaya": 2}
    assert g.RETLAB_SERVER.owners["Maykop"] == "blue"


def test_a_sanitized_server_runs_the_war_without_saving() -> None:
    harness = DcsPluginHarness()
    harness.lua.execute(_FAKE_MOOSE)
    harness.lua.execute("lfs = nil io = nil")
    harness.lua.globals().RETLAB_SERVER_LAYDOWN = harness.to_lua(PERSISTENT)
    harness.load_plugin_script(SCRIPT)
    harness.assert_no_lua_errors()
    assert len(_calls(harness, "CHIEF", "New")) == 2


def test_zones_are_map_drawings_not_f10_markers() -> None:
    harness = _run_persistent()
    assert all(a == [False] for a in _calls(harness, "OPSZONE", "SetMarkZone"))
    assert len(_calls(harness, "OPSZONE", "SetMarkZone")) == 2
    texts = harness.to_python(harness.lua.eval("DcsHarness.records.mapTexts"))
    assert sorted(t["text"] for t in texts) == ["Anapa", "Maykop"]
