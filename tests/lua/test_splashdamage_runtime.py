"""Headless runtime check for the Splash Damage plugin (splashdamage3).

Pins two fixes in RetLab's tuned copy:
- the napalm flag is per shot, so a Mk-77 drop no longer makes every later shot
  (SAMs, air-to-air missiles, artillery) a tracked weapon;
- the altitude gate: no pre-impact sphere searches while a store is above
  ``track_pre_explosion_agl_limit``, as in the author's 3.4.5.

The shared stubs carry no world.searchObjects, Object.Category or weapon
orientation, so this module adds a minimal fake of each that counts searches.
"""

from __future__ import annotations

from typing import Any

from tests.lua.harness import DcsPluginHarness

PLUGIN = "resources/plugins/splashdamage3/Splash_Damage_3.4.2_RetLab.lua"

PRELUDE = """
Object = Object or {}
Object.Category = { UNIT = 1, WEAPON = 2, STATIC = 3, BASE = 4, SCENERY = 5, CARGO = 6 }
world.VolumeType = { SEGMENT = 0, BOX = 1, SPHERE = 2, PYRAMID = 3 }
SplashSearches = 0
world.searchObjects = function(_, _, _)
    SplashSearches = SplashSearches + 1
    return 0
end
net = net or { get_player_list = function() return {} end, get_player_info = function() return nil end }
local nextWeaponId = 1000
local makeWeapon = DcsHarness.makeWeapon
DcsHarness.makeWeapon = function(spec)
    local w = makeWeapon(spec)
    nextWeaponId = nextWeaponId + 1
    w.id_ = nextWeaponId
    w.getCategory = function(self) return spec.category or Weapon.Category.BOMB end
    w.getPosition = function(self)
        return { p = self:getPoint(), x = { x = 0, y = -1, z = 0 } }
    end
    local getDesc = w.getDesc
    w.getDesc = function(self)
        local d = getDesc(self)
        d.category = spec.category or Weapon.Category.BOMB
        d.MissileCategory = spec.missileCategory
        return d
    end
    return w
end
"""


def _shooter(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "side": 2,
        "category": 0,
        "units": [
            {
                "name": name + "-1",
                "type": "F-4E-45MC",
                "x": 0.0,
                "z": 0.0,
                "alt": 3000,
                "airborne": True,
            }
        ],
    }


def _harness() -> DcsPluginHarness:
    h = DcsPluginHarness()
    h.lua.execute(PRELUDE)
    h.set_retribution_config()
    h.load_plugin_script(PLUGIN)
    h.add_group(_shooter("Uzi"))
    return h


def _tracked_types(h: DcsPluginHarness) -> list[str]:
    tracked = h.lua.globals().tracked_weapons
    return sorted(str(data.name) for data in tracked.values())


def test_plugin_loads_and_tracks_a_known_bomb() -> None:
    h = _harness()
    h.fire_shot(
        {
            "weapon": {"typeName": "Mk_82", "x": 0, "z": 0, "alt": 500},
            "initiator": "Uzi",
        }
    )
    assert _tracked_types(h) == ["Mk_82"]
    h.assert_no_lua_errors()


def test_napalm_drop_does_not_make_later_shots_tracked() -> None:
    h = _harness()
    h.fire_shot(
        {
            "weapon": {"typeName": "MK77mod0-WPN", "x": 0, "z": 0, "alt": 100},
            "initiator": "Uzi",
        }
    )
    # A SAM missile is in no splash table and must never be tracked.
    h.fire_shot(
        {
            "weapon": {
                "typeName": "SA48N6E2",
                "x": 0,
                "z": 0,
                "alt": 100,
                "category": 1,
                "missileCategory": 2,
            },
            "initiator": "Uzi",
        }
    )
    assert _tracked_types(h) == ["MK77mod0-WPN"]
    h.assert_no_lua_errors()


def test_no_pre_impact_scans_while_the_bomb_is_high() -> None:
    h = _harness()
    h.fire_shot(
        {
            "weapon": {
                "typeName": "Mk_82",
                "x": 0,
                "z": 0,
                "alt": 6000,
                "velocity": {"x": 0, "y": -200, "z": 0},
            },
            "initiator": "Uzi",
        }
    )
    h.advance_to(2.0)  # still above 5,000 m
    assert h.lua.globals().SplashSearches == 0
    h.advance_to(27.0)  # below the 1,000 m limit from 25 s
    assert h.lua.globals().SplashSearches > 0
    h.assert_no_lua_errors()


def test_low_release_is_scanned_from_the_first_tick() -> None:
    h = _harness()
    h.fire_shot(
        {
            "weapon": {"typeName": "Mk_82", "x": 0, "z": 0, "alt": 150},
            "initiator": "Uzi",
        }
    )
    h.advance_to(0.5)
    assert h.lua.globals().SplashSearches > 0
    h.assert_no_lua_errors()


def test_impact_still_detonates_with_the_tuned_power() -> None:
    h = _harness()
    h.fire_shot(
        {
            "weapon": {
                "typeName": "Mk_82",
                "x": 0,
                "z": 0,
                "alt": 150,
                "vanishAt": 0.35,
            },
            "initiator": "Uzi",
        }
    )
    h.advance_to(1.0)
    powers = [e["power"] for e in h.records("explosions")]
    assert powers and abs(powers[0] - 85 * 0.6) < 1e-6  # Mk_82 85 x overall_scaling 0.6
    h.assert_no_lua_errors()


def test_weapons_added_from_the_authors_table() -> None:
    table = _harness().lua.globals().explTable
    for name in ("AGM_62_I", "AGM_62_II", "AGM_65A", "AGM_65B", "Mk_83AIR", "GBU_24E"):
        assert table[name] is not None, name
    # Same warhead as a weapon already in our tuned table: same value.
    assert table["Mk_84AIR"].explosive == table["Mk_84"].explosive
    assert table["GBU_24E"].explosive == table["GBU_24"].explosive
    assert table["KAB_500L"].explosive == table["KAB_500"].explosive


SHIP_HIT = """
local ship = Unit.getByName("Frigate-1")
ship.emissionLog = {}
function ship:enableEmission(on) table.insert(self.emissionLog, on) end
DcsHarness.fireEvent({
    id = world.event.S_EVENT_HIT,
    target = ship,
    weapon = DcsHarness.makeWeapon({ typeName = WEAPON_TYPE, x = 0, z = 0, alt = 10 }),
})
return #ship.emissionLog, ship.emissionLog[1]
"""


def _ship_hit(weapon_type: str, category: int) -> tuple[int, Any]:
    h = _harness()
    h.add_group(
        {
            "name": "Frigate",
            "side": 1,
            "category": category,
            "units": [{"name": "Frigate-1", "type": "PERRY", "x": 0.0, "z": 0.0}],
        }
    )
    h.lua.globals().WEAPON_TYPE = weapon_type
    count, first = h.lua.execute(SHIP_HIT)
    h.assert_no_lua_errors()
    return count, first


def test_anti_radiation_hit_turns_a_ship_radar_off() -> None:
    assert _ship_hit("AGM_88C", 3) == (1, False)  # Unit.Category.SHIP


def test_other_hits_leave_the_radar_alone() -> None:
    assert _ship_hit("AGM_84D", 3) == (0, None)  # anti-ship missile on a ship
    assert _ship_hit("AGM_88C", 2) == (0, None)  # HARM on a ground radar
