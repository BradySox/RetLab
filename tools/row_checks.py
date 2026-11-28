"""Run in-game-pass rows that need no DCS, against a real shipped campaign.

Each check builds a fresh game from a campaign yaml (`_campaign_game.build_game`),
drives the real planner, and compares what it produced with the row's pass line.
A unit test with fakes is not evidence here: the logic behind every row is already
unit-tested, and the row owes the real run.

    python tools/row_checks.py            # every check
    python tools/row_checks.py B188       # the named rows

A row that passes is graded `◇ AUTO-PASS` by hand, with the printed evidence.
Exit 1 when any check fails.
"""

from __future__ import annotations

import logging
import random
import sys
from typing import Any, Callable

from _campaign_game import build_game

Check = Callable[[], list[str]]

#: Has a carrier and an LHA steaming together, a land front and deep targets.
CARRIER_CAMPAIGN = "syria_TheLongRoadToH3"
#: Airfields on both sides close together, flyable jets on each.
PARKING_CAMPAIGN = "syria_TheLongRoadToH3"


def _replan(game: Any) -> None:
    from game.sim import GameUpdateEvents

    random.seed(414)
    game.initialize_turn(GameUpdateEvents(), for_red=True, for_blue=True)


def _tasks(game: Any, coalition: str) -> list[str]:
    ato = getattr(game, coalition).ato
    return [p.primary_task.value for p in ato.packages if p.primary_task]


def check_b6() -> list[str]:
    """Red's offense loosens and thins as its command posts die; its defense holds."""
    import random

    from game.retlab import c2_decapitation as c2
    from game.sim import GameUpdateEvents
    from game.theater.player import Player

    game = build_game("red_tide")
    assert game.settings.c2_decapitation_effects, "Red Tide no longer presets it"
    defensive = {"BARCAP", "AEW&C", "Refueling", "CAS"}

    def plan(seed: int) -> list[tuple[str, str]]:
        random.seed(seed)
        game.initialize_turn(GameUpdateEvents(), for_red=True, for_blue=False)
        return [(p.primary_task.value, p.target.name) for p in game.red.ato.packages]

    def split(packages: list[tuple[str, str]]) -> tuple[list[Any], list[Any]]:
        return (
            sorted(p for p in packages if p[0] in defensive),
            [p for p in packages if p[0] not in defensive],
        )

    # Squadron availability has its own randomness, so plans are compared seed
    # for seed; the target order is the planner's and does not move.
    seeds = (1, 2, 3)
    intact = [plan(seed) for seed in seeds]
    offense = split(intact[0])[1]

    posts = [
        tgo
        for cp in game.theater.controlpoints
        if cp.captured is Player.RED
        for tgo in cp.ground_objects
        if tgo.category == c2.C2_CATEGORY
    ]
    assert len(posts) >= 6, f"Red Tide fields {len(posts)} command posts"
    # Blue has found four of them, as an engagement would; two of those and four
    # it never found are destroyed.
    for tgo in posts[:4]:
        tgo.discovered_by_player = True
    for tgo in posts[2:8]:
        for group in tgo.groups:
            for unit in group.units:
                unit.alive = False
    cap = c2.offensive_package_cap(game.red, game.theater, game.settings)
    line = c2.c2_status_line(game, Player.RED)
    known_alive = 2
    assert line == f"{known_alive}/4 known command posts operational", line

    after = [plan(seed) for seed in seeds]
    for before, now in zip(intact, after):
        assert split(now)[0] == split(before)[0], "red's defense changed with its HQs"
        assert len(split(now)[1]) <= (cap or 0), f"offense over the cap {cap}"
    loosened = [
        s
        for s, before, now in zip(seeds, intact, after)
        if split(now)[1] != split(before)[1]
    ]
    assert loosened, "red's offense is unchanged after the kill"

    game.settings.c2_decapitation_effects = False
    off = plan(1)
    assert off == intact[0], "with the setting off the plan still changed"
    return [
        f"intact, seed 1: offense {offense}",
        f"{len(posts) - 6}/{len(posts)} posts left alive: cap {cap}, "
        f"offense per seed {[split(p)[1] for p in after]}",
        f"defense identical to the intact plan, seed for seed: {split(intact[0])[0]}",
        f"SITREP line: {line}",
        "setting off with the posts dead: the intact plan",
    ]


def check_b19() -> list[str]:
    """Weather-aware planning: a storm puts front-line attack behind the deep work."""
    from game.weather.weather import ClearSkies, Thunderstorm

    game = build_game(CARRIER_CAMPAIGN)
    conditions = game.conditions
    args = (
        game.theater.seasonal_conditions,
        conditions.start_time.date(),
        conditions.time_of_day,
    )
    front = {"CAS", "BAI", "Armed Recon"}
    plans: dict[tuple[str, bool], dict[str, list[str]]] = {}
    for name, weather in (("clear", ClearSkies(*args)), ("storm", Thunderstorm(*args))):
        for enabled in (False, True):
            conditions.weather = weather
            game.settings.weather_aware_planning = enabled
            _replan(game)
            plans[name, enabled] = {s: _tasks(game, s) for s in ("blue", "red")}

    stock = plans["clear", False]
    assert plans["clear", True] == stock, "a clear-sky plan changes with the setting"
    assert plans["storm", False] == stock, "a storm changes the plan with it off"
    stormy = plans["storm", True]
    evidence = []
    for side in ("blue", "red"):
        assert front & set(stock[side]), f"{side} plans no front-line attack when clear"
        assert stormy[side] != stock[side], f"the storm left {side}'s plan alone"
        seen_front = False
        for task in stormy[side]:
            seen_front = seen_front or task in front
            deep = task in {"Strike", "DEAD", "Anti-ship", "OCA/Runway", "OCA/Aircraft"}
            assert not (seen_front and deep), f"{side}: {task} planned after CAS or BAI"
        evidence.append(f"{side} clear or setting off: {stock[side]}")
        evidence.append(f"{side} thunderstorm, setting on: {stormy[side]}")
    return evidence


def check_b65() -> list[str]:
    """A cut-off base recovers no strength, an air-supplied one a quarter; retaken, full."""
    import random

    import game.persistency as persistency
    from game.sim import GameUpdateEvents
    from game.theater.player import Player
    from game.theater.supply import supply_statuses

    persistency.autosave = lambda game: None
    game = build_game("Abchazian Blitz")
    named = game.theater.control_point_named
    # Red taking these two FARPs cuts Enguri Dam off and leaves Sukhumi air only.
    cuts = ("Zugdidi FARP", "Ochamchire FARP")
    watch = {"Enguri Dam": 0.0, "Sukhumi-Babushara": 0.05, "Senaki-Kolkhi": 0.2}

    def read() -> dict[str, tuple[str, float]]:
        status = supply_statuses(
            list(game.theater.player_points()), game.blue.transit_network
        )
        return {
            n: (status[named(n)].name, round(named(n).base.strength, 2)) for n in watch
        }

    def flip(side: Player) -> None:
        for name in cuts:
            named(name).capture(game, GameUpdateEvents(), side)
        game.blue.update_transit_network()
        game.red.update_transit_network()

    for name in watch:
        named(name).base.strength = 0.4
    flip(Player.RED)
    rows = [f"cut: {read()}"]
    for turn in (1, 2):
        before = read()
        random.seed(turn)
        game.pass_turn()
        after = read()
        for name, gain in watch.items():
            got = round(after[name][1] - before[name][1], 2)
            assert got == gain, f"turn {turn}: {name} {after[name][0]} gained {got}"
        rows.append(f"turn {turn}: {after}")
    flip(Player.BLUE)
    before = read()
    random.seed(3)
    game.pass_turn()
    after = read()
    gained = round(after["Enguri Dam"][1] - before["Enguri Dam"][1], 2)
    assert after["Enguri Dam"][0] == "SUPPLIED" and gained == 0.2, after
    rows.append(f"retaken, one turn: {after}")
    return rows


def check_b92() -> list[str]:
    """A marker outside every zone belongs to the base it sits next to (Desert Trident)."""
    import tempfile
    from pathlib import Path

    import dcs

    from game.missiongenerator import MissionGenerator
    from game.sim.missionsimulation import MissionSimulation
    from game.utils import meters

    game = build_game("operation_desert_trident")
    bases = {cp.name: cp for cp in game.theater.controlpoints}
    near, far = bases["King Abdullah II"], bases["Ben Gurion"]
    assert near.captured != far.captured, "the two bases are on one side"

    def nm(a: Any, b: Any) -> float:
        return meters(a.position.distance_to_point(b.position)).nautical_miles

    # The rule's own bounds: adopted within 35 km of a zoned base, and only when
    # the fallback owner is past 50 km. A marker outside them keeps its owner.
    adopt, stranded = 35 / 1.852, 50 / 1.852
    wrong = [
        t.name
        for t in far.ground_objects
        if nm(t, near) <= adopt and nm(t, far) > stranded
    ]
    assert not wrong, f"{far.name} still owns {wrong}, within 35 km of {near.name}"
    kept = [
        f"{t.name} {nm(t, near):.0f} NM from {near.name}"
        for t in far.ground_objects
        if nm(t, near) < nm(t, far)
    ]
    mine = {t.name for t in near.ground_objects}
    blue = [p.target.name for p in game.blue.ato.packages if p.target.name in mine]
    red = [p.target.name for p in game.red.ato.packages if p.target.name in mine]
    owner, enemy = (red, blue) if near.captured.is_red else (blue, red)
    assert not owner, f"{near.name}'s own side frags its objects: {owner}"

    sim = MissionSimulation(game)
    sim.begin_simulation()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "row_check.miz"
        MissionGenerator(game, sim.time).generate_miz(path)
        mission = dcs.Mission()
        mission.load_file(str(path))
    side = "red" if near.captured.is_red else "blue"
    groups = {
        g.name
        for country in mission.coalition[side].countries.values()
        for g in country.vehicle_group + country.static_group + country.ship_group
    }
    spawned = [n for n in mine if any(n in g for g in groups)]
    assert spawned, f"none of {near.name}'s objects spawned on its side"
    return [
        f"{near.name} owns {len(mine)} objects, all within "
        f"{max(nm(t, near) for t in near.ground_objects):.0f} NM; none of "
        f"{far.name}'s is inside the adoption bound",
        f"the other side frags {len(enemy)} of them, its own side none",
        f"{len(spawned)} of them spawn in the mission under {side}",
        f"{far.name} keeps, outside the 35 km bound: {kept or 'none'}",
    ]


def _miz_payloads(
    game: Any, types: set[str]
) -> dict[str, set[tuple[tuple[int, str], ...]]]:
    """Each aircraft type's distinct pylon sets in the turn's generated mission."""
    import tempfile
    from pathlib import Path

    import dcs

    from game.missiongenerator import MissionGenerator
    from game.sim.missionsimulation import MissionSimulation

    sim = MissionSimulation(game)
    sim.begin_simulation()
    found: dict[str, set[tuple[tuple[int, str], ...]]] = {}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "row_check.miz"
        MissionGenerator(game, sim.time).generate_miz(path)
        mission = dcs.Mission()
        mission.load_file(str(path))
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            for group in country.plane_group + country.helicopter_group:
                for unit in group.units:
                    if unit.type in types:
                        pylons = tuple(
                            sorted((int(n), s["CLSID"]) for n, s in unit.pylons.items())
                        )
                        found.setdefault(unit.type, set()).add(pylons)
    return found


def check_b20() -> list[str]:
    """Red rebuilds struck SAM sites two units a turn, priciest first; HQs stay dead."""
    import random

    import game.persistency as persistency
    from game.sim import GameUpdateEvents
    from game.theater.player import Player

    # pass_turn autosaves into the user's Saved Games; nothing here is a save.
    persistency.autosave = lambda game: None

    def run(repair: bool) -> tuple[list[str], list[Any]]:
        game = build_game("red_tide")
        game.settings.auto_repair_air_defenses = repair
        events = GameUpdateEvents()
        red = [cp for cp in game.theater.controlpoints if cp.captured is Player.RED]
        sites = [
            t
            for cp in red
            for t in cp.ground_objects
            if t.category == "aa" and len(list(t.units)) >= 4
        ]
        command = next(
            t for cp in red for t in cp.ground_objects if t.category == "commandcenter"
        )
        partial, full = sites[0], sites[1]
        for unit in sorted(partial.units, key=lambda u: -u.unit_type.price)[:2]:
            unit.kill(events)
        for unit in [*full.units, *command.units]:
            unit.kill(events)
        ring = full.max_threat_range()
        rows, order = [], []
        dead = {id(u) for u in full.units}
        for turn in (1, 2, 3):
            random.seed(turn)
            game.pass_turn(no_action=True)
            back = [u for u in full.units if u.alive and id(u) in dead]
            order.extend(back)
            dead -= {id(u) for u in back}
            rows.append(
                f"turn {turn}: {partial.name} "
                f"{sum(u.alive for u in partial.units)}/{len(list(partial.units))}, "
                f"{full.name} {sum(u.alive for u in full.units)}/"
                f"{len(list(full.units))}, command post "
                f"{sum(u.alive for u in command.units)} alive"
            )
        assert not any(u.alive for u in command.units), "a command post came back"
        return rows, [partial, full, ring, order]

    rows, (partial, full, ring, order) = run(True)
    assert all(u.alive for u in partial.units), "the damaged site was not rebuilt"
    alive = sum(u.alive for u in full.units)
    assert 0 < alive <= 2 * 2, f"{full.name}: {alive} units back by turn 3"
    prices = [u.unit_type.price for u in order]
    assert prices == sorted(prices, reverse=True), f"repair order {prices}"
    assert full.max_threat_range() > ring, "the rebuilt site's ring did not grow"

    off_rows, (_, off_full, _, _) = run(False)
    assert not any(u.alive for u in off_full.units), "repairs with the setting off"
    return [
        *rows,
        f"{full.name}'s ring {ring.nautical_miles:.0f} -> "
        f"{full.max_threat_range().nautical_miles:.0f} NM; repaired in price order "
        f"{prices}",
        f"setting off: {off_rows[-1]}",
    ]


def check_b282() -> list[str]:
    """The new stock AI jets fly their Retribution presets, as written to the mission."""
    from game.data.weapons import Weapon
    from game.dcs.aircrafttype import AircraftType

    # No shipped campaign fields all five, so real squadrons of one take each type.
    swaps = {
        "F/A-18C Hornet (Lot 20)": "F/A-18A",
        "Mirage-F1EQ": "Mirage-F1JA",
        "MiG-29A Fulcrum": "Mirage-F1JA",
        "JF-17 Thunder": "Mirage-F1JA",
        "MiG-21bis Fishbed-N": "Mirage-F1AZ",
        "Su-24M Fencer-D": "Mirage-F1CR",
        "Su-34 Fullback": "Mirage-F1CR",
        "Su-25 Frogfoot": "Su-25TM",
    }
    game = build_game("operation_desert_aladeen")
    by_id = {a.dcs_unit_type.id: a for a in AircraftType.iter_all()}
    for coalition in (game.blue, game.red):
        for squadron in coalition.air_wing.iter_squadrons():
            if squadron.aircraft.display_name in swaps:
                squadron.aircraft = by_id[swaps[squadron.aircraft.display_name]]
                # A squadron built for the new type would only auto-assign its tasks.
                squadron.auto_assignable_mission_types = {
                    task
                    for task in squadron.auto_assignable_mission_types
                    if squadron.aircraft.capable_of(task)
                }
    _replan(game)

    planned: dict[str, set[tuple[tuple[int, str], ...]]] = {}
    names: dict[str, set[str]] = {}
    for coalition in (game.blue, game.red):
        for flight in (f for p in coalition.ato.packages for f in p.flights):
            kind = flight.unit_type.dcs_unit_type.id
            if kind not in swaps.values():
                continue
            loadout = next(flight.iter_members()).loadout
            assert loadout.name.startswith(
                "Retribution "
            ), f"{kind} {flight.flight_type.value}: {loadout.name}"
            pylons = tuple(sorted((n, w.clsid) for n, w in loadout.pylons.items() if w))
            assert pylons, f"{kind} {flight.flight_type.value}: empty loadout"
            planned.setdefault(kind, set()).add(pylons)
            names.setdefault(kind, set()).add(
                f"{flight.flight_type.value}: {loadout.name}"
            )
    missing = set(swaps.values()) - set(planned)
    assert not missing, f"the planner fragged none of {sorted(missing)}"

    written = _miz_payloads(game, set(swaps.values()))
    for kind, sets in planned.items():
        clean = {
            tuple(p for p in s if p[1] != "<CLEAN>") for s in written.get(kind, set())
        }
        assert sets <= clean, f"{kind}: the mission does not carry the planned fit"
    for pylons in written["Mirage-F1JA"]:
        tips = {n for n, clsid in pylons if clsid == "{R550_Magic_1}"}
        assert {1, 7} <= tips, f"F1JA wingtips empty: {pylons}"
    for pylons in written["F/A-18A"]:
        for _, clsid in pylons:
            weapon = Weapon.with_clsid(clsid)
            label = weapon.name if weapon else clsid
            assert "FLIR" not in label and "AAS-38" not in label, f"F/A-18A: {label}"
    return [f"{kind}: {sorted(names[kind])}" for kind in sorted(names)] + [
        "F1JA: R550 Magic on stations 1 and 7 in every group",
        "F/A-18A: no FLIR pod on any station",
    ]


def check_b319() -> list[str]:
    """A player escort's route ends at its Escort Hold; nothing sits on the target."""
    from game.ato.flighttype import FlightType
    from game.utils import meters

    game = build_game(CARRIER_CAMPAIGN)
    evidence = []
    for package in game.blue.ato.packages:
        if package.primary_task not in (FlightType.DEAD, FlightType.STRIKE):
            continue
        primary = next(
            f for f in package.flights if f.flight_type == package.primary_task
        )
        for flight in package.flights:
            if flight.flight_type not in (FlightType.ESCORT, FlightType.SEAD_ESCORT):
                continue
            next(flight.iter_members()).pilot.player = True
            flight.recreate_flight_plan()
            route = list(flight.flight_plan.iter_waypoints())
            names = [w.name for w in route]
            label = f"{package.primary_task.value} {flight.flight_type.value}"
            hold = names.index("ESCORT HOLD")
            assert names[hold - 1] == "INGRESS", f"{label}: {names}"
            split = names.index("SPLIT")
            # Egress NAV points may sit between the hold and the split.
            assert split > hold and all(
                n == "NAV" for n in names[hold + 1 : split]
            ), f"{label}: {names}"
            near = [
                w.name
                for w in route
                if meters(w.position.distance_to_point(package.target.position))
                < meters(1852 * 2)
            ]
            assert not near, f"{label}: {near} on the target"
            joins = [
                f.flight_plan.depart_time_for_waypoint(
                    next(w for w in f.flight_plan.iter_waypoints() if w.name == "JOIN")
                )
                for f in (flight, primary)
            ]
            assert joins[0] == joins[1], f"{label}: join {joins[0]} vs {joins[1]}"
            to_hold = meters(
                route[hold].position.distance_to_point(package.target.position)
            )
            evidence.append(
                f"{label}: {' > '.join(names[:split + 1])}, hold "
                f"{to_hold.nautical_miles:.1f} NM off the target, join with the primary"
            )
    assert evidence, "no Strike or DEAD package carries an escort"
    return evidence


def _parked_by_field(game: Any) -> dict[str, int]:
    """Uncontrolled (parked, untasked) aircraft per airfield in the generated mission."""
    import tempfile
    from pathlib import Path

    import dcs

    from game.missiongenerator import MissionGenerator
    from game.sim.missionsimulation import MissionSimulation

    sim = MissionSimulation(game)
    sim.begin_simulation()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "row_check.miz"
        MissionGenerator(game, sim.time).generate_miz(path)
        mission = dcs.Mission()
        mission.load_file(str(path))
    parked: dict[str, int] = {}
    for coalition in mission.coalition.values():
        for country in coalition.countries.values():
            for group in country.plane_group + country.helicopter_group:
                # A delayed cold-start flight is uncontrolled too, but has a route.
                if not getattr(group, "uncontrolled", False) or len(group.points) > 1:
                    continue
                field = group.points[0].airdrome_id
                if field is None:
                    continue
                name = mission.terrain.airport_by_id(field).name
                parked[name] = parked.get(name, 0) + len(group.units)
    return parked


def check_b161() -> list[str]:
    """Untasked parked aircraft spawn only at fields a player flight comes near."""
    from shapely.geometry import LineString, Point

    from game.ato.flighttype import FlightType
    from game.theater.controlpoint import Airfield
    from game.utils import meters

    game = build_game(PARKING_CAMPAIGN)
    game.settings.perf_disable_untasked_blufor_aircraft = False
    game.settings.perf_disable_untasked_opfor_aircraft = False
    oca = {
        p.target.name
        for p in game.blue.ato.packages
        if p.primary_task == FlightType.OCA_AIRCRAFT
    }
    enemy = [
        cp
        for cp in game.theater.controlpoints
        if isinstance(cp, Airfield)
        and cp.captured.is_red
        and cp.name not in oca
        and sum(s.untasked_aircraft for s in cp.squadrons)
    ]

    def route_of(flight: Any) -> LineString:
        return LineString(
            [
                (w.position.x, w.position.y)
                for w in flight.flight_plan.iter_waypoints()
                if w.waypoint_type.name != "BULLSEYE"
            ]
        )

    def route_nm(route: LineString, cp: Any) -> float:
        return meters(
            route.distance(Point(cp.position.x, cp.position.y))
        ).nautical_miles

    # A flyable flight from an airfield whose route passes an enemy field.
    # Its route is rebuilt with the player seat taken, so test after that.
    candidates = [
        f
        for p in game.blue.ato.packages
        for f in p.flights
        if isinstance(f.departure, Airfield) and f.unit_type.dcs_unit_type.flyable
    ]
    for flight in candidates:
        next(flight.iter_members()).pilot.player = True
        flight.recreate_flight_plan()
        route = route_of(flight)
        if any(route_nm(route, cp) <= 20 for cp in enemy):
            break
        next(flight.iter_members()).pilot.player = False
        flight.recreate_flight_plan()
    else:
        raise AssertionError("no flyable blue flight passes an enemy field")
    parked = _parked_by_field(game)
    near = [
        cp.name for cp in enemy if route_nm(route, cp) <= 20 and parked.get(cp.name)
    ]
    far = [cp.name for cp in enemy if route_nm(route, cp) > 25]
    assert parked.get(flight.departure.name), f"{flight.departure.name} ramp is empty"
    assert near, "no enemy field within 20 NM of the route has parked aircraft"
    full = [n for n in far if parked.get(n)]
    assert not full, f"parked aircraft at fields far from every player: {full}"

    game.settings.perf_disable_untasked_blufor_aircraft = True
    game.settings.perf_disable_untasked_opfor_aircraft = True
    ticked = _parked_by_field(game)
    assert not ticked, f"parked aircraft with both boxes ticked: {ticked}"
    return [
        f"player {flight.flight_type.value} from {flight.departure.name}: "
        f"{parked[flight.departure.name]} parked there",
        f"enemy fields within 20 NM of the route, parked: "
        f"{ {n: parked[n] for n in near} }",
        f"{len(far)} enemy fields over 25 NM from it, none parked",
        "both boxes ticked: no parked aircraft anywhere",
    ]


def check_b180() -> list[str]:
    """Red Tide: Haina's motorpool depot changes hands with the base, and only once."""
    import pickle
    import random
    import tempfile
    from pathlib import Path

    import dcs

    import game.persistency as persistency
    from game.ground_forces.ai_ground_planner import reserve_armor_for
    from game.missiongenerator import MissionGenerator
    from game.sim import GameUpdateEvents
    from game.sim.missionsimulation import MissionSimulation
    from game.theater.player import Player
    from game.utils import meters

    persistency.autosave = lambda game: None
    game = build_game("red_tide")
    haina = game.theater.control_point_named("Haina")

    def depots(g: Any) -> list[Any]:
        return [t for t in g.theater.ground_objects if t.category == "motorpool"]

    depot = next(t for t in depots(game) if t.control_point is haina)
    spot = depot.position
    assert haina.captured is Player.RED
    haina.capture(game, GameUpdateEvents(), Player.BLUE)
    random.seed(1)
    game.pass_turn()

    land = [
        cp
        for cp in game.theater.controlpoints
        if not cp.is_fleet and type(cp).__name__ != "OffMapSpawn"
    ]
    nearest = min(land, key=lambda cp: cp.position.distance_to_point(spot))
    assert (
        depot.control_point is nearest
    ), f"{depot.name} is {depot.control_point.name}'s"
    assert nearest.captured is Player.BLUE, f"{nearest.name} is not blue"

    # A front base deploys its first ~60 vehicles; give it a reserve to park.
    tank = next(
        u for u in game.blue.faction.ground_units if u.unit_class.name == "TANK"
    )
    nearest.base.commission_units({tank: 100})

    sim = MissionSimulation(game)
    sim.begin_simulation()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "row_check.miz"
        MissionGenerator(game, sim.time).generate_miz(path)
        mission = dcs.Mission()
        mission.load_file(str(path))
    # Matched by place: the mission renames groups.
    parked_groups = [
        (side, group)
        for side in ("blue", "red")
        for country in mission.coalition[side].countries.values()
        for group in country.vehicle_group
        if group.units[0].position.distance_to_point(spot) < 600
    ]
    names = [group.name for _, group in parked_groups]
    sides = {side for side, _ in parked_groups}
    assert sides == {"blue"}, f"{depot.name}'s vehicles spawn under {sides}"
    reserve = {u.dcs_unit_type.id for u in reserve_armor_for(nearest)}
    parked = {u.type for _, g in parked_groups for u in g.units}
    assert (
        parked <= reserve
    ), f"parked {parked - reserve} not in {nearest.name}'s reserve"

    loaded = pickle.loads(pickle.dumps(game))
    near_spot = [
        t
        for t in depots(loaded)
        if meters(t.position.distance_to_point(spot)).meters < 500
    ]
    assert len(near_spot) == 1, f"{len(near_spot)} depots at Haina after a reload"
    return [
        f"{depot.name}: Haina's depot, red; Haina captured, one turn passed",
        f"now {nearest.name}'s ({nearest.captured.name}), the nearest land base, "
        f"{meters(nearest.position.distance_to_point(spot)).nautical_miles:.1f} NM",
        f"given 100 {tank}: the mission parks {len(names)} groups there, "
        f"all blue, types {sorted(parked)} from the base's reserve",
        "saved and reloaded: one depot at the spot",
    ]


def check_b188() -> list[str]:
    """An LHA within 80 NM of a carrier gets no BARCAP; a lone LHA gets its own."""
    from game.utils import meters

    game = build_game(CARRIER_CAMPAIGN)
    blue = [cp for cp in game.theater.controlpoints if cp.captured.is_blue]
    carrier = next(cp for cp in blue if cp.is_carrier)
    lha = next(cp for cp in blue if cp.is_lha)

    def barcap_targets() -> list[str]:
        return [
            p.target.name
            for p in game.blue.ato.packages
            if p.primary_task and p.primary_task.value == "BARCAP"
        ]

    def gap() -> float:
        return meters(lha.position.distance_to_point(carrier.position)).nautical_miles

    near_gap, near = gap(), barcap_targets()
    assert near_gap < 80, f"{lha.name} starts {near_gap:.0f} NM from the carrier"
    assert carrier.name in near, f"no BARCAP on {carrier.name}"
    assert lha.name not in near, f"BARCAP on {lha.name} beside its carrier"

    # No shipped campaign sails a lone LHA, so this one is moved 150 NM off.
    heading = carrier.position.heading_between_point(lha.position)
    lha.position = carrier.position.point_from_heading(heading, 150 * 1852)
    _replan(game)
    far_gap, far = gap(), barcap_targets()
    assert lha.name in far, f"no BARCAP on {lha.name} at {far_gap:.0f} NM"
    return [
        f"{lha.name} {near_gap:.0f} NM from {carrier.name}: BARCAP on {near}",
        f"{lha.name} moved to {far_gap:.0f} NM: BARCAP on {far}",
    ]


def check_b334() -> list[str]:
    """No transit leg runs straight through a known ring it could bend round."""
    from shapely.geometry import LineString

    from game.flightplan.samdetour import detour, sam_rings

    game = build_game(CARRIER_CAMPAIGN)
    rings = sam_rings(game.blue)
    assert rings, "blue knows no SAM site on this campaign"
    theater = game.theater
    bent = straight = helos = 0
    for package in game.blue.ato.packages:
        target = package.target.position
        for flight in package.flights:
            points = [
                w.position
                for w in flight.flight_plan.iter_waypoints()
                if w.waypoint_type.name != "BULLSEYE"
            ]
            if flight.is_helo:
                helos += 1
                continue
            for start, end in zip(points, points[1:]):
                leg = LineString([(start.x, start.y), (end.x, end.y)])
                if not any(leg.intersects(r.shape) for r in rings):
                    continue
                extra = detour(theater, start, end, rings, [target])
                label = f"{package.primary_task.value} {flight.flight_type.value}"
                assert not extra, f"{label}: a leg crosses a ring with a way round"
                straight += 1
            names = [w.name for w in flight.flight_plan.iter_waypoints()]
            bent += names.count("NAV") > 0
    return [
        f"{len(rings)} known rings; {bent} flights carry NAV bends",
        f"{straight} legs still cross a ring, each with no way round inside 1.5x",
        f"{helos} helicopter flights skipped",
    ]


def check_b348() -> list[str]:
    """Red's attack packages land in 2 or 3 waves, suppression first, before the end."""
    from datetime import timedelta

    from game.ato.flighttype import FlightType
    from game.ato.traveltime import TotEstimator
    from game.commander.missionscheduler import MissionScheduler

    game = build_game(CARRIER_CAMPAIGN)
    start = game.conditions.start_time
    end = start + game.settings.desired_player_mission_duration
    movable = [
        p
        for p in game.red.ato.packages
        if p.primary_task in MissionScheduler.RED_WAVE_TYPES
        and not p.auto_asap
        and not p.has_players
    ]
    # A package that cannot arrive before the end makes no wave and keeps its TOT.
    late = [p for p in movable if TotEstimator(p).earliest_tot(start) > end]
    attacks = [p for p in movable if p not in late]
    assert len(attacks) >= 4, f"red planned {len(attacks)} attack packages"
    tots = sorted(p.time_over_target for p in attacks)
    groups: list[list] = [[tots[0]]]
    for tot in tots[1:]:
        if tot - groups[-1][-1] <= timedelta(minutes=4):
            groups[-1].append(tot)
        else:
            groups.append([tot])
    assert 2 <= len(groups) <= 3, f"{len(groups)} groups: {[len(g) for g in groups]}"
    assert (
        tots[-1] <= end
    ), f"last raid {tots[-1] - start} after start, mission ends at {end - start}"
    for package in attacks:
        if package.primary_task in (FlightType.SEAD, FlightType.DEAD):
            continue
        group = next(g for g in groups if package.time_over_target in g)
        firsts = [
            p.time_over_target
            for p in attacks
            if p.primary_task in (FlightType.SEAD, FlightType.DEAD)
            and p.time_over_target in group
        ]
        assert all(
            f <= package.time_over_target for f in firsts
        ), f"a {package.primary_task.value} lands ahead of its wave's suppression"
    return [
        f"{len(attacks)} red attack packages in {len(groups)} waves: "
        + ", ".join(f"{len(g)} at +{(g[0] - start).seconds // 60} min" for g in groups),
        f"mission ends at +{(end - start).seconds // 60} min; "
        f"{len(late)} more cannot arrive before it and keep their own TOT",
    ]


def check_b197() -> list[str]:
    """ASAP tankers, AWACS and first CAPs launch at an early mission start."""
    from datetime import timedelta

    from game.sim.missionstart import launches_with_mission, settle_mission_start

    game = build_game(CARRIER_CAMPAIGN)
    turn = game.conditions.start_time
    start = settle_mission_start(game)
    support = []
    for coalition in (game.blue, game.red):
        for package in coalition.ato.packages:
            if not launches_with_mission(package):
                continue
            first = min(f.flight_plan.startup_time() for f in package.flights)
            assert first <= start + timedelta(
                minutes=2
            ), f"{package.primary_task.value} starts {first - start} after the mission"
            support.append(package.primary_task.value)
    assert support, "no ASAP support package on this campaign"
    late = [
        f
        for c in (game.blue, game.red)
        for p in c.ato.packages
        for f in p.flights
        if f.flight_plan.startup_time() < start
    ]
    assert not late, f"{len(late)} flights start before the mission and fly late"
    return [
        f"mission starts {(turn - start).seconds // 60} min before the turn clock",
        f"{len(support)} ASAP support packages launch with it: {sorted(set(support))}",
        "no flight starts before the mission",
    ]


CHECKS: dict[str, Check] = {
    "B6": check_b6,
    "B92": check_b92,
    "B19": check_b19,
    "B20": check_b20,
    "B65": check_b65,
    "B161": check_b161,
    "B180": check_b180,
    "B282": check_b282,
    "B319": check_b319,
    "B188": check_b188,
    "B197": check_b197,
    "B334": check_b334,
    "B348": check_b348,
}


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.disable(logging.CRITICAL)
    failed = False
    for row in argv or list(CHECKS):
        try:
            evidence = CHECKS[row]()
        except AssertionError as error:
            failed = True
            print(f"{row} FAIL: {error}")
            continue
        print(f"{row} PASS")
        for line in evidence:
            print(f"  {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
