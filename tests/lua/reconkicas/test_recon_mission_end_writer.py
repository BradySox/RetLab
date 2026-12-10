"""The base state writer carries the Recon/KICAS payload (§135).

The writer itself cannot open a file here, so this checks the two hooks it
uses: the payload builder and the finalize call at mission end.
"""

from __future__ import annotations

from tests.lua.harness import DcsPluginHarness

PLUGIN = "resources/plugins/base/dcs_retribution.lua"

_PRELUDE = """
os = nil
lfs = nil
json = { encode = function(_, t) return "{}" end }
"""


def _load() -> DcsPluginHarness:
    harness = DcsPluginHarness()
    harness.lua.execute(_PRELUDE)
    harness.load_plugin_script(PLUGIN)
    harness.harness.records.errors = harness.lua.table()
    return harness


def test_no_plugin_means_no_key() -> None:
    harness = _load()
    assert harness.lua.eval("recon_reporting_payload()") is None


def test_reports_and_collateral_ride_together() -> None:
    harness = _load()
    harness.lua.execute("""
        recon_reporting = { export = function()
            return { reports = { { site = "s1" } }, targeted_sorties = {} }
        end }
        collateral = { writer = function()
            return { results = { { victim_id = "v1" } } }
        end }
    """)
    payload = harness.to_python(harness.lua.eval("recon_reporting_payload()"))
    assert payload["reports"] == [{"site": "s1"}]
    assert payload["collateral"] == [{"victim_id": "v1"}]


def test_mission_end_finalizes_the_reports() -> None:
    harness = _load()
    harness.lua.execute("""
        finalized = false
        recon_reporting = {
            export = function() return {} end,
            finalize = function() finalized = true end,
        }
    """)
    harness.fire_event({"id": harness.lua.eval("world.event.S_EVENT_MISSION_END")})
    assert harness.lua.eval("finalized") is True
