"""§137 flight prerequisites in the mission: outcomes, the wait and the release.

Adapted from juanjux/dcs-escalation game/missiongenerator/prerequisites.py and
flightoutcomes.py (#767, #777, #802; LGPL-3.0). His outcome script leaned on his
IMAC and Realistic CAS scripts; ours (`base/prerequisite-outcomes.lua`) stands
alone. Design note: docs/dev/design/retlab-flight-prerequisites-notes.md.

Flags, per flight id: `prerequisite-outcome-` (0 open, 1 success, 2 failure, set by
a radar-death trigger or the Lua), `prerequisite-result-` (final), `prerequisites-`
(the waiting flight's gate) and `end-wait-` (stops its orbit).
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING
from uuid import UUID

from dcs import Mission
from dcs.action import Coalition, MessageToCoalition, SetFlagValue
from dcs.condition import FlagEquals, UnitDead
from dcs.lua import dumps
from dcs.point import MovingPoint
from dcs.task import ControlledTask, OrbitAction, RunScript
from dcs.triggers import Event, TriggerOnce

from game.ato import prerequisites
from game.ato.flightstate import InFlight
from game.ato.flighttype import FlightType
from game.ato.flightwaypointtype import FlightWaypointType
from game.utils import meters, nautical_miles

if TYPE_CHECKING:
    from dcs.unitgroup import FlyingGroup

    from game.ato import Flight, FlightWaypoint, Package
    from game.unitmap import UnitMap
    from .luagenerator import LuaGenerator

SUCCESS = 1
FAILURE = 2

#: Juan's sweep box: the sweep's own engage range either side of its leg.
SWEEP_RANGE_METERS = int(nautical_miles(50).meters)


def gate_flag(key: UUID) -> str:
    return f"prerequisites-{key}"


def result_flag(key: UUID) -> str:
    return f"prerequisite-result-{key}"


def end_wait_flag(key: UUID) -> str:
    return f"end-wait-{key}"


def generate_events(mission: Mission, packages: list[Package], side: Coalition) -> None:
    """The release and cancel triggers. Each result, once set, is final."""
    selected = {key for p in packages for key in p.prerequisite_flights}
    if not selected:
        return
    for package in packages:
        for flight in package.flights:
            needs = prerequisites.required_by(flight)
            if not needs and flight.id not in selected:
                continue
            key = flight.id
            gate = gate_flag(key)
            result = result_flag(key)
            label = prerequisites.flight_name(flight)
            if key in selected:
                for value, title in ((SUCCESS, "success"), (FAILURE, "failure")):
                    event = TriggerOnce(Event.NoEvent, f"Prerequisite {title}: {label}")
                    event.add_condition(
                        FlagEquals(prerequisites.outcome_flag(key), value)
                    )
                    event.add_condition(FlagEquals(result, 0))
                    # A chained flight succeeds only once its own wait released.
                    if needs and value == SUCCESS:
                        event.add_condition(FlagEquals(gate, SUCCESS))
                    event.add_action(SetFlagValue(result, value))
                    mission.triggerrules.triggers.append(event)
            if not needs:
                continue
            # Every success releases the wait; any one failure cancels it.
            for required, value in [
                (needs, SUCCESS),
                *[([source], FAILURE) for source in needs],
            ]:
                verb = "release" if value == SUCCESS else "cancel"
                event = TriggerOnce(Event.NoEvent, f"Prerequisites {verb}: {label}")
                event.add_condition(FlagEquals(gate, 0))
                for source in required:
                    event.add_condition(FlagEquals(result_flag(source), value))
                event.add_action(SetFlagValue(gate, value))
                event.add_action(SetFlagValue(end_wait_flag(key), 1))
                if value == FAILURE and key in selected:
                    event.add_action(SetFlagValue(result, FAILURE))
                message = (
                    f"{label}: prerequisites complete, continue the mission."
                    if value == SUCCESS
                    else f"{label}: {prerequisites.describe(package, required[0])} "
                    "failed, return to base."
                )
                event.add_action(
                    MessageToCoalition(side, mission.translation.create_string(message))
                )
                mission.triggerrules.triggers.append(event)


def configure_wait(
    flight: Flight,
    group: FlyingGroup[Any],
    generated: list[tuple[FlightWaypoint, MovingPoint]],
) -> None:
    """Orbit at the wait point until released; on a failure skip to landing."""
    if not prerequisites.required_by(flight):
        return
    wait = next(
        (
            point
            for source, point in generated
            if source.waypoint_type is FlightWaypointType.PREREQUISITE_WAIT
        ),
        None,
    )
    landing = next(
        (
            point
            for source, point in generated
            if source.waypoint_type is FlightWaypointType.LANDING_POINT
        ),
        None,
    )
    # A fast-forwarded group can spawn past its wait point: the first point
    # it has left is the only place to wait.
    if wait is None and isinstance(flight.state, InFlight) and generated:
        if generated[0][1] is landing:
            return
        wait = group.points[0]
    if wait is None or landing is None:
        raise ValueError(
            f"{prerequisites.flight_name(flight)} needs its wait point and a landing "
            "point in its route to wait for its prerequisites."
        )
    key = flight.id
    speed = flight.unit_type.preferred_patrol_speed(meters(wait.alt))
    orbit = ControlledTask(
        OrbitAction(wait.alt, speed.kph, OrbitAction.OrbitPattern.Circle)
    )
    orbit.start_if_user_flag(end_wait_flag(key), False)
    orbit.stop_if_user_flag(end_wait_flag(key), True)
    # Group indexes, so a mid-flight start or an omitted point still lines up.
    command = f"""if trigger.misc.getUserFlag("{gate_flag(key)}") == {FAILURE} then
    local g = Group.getByName({dumps(group.name)})
    if g and g:isExist() then
        g:getController():setCommand({{id="SwitchWaypoint",params={{
            fromWaypointIndex={group.points.index(wait) + 1},
            goToWaypointIndex={group.points.index(landing) + 1}
        }}}})
    end
end"""
    wait.tasks[:0] = [orbit, RunScript(command)]


def mark_return(
    flight: Flight, generated: list[tuple[FlightWaypoint, MovingPoint]]
) -> None:
    """Tell the outcome script where a prerequisite flight's job ends."""
    if flight.flight_type not in prerequisites.ELIGIBLE or not any(
        flight.id in p.prerequisite_flights for p in flight.coalition.ato.packages
    ):
        return
    layout = flight.flight_plan.layout
    return_points = [
        getattr(layout, "split", None),
        getattr(layout, "refuel", None),
        *getattr(layout, "nav_from", ()),
    ]
    for source, native in generated:
        if flight.flight_type is FlightType.SWEEP and source is getattr(
            layout, "sweep_start", None
        ):
            native.tasks.insert(
                0,
                RunScript(f'trigger.action.setUserFlag("sweep-start-{flight.id}", 1)'),
            )
        if any(
            source is point for point in return_points if point is not None
        ) or source.waypoint_type in {
            FlightWaypointType.EGRESS,
            FlightWaypointType.SPLIT,
            FlightWaypointType.LANDING_POINT,
        }:
            flag = "prerequisite-return"
            if flight.flight_type is FlightType.SWEEP and (
                source is getattr(layout, "sweep_end", None)
                or source in getattr(layout, "nav_from", ())
            ):
                flag = "sweep-end"
            native.tasks.insert(
                0,
                RunScript(f'trigger.action.setUserFlag("{flag}-{flight.id}", 1)'),
            )
            break


def objective_ids(target: object, exported: dict[int, int]) -> list[int] | None:
    """DCS ids of the live tracking radars; None when the mission cannot tell."""
    tagged = prerequisites.objective_units(target)
    if not tagged:
        return None
    alive = [unit.id for unit in tagged if unit.alive]
    if any(key not in exported for key in alive):
        # A live unit missing from the .miz never raises a death event.
        return None
    return [exported[key] for key in alive]


def sweep_zone(flight: Flight) -> dict[str, float | bool]:
    # A custom route without a sweep leg uses a circle at the package target.
    layout = flight.flight_plan.layout
    end = getattr(layout, "sweep_end", flight.package.target).position
    start = getattr(layout, "sweep_start", None)
    origin = start.position if start else end
    return {
        "x1": origin.x,
        "z1": origin.y,
        "x2": end.x,
        "z2": end.y,
        "radius": SWEEP_RANGE_METERS,
        "enemy": 1 if flight.blue.is_blue else 2,
        "manual": bool(flight.client_count) or not start,
    }


def outcome_config(
    packages: list[Package], unit_map: UnitMap, mission: Mission
) -> tuple[dict[str, list[str]], dict[str, dict[str, float | bool]]] | None:
    """Radar-death triggers, plus the members and sweep boxes the Lua watches."""
    selected = {key for p in packages for key in p.prerequisite_flights}
    providers = {
        f.id: f
        for p in packages
        for f in p.flights
        if f.id in selected and f.flight_type in prerequisites.ELIGIBLE
    }
    if not providers:
        return None
    members: dict[UUID, list[str]] = {key: [] for key in providers}
    for name, entry in unit_map.aircraft.items():
        if entry.flight.id in members:
            members[entry.flight.id].append(name)
    exported = {
        mapping.theater_unit.id: mapping.dcs_unit.id
        for mapping in unit_map.theater_objects.values()
    }
    sweeps: dict[str, dict[str, float | bool]] = {}
    for key, flight in providers.items():
        if flight.flight_type is FlightType.SWEEP:
            sweeps[str(key)] = sweep_zone(flight)
            continue
        ids = objective_ids(flight.package.target, exported)
        if ids is None:
            continue
        success = TriggerOnce(
            Event.NoEvent,
            f"Prerequisite objective: {prerequisites.flight_name(flight)}",
        )
        success.add_condition(FlagEquals(prerequisites.outcome_flag(key), 0))
        for unit_id in ids:
            success.add_condition(UnitDead(unit_id))
        success.add_action(SetFlagValue(prerequisites.outcome_flag(key), SUCCESS))
        mission.triggerrules.triggers.append(success)
    return {str(key): names for key, names in members.items()}, sweeps


def inject(generator: LuaGenerator) -> None:
    unit_map = generator.unit_map
    if unit_map is None:
        return
    packages = [p for side in generator.game.coalitions for p in side.ato.packages]
    config = outcome_config(packages, unit_map, generator.mission)
    if config is None:
        return
    members, sweeps = config
    generator.inject_plugin_script(
        "base", "prerequisite-outcomes.lua", "prerequisite-outcomes.lua"
    )
    generator.inject_lua_trigger(
        f"RetLabPrerequisites.start({dumps(members)}, {dumps(sweeps)})",
        "Flight prerequisites",
    )
