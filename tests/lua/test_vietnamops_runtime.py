"""Headless runtime smoke tests for the vietnamops Lua plugin.

First user of the lupa harness (tests/lua/harness.py): loads the real
resources/plugins/vietnamops/vietnamops-config.lua into a Lua 5.1 interpreter
against a faked DCS sandbox, drives the virtual mission clock, and asserts the
plugin's observable behavior -- the config gates, the Arc Light release logic,
and the flak envelope. These are the guarantees an in-game pass would
otherwise be the first to exercise.
"""

from __future__ import annotations

import math
from typing import Any

import pytest

from tests.lua.harness import DcsPluginHarness

PLUGIN = "resources/plugins/vietnamops/vietnamops-config.lua"

NM_TO_M = 1852
FT_TO_M = 0.3048
LB_TO_KG = 0.453592


@pytest.fixture
def harness() -> DcsPluginHarness:
    return DcsPluginHarness()


def bomber(
    harness: DcsPluginHarness, name: str, x: float, z: float, **unit: Any
) -> None:
    harness.add_group(
        {
            "name": name,
            "side": 2,  # BLUE
            "category": 0,  # AIRPLANE
            "units": [
                {
                    "name": f"{name}-1",
                    "type": "B-52H",
                    "x": x,
                    "z": z,
                    "alt": 9000,
                    "airborne": True,
                    **unit,
                }
            ],
        }
    )


class TestPluginGate:
    def test_inert_without_vietnam_ops_data(self, harness: DcsPluginHarness) -> None:
        """No VietnamOps table -> the plugin logs a skip and schedules nothing."""
        harness.lua.globals().dcsRetribution = harness.to_lua({"plugins": {}})
        harness.load_plugin_script(PLUGIN)
        assert harness.pending_scheduled() == 0
        assert any("skipping" in line for line in harness.records("infos"))
        harness.assert_no_lua_errors()

    def test_inert_with_empty_suite(self, harness: DcsPluginHarness) -> None:
        """VietnamOps present but every feature absent -> nothing arms."""
        harness.set_retribution_config(vietnam_ops={})
        harness.load_plugin_script(PLUGIN)
        assert harness.pending_scheduled() == 0
        harness.assert_no_lua_errors()


class TestArcLight:
    def strikes(self, group: str) -> dict[str, Any]:
        return {"arcLight": {"strikes": [{"group": group, "x": 0, "y": 0}]}}

    def test_carpet_fires_when_bomber_reaches_release_range(
        self, harness: DcsPluginHarness
    ) -> None:
        # Bomber 2 NM out, inside the default 3 NM release range, inbound the origin.
        bomber(harness, "ARCLIGHT", x=2 * NM_TO_M, z=0)
        harness.set_retribution_config(vietnam_ops=self.strikes("ARCLIGHT"))
        harness.load_plugin_script(PLUGIN)

        harness.advance_to(60)  # first poll at t=5; carpet walks over ~3.5 s

        explosions = harness.records("explosions")
        assert len(explosions) == 14 * 5, "the full 14x5 carpet should land"
        # Impacts carry the default 660 lb TNT power, converted to kg.
        assert explosions[0]["power"] == pytest.approx(660 * LB_TO_KG)
        # The carpet lands on the target, not on the bomber: every impact within
        # the carpet footprint (half of 6000 ft length + jitter) of the origin.
        reach = (6000 / 2) * FT_TO_M + 100
        for impact in explosions:
            assert math.hypot(impact["x"], impact["z"]) <= reach
        assert any("ARC LIGHT" in t["text"] for t in harness.records("texts"))
        harness.assert_no_lua_errors()

    def test_carpet_is_one_shot(self, harness: DcsPluginHarness) -> None:
        bomber(harness, "ARCLIGHT", x=2 * NM_TO_M, z=0)
        harness.set_retribution_config(vietnam_ops=self.strikes("ARCLIGHT"))
        harness.load_plugin_script(PLUGIN)

        harness.advance_to(600)  # many poll cycles

        assert len(harness.records("explosions")) == 14 * 5
        harness.assert_no_lua_errors()

    def test_no_carpet_outside_release_range(self, harness: DcsPluginHarness) -> None:
        bomber(harness, "ARCLIGHT", x=10 * NM_TO_M, z=0)
        harness.set_retribution_config(vietnam_ops=self.strikes("ARCLIGHT"))
        harness.load_plugin_script(PLUGIN)

        harness.advance_to(120)

        assert harness.records("explosions") == []
        harness.assert_no_lua_errors()

    def test_dead_bomber_never_fires(self, harness: DcsPluginHarness) -> None:
        """A bomber killed before the run-in must not release -- losses stay native."""
        bomber(harness, "ARCLIGHT", x=2 * NM_TO_M, z=0, life=0)
        harness.set_retribution_config(vietnam_ops=self.strikes("ARCLIGHT"))
        harness.load_plugin_script(PLUGIN)

        harness.advance_to(120)

        assert harness.records("explosions") == []
        harness.assert_no_lua_errors()

    def test_malformed_strike_entry_degrades_quietly(
        self, harness: DcsPluginHarness
    ) -> None:
        """A record without coordinates is skipped, never a scripting error."""
        harness.set_retribution_config(
            vietnam_ops={"arcLight": {"strikes": [{"group": "ARCLIGHT"}]}}
        )
        harness.load_plugin_script(PLUGIN)
        harness.advance_to(120)
        assert harness.records("explosions") == []
        harness.assert_no_lua_errors()


class TestFlakGauntlet:
    def arm(self, harness: DcsPluginHarness) -> None:
        harness.set_retribution_config(vietnam_ops={"flak": {"enabled": True}})
        harness.load_plugin_script(PLUGIN)

    def aaa_site(self, harness: DcsPluginHarness) -> None:
        harness.add_group(
            {
                "name": "RED-AAA",
                "side": 1,  # RED
                "category": 2,  # GROUND
                "units": [
                    {
                        "name": "RED-AAA-1",
                        "type": "ZU-23",
                        "x": 0,
                        "z": 0,
                        "attributes": {"AAA": True},
                    }
                ],
            }
        )

    def plane(self, harness: DcsPluginHarness, alt: float) -> None:
        harness.add_group(
            {
                "name": "BLUE-CAS",
                "side": 2,
                "category": 0,
                "units": [
                    {
                        "name": "BLUE-CAS-1",
                        "type": "A-1H",
                        "x": 1000,
                        "z": 0,
                        "alt": alt,
                        "airborne": True,
                        "velocity": {"x": 120, "y": 0, "z": 0},
                    }
                ],
            }
        )

    def test_aircraft_in_envelope_draws_bursts(self, harness: DcsPluginHarness) -> None:
        self.aaa_site(harness)
        self.plane(harness, alt=1500)  # ~5000 ft AGL, well inside the envelope
        self.arm(harness)

        harness.advance_to(30)  # several 2.5 s flak ticks

        bursts = harness.records("explosions")
        assert bursts, "an aircraft inside an alive gun's envelope must draw flak"
        # Barrage bursts scatter around the aircraft, never on it: each within the
        # loosest miss distance (1000 ft) + the 40 m altitude jitter of its position.
        for burst in bursts:
            offset = math.hypot(burst["x"] - 1000, burst["z"] - 0)
            assert offset <= 1000 * FT_TO_M * 1.4 + 1
        harness.assert_no_lua_errors()

    def test_aircraft_above_ceiling_is_safe(self, harness: DcsPluginHarness) -> None:
        self.aaa_site(harness)
        self.plane(harness, alt=6000)  # ~19700 ft, above the 15000 ft default ceiling
        self.arm(harness)

        harness.advance_to(30)

        assert harness.records("explosions") == []
        harness.assert_no_lua_errors()

    def test_no_guns_no_flak(self, harness: DcsPluginHarness) -> None:
        self.plane(harness, alt=1500)
        self.arm(harness)

        harness.advance_to(30)

        assert harness.records("explosions") == []
        harness.assert_no_lua_errors()

    def test_gun_killed_between_refreshes_stops_firing(
        self, harness: DcsPluginHarness
    ) -> None:
        """The tick range-tests cached gun POSITIONS (so the hot loop is arithmetic,
        not one DCS call per aircraft x gun), but liveness is still checked per tick
        on the guns that pass that test. A gun killed inside the 30 s cache window
        must go quiet immediately, not keep shooting until the next refresh."""
        self.aaa_site(harness)
        self.plane(harness, alt=1500)
        self.arm(harness)

        harness.advance_to(10)  # inside the first cache window
        assert harness.records("explosions"), "the live gun should be firing"

        harness.update_unit("RED-AAA", {"life": 0})
        before = len(harness.records("explosions"))
        harness.advance_to(25)  # several more ticks, still pre-refresh

        assert (
            len(harness.records("explosions")) == before
        ), "a dead gun must stop firing without waiting for the AAA cache refresh"
        harness.assert_no_lua_errors()

    def test_gun_added_after_load_fires_within_one_refresh_cycle(
        self, harness: DcsPluginHarness
    ) -> None:
        """Later sweeps read the ground groups in slices over AAA_REFRESH (30 s) and swap
        in on the last slice, so a gun that appears after load is shooting by ~33 s."""
        self.plane(harness, alt=1500)
        self.arm(harness)
        harness.advance_to(10)
        assert harness.records("explosions") == []

        self.aaa_site(harness)
        harness.advance_to(45)

        assert harness.records("explosions"), "the new gun should be firing by now"
        harness.assert_no_lua_errors()


GAGGLE = {
    "superGaggle": {
        "coalition": "BLUE",
        "countryId": "2",
        "outpost": {"name": "FOB Khe Sanh", "x": "20000", "y": "0"},
        "launch": {"x": "0", "y": "0"},
        "helo": {"type": "UH-1H", "names": ["SG-Helo-1", "SG-Helo-2"]},
        "suppressor": {
            "type": "F-4E-45MC",
            "names": ["SG-Sandy-1"],
            "payload": {
                "fuel": "5510.5",
                "flare": "30",
                "chaff": "120",
                "pylons": [
                    {"num": "1", "clsid": "{MK-82-SNAKEYE}"},
                    {"num": "9", "clsid": "{MK-82-SNAKEYE}"},
                ],
            },
        },
    }
}


def capture_spawns(harness: DcsPluginHarness) -> None:
    """Record the raw addGroup data (payload, route) the stub otherwise drops."""
    harness.lua.execute("""
        DcsHarness.spawnData = {}
        local stubAddGroup = coalition.addGroup
        coalition.addGroup = function(countryId, category, data)
            DcsHarness.spawnData[data.name] = data
            return stubAddGroup(countryId, category, data)
        end
        DcsHarness.countrySide = { [2] = coalition.side.BLUE }
        """)


class TestSuperGaggle:
    def test_suppressors_spawn_with_the_emitted_payload(
        self, harness: DcsPluginHarness
    ) -> None:
        capture_spawns(harness)
        harness.set_retribution_config(vietnam_ops=GAGGLE)
        harness.load_plugin_script(PLUGIN)
        harness.advance_to(700)  # past the launch delay and the Sandys' later start

        data = harness.lua.globals().DcsHarness.spawnData
        sandy = data["SuperGaggleSandy"]
        assert sandy is not None, "the suppressor flight must spawn"
        payload = sandy.units[1].payload
        assert payload is not None, "an addGroup unit with no payload flies unarmed"
        assert payload.pylons[1].CLSID == "{MK-82-SNAKEYE}"
        assert payload.pylons[9].CLSID == "{MK-82-SNAKEYE}"
        assert payload.fuel == 5510.5
        assert data["SuperGaggleHelos"].units[1].payload is None
        harness.assert_no_lua_errors()

    def test_sandys_launch_to_meet_the_helos_and_circle_the_outpost(
        self, harness: DcsPluginHarness
    ) -> None:
        """Test 72: at full speed the Sandys were home before the helos arrived."""
        capture_spawns(harness)
        harness.set_retribution_config(vietnam_ops=GAGGLE)
        harness.load_plugin_script(PLUGIN)
        harness.advance_to(605)
        data = harness.lua.globals().DcsHarness.spawnData
        assert data["SuperGaggleHelos"] is not None
        assert not data["SuperGaggleSandy"], "the Sandys wait for the helos"

        # 20 km: helos 353 s at 110 kt, Sandys 177 s at 220 kt, 120 s lead: 56 s later.
        harness.advance_to(650)
        assert not data["SuperGaggleSandy"]
        harness.advance_to(670)
        sandy = data["SuperGaggleSandy"]
        assert sandy is not None
        points = sandy.route.points
        assert abs(points[1].speed - 220 * 0.514444) < 0.01
        tasks = points[2].task.params.tasks
        assert tasks[1].id == "EngageTargetsInZone"
        assert tasks[1].params.x == 20000
        orbit = tasks[2]
        assert orbit.params.task.id == "Orbit"
        assert orbit.params.task.params.pattern == "Circle"
        assert orbit.params.stopCondition.userFlag == "SuperGaggleDone"
        harness.assert_no_lua_errors()


class TestNavalGunfire:
    def gun_ship(self, harness: DcsPluginHarness) -> None:
        harness.add_group(
            {
                "name": "BLUE-DD",
                "side": 2,
                "category": 3,  # SHIP
                "units": [
                    {
                        "name": "BLUE-DD-1",
                        "type": "USS_Arleigh_Burke_IIa",
                        "x": 5000,
                        "z": 0,
                    }
                ],
            }
        )

    def fire_command(self, harness: DcsPluginHarness) -> tuple[Any, Any]:
        for record in harness.records("menus"):
            if (
                isinstance(record, dict)
                and str(record.get("path", "")).startswith("Fire on last F10")
                and "fn" in record
            ):
                return record["fn"], record["arg"]
        raise AssertionError("no naval call-for-fire command registered")

    def test_fire_on_mark_ignores_the_plugins_own_marks(
        self, harness: DcsPluginHarness
    ) -> None:
        """The Super Gaggle mark (id 980001+) must not outrank the player's marker."""
        capture_spawns(harness)
        self.gun_ship(harness)
        harness.set_retribution_config(
            vietnam_ops={
                **GAGGLE,
                "navalGunfire": {"ships": [{"group": "BLUE-DD", "coalition": "BLUE"}]},
            },
            plugin_options={"vietnamops": {"ngfsAuto": False}},
        )
        harness.load_plugin_script(PLUGIN)
        harness.advance_to(620)

        gaggle_marks = [m for m in harness.records("marks") if m["id"] >= 980001]
        assert gaggle_marks, "the gaggle should have drawn its F10 mark"
        own = gaggle_marks[-1]
        harness.harness.markPanels = harness.to_lua(
            [
                {
                    "idx": 3,
                    "coalition": 2,
                    "initiator": {"name": "player"},
                    "pos": {"x": 9000.0, "y": 0, "z": 1500.0},
                },
                {
                    "idx": own["id"],
                    "coalition": 2,
                    "pos": {"x": own["x"], "y": 0, "z": own["z"]},
                },
            ]
        )
        fire, side = self.fire_command(harness)
        fire(side)

        tasks = harness.records("firedTasks")
        assert len(tasks) == 1
        assert (tasks[0]["x"], tasks[0]["y"]) == (9000.0, 1500.0)
        harness.assert_no_lua_errors()

    def test_fire_on_mark_ignores_script_marks(self, harness: DcsPluginHarness) -> None:
        """A newer mark with no initiator (a script's, e.g. the C-130J's emitter mark)
        is not a fire request; the player's own marker wins."""
        self.gun_ship(harness)
        harness.set_retribution_config(
            vietnam_ops={
                "navalGunfire": {"ships": [{"group": "BLUE-DD", "coalition": "BLUE"}]}
            },
            plugin_options={"vietnamops": {"ngfsAuto": False}},
        )
        harness.load_plugin_script(PLUGIN)
        harness.harness.markPanels = harness.to_lua(
            [
                {
                    "idx": 3,
                    "coalition": 2,
                    "initiator": {"name": "player"},
                    "pos": {"x": 9000.0, "y": 0, "z": 1500.0},
                },
                {
                    "idx": 50,
                    "coalition": 2,
                    "pos": {"x": 7000.0, "y": 0, "z": -2000.0},
                },
            ]
        )
        fire, side = self.fire_command(harness)
        fire(side)

        tasks = harness.records("firedTasks")
        assert len(tasks) == 1
        assert (tasks[0]["x"], tasks[0]["y"]) == (9000.0, 1500.0)
        harness.assert_no_lua_errors()

    def red_site(self, harness: DcsPluginHarness, name: str, x: float) -> None:
        harness.add_group(
            {
                "name": name,
                "side": 1,
                "category": 2,  # GROUND
                "units": [{"name": f"{name}-1", "type": "SNR_75V", "x": x, "z": 0}],
            }
        )

    def auto_fire_targets(
        self, harness: DcsPluginHarness, skip: list[dict[str, str]]
    ) -> list[tuple[Any, Any]]:
        self.gun_ship(harness)
        self.red_site(harness, "WHALE", 7000)
        self.red_site(harness, "CARP", 9000)
        harness.set_retribution_config(
            vietnam_ops={
                "navalGunfire": {
                    "ships": [{"group": "BLUE-DD", "coalition": "BLUE"}],
                    "skip": skip,
                }
            },
        )
        harness.load_plugin_script(PLUGIN)
        harness.advance_to(100)
        harness.assert_no_lua_errors()
        return [(t["x"], t["y"]) for t in harness.records("firedTasks")]

    def test_auto_fire_shells_the_nearest_site(self, harness: DcsPluginHarness) -> None:
        assert self.auto_fire_targets(harness, []) == [(7000.0, 0.0)]

    def test_auto_fire_skips_a_fragged_or_unseen_site(
        self, harness: DcsPluginHarness
    ) -> None:
        """Test 72: the battleship killed the SA-2 a DEAD package was fragged on."""
        skip = [{"group": "WHALE", "coalition": "BLUE"}]
        assert self.auto_fire_targets(harness, skip) == [(9000.0, 0.0)]

    def test_a_skip_for_the_other_side_does_not_hold_fire(
        self, harness: DcsPluginHarness
    ) -> None:
        skip = [{"group": "WHALE", "coalition": "RED"}]
        assert self.auto_fire_targets(harness, skip) == [(7000.0, 0.0)]
