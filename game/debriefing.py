from __future__ import annotations

import itertools
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from typing import (
    Any,
    Dict,
    Iterator,
    List,
    TYPE_CHECKING,
    Union,
)
from uuid import UUID

from game.dcs.aircrafttype import AircraftType
from game.dcs.groundunittype import GroundUnitType
from game.missiongenerator.interceptattrition import (
    fielded_qra_by_squadron,
    reconcile_intercept_losses,
)
from game.collateral import CollateralResult, parse_collateral_records
from game.losscauses import KillCause
from game.retlab.ship_damage import parse_ship_health
from game.sortierecord import SortieRecord, parse_sortie_records
from game.theater import Airfield, ControlPoint, Player

if TYPE_CHECKING:
    from dcs.mapping import Point
    from game import Game
    from game.ato.flight import Flight
    from game.squadrons.downedpilot import DownedPilot
    from game.sim.simulationresults import SimulationResults
    from game.unitmap import (
        AirliftUnits,
        CargoShipUnit,
        ConvoyUnit,
        FlyingUnit,
        FrontLineUnit,
        TheaterUnitMapping,
        UnitMap,
        SceneryObjectMapping,
    )

DEBRIEFING_LOG_EXTENSION = "log"


@dataclass(frozen=True)
class AirLosses:
    player: list[FlyingUnit]
    enemy: list[FlyingUnit]

    @property
    def losses(self) -> Iterator[FlyingUnit]:
        return itertools.chain(self.player, self.enemy)

    def by_type(self, player: Player) -> Dict[AircraftType, int]:
        losses_by_type: Dict[AircraftType, int] = defaultdict(int)
        losses = self.player if player.is_blue else self.enemy
        for loss in losses:
            losses_by_type[loss.flight.unit_type] += 1
        return losses_by_type

    def surviving_flight_members(self, flight: Flight) -> int:
        losses = 0
        for loss in self.losses:
            if loss.flight == flight:
                losses += 1
        return flight.count - losses


@dataclass
class GroundLosses:
    player_front_line: List[FrontLineUnit] = field(default_factory=list)
    enemy_front_line: List[FrontLineUnit] = field(default_factory=list)

    player_motorpool: List[FrontLineUnit] = field(default_factory=list)
    enemy_motorpool: List[FrontLineUnit] = field(default_factory=list)

    player_convoy: List[ConvoyUnit] = field(default_factory=list)
    enemy_convoy: List[ConvoyUnit] = field(default_factory=list)

    player_cargo_ships: List[CargoShipUnit] = field(default_factory=list)
    enemy_cargo_ships: List[CargoShipUnit] = field(default_factory=list)

    player_airlifts: List[AirliftUnits] = field(default_factory=list)
    enemy_airlifts: List[AirliftUnits] = field(default_factory=list)

    player_ground_objects: List[TheaterUnitMapping] = field(default_factory=list)
    enemy_ground_objects: List[TheaterUnitMapping] = field(default_factory=list)

    player_scenery: List[SceneryObjectMapping] = field(default_factory=list)
    enemy_scenery: List[SceneryObjectMapping] = field(default_factory=list)

    player_airfields: List[Airfield] = field(default_factory=list)
    enemy_airfields: List[Airfield] = field(default_factory=list)


@dataclass(frozen=True)
class BaseCaptureEvent:
    control_point: ControlPoint
    captured_by_player: Player


@dataclass(frozen=True)
class SideLossCounts:
    aircraft: int
    front_line: int
    motorpool: int
    convoy: int
    cargo_ships: int
    airlift_cargo: int
    ground_objects: int
    scenery: int
    bases_captured: int
    bases_lost: int
    runways_destroyed: int
    pilots_rescued: int


@dataclass(frozen=True)
class RescuedPilot:
    """A downed pilot recovered by CSAR during this mission."""

    name: str
    aircraft: str
    squadron: str
    player: Player


@dataclass(frozen=True)
class StateData:
    #: True if the mission ended. If False, the mission exited abnormally.
    mission_ended: bool

    #: Names of aircraft units that were killed during the mission.
    killed_aircraft: List[str]

    #: Names of vehicles, ships or buildings that were killed during the mission.
    killed_ground_units: List[str]

    #: List of descriptions of destroyed statics. Format of each element is a mapping of
    #: the coordinate type ("x", "y", "z", "type", "orientation") to the value.
    destroyed_statics: List[dict[str, Union[float, str]]]

    #: Mangled names of bases that were captured during the mission.
    base_capture_events: List[str]

    #: Per-squadron QRA survivor counts reported by the intercept plugin.
    intercept_survivors: dict[str, int]

    #: ``(ship_group_name, fired)`` per ship group that launched cruise missiles this
    #: mission (the §63 ``cruisemissiles`` plugin mirrors its expenditure).
    #: ``reconcile_cruise_missiles`` debits the persisted campaign magazine by ``fired``
    #: at the turn boundary -- the only debit site, so re-generating a mission never
    #: double-counts. Empty on pre-feature state files / when the feature is off.
    cruise_missiles_state: list[tuple[str, int]]

    #: ``(naval_group_name, fired)`` per naval group that fired ANTI-SHIP missiles
    #: this mission (the §81 ``navalmagazines`` plugin mirrors its expenditure).
    #: ``reconcile_naval_magazines`` debits the persisted campaign magazine by
    #: ``fired`` at the turn boundary -- the only debit site, so re-generating a
    #: mission never double-counts. The weapon set is disjoint from
    #: ``cruise_missiles_state``'s land-attack families, so a shot is never
    #: charged to both. Empty on pre-feature state files / when the feature is off.
    naval_magazines_state: list[tuple[str, int]]

    #: Maps an aircraft unit name to the (x, z) DCS-world position where its pilot
    #: came down, for pilots that ejected during the mission.
    ejections: Dict[str, tuple[float, float]]

    #: UUID strings of downed pilots confirmed rescued in-mission by Ops.CSAR.
    rescued_pilot_ids: List[str]

    #: Survivor group name to the aircraft he ejected from, for pilots who went down
    #: and were flown home in this same mission. They have no DownedPilot id yet.
    rescued_ejectees: Dict[str, str] = field(default_factory=dict)

    #: Every aircraft DCS reported an ejection from, with or without a position.
    ejected_unit_names: frozenset[str] = frozenset()

    #: What each flight actually did -- track, time airborne, fuel, shots, hits.
    #: The general channel the seven bespoke ones above should collapse into; see
    #: `game/sortierecord.py` and the long-view note, seam 1. Empty when the
    #: recorder is off or the save predates it.
    sortie_records: tuple[SortieRecord, ...] = ()

    #: Maps an aircraft unit name to the (x, z) position DCS reported its crash at.
    crash_positions: Dict[str, tuple[float, float]] = field(default_factory=dict)

    #: Each kill DCS named a killer for; see `game/losscauses.py`. Empty on a state
    #: file from before the base plugin recorded it.
    kill_causes: tuple[KillCause, ...] = ()

    #: Each surviving ship's life fraction at the last write (§124). Empty with
    #: carry-over ship damage off or on a state file from before it.
    ship_health: Dict[str, float] = field(default_factory=dict)

    #: §135: Recon/KICAS F10 reports as written, ``{site, units: [{name}]}``.
    #: Resolved against the unit map by ``Debriefing.recon_reported_sites``.
    recon_reports: tuple[Dict[str, Any], ...] = ()

    #: §135: civilian buildings destroyed this mission and who is blamed.
    collateral: tuple[CollateralResult, ...] = ()

    @classmethod
    def from_json(cls, data: Dict[str, Any], unit_map: UnitMap) -> StateData:
        def clean_unit_list(unit_list: List[Any]) -> List[str]:
            # Cleans list of units in state.json by
            # - Removing duplicates. Airfields emit a new "dead" event every time a bomb
            #   is dropped on them when they've already dead.
            # - Normalise dead map objects (which are ints) to strings. The unit map
            #   only stores strings
            # - Dropping empty names. DCS reports some deaths with no usable
            #   identifier (4 of them in the flown 2026-08-16 state.json); an
            #   empty string can never match a unit and only inflates the
            #   untracked-deaths count that a reader uses to judge whether
            #   something real went unrecorded.
            units = set()
            for unit in unit_list:
                name = str(unit).strip()
                if name:
                    units.add(name)
            return list(units)

        def parse_intercept_survivors(raw: Any) -> dict[str, int]:
            # Lua JSON encoders serialize an empty table as [], so missions with no
            # active QRA survivors can still produce a list here. Treat any non-dict
            # form as "no survivor data" instead of crashing debrief parsing.
            if not isinstance(raw, dict):
                return {}
            return {str(k): int(v) for k, v in raw.items()}

        killed_aircraft = []
        killed_ground_units = []

        # Process killed units from S_EVENT_UNIT_LOST, S_EVENT_CRASH, S_EVENT_DEAD & S_EVENT_KILL
        # Try to process every event that could indicate a unit was killed, even if it is
        # inefficient and results in duplication as the logic DCS uses to trigger the various
        # event types is not clear and may change over time.
        killed_units = clean_unit_list(
            data.get("unit_lost_events", [])
            + data.get("kill_events", [])
            + data.get("crash_events", [])
            + data.get("dead_events", [])
        )
        for unit in killed_units:  # organize killed units into aircraft vs ground
            if unit_map.flight(unit) is not None:
                killed_aircraft.append(unit)
            else:
                killed_ground_units.append(unit)

        intercept_survivors = parse_intercept_survivors(
            data.get("intercept_survivors", {})
        )

        def parse_group_fired_state(raw: Any) -> list[tuple[str, int]]:
            # The §63 cruisemissiles and §81 navalmagazines plugins both write
            # {group=, fired=} per group that launched (or the Lua JSON encoder yields
            # [] when none, and pre-feature state files omit the key). Pull the tuple
            # defensively, skipping malformed / unnamed entries.
            if not isinstance(raw, list):
                return []
            out: list[tuple[str, int]] = []
            for entry in raw:
                if not isinstance(entry, dict):
                    continue
                group = entry.get("group")
                fired = entry.get("fired")
                if isinstance(group, str) and group and isinstance(fired, (int, float)):
                    out.append((group, int(fired)))
            return out

        cruise_missiles_state = parse_group_fired_state(
            data.get("cruise_missiles_state", [])
        )
        naval_magazines_state = parse_group_fired_state(
            data.get("naval_magazines_state", [])
        )

        ejections: Dict[str, tuple[float, float]] = {}
        ejected_unit_names: set[str] = set()
        for event in data.get("ejection_events", []):
            try:
                unit = str(event["unit"])
                ejected_unit_names.add(unit)
                ejections[unit] = (float(event["x"]), float(event["z"]))
            except (KeyError, TypeError, ValueError):
                logging.warning("Ignoring malformed ejection event: %s", event)

        rescued_ejectees: Dict[str, str] = {}
        for detail in data.get("csar_rescued_details", []):
            try:
                rescued_ejectees[str(detail["uuid"])] = str(detail["ejectee"])
            except (KeyError, TypeError):
                logging.warning("Ignoring malformed rescue detail: %s", detail)

        crash_positions: Dict[str, tuple[float, float]] = {}
        for event in data.get("crash_positions", []):
            try:
                crash_positions[str(event["unit"])] = (
                    float(event["x"]),
                    float(event["z"]),
                )
            except (KeyError, TypeError, ValueError):
                logging.warning("Ignoring malformed crash position: %s", event)

        return cls(
            mission_ended=data.get("mission_ended", False),
            killed_aircraft=killed_aircraft,
            killed_ground_units=killed_ground_units,
            destroyed_statics=data.get("destroyed_objects_positions", []),
            base_capture_events=data.get("base_capture_events", []),
            intercept_survivors=intercept_survivors,
            cruise_missiles_state=cruise_missiles_state,
            naval_magazines_state=naval_magazines_state,
            ejections=ejections,
            rescued_pilot_ids=[str(x) for x in data.get("csar_rescued", [])],
            rescued_ejectees=rescued_ejectees,
            ejected_unit_names=frozenset(ejected_unit_names),
            sortie_records=parse_sortie_records(data.get("sortie_records")),
            crash_positions=crash_positions,
            kill_causes=KillCause.parse(data.get("kill_causes")),
            ship_health=parse_ship_health(data.get("ship_health")),
            recon_reports=parse_recon_reports(data.get("recon_reporting")),
            collateral=parse_collateral_records(
                data["recon_reporting"].get("collateral")
                if isinstance(data.get("recon_reporting"), dict)
                else None
            ),
        )


def parse_recon_reports(payload: Any) -> tuple[Dict[str, Any], ...]:
    """The report records, defensively: a missing or odd payload is no reports."""
    if not isinstance(payload, dict):
        return ()
    reports = payload.get("reports")
    if not isinstance(reports, list):
        return ()
    return tuple(r for r in reports if isinstance(r, dict))


class Debriefing:
    def __init__(
        self, state_data: Dict[str, Any], game: Game, unit_map: UnitMap
    ) -> None:
        self.state_data = StateData.from_json(state_data, unit_map)
        self.game = game
        self.unit_map = unit_map

        self.player_country = game.blue.faction.country.name
        self.enemy_country = game.red.faction.country.name

        self.air_losses = self.dead_aircraft()
        self.ground_losses = self.dead_ground_units()
        self.base_captures = self.base_capture_events()
        self.ejected_pilot_positions = self._ejected_pilot_positions()
        self.loss_positions = self._loss_positions()
        #: Downed pilots recovered this mission, keyed by their DownedPilot id so
        #: repeated state.json polls (and the AI-flight fallback added later by
        #: MissionResultsProcessor) can't double-count the same rescue.
        self.rescued_pilots: Dict[UUID | str, RescuedPilot] = {}
        self._collect_reported_rescues()
        #: Aircraft whose pilot ejected and was flown home in this same mission.
        self.delivered_ejectees = self._delivered_ejectees()

    def recon_reported_sites(self) -> list[UUID]:
        """Sites a Recon or KICAS pilot reported from the F10 menu (§135).

        A report counts only when one of its units resolves through the unit
        map to the site it names: a stale or edited payload reveals nothing.
        """
        sites: list[UUID] = []
        for report in self.state_data.recon_reports:
            try:
                site_id = UUID(str(report.get("site")))
            except ValueError:
                continue
            units = report.get("units")
            if not isinstance(units, list):
                continue
            for unit in units:
                name = unit.get("name") if isinstance(unit, dict) else None
                mapping = (
                    self.unit_map.theater_units(name) if isinstance(name, str) else None
                )
                if mapping and mapping.theater_unit.ground_object.id == site_id:
                    if site_id not in sites:
                        sites.append(site_id)
                    break
        return sites

    def _collect_reported_rescues(self) -> None:
        """Records rescues confirmed in-mission and reported via state.json."""
        reported = self.state_data.rescued_pilot_ids
        if not reported:
            return
        for uuid_str in reported:
            try:
                downed = self.game.db.downed_pilots.get(UUID(uuid_str))
            except ValueError:
                logging.warning(
                    "Mission reported a rescued pilot id that isn't a UUID: %r. "
                    "The rescue will not be credited.",
                    uuid_str,
                )
                continue
            except KeyError:
                # Expected once the results have been committed, since committing
                # a rescue removes the pilot from the database. Anything else
                # means the mission and the campaign disagree about who was down,
                # which would silently lose a rescue, so say so.
                logging.info(
                    "Mission reported rescued pilot %s, who is not (or no longer) "
                    "a tracked downed pilot. Not credited.",
                    uuid_str,
                )
                continue
            self.record_rescue(downed)
        logging.info(
            "Mission reported %d rescued pilot(s); %d credited.",
            len(reported),
            len(self.rescued_pilots),
        )

    def _delivered_ejectees(self) -> list[FlyingUnit]:
        """Resolves the pilots who went down and were flown home this mission."""
        delivered: list[FlyingUnit] = []
        for unit_name in sorted(set(self.state_data.rescued_ejectees.values())):
            aircraft = self.unit_map.flight(unit_name)
            if (
                unit_name not in self.state_data.ejected_unit_names
                or aircraft is None
                or aircraft.pilot is None
            ):
                logging.warning(
                    "Mission reported flying home the pilot of %s, which is not a "
                    "crewed aircraft that was ejected from. Not credited.",
                    unit_name,
                )
                continue
            delivered.append(aircraft)
            squadron = aircraft.flight.squadron
            self.rescued_pilots[unit_name] = RescuedPilot(
                name=aircraft.pilot.name,
                aircraft=squadron.aircraft.display_name,
                squadron=str(squadron),
                player=squadron.player,
            )
        return delivered

    def record_rescue(self, downed: DownedPilot) -> None:
        """Records a downed pilot as rescued for reporting purposes.

        Idempotent: the same pilot may be reported by both the in-mission
        Ops.CSAR result and the AI-flight fallback in the results processor.
        """
        self.rescued_pilots[downed.id] = RescuedPilot(
            name=downed.pilot.name,
            aircraft=downed.aircraft_name,
            squadron=str(downed.squadron),
            player=downed.player,
        )

    def rescued_pilots_for(self, player: Player) -> list[RescuedPilot]:
        return [p for p in self.rescued_pilots.values() if p.player == player]

    def _ejected_pilot_positions(self) -> Dict[int, "Point"]:
        """Maps ``id(pilot)`` to the world position where they came down.

        Resolved from the ejection unit names in the same way :meth:`dead_aircraft`
        resolves killed aircraft, so the loss-processing code can look up an
        ejection by the pilot object it already has in hand.
        """
        from dcs.mapping import Point

        positions: Dict[int, Point] = {}
        terrain = self.game.theater.terrain
        for unit_name, (x, z) in self.state_data.ejections.items():
            flying_unit = self.unit_map.flight(unit_name)
            if flying_unit is None or flying_unit.pilot is None:
                continue
            positions[id(flying_unit.pilot)] = Point(x, z, terrain)
        return positions

    def _loss_positions(self) -> Dict[int, "Point"]:
        """Maps ``id(pilot)`` to where the aircraft he flew was lost.

        The crash point when DCS reported one, else the last §91 track sample
        (30 s cadence, and only a group's lead and humans are recorded).
        """
        from dcs.mapping import Point

        positions: Dict[int, Point] = {}
        terrain = self.game.theater.terrain
        for record in self.state_data.sortie_records:
            if not record.track:
                continue
            flying_unit = self.unit_map.flight(record.unit)
            if flying_unit is None or flying_unit.pilot is None:
                continue
            last = record.track[-1]
            positions[id(flying_unit.pilot)] = Point(last.x, last.y, terrain)
        for unit_name, (x, z) in self.state_data.crash_positions.items():
            flying_unit = self.unit_map.flight(unit_name)
            if flying_unit is None or flying_unit.pilot is None:
                continue
            positions[id(flying_unit.pilot)] = Point(x, z, terrain)
        return positions

    def merge_simulation_results(self, results: SimulationResults) -> None:
        for air_loss in results.air_losses:
            if air_loss.flight.squadron.player.is_blue:
                self.air_losses.player.append(air_loss)
            else:
                self.air_losses.enemy.append(air_loss)

    @property
    def front_line_losses(self) -> Iterator[FrontLineUnit]:
        yield from self.ground_losses.player_front_line
        yield from self.ground_losses.enemy_front_line

    @property
    def motorpool_losses(self) -> Iterator[FrontLineUnit]:
        yield from self.ground_losses.player_motorpool
        yield from self.ground_losses.enemy_motorpool

    @property
    def convoy_losses(self) -> Iterator[ConvoyUnit]:
        yield from self.ground_losses.player_convoy
        yield from self.ground_losses.enemy_convoy

    @property
    def cargo_ship_losses(self) -> Iterator[CargoShipUnit]:
        yield from self.ground_losses.player_cargo_ships
        yield from self.ground_losses.enemy_cargo_ships

    @property
    def airlift_losses(self) -> Iterator[AirliftUnits]:
        yield from self.ground_losses.player_airlifts
        yield from self.ground_losses.enemy_airlifts

    @property
    def ground_object_losses(self) -> Iterator[TheaterUnitMapping]:
        yield from self.ground_losses.player_ground_objects
        yield from self.ground_losses.enemy_ground_objects

    @property
    def scenery_object_losses(self) -> Iterator[SceneryObjectMapping]:
        yield from self.ground_losses.player_scenery
        yield from self.ground_losses.enemy_scenery

    @property
    def damaged_runways(self) -> Iterator[Airfield]:
        yield from self.ground_losses.player_airfields
        yield from self.ground_losses.enemy_airfields

    @cached_property
    def _casualties_by_origin(self) -> Dict[ControlPoint, int]:
        # commit_front_line_battle_impact() calls casualty_count() twice per
        # front-line pair; computing this once avoids re-scanning every
        # front-line loss on each call (O(pairs x losses), thousands per mission).
        counts: Dict[ControlPoint, int] = defaultdict(int)
        for loss in self.front_line_losses:
            counts[loss.origin] += 1
        return counts

    def casualty_count(self, control_point: ControlPoint) -> int:
        return self._casualties_by_origin.get(control_point, 0)

    def front_line_losses_by_type(self, player: Player) -> dict[GroundUnitType, int]:
        losses_by_type: dict[GroundUnitType, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_front_line
        else:
            losses = self.ground_losses.enemy_front_line
        for loss in losses:
            losses_by_type[loss.unit_type] += 1
        return losses_by_type

    def motorpool_losses_by_type(self, player: Player) -> dict[GroundUnitType, int]:
        losses_by_type: dict[GroundUnitType, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_motorpool
        else:
            losses = self.ground_losses.enemy_motorpool
        for loss in losses:
            losses_by_type[loss.unit_type] += 1
        return losses_by_type

    def convoy_losses_by_type(self, player: Player) -> dict[GroundUnitType, int]:
        losses_by_type: dict[GroundUnitType, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_convoy
        else:
            losses = self.ground_losses.enemy_convoy
        for loss in losses:
            losses_by_type[loss.unit_type] += 1
        return losses_by_type

    def cargo_ship_losses_by_type(self, player: Player) -> dict[GroundUnitType, int]:
        losses_by_type: dict[GroundUnitType, int] = defaultdict(int)
        if player.is_blue:
            ships = self.ground_losses.player_cargo_ships
        else:
            ships = self.ground_losses.enemy_cargo_ships
        for hull in ships:
            for unit_type, count in hull.cargo:
                losses_by_type[unit_type] += count
        return losses_by_type

    def airlift_losses_by_type(self, player: Player) -> dict[GroundUnitType, int]:
        losses_by_type: dict[GroundUnitType, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_airlifts
        else:
            losses = self.ground_losses.enemy_airlifts
        for loss in losses:
            for unit_type in loss.cargo:
                losses_by_type[unit_type] += 1
        return losses_by_type

    def ground_object_losses_by_type(self, player: Player) -> Dict[str, int]:
        losses_by_type: Dict[str, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_ground_objects
        else:
            losses = self.ground_losses.enemy_ground_objects
        for loss in losses:
            losses_by_type[loss.theater_unit.type.id] += 1
        return losses_by_type

    def scenery_losses_by_type(self, player: Player) -> Dict[str, int]:
        losses_by_type: Dict[str, int] = defaultdict(int)
        if player.is_blue:
            losses = self.ground_losses.player_scenery
        else:
            losses = self.ground_losses.enemy_scenery
        for loss in losses:
            losses_by_type[loss.trigger_zone.name] += 1
        return losses_by_type

    def qra_losses_by_type(self, player: Player) -> Dict[AircraftType, int]:
        losses_by_type: Dict[AircraftType, int] = defaultdict(int)
        # state_data/game are only absent on lightweight Debriefings built for
        # tests; missions without intercept data simply have no QRA losses.
        state_data = getattr(self, "state_data", None)
        if state_data is None:
            return losses_by_type
        survivors = state_data.intercept_survivors
        squadrons = (
            self.game.blue.air_wing.iter_squadrons()
            if player.is_blue
            else self.game.red.air_wing.iter_squadrons()
        )
        fielded_by_squadron, squadrons_by_id = fielded_qra_by_squadron(squadrons)
        for squadron_id, loss in reconcile_intercept_losses(
            fielded_by_squadron, survivors
        ).items():
            if loss > 0:
                losses_by_type[squadrons_by_id[squadron_id].aircraft] += loss
        return losses_by_type

    def aircraft_losses_by_type(self, player: Player) -> Dict[AircraftType, int]:
        merged: Dict[AircraftType, int] = defaultdict(int)
        for unit_type, count in self.air_losses.by_type(player).items():
            merged[unit_type] += count
        for unit_type, count in self.qra_losses_by_type(player).items():
            merged[unit_type] += count
        return dict(merged)

    def loss_counts(self, player: Player) -> SideLossCounts:
        gl = self.ground_losses
        if player.is_blue:
            air = self.air_losses.player
            front_line = gl.player_front_line
            motorpool = gl.player_motorpool
            convoy = gl.player_convoy
            cargo_ships = gl.player_cargo_ships
            airlifts = gl.player_airlifts
            ground_objects = gl.player_ground_objects
            scenery = gl.player_scenery
            airfields = gl.player_airfields
        else:
            air = self.air_losses.enemy
            front_line = gl.enemy_front_line
            motorpool = gl.enemy_motorpool
            convoy = gl.enemy_convoy
            cargo_ships = gl.enemy_cargo_ships
            airlifts = gl.enemy_airlifts
            ground_objects = gl.enemy_ground_objects
            scenery = gl.enemy_scenery
            airfields = gl.enemy_airfields
        return SideLossCounts(
            aircraft=len(air) + sum(self.qra_losses_by_type(player).values()),
            front_line=len(front_line),
            motorpool=len(motorpool),
            convoy=len(convoy),
            cargo_ships=len(cargo_ships),
            airlift_cargo=sum(len(loss.cargo) for loss in airlifts),
            ground_objects=len(ground_objects),
            scenery=len(scenery),
            bases_captured=sum(
                1
                for capture in self.base_captures
                if capture.captured_by_player == player
            ),
            # A neutral base taken by one side is no loss for the other.
            bases_lost=sum(
                1
                for capture in self.base_captures
                if capture.captured_by_player == player.opponent
                and capture.control_point.captured == player
            ),
            runways_destroyed=len(airfields),
            pilots_rescued=len(self.rescued_pilots_for(player)),
        )

    def dead_aircraft(self) -> AirLosses:
        player_losses = []
        enemy_losses = []
        for unit_name in self.state_data.killed_aircraft:
            aircraft = self.unit_map.flight(unit_name)
            if aircraft is None:
                logging.error(f"Could not find Flight matching {unit_name}")
                continue
            if aircraft.flight.departure.captured.is_blue:
                player_losses.append(aircraft)
            else:
                enemy_losses.append(aircraft)
        return AirLosses(player_losses, enemy_losses)

    def dead_ground_units(self) -> GroundLosses:
        losses = GroundLosses()
        untracked: List[str] = []
        for unit_name in self.state_data.killed_ground_units:
            front_line_unit = self.unit_map.front_line_unit(unit_name)
            if front_line_unit is not None:
                if front_line_unit.origin.captured.is_blue:
                    losses.player_front_line.append(front_line_unit)
                else:
                    losses.enemy_front_line.append(front_line_unit)
                continue

            motorpool_unit = self.unit_map.motorpool_unit(unit_name)
            if motorpool_unit is not None:
                if motorpool_unit.origin.captured.is_blue:
                    losses.player_motorpool.append(motorpool_unit)
                else:
                    losses.enemy_motorpool.append(motorpool_unit)
                continue

            convoy_unit = self.unit_map.convoy_unit(unit_name)
            if convoy_unit is not None:
                if convoy_unit.convoy.player_owned.is_blue:
                    losses.player_convoy.append(convoy_unit)
                else:
                    losses.enemy_convoy.append(convoy_unit)
                continue

            cargo_ship_hull = self.unit_map.cargo_ship_hull(unit_name)
            if cargo_ship_hull is not None:
                if cargo_ship_hull.ship.player_owned.is_blue:
                    losses.player_cargo_ships.append(cargo_ship_hull)
                else:
                    losses.enemy_cargo_ships.append(cargo_ship_hull)
                continue

            ground_object = self.unit_map.theater_units(unit_name)
            if ground_object is not None:
                if ground_object.theater_unit.ground_object.is_friendly(
                    to_player=Player.BLUE
                ):
                    losses.player_ground_objects.append(ground_object)
                else:
                    losses.enemy_ground_objects.append(ground_object)
                continue

            scenery_object = self.unit_map.scenery_object(unit_name)
            # Try appending object to the name, because we do this for building statics.
            if scenery_object is not None:
                if scenery_object.ground_unit.ground_object.is_friendly(
                    to_player=Player.BLUE
                ):
                    losses.player_scenery.append(scenery_object)
                else:
                    losses.enemy_scenery.append(scenery_object)
                continue

            airfield = self.unit_map.airfield(unit_name)
            if airfield is not None:
                if airfield.captured.is_blue:
                    losses.player_airfields.append(airfield)
                elif airfield.captured.is_red:
                    losses.enemy_airfields.append(airfield)
                continue

            # We don't track infantry or map/scenery objects, so a mission can
            # end with thousands of these unclaimed deaths. Collect them and log
            # one summary instead of a line each: per-unit logging here floods
            # the handlers (a file stat + flush per line, plus the log-window UI
            # hook) and froze the debrief for ~20s on busy missions.
            untracked.append(unit_name)

        if untracked:
            logging.debug(
                "%d untracked ground unit deaths had no effect (untracked "
                "infantry or map/scenery objects). First few: %s",
                len(untracked),
                ", ".join(untracked[:10]),
            )

        # §131: a towed piece riding a tractor dies with it.
        lost = {
            loss.theater_unit.id
            for loss in losses.player_ground_objects + losses.enemy_ground_objects
        }
        for name in set(self.state_data.killed_ground_units):
            for cargo in self.unit_map.ground_transport_cargo.get(name, []):
                if cargo.theater_unit.id in lost:
                    continue
                lost.add(cargo.theater_unit.id)
                if cargo.theater_unit.ground_object.is_friendly(Player.BLUE):
                    losses.player_ground_objects.append(cargo)
                else:
                    losses.enemy_ground_objects.append(cargo)

        for unit_name in self.state_data.killed_aircraft:
            airlift_unit = self.unit_map.airlift_unit(unit_name)
            if airlift_unit is not None:
                if airlift_unit.transfer.player.is_blue:
                    losses.player_airlifts.append(airlift_unit)
                else:
                    losses.enemy_airlifts.append(airlift_unit)
                continue

        return losses

    def base_capture_events(self) -> List[BaseCaptureEvent]:
        """Keeps only the last instance of a base capture event for each base ID."""
        blue_coalition_id = 2
        seen = set()
        captures = []
        for capture in reversed(self.state_data.base_capture_events):
            # The ID string in the JSON file will be the UUID generated from retribution
            cp_id, new_owner_id_str, _name = capture.split("||")

            # Only the most recent capture event matters.
            if cp_id in seen:
                continue
            seen.add(cp_id)

            try:
                control_point = self.game.theater.find_control_point_by_id(UUID(cp_id))
            except (KeyError, ValueError):
                # Captured base is not a part of the campaign. This happens when neutral
                # bases are near the conflict. Nothing to do.
                continue
            if int(new_owner_id_str) == blue_coalition_id:
                captured_by_player = Player.BLUE
            else:
                captured_by_player = Player.RED
            if control_point.is_friendly(to_player=captured_by_player):
                # Base is currently friendly to the new owner. Was captured and
                # recaptured in the same mission. Nothing to do.
                continue

            captures.append(BaseCaptureEvent(control_point, captured_by_player))
        return captures
