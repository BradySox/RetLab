"""Headless runtime checks for Growler and Prowler jamming and the shared SAM hold.

Randomness is pinned through math.random: 0.99 beats every ECCM resistance roll and
0.0 loses it. The harness models no DCS AI or missile flight.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.lua.harness import DcsPluginHarness

HOLD_LIB = "resources/plugins/base/sam_hold.lua"
PLUGIN = "resources/plugins/aeajamming/aea_jamming.lua"
NM = 1852.0
OPEN_FIRE, WEAPON_HOLD = 2, 4
RED, BLUE = 1, 2
MISSILE, RADAR_ACTIVE, INFRARED = 1, 3, 2


def _growler(name: str = "Zapper", players: tuple[str, ...] = ()) -> dict[str, Any]:
    units = [
        {
            "name": f"{name}-{i}",
            "id": 100 + i,
            "type": "EA-18G",
            "x": 0.0,
            "z": 0.0,
            "alt": 7000,
            "airborne": True,
            "playerName": player,
        }
        for i, player in enumerate(players or (None,), start=1)
    ]
    return {"name": name, "id": 7, "side": BLUE, "category": 0, "units": units}


def _sam(name: str = "SA-6", x_nm: float = 40.0, radars: int = 1) -> dict[str, Any]:
    return {
        "name": name,
        "side": RED,
        "category": 2,
        "units": [
            {
                "name": f"{name}-{i}",
                "id": 200 + i,
                "type": "Kub 1S91 str",
                "x": x_nm * NM,
                "z": 0.0,
                "attributes": {"SAM TR": True},
                "radar": True,
            }
            for i in range(1, radars + 1)
        ],
    }


def _entry(unit: str, **over: str) -> dict[str, str]:
    return {
        "unitName": unit,
        "loadout": "3xALQ99",
        "ai": "true",
        "gated": "false",
        "armed": "false",
        **over,
    }


def _load(*entries: dict[str, str], roll: float = 0.99) -> DcsPluginHarness:
    h = DcsPluginHarness()
    h.lua.execute(f"math.random = function() return {roll} end")
    config: dict[str, Any] = {
        "plugins": {"aeajamming": {"rangePct": 70, "missileDefeatPct": 50}}
    }
    if entries:
        config["aeaJammers"] = list(entries)
    h.lua.globals().dcsRetribution = h.to_lua(config)
    h.load_plugin_script(HOLD_LIB)
    h.load_plugin_script(PLUGIN)
    return h


def _light_up(h: DcsPluginHarness, sam: str = "SA-6", target: str = "Zapper-1") -> None:
    h.lua.execute(f'Unit.getByName("{sam}-1").radarTarget = Unit.getByName("{target}")')


def _roe(h: DcsPluginHarness, group: str = "SA-6") -> list[tuple[float, int]]:
    return [(o["t"], o["value"]) for o in h.records("options") if o["group"] == group]


def _held_at(h: DcsPluginHarness, group: str = "SA-6") -> bool:
    states = _roe(h, group)
    return bool(states) and states[-1][1] == WEAPON_HOLD


def _press(h: DcsPluginHarness, label: str, nth: int = 0) -> None:
    items = [m for m in h.records("menus") if m["path"] == label and m.get("fn")]
    items[nth]["fn"]()


def test_nothing_starts_without_jammers() -> None:
    h = _load()
    assert h.pending_scheduled() == 0


def test_ai_stays_quiet_until_a_radar_tracks_the_package() -> None:
    h = _load(_entry("Zapper-1"))
    h.add_group(_growler())
    h.add_group(_sam())
    h.advance_to(30)
    assert not _roe(h)

    _light_up(h)
    h.advance_to(40)
    assert _held_at(h)
    h.assert_no_lua_errors()


def test_ai_window_opens_at_join_and_closes_at_split() -> None:
    h = _load(_entry("Zapper-1", gated="true"))
    h.add_group(_growler())
    h.add_group(_sam())
    _light_up(h)
    h.advance_to(30)
    assert not _roe(h)

    h.lua.execute('AEA_SetArmed("Zapper-1", true)')
    h.advance_to(40)
    assert _roe(h)

    h.lua.execute('AEA_SetArmed("Zapper-1", false)')
    h.advance_to(75)
    before = len(_roe(h))
    h.advance_to(140)
    assert len(_roe(h)) == before
    assert not _held_at(h)
    h.assert_no_lua_errors()


def test_an_aircraft_spawned_past_join_is_already_armed() -> None:
    h = _load(_entry("Zapper-1", gated="true", armed="true"))
    h.add_group(_growler())
    h.add_group(_sam())
    _light_up(h)
    h.advance_to(20)
    assert _roe(h)


def test_a_resisted_pulse_holds_nothing() -> None:
    h = _load(_entry("Zapper-1"), roll=0.0)
    h.add_group(_growler())
    h.add_group(_sam())
    _light_up(h)
    h.advance_to(60)
    assert not _roe(h)


def test_out_of_range_sam_is_left_alone() -> None:
    h = _load(_entry("Zapper-1"))
    h.add_group(_growler())
    h.add_group(_sam(x_nm=80.0))
    _light_up(h)
    h.advance_to(60)
    assert not _roe(h)


@pytest.mark.parametrize("radars", [1, 3])
def test_four_jammers_still_leave_the_site_free_to_shoot(radars: int) -> None:
    names = ["A", "B", "C", "D"]
    h = _load(*[_entry(f"{n}-1") for n in names])
    for n in names:
        h.add_group(_growler(n))
    h.add_group(_sam(radars=radars))
    _light_up(h, target="A-1")

    free = held = longest_free = longest_held = 0
    for second in range(1, 301):
        h.advance_to(second)
        if _held_at(h):
            held, free = held + 1, 0
        else:
            free, held = free + 1, 0
        longest_held = max(longest_held, held)
        longest_free = max(longest_free, free)
    assert longest_held <= 31
    assert longest_free >= 19
    h.assert_no_lua_errors()


def test_a_dead_jammer_frees_the_site() -> None:
    h = _load(_entry("Zapper-1"))
    h.add_group(_growler())
    h.add_group(_sam())
    _light_up(h)
    h.advance_to(10)
    assert _held_at(h)
    h.update_unit("Zapper", {"exists": False})
    h.advance_to(45)
    assert not _held_at(h)


def _missile(h: DcsPluginHarness, guidance: int, side: int = RED) -> None:
    shooter, target = ("SA-6", "Zapper") if side == RED else ("Zapper", "SA-6")
    h.fire_shot(
        {
            "weapon": {
                "typeName": "missile",
                "x": 5 * NM,
                "z": 0.0,
                "alt": 7000,
                "category": MISSILE,
                "guidance": guidance,
            },
            "initiator": shooter,
            "target": target,
        }
    )


@pytest.mark.parametrize(
    "guidance, side, roll, destroyed",
    [
        (RADAR_ACTIVE, RED, 0.4, 1),
        (RADAR_ACTIVE, RED, 0.99, 0),
        (INFRARED, RED, 0.4, 0),
        (RADAR_ACTIVE, BLUE, 0.4, 0),
    ],
)
def test_only_enemy_radar_missiles_are_rolled(
    guidance: int, side: int, roll: float, destroyed: int
) -> None:
    h = _load(_entry("Zapper-1"), roll=roll)
    h.add_group(_growler())
    h.add_group(_sam())
    _light_up(h)
    h.advance_to(5)
    _missile(h, guidance, side)
    h.advance_to(30)
    assert len(h.records("weaponDestroys")) == destroyed
    h.assert_no_lua_errors()


def test_two_jammers_roll_a_missile_once() -> None:
    h = _load(_entry("A-1"), _entry("B-1"))
    h.add_group(_growler("A"))
    h.add_group(_growler("B"))
    h.add_group(_sam())
    _light_up(h, target="A-1")
    h.advance_to(6)
    # Alternating rolls: the first roll fails, so any second one would succeed.
    h.lua.execute(
        "local n = 0; math.random = function() n = n + 1; "
        "return n == 1 and 0.99 or 0.1 end"
    )
    h.lua.execute('Unit.getByName("SA-6-1").exists = false')
    h.fire_shot(
        {
            "weapon": {"x": 5 * NM, "z": 0.0, "category": 1, "guidance": 3},
            "target": "A",
        }
    )
    h.advance_to(30)
    assert not h.records("weaponDestroys")


def test_each_player_in_a_flight_gets_a_page() -> None:
    h = _load(_entry("Zapper-1", ai="false"), _entry("Zapper-2", ai="false"))
    h.add_group(_growler(players=("Flash", "Viper")))
    h.add_group(_sam())
    h.advance_to(5)
    pages = [m["path"] for m in h.records("menus")]
    assert "Flash" in pages and "Viper" in pages
    assert pages.count("AEA MENU") == 1  # not rebuilt every second

    assert not _roe(h)
    _press(h, "XMIT", nth=1)
    h.advance_to(12)
    assert _held_at(h)
    # Only the second crew is transmitting, so only that cockpit gets status lines.
    told = {t.get("unitId") for t in h.records("texts") if "XMIT |" in t["text"]}
    assert told == {102}
    h.assert_no_lua_errors()


def test_a_lone_player_gets_the_menu_directly() -> None:
    h = _load(_entry("Zapper-1", ai="false"))
    h.add_group(_growler(players=("Flash",)))
    h.advance_to(3)
    pages = [m["path"] for m in h.records("menus")]
    assert "JMRS" in pages and "Flash" not in pages


@pytest.mark.parametrize("side, z_nm", [("LEFT", -30.0), ("RIGHT", 30.0)])
def test_direction_bias_picks_the_named_side(side: str, z_nm: float) -> None:
    """Heading north, a site to the west is on the left."""
    h = _load(_entry("Zapper-1", ai="false", loadout="1xALQ99"))
    h.add_group(_growler(players=("Flash",)))
    for name, z in (("near-side", z_nm), ("far-side", -z_nm)):
        spec = _sam(name, x_nm=0.0)
        spec["units"][0]["z"] = z * NM
        h.add_group(spec)
    h.advance_to(2)
    _press(h, side)
    # One target only, so the bias alone decides.
    h.lua.execute(
        "local s = table.sort; table.sort = function(t, f) s(t, f); "
        "if t[1] and t[1].groupName then t[2] = nil end end"
    )
    _press(h, "XMIT")
    h.advance_to(12)
    assert _held_at(h, "near-side")
    assert not _roe(h, "far-side")
    h.assert_no_lua_errors()


def test_launch_warning_gives_a_compass_bearing() -> None:
    h = _load(_entry("Zapper-1", ai="false"))
    h.add_group(_growler(players=("Flash",)))
    h.add_group(_sam())
    h.advance_to(2)
    _press(h, "ON")
    h.fire_shot(
        {
            "weapon": {"x": 0.0, "z": 20 * NM, "category": 1, "guidance": 3},
            "initiator": "SA-6",
        }
    )
    warnings = [t["text"] for t in h.records("texts") if "MSL LAUNCH" in t["text"]]
    assert len(warnings) == 1 and "090" in warnings[0]  # due east


# -- the shared hold ----------------------------------------------------------


def _hold_harness() -> DcsPluginHarness:
    h = DcsPluginHarness()
    h.load_plugin_script(HOLD_LIB)
    h.add_group(_sam())
    h.lua.execute('site = Group.getByName("SA-6")')
    return h


def test_one_jammer_finishing_does_not_free_the_others_site() -> None:
    h = _hold_harness()
    h.lua.execute('SamHold.hold(site, "c130j"); SamHold.hold(site, "aeajamming", 5)')
    h.advance_to(20)
    assert _held_at(h)
    h.lua.execute('SamHold.release(site, "c130j")')
    assert not _held_at(h)
    h.advance_to(60)
    assert not _held_at(h)
    assert h.pending_scheduled() == 0


def test_a_timed_hold_ends_on_time() -> None:
    h = _hold_harness()
    h.lua.execute('SamHold.hold(site, "a", 5)')
    h.advance_to(5)
    assert _roe(h)[-1] == (5, OPEN_FIRE)


def test_a_running_hold_is_written_again_after_the_iads_clears_it() -> None:
    h = _hold_harness()
    h.lua.execute('SamHold.hold(site, "a", 60)')
    h.lua.execute("site:getController():setOption(0, 0)")
    h.advance_to(3)
    assert _held_at(h)


def test_releasing_a_site_never_held_leaves_its_roe_alone() -> None:
    h = _hold_harness()
    h.lua.execute('SamHold.release(site, "a")')
    assert not _roe(h)


def test_a_destroyed_site_is_dropped() -> None:
    h = _hold_harness()
    h.lua.execute('SamHold.hold(site, "a", 60); site.exists = false')
    h.advance_to(70)
    assert h.pending_scheduled() == 0
    h.assert_no_lua_errors()
