from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from game.ato import FlightType
from game.data.units import UnitClass
from game.missiongenerator.luagenerator import LuaData
from game.missiongenerator.vietnamopsluadata import (
    HEAVY_BOMBER_DCS_IDS,
    populate_vietnam_ops_lua,
)
from game.theater import ControlPointType


def _flight(dcs_id: str, flight_type: FlightType, group_name: str) -> Any:
    """A duck-typed FlightData with just the fields the Arc Light emitter reads."""
    return SimpleNamespace(
        flight_type=flight_type,
        aircraft_type=SimpleNamespace(dcs_unit_type=SimpleNamespace(id=dcs_id)),
        group_name=group_name,
        package=SimpleNamespace(
            target=SimpleNamespace(position=SimpleNamespace(x=1000.0, y=2000.0))
        ),
    )


def _ship_go(group_name: str, unit_class: UnitClass, color: str) -> Any:
    """A duck-typed naval TheaterGroundObject for the NGFS emitter."""
    unit = SimpleNamespace(unit_type=SimpleNamespace(unit_class=unit_class))
    group = SimpleNamespace(group_name=group_name, units=[unit])
    return SimpleNamespace(groups=[group], faction_color=color)


def _emit(
    flights: list[Any],
    arc_light: bool = False,
    flak: bool = False,
    ngfs: bool = False,
    ground_objects: list[Any] | None = None,
    control_points: list[Any] | None = None,
    fronts: list[Any] | None = None,
    coalitions: list[Any] | None = None,
    super_gaggle: bool = False,
    fac: bool = False,
    snake_nape: bool = False,
    super_gaggle_commitment: Any | None = None,
) -> str:
    root = LuaData("dcsRetribution")
    game = SimpleNamespace(
        settings=SimpleNamespace(
            vietnam_arc_light=arc_light,
            vietnam_flak_gauntlet=flak,
            vietnam_naval_gunfire=ngfs,
            vietnam_super_gaggle=super_gaggle,
            vietnam_fac_marking=fac,
            vietnam_snake_and_nape=snake_nape,
            restrict_weapons_by_date=False,
        ),
        theater=SimpleNamespace(
            ground_objects=ground_objects or [],
            controlpoints=control_points or [],
            conflicts=lambda: list(fronts or []),
        ),
        coalitions=coalitions or [],
        # §37: the gaggle spawns under the BLUE faction country (Lua countryId).
        blue=SimpleNamespace(
            faction=SimpleNamespace(country=SimpleNamespace(id=2))  # USA
        ),
        # §37: the emitter reads the planned gaggle off the game, not geography.
        super_gaggle_commitment=super_gaggle_commitment,
    )
    mission_data = SimpleNamespace(flights=flights)
    populate_vietnam_ops_lua(root, game, mission_data)  # type: ignore[arg-type]
    return root.create_operations_lua()


def _front() -> Any:
    # Distance-to-front is faked as the point's |x|, so a smaller-x corridor is "nearer".
    return SimpleNamespace(
        position=SimpleNamespace(distance_to_point=lambda pt: abs(pt.x))
    )


def test_arc_light_matches_only_heavy_bomber_strike() -> None:
    flights = [
        _flight("B-52H", FlightType.STRIKE, "Arc Light B-52"),
        _flight("F-4E", FlightType.STRIKE, "Tac Strike Phantom"),
        _flight("B-52H", FlightType.BARCAP, "Bomber Not Striking"),
    ]
    lua = _emit(flights, arc_light=True)
    assert "VietnamOps" in lua
    assert "arcLight" in lua
    assert "Arc Light B-52" in lua
    # A tactical striker and a non-Strike bomber are never carpeted.
    assert "Tac Strike Phantom" not in lua
    assert "Bomber Not Striking" not in lua


def test_no_node_when_all_features_off() -> None:
    flights = [_flight("B-52H", FlightType.STRIKE, "Arc Light B-52")]
    lua = _emit(flights, arc_light=False, flak=False)
    assert "VietnamOps" not in lua


def test_flak_marker_emitted_when_on() -> None:
    lua = _emit([], arc_light=False, flak=True)
    assert "VietnamOps" in lua
    assert "flak" in lua
    assert "enabled" in lua


def test_flak_and_arc_light_are_independent() -> None:
    # Flak on, Arc Light off: a flak node, no arcLight node.
    lua = _emit([], arc_light=False, flak=True)
    assert "flak" in lua
    assert "arcLight" not in lua


def test_fac_marker_emitted_when_on() -> None:
    lua = _emit([], fac=True)
    assert "VietnamOps" in lua
    assert "fac" in lua
    assert "enabled" in lua


def test_fac_off_no_node() -> None:
    lua = _emit([], fac=False)
    assert "VietnamOps" not in lua


def test_fac_is_independent_of_flak() -> None:
    # FAC on, flak off: a fac node, no flak node (the on-markers don't leak into each other).
    lua = _emit([], fac=True)
    assert "fac" in lua
    assert "flak" not in lua


def test_snake_nape_marker_emitted_when_on() -> None:
    lua = _emit([], snake_nape=True)
    assert "VietnamOps" in lua
    assert "snakeNape" in lua
    assert "enabled" in lua


def test_snake_nape_off_no_node() -> None:
    lua = _emit([], snake_nape=False)
    assert "VietnamOps" not in lua


def test_snake_nape_is_independent_of_fac() -> None:
    # Snake-and-nape on, FAC off: a snakeNape node, no fac node (on-markers don't leak).
    lua = _emit([], snake_nape=True)
    assert "snakeNape" in lua
    assert "fac" not in lua


def test_no_arclight_record_without_eligible_bombers() -> None:
    flights = [_flight("F-4E", FlightType.STRIKE, "Tac Strike Phantom")]
    lua = _emit(flights, arc_light=True)
    assert "arcLight" not in lua


def test_b52h_is_a_recognised_heavy_bomber() -> None:
    assert "B-52H" in HEAVY_BOMBER_DCS_IDS


def test_naval_gunfire_emits_gun_ships_with_coalition() -> None:
    gos = [
        _ship_go("New Jersey", UnitClass.DESTROYER, "BLUE"),
        _ship_go("Oklahoma City", UnitClass.CRUISER, "BLUE"),
        # A carrier is not a gun ship and must not be emitted.
        _ship_go("CV Carrier", UnitClass.AIRCRAFT_CARRIER, "BLUE"),
    ]
    lua = _emit([], ngfs=True, ground_objects=gos)
    assert "navalGunfire" in lua
    assert "New Jersey" in lua
    assert "Oklahoma City" in lua
    assert "CV Carrier" not in lua
    assert "BLUE" in lua


def test_naval_gunfire_off_no_node() -> None:
    gos = [_ship_go("New Jersey", UnitClass.DESTROYER, "BLUE")]
    lua = _emit([], ngfs=False, ground_objects=gos)
    assert "navalGunfire" not in lua


def test_naval_gunfire_no_node_without_gun_ships() -> None:
    gos = [_ship_go("CV Carrier", UnitClass.AIRCRAFT_CARRIER, "BLUE")]
    lua = _emit([], ngfs=True, ground_objects=gos)
    assert "navalGunfire" not in lua


# Convoy interdiction (§35) no longer emits a Lua node -- it creates a real, tracked enemy
# convoy in the force model instead of a phantom runtime column. Its coverage now lives in
# tests/retlab/test_vietnam_convoy.py; the emitter must never emit a "convoy" node.
def test_convoy_never_emits_a_lua_node() -> None:
    # Even with the toggle on (via another suite feature present), no convoy sub-node exists.
    lua = _emit([], flak=True)
    assert "convoy" not in lua


class _GeoPoint:
    """A point that can measure distance to another point (for the launch-field pick)."""

    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def distance_to_point(self, other: "_GeoPoint") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


class _Field:
    """A hashable duck-typed airfield/FARP/FOB ControlPoint for the Super Gaggle emitter.

    Hashable like ``_CP`` (SimpleNamespace is not); the emitter measures
    ``position.distance_to_point`` when picking the launch field, so the position is a
    ``_GeoPoint``.
    """

    def __init__(
        self,
        name: str,
        cptype: ControlPointType,
        captured: Any,
        x: float,
        y: float = 0.0,
    ) -> None:
        self.full_name = name
        self.cptype = cptype
        self.captured = captured
        self.position = _GeoPoint(x, y)


def _field(
    name: str, cptype: ControlPointType, captured: Any, x: float, y: float = 0.0
) -> _Field:
    return _Field(name, cptype, captured, x, y)


# The Super Gaggle geography + squadron selection now live in game/retlab/super_gaggle.py
# (plan_super_gaggle), tested in tests/retlab/test_super_gaggle.py. The emitter just
# serializes the planned commitment off the game -- so it emits a node iff one was planned.
def _commitment() -> Any:
    return SimpleNamespace(
        outpost_name="Hill 861",
        outpost_x=1000.0,
        outpost_y=2000.0,
        launch_x=3000.0,
        launch_y=4000.0,
        helo_type="UH-1H",
        helo_unit_names=["SuperGaggle-T3-Helo-1", "SuperGaggle-T3-Helo-2"],
        supp_squadron_id=None,
        supp_type="A-4E-C",
        supp_unit_names=["SuperGaggle-T3-Sandy-1"],
    )


def test_super_gaggle_no_node_without_a_commitment() -> None:
    # No planned gaggle (feature off / no plannable run) -> no node, even with the toggle on.
    lua = _emit([], super_gaggle=True, super_gaggle_commitment=None)
    assert "superGaggle" not in lua


def test_super_gaggle_emits_the_committed_run() -> None:
    lua = _emit([], super_gaggle=True, super_gaggle_commitment=_commitment())
    assert "VietnamOps" in lua
    assert "superGaggle" in lua
    assert "Hill 861" in lua  # the besieged outpost
    assert "BLUE" in lua  # the friendly resupply coalition
    # The spawn country: the BLUE faction country id, so the plugin never falls
    # back to its hardcoded USA default (which spawns NEUTRAL for other factions).
    assert "countryId" in lua
    assert '"2"' in lua
    # The exact per-airframe unit names are emitted so a killed name maps back to a squadron.
    assert "SuperGaggle-T3-Helo-1" in lua
    assert "SuperGaggle-T3-Helo-2" in lua
    assert "UH-1H" in lua  # the real helo squadron's aircraft type
    assert "SuperGaggle-T3-Sandy-1" in lua  # the committed suppressor airframe
    assert "A-4E-C" in lua


def test_super_gaggle_emits_helos_without_a_suppressor() -> None:
    commit = _commitment()
    commit.supp_type = None
    commit.supp_unit_names = []
    lua = _emit([], super_gaggle=True, super_gaggle_commitment=commit)
    assert "superGaggle" in lua
    assert "SuperGaggle-T3-Helo-1" in lua
    assert "suppressor" not in lua  # no suppressor sub-node when none was committed


def test_super_gaggle_suppressors_carry_their_squadrons_cas_fit(
    monkeypatch: Any,
) -> None:
    # addGroup mounts nothing without a payload, so the emitter must send the fit.
    from dcs.planes import F_4E_45MC

    from game.retlab import super_gaggle

    squadron = SimpleNamespace(aircraft=SimpleNamespace(dcs_unit_type=F_4E_45MC))
    monkeypatch.setattr(super_gaggle, "squadron_by_id", lambda game, sid: squadron)
    commit = _commitment()
    commit.supp_squadron_id = "sq-1"
    commit.supp_type = "F-4E-45MC"

    lua = _emit([], super_gaggle=True, super_gaggle_commitment=commit)
    assert "payload" in lua
    assert f'fuel = "{F_4E_45MC.fuel_max}"' in lua
    assert "clsid" in lua


def test_super_gaggle_payload_skipped_when_the_squadron_is_gone(
    monkeypatch: Any,
) -> None:
    from game.retlab import super_gaggle

    monkeypatch.setattr(super_gaggle, "squadron_by_id", lambda game, sid: None)
    commit = _commitment()
    commit.supp_squadron_id = "sq-1"
    lua = _emit([], super_gaggle=True, super_gaggle_commitment=commit)
    assert "SuperGaggle-T3-Sandy-1" in lua
    assert "payload" not in lua


def _site_go(group_name: str, color: str, hidden: bool = False) -> Any:
    """A duck-typed land site for the bombardment skip list."""
    return SimpleNamespace(
        groups=[SimpleNamespace(group_name=group_name, units=[])],
        faction_color=color,
        hidden_on_player_map=lambda viewer: hidden,
    )


def _emit_with_packages(gos: list[Any], blue: list[Any], red: list[Any]) -> str:
    from game.missiongenerator.vietnamopsluadata import _populate_naval_gunfire

    root = LuaData("dcsRetribution")
    vietnam = root.add_item("VietnamOps")
    game = SimpleNamespace(
        theater=SimpleNamespace(ground_objects=gos),
        blue=SimpleNamespace(
            ato=SimpleNamespace(packages=[SimpleNamespace(target=t) for t in blue])
        ),
        red=SimpleNamespace(
            ato=SimpleNamespace(packages=[SimpleNamespace(target=t) for t in red])
        ),
    )
    _populate_naval_gunfire(vietnam, game)  # type: ignore[arg-type]
    return root.create_operations_lua()


def test_naval_gunfire_skips_package_targets_and_unseen_sites() -> None:
    # Test 72: the battleship shelled the SA-2 a DEAD package was fragged on.
    whale = _site_go("WHALE (SAM)", "RED")
    hidden_cp = _site_go("HQ (Command Post)", "RED", hidden=True)
    open_site = _site_go("CARP (Armor Group)", "RED")
    blue_fob = _site_go("Con Thien (FOB)", "BLUE")
    gos = [
        _ship_go("New Jersey", UnitClass.DESTROYER, "BLUE"),
        whale,
        hidden_cp,
        open_site,
        blue_fob,
    ]
    lua = _emit_with_packages(gos, blue=[whale], red=[blue_fob])
    assert "skip" in lua
    assert "WHALE (SAM)" in lua
    assert "HQ (Command Post)" in lua
    assert "Con Thien (FOB)" in lua
    assert "CARP (Armor Group)" not in lua


def test_naval_gunfire_no_skip_node_when_nothing_to_skip() -> None:
    gos = [
        _ship_go("New Jersey", UnitClass.DESTROYER, "BLUE"),
        _site_go("CARP (Armor Group)", "RED"),
    ]
    lua = _emit_with_packages(gos, blue=[], red=[])
    assert "navalGunfire" in lua
    assert "skip" not in lua
