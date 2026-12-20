"""Warsaw Pact GCI for red QRA (§1, ``intercept-redgci.lua``).

Runs the real ``intercept-redgci.lua`` and ``intercept-config.lua`` against the
harness, with the EASYGCICAP fake from ``test_intercept_filter.py`` and a
recording fake of REDGCI / REDGCI2v2 (the real ones fly DCS AI).

Pinned here:

* only RED records with ``warsawPactGci`` attach; BLUE never does;
* every REDGCI is silent: no SRS objects, no radio calls, no on-screen text;
* only intercepts are taken; jets of one raid are paired, an odd one flies alone;
* the controller is aimed at the mission's target and sent home to its own base;
* Ops ending the mission (leash, low fuel, dead target) stops the controller;
* a controller that ends first cancels the flight's mission, once, so Ops flies
  it home and returns the jet;
* a bundle without REDGCI leaves the plain Ops intercepts flying.

``test_moose_classes.py`` checks the overridden REDGCI methods are in the bundle.
The in-game pass is checklist B391.
"""

from __future__ import annotations

from typing import Any

from tests.lua.harness import REPO_ROOT, DcsPluginHarness
from tests.lua.test_intercept_filter import (
    BUILD_DELAY_S,
    MOOSE_FAKE,
    PLUGIN,
    _intercept_record,
)

REDGCI_PLUGIN = "resources/plugins/intercept/intercept-redgci.lua"
PAIR_WAIT_S = 10  # intercept-redgci.lua PAIR_WAIT_S
WATCH_INTERVAL_S = 10  # intercept-redgci.lua WATCH_INTERVAL

REDGCI_FAKE = """
RedGciTest = { ctrls = {}, spoken = 0 }

local function fsm(obj)
    obj.state = "Stopped"
    function obj:Is(s) return self.state == s end
    function obj:Stop() self.state = "Stopped" end
    return obj
end

REDGCI = {}
function REDGCI:_InitSRS() self._msrs = "msrs"; self._srs_queue = "queue" end
function REDGCI:_Transmit() RedGciTest.spoken = RedGciTest.spoken + 1 end
function REDGCI:_TransmitPilot() RedGciTest.spoken = RedGciTest.spoken + 1 end
function REDGCI:_ReturnChannelCall() RedGciTest.spoken = RedGciTest.spoken + 1 end
function REDGCI:_SetupF10Menu() RedGciTest.spoken = RedGciTest.spoken + 1 end
function REDGCI:New(fighter, target, callsign, side)
    local o = fsm({ kind = "single", fighter = fighter, target = target, side = side })
    setmetatable(o, { __index = REDGCI })
    table.insert(RedGciTest.ctrls, o)
    return o
end
function REDGCI:SetAIMode(ai, base) self.ai = ai; self.base = base; return self end
function REDGCI:Start() self.state = "Running"; self:_InitSRS() end

REDGCI2v2 = {}
function REDGCI2v2:New(f1, f2, t1, t2, callsign, side)
    local o = fsm({ kind = "pair", f1 = f1, f2 = f2, t1 = t1, t2 = t2, side = side })
    function o:SetAIMode(ai, base) self.ai = ai; self.base = base; return self end
    function o:Start()
        self.state = "Running"
        self._gci1 = REDGCI:New(f1, t1, "1", side):SetAIMode(self.ai, self.base)
        self._gci2 = REDGCI:New(f2, t1, "2", side):SetAIMode(self.ai, self.base)
        self._gci1:Start()
        self._gci2:Start()
    end
    table.insert(RedGciTest.ctrls, o)
    return o
end

function RedGciTest.flight(name)
    local f = { name = name, alive = true, returning = false, cancels = 0 }
    function f:GetName() return self.name end
    function f:IsAlive() return self.alive end
    function f:IsReturning() return self.returning end
    function f:MissionCancel(m) self.cancels = self.cancels + 1 end
    return f
end

function RedGciTest.mission(target, kind)
    local m = { type = kind or AUFTRAG.Type.INTERCEPT, over = false, name = "m" }
    function m:IsOver() return self.over end
    function m:GetObjective()
        return { GetName = function() return target end }
    end
    function m:GetGroupStatus(f) return "executing" end
    return m
end

function RedGciTest.launch(wing, flight, mission)
    wing:OnAfterFlightOnMission("Running", "FlightOnMission", "Running", flight, mission)
end
"""


def _red_records(warsaw: str = "true") -> list[dict[str, str]]:
    return [
        _intercept_record("Red AFB", "sq-red", coalition="RED", warsawPactGci=warsaw)
    ]


def _load(
    harness: DcsPluginHarness,
    red: list[dict[str, str]],
    blue: list[dict[str, str]] | None = None,
    with_redgci: bool = True,
) -> Any:
    """Load both plugin files on a RED (and optionally BLUE) alert net."""
    bases = {r["airbaseName"] for r in red + (blue or [])}
    for base in sorted(bases):
        harness.add_airbase({"name": base, "x": 0.0, "z": 0.0, "elev": 100.0})
    for side, name in (("RED", "0041 | LION (EWR)"), ("BLUE", "0042 | ORCA (EWR)")):
        harness.add_group(
            {
                "name": name,
                "side": getattr(harness.side, side),
                "category": harness.category.GROUND,
                "units": [{"name": f"{name} radar", "type": "55G6"}],
            }
        )
    harness.set_retribution_config(plugin_options={})
    config = harness.lua.globals().dcsRetribution
    config.Intercept = harness.to_lua({"RED": red, "BLUE": blue or []})
    config.IADS = harness.to_lua(
        {
            "RED": {"Ewr": [{"dcsGroupName": "0041 | LION (EWR)"}]},
            "BLUE": {"Ewr": [{"dcsGroupName": "0042 | ORCA (EWR)"}]},
        }
    )
    harness.lua.execute(MOOSE_FAKE)
    if with_redgci:
        harness.lua.execute(REDGCI_FAKE)
    else:
        harness.lua.execute(REDGCI_FAKE.split("function RedGciTest.flight")[0])
        harness.lua.execute("REDGCI = nil; REDGCI2v2 = nil")
        harness.lua.execute(
            "function RedGciTest.flight"
            + REDGCI_FAKE.split("function RedGciTest.flight")[1]
        )
    tg = harness.lua.globals().InterceptTest
    for record in red + (blue or []):
        tg.statics[record["airbaseName"]] = True
        tg.templates[record["templatePrefix"]] = harness.to_lua(
            {"units": [{"skill": "Excellent", "onboard_num": "051"}]}
        )
    harness.load_plugin_script(REDGCI_PLUGIN)
    harness.load_plugin_script(PLUGIN)
    harness.advance_to(BUILD_DELAY_S + 1)
    harness.assert_no_lua_errors()
    gcis = tg.gcis
    index = 1
    while gcis[index] is not None:
        tg.start(gcis[index])
        index += 1
    if with_redgci:
        harness.assert_no_lua_errors()
    return tg


def _wing(harness: DcsPluginHarness, base: str) -> Any:
    tg = harness.lua.globals().InterceptTest
    index = 1
    while tg.gcis[index] is not None:
        entry = tg.gcis[index].wings[base]
        if entry is not None:
            return entry[1]
        index += 1
    raise AssertionError(f"no wing at {base}")


def _ctrls(harness: DcsPluginHarness) -> list[Any]:
    ctrls = harness.lua.globals().RedGciTest.ctrls
    return [ctrls[i] for i in range(1, len(ctrls) + 1)]


def _launch(
    harness: DcsPluginHarness, wing: Any, names: list[str], mission: Any
) -> list[Any]:
    rt = harness.lua.globals().RedGciTest
    flights = [rt.flight(name) for name in names]
    for flight in flights:
        rt.launch(wing, flight, mission)
    return flights


def test_a_red_pair_flies_as_one_warsaw_pact_flight() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    mission = rt.mission("Enforcer 1")
    _launch(harness, _wing(harness, "Red AFB"), ["MiG #1", "MiG #2"], mission)
    assert not _ctrls(harness), "handed over before the pair wait"
    harness.advance_to(BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1)
    harness.assert_no_lua_errors()
    pair = _ctrls(harness)[0]
    assert pair.kind == "pair"
    assert (pair.f1, pair.f2, pair.t1, pair.t2) == (
        "MiG #1",
        "MiG #2",
        "Enforcer 1",
        None,
    )
    assert pair.ai is True and pair.base == "Red AFB"
    assert pair.side == harness.side.RED
    assert pair.state == "Running"


def test_every_redgci_is_silent() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    _launch(harness, _wing(harness, "Red AFB"), ["MiG #1"], rt.mission("Enforcer 1"))
    harness.advance_to(BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1)
    single = _ctrls(harness)[0]
    assert single.kind == "single"
    assert single._msrs is None and single._srs_queue is None
    for method in (
        "_Transmit",
        "_TransmitPilot",
        "_ReturnChannelCall",
        "_SetupF10Menu",
    ):
        getattr(single, method)(single)
    assert rt.spoken == 0
    assert not harness.records("texts")
    harness.assert_no_lua_errors()


def test_three_jets_make_a_pair_and_a_single() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    _launch(
        harness, _wing(harness, "Red AFB"), ["A", "B", "C"], rt.mission("Enforcer 1")
    )
    harness.advance_to(BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1)
    top = [c for c in _ctrls(harness) if c.kind == "pair" or c.fighter == "C"]
    assert [c.kind for c in top] == ["pair", "single"]


def test_only_intercepts_are_taken() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    _launch(harness, _wing(harness, "Red AFB"), ["MiG #1"], rt.mission("x", "Alert5"))
    harness.advance_to(BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1)
    assert not _ctrls(harness)


def test_blue_and_unflagged_red_never_attach() -> None:
    harness = DcsPluginHarness()
    blue = [_intercept_record("Blue AFB", "sq-blue", warsawPactGci="true")]
    _load(harness, _red_records(warsaw="false"), blue=blue)
    for base in ("Red AFB", "Blue AFB"):
        assert _wing(harness, base).OnAfterFlightOnMission is None


def test_ops_ending_the_mission_stops_the_controller() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    mission = rt.mission("Enforcer 1")
    flights = _launch(harness, _wing(harness, "Red AFB"), ["MiG #1", "MiG #2"], mission)
    t = BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1
    harness.advance_to(t)
    pair = _ctrls(harness)[0]
    mission.over = True  # the leash, or the target died
    harness.advance_to(t + WATCH_INTERVAL_S + 1)
    harness.assert_no_lua_errors()
    assert pair._gci1.state == "Stopped" and pair._gci2.state == "Stopped"
    assert pair.state == "Stopped"
    assert [f.cancels for f in flights] == [0, 0], "Ops already ended it"


def test_a_returning_jet_is_released_and_its_wingman_flies_on() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    mission = rt.mission("Enforcer 1")
    flights = _launch(harness, _wing(harness, "Red AFB"), ["MiG #1", "MiG #2"], mission)
    t = BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1
    harness.advance_to(t)
    pair = _ctrls(harness)[0]
    flights[0].returning = True  # Ops low fuel
    harness.advance_to(t + WATCH_INTERVAL_S + 1)
    assert pair._gci1.state == "Stopped"
    assert pair._gci2.state == "Running"
    assert pair.state == "Running"


def test_a_controller_that_ends_first_hands_the_jet_back_once() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records())
    rt = harness.lua.globals().RedGciTest
    mission = rt.mission("Enforcer 1")
    flights = _launch(harness, _wing(harness, "Red AFB"), ["MiG #1"], mission)
    t = BUILD_DELAY_S + 1 + PAIR_WAIT_S + 1
    harness.advance_to(t)
    single = _ctrls(harness)[0]
    single.state = "Stopped"  # REDGCI ended it: bingo, escape or abort
    harness.advance_to(t + 3 * WATCH_INTERVAL_S + 1)
    harness.assert_no_lua_errors()
    assert flights[0].cancels == 1


def test_a_bundle_without_redgci_leaves_plain_intercepts() -> None:
    harness = DcsPluginHarness()
    _load(harness, _red_records(), with_redgci=False)
    assert _wing(harness, "Red AFB").OnAfterFlightOnMission is None
    errors = harness.records("errors")
    assert len(errors) == 1 and "no REDGCI" in str(errors[0])
