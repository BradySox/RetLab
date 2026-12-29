from __future__ import annotations

import logging
import random
from datetime import datetime
from typing import Any, Optional, TYPE_CHECKING

from dcs import Mission, Point
from dcs.flyingunit import FlyingUnit
from dcs.unit import Skill
from dcs.unitgroup import FlyingGroup

from game.ato import Flight, FlightType
from game.ato.flightplans.shiprecoverytanker import RecoveryTankerFlightPlan
from game.callsigns import callsign_for_support_unit
from game.data.gunammunition import (
    GAU8_AIRCRAFT,
    GAU8_AMMUNITION,
    GAU8_DEFAULT_AMMUNITION,
)
from game.data.stationconflicts import (
    clean_rails_for_store,
    conflicting_rails,
    drop_conflicting_rails,
    rails_needing_clean,
)
from game.data.weapons import Pylon, Weapon
from game.dcs.aircraftproperties import (
    PropertyDateGate,
    combat_tree_override,
    female_pilot_model,
    home_tacan_preset,
    night_vision_overrides,
)
from game.lasercodes.lasercode import LaserCode
from game.missiongenerator.aircraft.iffcodes import (
    iff_tag,
    mode1_for,
    mode2_for,
    mode2_properties,
    mode3_for,
)
from game.missiongenerator.aircraft.formation import (
    is_airborne_start,
    space_airborne_group,
)
from game.missiongenerator.logisticsgenerator import LogisticsGenerator
from game.missiongenerator.missiondata import MissionData, AwacsInfo, TankerInfo
from game.radio.radios import RadioFrequency, RadioRegistry
from game.radio.tacan import (
    TacanBand,
    TacanChannel,
    TacanRegistry,
    TacanUsage,
    OutOfTacanChannelsError,
)
from game.retlab.airframe_condition import condition_defaults
from game.runways import RunwayData
from game.missiongenerator.missiondata import EscortInfo
from game.squadrons import Pilot
from game.missiongenerator.aeajammingluadata import jammers_in_group
from game.weather.daylight import in_darkness, theater_middle
from .aircraftbehavior import AircraftBehavior
from .aircraftpainter import AircraftPainter
from .bingoestimator import BingoEstimator
from .flightdata import FlightData
from .liveryallocator import LiveryAllocator
from .waypoints import WaypointGenerator
from ...ato.flightmember import FlightMember
from ...ato.flightplans.aewc import AewcFlightPlan
from ...ato.flightplans.flightplan import FlightPlan
from ...ato.flightplans.loiter import LoiterFlightPlan
from ...ato.flightplans.packagerefueling import PackageRefuelingFlightPlan
from ...ato.flightplans.uizonedisplay import UiZoneDisplay
from ...ato.flightplans.theaterrefueling import TheaterRefuelingFlightPlan
from ...radio.datalink import (
    DataLinkRegistry,
    DataLinkKey,
    DataLinkIdentifier,
    typed_identifier,
    VOICE_CALLSIGN_LABEL,
    VOICE_CALLSIGN_NUMBER,
    OWNSHIP_CALLSIGN,
)
from ...theater import Fob

if TYPE_CHECKING:
    from game import Game
    from game.retlab.squadron_standards import StandardsRadioPlan

_SUPPORT_FLIGHT_TYPES = frozenset(
    {FlightType.AEWC, FlightType.REFUELING, FlightType.RECOVERY}
)


def flight_time_on_target(flight_plan: FlightPlan[Any]) -> Optional[datetime]:
    """The flight's own TOT: the time its table prints at the TOT waypoint.

    Not the package's, which a SEAD or Sweep flight is offset from. Call it after
    the waypoints are built, which is what times them. A recovery tanker anchors
    on its departure, where the table's time is the takeoff, so that falls back
    to the planned TOT.
    """
    if flight_plan.package.time_over_target == datetime.min:
        return None
    waypoint = flight_plan.tot_waypoint
    if waypoint.tot is None or waypoint is flight_plan.waypoints[0]:
        return flight_plan.tot
    return waypoint.tot


class FlightGroupConfigurator:
    def __init__(
        self,
        flight: Flight,
        group: FlyingGroup[Any],
        game: Game,
        mission: Mission,
        time: datetime,
        radio_registry: RadioRegistry,
        tacan_registry: TacanRegistry,
        datalink_registry: DataLinkRegistry,
        mission_data: MissionData,
        dynamic_runways: dict[str, RunwayData],
        use_client: bool,
        livery_allocator: Optional[LiveryAllocator] = None,
        activation_by_script: bool = False,
    ) -> None:
        self.flight = flight
        self.group = group
        self.game = game
        self.mission = mission
        self.time = time
        self.radio_registry = radio_registry
        self.tacan_registry = tacan_registry
        self.datalink_registry = datalink_registry
        self.mission_data = mission_data
        self.dynamic_runways = dynamic_runways
        self.use_client = use_client
        self.livery_allocator = livery_allocator
        self.activation_by_script = activation_by_script

    def configure(self) -> FlightData:
        flight_channel = self.setup_radios()
        AircraftBehavior(self.flight.flight_type, self.mission_data).apply_to(
            self.flight, self.group
        )
        AircraftPainter(self.flight, self.group, self.livery_allocator).apply_livery()
        self.setup_props()
        self.setup_payloads()
        self.setup_fuel()

        laser_codes: list[Optional[int]] = []
        for unit, member in zip(self.group.units, self.flight.iter_members()):
            self.configure_flight_member(unit, member, laser_codes)
        self.mission_data.aea_jammers.extend(jammers_in_group(self.flight, self.group))

        divert = None
        if self.flight.divert is not None:
            divert = self.flight.divert.active_runway(
                self.game.theater, self.game.conditions, self.dynamic_runways
            )

        if self.flight.flight_type in [
            FlightType.TRANSPORT,
            FlightType.AIR_ASSAULT,
        ] and self.game.settings.plugin_option("ctld"):
            transfer = None
            if self.flight.flight_type == FlightType.TRANSPORT:
                coalition = self.game.coalition_for(player=self.flight.blue)
                transfer = coalition.transfers.transfer_for_flight(self.flight)
            self.mission_data.logistics.append(
                LogisticsGenerator(
                    self.flight, self.group, self.mission, self.game.settings, transfer
                ).generate_logistics()
            )

        waypoint_generator = WaypointGenerator(
            self.flight,
            self.group,
            self.mission,
            self.time,
            self.game.settings,
            self.mission_data,
            self.use_client,
            self.activation_by_script,
        )
        mission_start_time, waypoints = waypoint_generator.create_waypoints()
        if is_airborne_start(self.group):
            space_airborne_group(self.group)

        # Special handling for landing waypoints when:
        # 1. It's an AI-only flight
        # 2. Aircraft are not helicopters/VTOL
        # 3. Landing waypoint does not point to an airfield
        if (
            self.flight.client_count < 1
            and not self.flight.unit_type.helicopter
            and not self.flight.unit_type.lha_capable
            and isinstance(self.flight.squadron.location, Fob)
        ):
            # Need to set uncontrolled to false, otherwise the AI will skip the mission and just land
            self.group.uncontrolled = False

        divert_position: Point | None = None
        if self.flight.divert is not None:
            divert_position = self.flight.divert.position
        # A REFUEL waypoint counts as a fuel source, so a dropped one has to leave
        # this list too or bingo comes out optimistic against a tanker that is not
        # there. Not the kneeboard list, which is sliced for in-flight starts.
        bingo_waypoints = [
            waypoint
            for waypoint in self.flight.flight_plan.waypoints
            if not waypoint_generator.refuel_was_dropped(waypoint)
        ]
        bingo_estimator = BingoEstimator(
            self.flight.unit_type.fuel_consumption,
            self.flight.arrival.position,
            divert_position,
            bingo_waypoints,
        )

        # Racetrack plans carry their on-station speed to the kneeboard: the
        # racetrack row's schedule time is dwell, not transit, so the flight
        # plan table shows the planned patrol speed there instead of dist/time.
        flight_plan = self.flight.flight_plan
        patrol_speed = (
            flight_plan.patrol_speed if flight_plan.is_patrol(flight_plan) else None
        )

        flight_data = FlightData(
            package=self.flight.package,
            aircraft_type=self.flight.unit_type,
            squadron=self.flight.squadron,
            probe_adapter=self.flight.probe_adapter,
            flight_type=self.flight.flight_type,
            group_name=self.group.name,
            units=self.group.units,
            size=len(self.group.units),
            friendly=self.flight.departure.captured,
            departure_delay=mission_start_time,
            departure=self.flight.departure.active_runway(
                self.game.theater, self.game.conditions, self.dynamic_runways
            ),
            arrival=self.flight.arrival.active_runway(
                self.game.theater, self.game.conditions, self.dynamic_runways
            ),
            divert=divert,
            waypoints=waypoints,
            intra_flight_channel=flight_channel,
            bingo_fuel=bingo_estimator.estimate_bingo(),
            joker_fuel=bingo_estimator.estimate_joker(),
            custom_name=self.flight.custom_name,
            laser_codes=laser_codes,
            start_type=self.flight.start_type,
            ai_pilot_names={
                str(unit.name): pilot.name
                for unit, pilot in zip(
                    self.group.units, self.flight.roster.iter_pilots()
                )
                if pilot is not None and not pilot.player
            },
            patrol_speed=patrol_speed,
            dtc_options=self.flight.dtc_options,
            saved_points=list(self.flight.saved_points),
            saved_drawings=list(self.flight.saved_drawings),
            mission_start=self.time,
            work_zone=(
                flight_plan.ui_zone()
                if isinstance(flight_plan, UiZoneDisplay)
                else None
            ),
            activation_delay=waypoint_generator.activation_delay,
            push_time=(
                flight_plan.push_time
                if isinstance(flight_plan, LoiterFlightPlan)
                and getattr(flight_plan.layout, "hold", None) is not None
                else None
            ),
            tot=flight_time_on_target(flight_plan),
        )

        self.register_escort_leash()
        self.tag_iff_codes()

        return flight_data

    def tag_iff_codes(self) -> None:
        """Blue aircraft carry F-4E-readable IFF codes in their unit names."""
        if not self.flight.blue.is_blue:
            return
        mode1 = mode1_for(self.flight.flight_type)
        mode3 = mode3_for(self.mission_data.iff_mode3_issued)
        self.mission_data.iff_mode3_issued += 1
        properties = self.flight.unit_type.dcs_unit_type.properties
        for unit, member in zip(self.group.units, self.flight.iter_members()):
            mode2 = mode2_for(str(unit.onboard_num))
            unit.name = f"{unit.name} {iff_tag(mode1, mode2, mode3)}"
            if member.is_player:
                for prop_id, value in mode2_properties(
                    properties, member.properties, mode2
                ):
                    unit.set_property(prop_id, value)

    def register_escort_leash(self) -> None:
        if self.flight.flight_type not in [
            FlightType.ESCORT,
            FlightType.SEAD_ESCORT,
        ]:
            return

        if self.flight.package.primary_flight is None:
            return

        escort_group_id = self.flight.group_id
        escorted_group_id = self.flight.package.primary_flight.group_id
        if escort_group_id <= 0 or escorted_group_id <= 0:
            return

        engagement_range = (
            self.flight.coalition.doctrine.sead_escort_engagement_range
            if self.flight.flight_type == FlightType.SEAD_ESCORT
            else self.flight.coalition.doctrine.escort_engagement_range
        ).meters

        if self.flight.is_helo:
            engagement_range *= 0.25

        escorted_group = self.mission.find_group_by_id(escorted_group_id)
        escorted_group_name = str(escorted_group.name) if escorted_group else ""

        self.mission_data.escorts.append(
            EscortInfo(
                escort_group_id=escort_group_id,
                escorted_group_id=escorted_group_id,
                engagement_range_meters=int(engagement_range),
                escort_group_name=str(self.group.name),
                escorted_group_name=escorted_group_name,
            )
        )

    def configure_flight_member(
        self, unit: FlyingUnit, member: FlightMember, laser_codes: list[Optional[int]]
    ) -> None:
        self.set_skill(unit, member)

        # Only surface the laser code on the kneeboard when this member's loadout can
        # actually use it (LGB or targeting pod). An escort F/A-18 still gets a code
        # allocated (member.tgp_laser_code, applied to the unit for the .miz), but
        # printing a Laser Code page for an aircraft carrying neither is just noise.
        if (
            code := member.tgp_laser_code
        ) is not None and member.loadout.uses_laser_code():
            laser_codes.append(code.code)
        else:
            laser_codes.append(None)

    def setup_radios(self) -> RadioFrequency:
        freq = self.flight.frequency
        if freq is None and (freq := self.flight.package.frequency) is None:
            plan = self.standards_plan()
            freq = plan.next_frequency(self.package_role()) if plan else None
            if freq is None:
                freq = self.radio_registry.alloc_uhf()
            self.flight.package.frequency = freq
        if freq not in self.radio_registry.allocated_channels:
            self.radio_registry.reserve(freq)

        if self.flight.flight_type in {
            FlightType.AEWC,
            FlightType.REFUELING,
            FlightType.RECOVERY,
        }:
            freq = self.dedicated_support_frequency(freq)
            self.register_air_support(freq)
        elif self.flight.client_count and self.flight.squadron.radio_presets:
            freq = self.flight.squadron.radio_presets["intra_flight"][0]
        elif self.flight.frequency is None and self.flight.client_count:
            freq = self.flight.unit_type.alloc_flight_radio(self.radio_registry)

        self.group.set_frequency(freq.mhz)
        return freq

    def dedicated_support_frequency(self, channel: RadioFrequency) -> RadioFrequency:
        """Keeps every tanker and AEW&C flight on a channel of its own.

        Support flights normally inherit their package frequency, which is fine while
        each one is the only support flight in its package (the theater tanker/AEW&C
        packages). A package that fields two of them - the long range carrier strike
        puts a buddy tanker *and* an E-2 in as primary flights - would otherwise hand
        both the same frequency, and DCS builds the comms menu per frequency: only one
        of the two answers, so the other is unreachable from the cockpit.

        An explicitly assigned flight frequency is honored as-is; only the inherited
        package frequency is replaced.
        """
        if self.flight.frequency is not None:
            return channel
        plan = self.standards_plan()
        role = self.support_role() if plan is not None else None
        if plan is not None and role is not None and not self.support_only_package():
            # A buddy tanker or E-2 inside a strike package: its own standard net.
            if (standard := plan.next_frequency(role)) is not None:
                return standard
        if channel not in self.support_frequencies():
            return channel
        if plan is not None and role is not None:
            if (standard := plan.next_frequency(role)) is not None:
                return standard
        return self.radio_registry.alloc_uhf()

    def standards_plan(self) -> Optional[StandardsRadioPlan]:
        """Blue's squadron standards for this mission (§138); red keeps random."""
        try:
            if not self.flight.coalition.player.is_blue:
                return None
        except AttributeError:
            return None
        return getattr(self.mission_data, "standards_plan", None)

    def support_role(self) -> Optional[str]:
        flight_type = self.flight.flight_type
        if flight_type is FlightType.AEWC:
            return "awacs"
        if flight_type in {FlightType.REFUELING, FlightType.RECOVERY}:
            return "tanker"
        return None

    def support_only_package(self) -> bool:
        return all(
            f.flight_type in _SUPPORT_FLIGHT_TYPES for f in self.flight.package.flights
        )

    def package_role(self) -> str:
        """Which standard net a package takes: its support role, else Strike."""
        role = self.support_role()
        if role is not None and self.support_only_package():
            return role
        return "strike"

    def support_frequencies(self) -> set[RadioFrequency]:
        """The channels already claimed by tanker/AEW&C flights this mission."""
        return {tanker.freq for tanker in self.mission_data.tankers} | {
            awacs.freq for awacs in self.mission_data.awacs
        }

    def register_air_support(self, channel: RadioFrequency) -> None:
        callsign = callsign_for_support_unit(self.group)
        if isinstance(self.flight.flight_plan, AewcFlightPlan):
            self.mission_data.awacs.append(
                AwacsInfo(
                    group_name=str(self.group.name),
                    callsign=callsign,
                    freq=channel,
                    depature_location=self.flight.departure.name,
                    start_time=self.flight.flight_plan.patrol_start_time,
                    end_time=self.flight.flight_plan.patrol_end_time,
                    blue=self.flight.departure.captured,
                    unit=self.group.units[0],
                )
            )
        elif (
            isinstance(self.flight.flight_plan, TheaterRefuelingFlightPlan)
            or isinstance(self.flight.flight_plan, PackageRefuelingFlightPlan)
            or isinstance(self.flight.flight_plan, RecoveryTankerFlightPlan)
        ):
            tacan = self.flight.tacan
            plan = self.standards_plan()
            if (
                tacan is None
                and plan is not None
                and self.flight.squadron.aircraft.dcs_unit_type.tacan
            ):
                tacan = plan.next_tanker_tacan()
            if tacan is None and self.flight.squadron.aircraft.dcs_unit_type.tacan:
                try:
                    tacan = self.tacan_registry.alloc_for_band(
                        TacanBand.Y, TacanUsage.AirToAir
                    )
                except OutOfTacanChannelsError:
                    tacan = random.choice(list(self.tacan_registry.allocated_channels))
            else:
                tacan = self.flight.tacan
            layout = self.flight.flight_plan.layout
            orbit_start = getattr(layout, "patrol_start", None)
            orbit_end = getattr(layout, "patrol_end", None)
            self.mission_data.tankers.append(
                TankerInfo(
                    group_name=str(self.group.name),
                    callsign=callsign,
                    variant=self.flight.unit_type.display_name,
                    freq=channel,
                    tacan=tacan,
                    start_time=self.flight.flight_plan.patrol_start_time,
                    end_time=self.flight.flight_plan.patrol_end_time,
                    blue=self.flight.departure.captured,
                    aircraft_type=self.flight.unit_type,
                    orbit_start=orbit_start.position if orbit_start else None,
                    orbit_end=orbit_end.position if orbit_end else None,
                    recovery=isinstance(
                        self.flight.flight_plan, RecoveryTankerFlightPlan
                    ),
                    theater=isinstance(
                        self.flight.flight_plan, TheaterRefuelingFlightPlan
                    ),
                )
            )

    def set_skill(self, unit: FlyingUnit, member: FlightMember) -> None:
        if not member.is_player:
            unit.skill = self.skill_level_for(unit, member.pilot)
            return

        if self.use_client or "Pilot #1" not in unit.name:
            unit.set_client()
        else:
            unit.set_player()

    def skill_level_for(self, unit: FlyingUnit, pilot: Optional[Pilot]) -> Skill:
        squadron = self.flight.squadron
        if pilot is None:
            logging.error(f"Cannot determine skill level: {unit.name} has not pilot")
            return squadron.base_skill
        return squadron.pilot_skill(pilot)

    def setup_props(self) -> None:
        unit: FlyingUnit
        member: FlightMember
        spawn_defaults = condition_defaults(
            self.flight.unit_type.dcs_unit_type,
            self.game.date,
            self.flight.squadron.airframe_wear,
        )
        night = self.flies_in_darkness()
        home_tacan = self.home_base_tacan()
        gate = (
            self.flight.unit_type.property_date_gate
            if self.game.settings.restrict_props_by_date
            else PropertyDateGate()
        )
        for unit, member in zip(self.group.units, self.flight.iter_members()):
            props = dict(member.properties)
            if getattr(getattr(member, "pilot", None), "female", False) is True:
                props.update(
                    female_pilot_model(
                        self.flight.unit_type.dcs_unit_type.properties, props
                    )
                )
            if member.is_player:
                for prop_id, spawn_value in spawn_defaults.items():
                    props.setdefault(prop_id, spawn_value)
                if home_tacan is not None:
                    props.update(
                        home_tacan_preset(
                            self.flight.unit_type.dcs_unit_type.properties,
                            props,
                            home_tacan.number,
                            home_tacan.band.value,
                        )
                    )
            if (code := member.weapon_laser_code) is not None:
                for laser_code_config in self.flight.unit_type.laser_code_configs:
                    props.update(laser_code_config.property_dict_for_code(code.code))
            if unit.unit_type.datalink_networkable():
                self.set_datalink(props, unit.callsign_as_str())
            props.update(
                combat_tree_override(
                    self.flight.unit_type.dcs_unit_type.properties,
                    props,
                    self.game.settings.f4e_combat_tree.value,
                )
            )
            if night:
                props.update(
                    night_vision_overrides(
                        self.flight.unit_type.dcs_unit_type.properties,
                        props,
                        gate,
                        self.game.date,
                    )
                )
            if self.game.settings.restrict_props_by_date:
                self.degrade_props_for_date(props)
            for prop_id, value in props.items():
                unit.set_property(prop_id, value)

    def home_base_tacan(self) -> Optional[TacanChannel]:
        """The departure field's or ship's TACAN, for jets that preset it at spawn."""
        if not self.flight.unit_type.preset_home_tacan:
            return None
        return self.flight.departure.active_runway(
            self.game.theater, self.game.conditions, self.dynamic_runways
        ).tacan

    def flies_in_darkness(self) -> bool:
        """Whether any of this flight, start-up to landing, is before sunrise or
        after sunset at the middle of the theater."""
        plan = self.flight.flight_plan
        start = max(self.time, plan.startup_time())
        try:
            end = max(start, plan.landing_time)
        except NotImplementedError:
            end = start
        theater = self.game.theater
        return in_darkness(theater_middle(theater), theater.timezone, start, end)

    def degrade_props_for_date(
        self, props: dict[str, bool | float | int | str]
    ) -> None:
        """Clamp date-gated aircraft properties (e.g. JHMCS) to a period-correct value.

        Mirrors weapon date-gating. We resolve each gated property against the unit
        type's default and force-set the fallback when needed, because an unset helmet
        device still defaults to JHMCS in the .miz — so only inspecting ``props`` would
        miss the (common) defaulted case.
        """
        date = self.game.date
        unit_type = self.flight.unit_type
        gate = unit_type.property_date_gate
        for prop in gate.gated_props(unit_type.dcs_unit_type.properties):
            if prop.values is None or prop.default is None:
                continue
            current = props.get(prop.identifier, prop.default)
            clamped = gate.period_correct_value(prop, current, date)
            if clamped is not None and clamped != current:
                props[prop.identifier] = clamped
        props.update(gate.refit_locks(unit_type.dcs_unit_type.properties, date))

    def set_datalink(
        self, props: dict[str, bool | float | int | str], callsign: str
    ) -> None:
        vcl = callsign[:-2][0] + callsign[:-2][-1]
        vcn = callsign[-2:]
        # A typed identifier is kept (AircraftGenerator reserved it before any
        # allocation); the voice callsign is still filled around it.
        identifier = typed_identifier(self.flight.unit_type, props)
        if identifier is None:
            identifier = self.datalink_registry.alloc_for_aircraft(
                self.flight.unit_type
            )
        self.set_datalink_props(props, vcl.upper(), vcn, identifier)

    @staticmethod
    def set_datalink_props(
        props: dict[str, bool | float | int | str],
        label: str,
        number: str,
        identifier: DataLinkIdentifier,
    ) -> None:
        if identifier.type in [DataLinkKey.LINK16, DataLinkKey.SADL]:
            if not props.get(VOICE_CALLSIGN_LABEL):
                props[VOICE_CALLSIGN_LABEL] = label
            if not props.get(VOICE_CALLSIGN_NUMBER):
                props[VOICE_CALLSIGN_NUMBER] = number
        elif identifier.type in [DataLinkKey.IDM]:
            if not props.get(OWNSHIP_CALLSIGN):
                props[OWNSHIP_CALLSIGN] = f"G-{identifier.id}"
        props[identifier.type.value] = identifier.id

    def setup_payloads(self) -> None:
        for unit, member in zip(self.group.units, self.flight.iter_members()):
            self.setup_payload(unit, member)

    def setup_payload(self, unit: FlyingUnit, member: FlightMember) -> None:
        unit.pylons.clear()

        loadout = member.loadout
        if self.game.settings.restrict_weapons_by_date:
            loadout = loadout.degrade_for_date(
                self.flight.unit_type,
                self.game.date,
                self.flight.squadron.coalition.faction,
            )
        # Upstream matched seeker heads only under the date rule; the two are unrelated.
        if (
            not member.is_player
            or self.game.settings.apply_target_overrides_to_loadouts
        ):
            loadout = loadout.clone()
            loadout.apply_target_overrides(self.flight.package.target)
        aircraft_id = unit.type
        if conflicting_rails(aircraft_id, loadout.pylons):
            loadout = loadout.clone()
            drop_conflicting_rails(aircraft_id, loadout.pylons, unit.name)
        clean = Weapon.with_clsid("<CLEAN>")
        if clean is not None and rails_needing_clean(aircraft_id, loadout.pylons):
            loadout = loadout.clone()
            clean_rails_for_store(aircraft_id, loadout.pylons, clean)

        if unit.type in GAU8_AIRCRAFT:
            ammo_type = (
                loadout.ammo_type
                if loadout.ammo_type in GAU8_AMMUNITION
                else GAU8_DEFAULT_AMMUNITION
            )
            # pydcs infers None for this field, but serializes integer DCS indices.
            unit.ammo_type = ammo_type  # type: ignore[assignment]

        for pylon_number, weapon in loadout.pylons.items():
            if weapon is None:
                continue
            pylon = Pylon.for_aircraft(self.flight.unit_type, pylon_number)
            settings = self._merge_laser_code(
                loadout.pylon_settings.get(pylon_number),
                weapon,
                member.weapon_laser_code,
            )
            pylon.equip(unit, weapon, settings)

    @staticmethod
    def _merge_laser_code(
        base: Optional[dict[str, Any]],
        weapon: Weapon,
        laser_code: Optional[LaserCode],
    ) -> Optional[dict[str, Any]]:
        """Settings to write for this pylon, laser code included.

        DCS reads a weapon's settings table as the whole truth: a key that is absent
        is not fitted, and a bomb's fuze lives in that table. Start from the weapon's
        own defaults, which is what DCS applies when no table is written at all.
        """
        if laser_code is None or not weapon.accepts_laser_code():
            return base
        settings = weapon.create_settings()
        defaults = settings.to_dict() if settings is not None else {}
        merged = {**defaults, **(base or {})}
        merged["laser_code"] = laser_code.code
        return merged

    def setup_fuel(self) -> None:
        fuel = self.flight.state.estimate_fuel()
        if fuel < 0:
            logging.warning(
                f"Flight {self.flight} is estimated to have no fuel at mission start. "
                "This estimate does not account for external fuel tanks. Setting "
                "starting fuel to 100kg."
            )
            fuel = 100
        for unit, pilot in zip(self.group.units, self.flight.roster.iter_pilots()):
            if pilot is not None and pilot.player:
                unit.fuel = fuel
            else:
                unit.fuel = self.flight.fuel
