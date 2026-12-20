from __future__ import annotations

import logging
from dataclasses import replace
from datetime import datetime
from functools import cached_property
from typing import Any, Dict, List, TYPE_CHECKING, Tuple

from dcs import Point
from dcs.action import AITaskPush
from dcs.condition import FlagIsTrue, GroupDead, Or, FlagIsFalse
from dcs.country import Country
from dcs.datalinks.datalink import DataLinkType
from dcs.datalinks.datalinkbase import DataLinkSettingsWithFlightLead
from dcs.datalinks.link16 import Link16Network, ViperLink16NetworkMemberLink
from dcs.mission import Mission
from dcs.statics import Fortification
from dcs.terrain.terrain import NoParkingSlotError
from dcs.triggers import TriggerOnce, Event
from dcs.unit import Skill
from dcs.unitgroup import FlyingGroup, StaticGroup

from game.ato.airtaaskingorder import AirTaskingOrder
from game.ato.flight import Flight
from game.ato.flightstate import Completed, WaitingForStart
from game.ato.flighttype import FlightType
from game.ato.package import Package
from game.ato.starttype import StartType
from game.missiongenerator.countryassigner import CountryAssigner
from game.missiongenerator.interceptluadata import (
    QRA_ENGAGEMENT_RANGE_NM,
    QRA_GCI_MAX_RADIUS_NM,
    InterceptEntry,
    PlayerAlertEntry,
    dispatcher_tuning,
)
from game.missiongenerator.missiondata import MissionData
from game.missiongenerator.redscrambleluadata import (
    MAX_RED_SCRAMBLE_TYPES,
    RedScrambleTemplate,
)
from game.squadrons.intercept_reserve import (
    ai_qra_resource_count,
    qra_player_manned_count,
)
from game.radio.radios import RadioRegistry
from game.radio.tacan import TacanRegistry
from game.retlab.ai_fill import (
    AiFillEscort,
    AiFillPair,
    ai_fill_wanted,
    escort_task_of,
)
from game.runways import RunwayData
from game.settings import Settings
from game.theater.airfieldclearance import qra_anchor_position
from game.theater.blockedparking import occupy_blocked_stands
from game.theater.controlpoint import (
    Airfield,
    ControlPoint,
    Fob,
)
from game.unitmap import UnitMap
from .aircraftpainter import AircraftPainter
from .aitwin import ai_twin_view, copy_identity, player_units, twin_group_name
from .liveryallocator import LiveryAllocator
from .flightdata import FlightData
from .flightgroupconfigurator import FlightGroupConfigurator
from .flightgroupspawner import FlightGroupSpawner
from .modex import ModexAllocator
from .untaskedculling import airfields_players_see
from ...radio.datalink import DataLinkRegistry, typed_identifier

if TYPE_CHECKING:
    from game import Game
    from game.squadrons import Squadron


class AircraftGenerator:
    def __init__(
        self,
        mission: Mission,
        settings: Settings,
        game: Game,
        time: datetime,
        radio_registry: RadioRegistry,
        tacan_registry: TacanRegistry,
        datalink_registry: DataLinkRegistry,
        unit_map: UnitMap,
        mission_data: MissionData,
        helipads: dict[ControlPoint, list[StaticGroup]],
        ground_spawns_roadbase: dict[ControlPoint, list[Tuple[StaticGroup, Point]]],
        ground_spawns_large: dict[ControlPoint, list[Tuple[StaticGroup, Point]]],
        ground_spawns: dict[ControlPoint, list[Tuple[StaticGroup, Point]]],
        country_assigner: CountryAssigner,
    ) -> None:
        self.mission = mission
        self.settings = settings
        self.game = game
        self.time = time
        self.radio_registry = radio_registry
        self.tacan_registy = tacan_registry
        self.datalink_registry = datalink_registry
        self.unit_map = unit_map
        self.flights: List[FlightData] = []
        self.mission_data = mission_data
        self.helipads = helipads
        self.ground_spawns_roadbase = ground_spawns_roadbase
        self.ground_spawns_large = ground_spawns_large
        self.ground_spawns = ground_spawns
        self.country_assigner = country_assigner
        self.modex_allocator = ModexAllocator(game)
        self.livery_allocator = LiveryAllocator()

    @cached_property
    def use_client(self) -> bool:
        """True if Client should be used instead of Player."""
        blue_clients = self.client_slots_in_ato(self.game.blue.ato)
        red_clients = self.client_slots_in_ato(self.game.red.ato)
        return blue_clients + red_clients > 1

    @staticmethod
    def client_slots_in_ato(ato: AirTaskingOrder) -> int:
        total = 0
        for package in ato.packages:
            for flight in package.flights:
                total += flight.client_count
        return total

    def clear_parking_slots(self) -> None:
        terrain_name = self.game.theater.terrain.name
        for cp in self.game.theater.controlpoints:
            for parking_slot in cp.parking_slots:
                parking_slot.unit_id = None
            if isinstance(cp, Airfield):
                occupy_blocked_stands(terrain_name, cp.airport.name, cp.parking_slots)

    def _prioritized_packages(self, ato: AirTaskingOrder) -> List[Package]:
        """Returns the packages in the order they should be generated."""
        return sorted(
            ato.packages,
            key=lambda p: (
                (
                    1
                    if any(
                        f.flight_type in [FlightType.AEWC, FlightType.REFUELING]
                        for f in p.flights
                    )
                    else 0
                ),
                p.time_over_target,
            ),
        )

    def generate_flights(
        self,
        ato: AirTaskingOrder,
        dynamic_runways: Dict[str, RunwayData],
    ) -> None:
        """Adds aircraft to the mission for every flight in the ATO.

        Aircraft generation is done by walking the ATO and spawning each flight in turn.
        After the flight is generated the group is added to the UnitMap so aircraft
        deaths can be tracked. Each flight spawns under its squadron's DCS country
        (resolved by ``CountryAssigner``) so mixed-nation sides get nation-specific
        voiceovers/comms (#627).

        Args:
            ato: The ATO to spawn aircraft for.
            dynamic_runways: Runway data for carriers and FARPs.
        """
        self._reserve_frequencies_and_tacan(ato)

        for package in reversed(self._prioritized_packages(ato)):
            logging.info(f"Generating package for target: {package.target.name}")
            if not package.flights:
                continue
            spawned_flights: list[Flight] = []
            first_pair = len(self.mission_data.ai_fill_pairs)
            for flight in package.flights:
                if flight.alive and not isinstance(flight.state, Completed):
                    if not flight.squadron.location.runway_is_operational():
                        logging.warning(
                            f"Runway not operational, skipping flight: {flight.flight_type}"
                        )
                        flight.return_pilots_and_aircraft()
                        continue
                    logging.info(f"Generating flight: {flight.unit_type}")
                    country = self.country_assigner.for_squadron(flight.squadron)
                    group = self.create_and_configure_flight(
                        flight, country, dynamic_runways
                    )
                    self.unit_map.add_aircraft(group, flight)
                    if ai_fill_wanted(flight, self.settings):
                        self._spawn_ai_twin(flight, country, dynamic_runways, group)
                    spawned_flights.append(flight)
            self._hand_escorts_to_twin(package, spawned_flights, first_pair)
            if (
                package.primary_flight is not None
                and package.primary_flight.flight_plan.is_formation(
                    package.primary_flight.flight_plan
                )
            ):
                splittrigger = TriggerOnce(Event.NoEvent, f"Split-{id(package)}")
                splittrigger.add_condition(FlagIsTrue(flag=f"split-{id(package)}"))
                splittrigger.add_condition(Or())
                splittrigger.add_condition(FlagIsFalse(flag=f"split-{id(package)}"))
                splittrigger.add_condition(GroupDead(package.primary_flight.group_id))
                for flight in package.flights:
                    if flight.flight_type.is_escort_type:
                        splittrigger.add_action(AITaskPush(flight.group_id, 1))
                if len(splittrigger.actions) > 0:
                    self.mission.triggerrules.triggers.append(splittrigger)

        # at this point all flights were generated, so now start setting up datalink...
        # Blue and red each run this pass, so only this side's packages are linked.
        # Clearing the table here instead wiped blue's before package control (§117).
        self._link_datalink_on_package_level_and_awacs({id(p) for p in ato.packages})

    def _link_datalink_on_package_level_and_awacs(self, packages: set[int]) -> None:
        for key, flights in self.mission_data.packages.items():
            if key not in packages:
                continue
            for f in flights:
                if not f.aircraft_type.dcs_unit_type.networked_datalink:
                    continue
                for awacs in self.mission_data.awacs:
                    if awacs.blue == f.friendly:
                        for u in f.units:
                            assert u.datalink is not None
                            if u.datalink.link_type == DataLinkType.LINK16:
                                u.datalink.network.add_donor(awacs.unit.id)
                for unit in f.units:
                    assert unit.datalink is not None
                    link_type = unit.datalink.link_type
                    # check if there's room as team members
                    for package_flight in flights:
                        dcs_type = package_flight.aircraft_type.dcs_unit_type
                        if f is package_flight or not dcs_type.networked_datalink:
                            continue
                        default_link = dcs_type.get_default_datalink()
                        if default_link and link_type != default_link.link_type:
                            continue
                        pf_lead = package_flight.units[0]
                        if not (
                            unit.datalink.network.has_donors
                            and unit.datalink.network.add_donor(pf_lead.id)
                            or unit.datalink.network.add_member(pf_lead.id)
                        ):
                            break

    def spawn_unused_aircraft(self) -> None:
        bases = [
            cp
            for cp in self.game.theater.controlpoints
            if isinstance(cp, Airfield) or isinstance(cp, Fob)
        ]
        seen = airfields_players_see(self.game, bases)
        for control_point in bases:
            for squadron in control_point.squadrons:
                if self._cull_untasked(squadron) or control_point not in seen:
                    continue
                country = self.country_assigner.for_squadron(squadron)
                try:
                    self._spawn_unused_for(squadron, country)
                except NoParkingSlotError:
                    # If we run out of parking, stop spawning aircraft at this base.
                    break

    def spawn_intercept_templates(self) -> None:
        setting_engagement_nm = QRA_ENGAGEMENT_RANGE_NM
        setting_gci_nm = QRA_GCI_MAX_RADIUS_NM
        forward_defense = self.game.settings.qra_forward_defense
        warsaw_pact_gci = self.game.settings.opfor_qra_warsaw_pact_gci
        self._qra_anchored: set[str] = set()

        for control_point in self.game.theater.controlpoints:
            if not isinstance(control_point, Airfield):
                continue
            # A cratered runway cannot launch jets, so field no QRA there (this
            # also suppresses the §1 PlayerAlertEntry scramble cue below — no
            # alert flight spawned means nothing to cue); the reserve auto-resumes
            # once the runway repairs. Mirrors the normal-flight runway guard in
            # generate_flights. debug, not warning: a downed runway skipping QRA
            # is expected and recurs every turn until repair.
            if not control_point.runway_is_operational():
                logging.debug(
                    f"Runway not operational, skipping QRA at {control_point.name}"
                )
                continue

            base_is_blue = control_point.captured.is_blue
            # GCI-ambush posture (Vietnam W5): a gci_ambush doctrine shrinks this
            # side's engage/scramble radii to the era's late, close GCI slash and
            # flags the Lua-side hit-and-run leash. Forward defense (when on, and
            # never for an ambush doctrine) instead opens the scramble radius so rear
            # fields answer raids at the front. Other doctrines with forward defense
            # off pass the settings through unchanged.
            doctrine = self.game.coalition_for(control_point.captured).doctrine
            tuning = dispatcher_tuning(
                doctrine, setting_engagement_nm, setting_gci_nm, forward_defense
            )

            for squadron in control_point.squadrons:
                if not squadron.capable_of(FlightType.BARCAP):
                    continue

                country = self.country_assigner.for_squadron(squadron)

                available_pilots = (
                    squadron.number_of_available_pilots
                    if squadron.pilot_limits_enabled
                    else None
                )
                # A blue squadron the player has put on QRA gets a "raid inbound —
                # scramble" cue at its base (the alert flight itself is fragged at
                # planning, in Coalition._plan_player_qra). Emitted even when the AI
                # dispatcher entry below is skipped (a fully player-manned base).
                manned = qra_player_manned_count(
                    squadron.qra_player_manned,
                    squadron.intercept_reserve,
                    squadron.owned_aircraft,
                )
                if base_is_blue and manned > 0:
                    self.mission_data.player_alert_entries.append(
                        PlayerAlertEntry(
                            airbase_name=control_point.name,
                            coalition="BLUE",
                            # Never widen the human's cue. The player's alert flight
                            # defends its own field (a HomeBaseDefenseZone CAP), so a
                            # cue at the forward-defense reach would be constant false
                            # alarms for raids 200 NM away. min() also preserves the
                            # ambush doctrine's *shrunk* radius (Vietnam scrambles late).
                            scramble_radius_nm=min(tuning.scramble_nm, setting_gci_nm),
                        )
                    )
                # Player-manned QRA airframes (§1) are fragged as a cold-start
                # alert flight at planning, so they're debited here -- the AI
                # dispatcher only fields the reserve the player didn't take.
                resource_count = ai_qra_resource_count(
                    squadron.intercept_reserve,
                    squadron.owned_aircraft,
                    available_pilots,
                    squadron.qra_player_manned,
                )
                if resource_count <= 0:
                    continue

                template_prefix = f"Intercept|{control_point.name}|{squadron.id}"

                flight = Flight(
                    Package(squadron.location, self.game.db.flights),
                    squadron,
                    2,
                    FlightType.BARCAP,
                    StartType.COLD,
                    divert=None,
                    claim_inv=False,
                )
                flight.state = Completed(flight, self.game.settings)

                try:
                    group = FlightGroupSpawner(
                        flight,
                        country,
                        self.mission,
                        self.helipads,
                        self.ground_spawns_roadbase,
                        self.ground_spawns_large,
                        self.ground_spawns,
                        self.mission_data,
                    ).create_intercept_template(template_prefix)
                except NoParkingSlotError:
                    logging.warning(
                        f"No parking slots available for QRA template at "
                        f"{control_point.name} ({squadron}); skipping intercept entry."
                    )
                    continue
                else:
                    if group is None:
                        continue

                    # The QRA reserve is the squadron's own jets -- they wear
                    # the squadron modex sequence and paint too (§62; clones
                    # copy both). Unpainted, they launched in stock paint (test 62).
                    self.modex_allocator.assign(squadron, group, country)
                    AircraftPainter(flight, group, self.livery_allocator).apply_livery()
                    self.mission_data.intercept_entries.append(
                        InterceptEntry(
                            squadron_id=str(squadron.id),
                            squadron_name=str(squadron),
                            airbase_name=control_point.name,
                            template_prefix=template_prefix,
                            coalition="BLUE" if base_is_blue else "RED",
                            resource_count=resource_count,
                            engagement_range_nm=tuning.engage_nm,
                            gci_max_radius_nm=tuning.scramble_nm,
                            ambush=tuning.ambush,
                            disengage_radius_nm=tuning.disengage_nm,
                            warsaw_pact_gci=warsaw_pact_gci and not base_is_blue,
                        )
                    )
                    self._place_qra_anchor(control_point, country)
                finally:
                    flight.roster.clear()

    def _place_qra_anchor(self, control_point: Airfield, country: Country) -> None:
        """The static MOOSE's EASYGCICAP anchors this base's airwing on (§1).

        Named exactly after the airbase, hidden on the F10 map, placed clear of the
        runway bands and stands; one per base. A base with no clear spot gets none
        and the plugin fields no QRA there.
        """
        if control_point.name in self._qra_anchored:
            return
        self._qra_anchored.add(control_point.name)
        spot = qra_anchor_position(self.game.theater, control_point)
        if spot is None:
            logging.warning(
                f"QRA: no clear spot for the anchor static at {control_point.name}; "
                "that base fields no QRA this turn."
            )
            return
        group = self.mission.static_group(
            country=country,
            name=control_point.name,
            _type=Fortification.Container_brown,
            position=Point(spot[0], spot[1], self.mission.terrain),
            heading=0,
            hidden=True,
        )
        # MOOSE finds a static by its unit name; pydcs appends " object" to it.
        group.units[0].name = control_point.name

    def spawn_red_scramble_templates(self) -> None:
        """Cold late-activation red interceptor templates for the host F10 menu (§61).

        With ``host_red_scramble`` on, one 2-ship template per distinct red fighter
        type (best BARCAP airframe first, capped at ``MAX_RED_SCRAMBLE_TYPES``) is
        parked late-activation at its squadron's home field -- the QRA clone pattern.
        The ``redscramble`` plugin SPAWN-clones a template at whichever red base the
        host picks (MOOSE ``SpawnAtAirbase`` re-bases the clone, so the template's
        own parking spot is irrelevant to where it launches).

        ``claim_inv=False`` and no UnitMap entry: these are **untracked event-tool
        freebies by design** (the §20 drop-spawn cheat precedent) -- red is never
        debited an airframe and a dead clone changes nothing at the turn boundary.
        A template that cannot be built (no parking, spawn error) is skipped; this
        cheat must never break mission generation.
        """
        if not self.game.settings.host_red_scramble:
            return

        candidates: dict[Any, Squadron] = {}
        for control_point in self.game.theater.controlpoints:
            if not isinstance(control_point, Airfield):
                continue
            if control_point.captured.is_blue or control_point.captured.is_neutral:
                continue
            for squadron in control_point.squadrons:
                aircraft = squadron.aircraft
                if aircraft.helicopter or not aircraft.capable_of(FlightType.BARCAP):
                    continue
                if aircraft not in candidates:
                    candidates[aircraft] = squadron

        ordered = sorted(
            candidates.items(),
            key=lambda item: (
                -item[0].task_priority(FlightType.BARCAP),
                item[0].variant_id,
            ),
        )
        for aircraft, squadron in ordered[:MAX_RED_SCRAMBLE_TYPES]:
            group_name = f"RedScramble|{aircraft.variant_id}"
            country = self.country_assigner.for_squadron(squadron)
            flight = Flight(
                Package(squadron.location, self.game.db.flights),
                squadron,
                2,
                FlightType.BARCAP,
                StartType.COLD,
                divert=None,
                claim_inv=False,
            )
            flight.state = Completed(flight, self.game.settings)
            try:
                group = FlightGroupSpawner(
                    flight,
                    country,
                    self.mission,
                    self.helipads,
                    self.ground_spawns_roadbase,
                    self.ground_spawns_large,
                    self.ground_spawns,
                    self.mission_data,
                ).create_intercept_template(group_name)
            except Exception:
                logging.warning(
                    "Could not create the red-scramble template for %s at %s; "
                    "the host menu skips this type.",
                    aircraft,
                    squadron.location,
                    exc_info=True,
                )
                continue
            else:
                # Painted while the roster still holds the members it reads.
                if group is not None:
                    self.modex_allocator.assign(squadron, group, country)
                    AircraftPainter(flight, group, self.livery_allocator).apply_livery()
            finally:
                flight.roster.clear()
            if group is None:
                continue
            self.mission_data.red_scramble_templates.append(
                RedScrambleTemplate(group_name=group_name, label=aircraft.variant_id)
            )

    def _cull_untasked(self, squadron: Squadron) -> bool:
        if squadron.coalition.player.is_blue:
            return self.game.settings.perf_disable_untasked_blufor_aircraft
        if squadron.coalition.player.is_red:
            return self.game.settings.perf_disable_untasked_opfor_aircraft
        return False

    def _spawn_unused_for(self, squadron: Squadron, country: Country) -> None:
        assert isinstance(squadron.location, Airfield) or isinstance(
            squadron.location, Fob
        )
        for _ in range(squadron.untasked_aircraft):
            flight = Flight(
                Package(squadron.location, self.game.db.flights),
                squadron,
                1,
                FlightType.BARCAP,
                StartType.COLD,
                divert=None,
                claim_inv=False,
            )
            flight.state = Completed(flight, self.game.settings)

            group = FlightGroupSpawner(
                flight,
                country,
                self.mission,
                self.helipads,
                self.ground_spawns_roadbase,
                self.ground_spawns_large,
                self.ground_spawns,
                self.mission_data,
            ).create_idle_aircraft()
            if group:
                if (
                    squadron.coalition.player.is_red
                    and squadron.aircraft.flyable
                    and (
                        self.game.settings.enable_squadron_pilot_limits
                        or squadron.number_of_available_pilots > 0
                    )
                    and self.game.settings.untasked_opfor_client_slots
                ):
                    flight.state = WaitingForStart(
                        flight, self.game.settings, self.time
                    )
                    group.uncontrolled = False
                    group.units[0].skill = Skill.Client
                # Number before paint: the livery follows the board number.
                self.modex_allocator.assign(squadron, group, country)
                AircraftPainter(flight, group, self.livery_allocator).apply_livery()
                self.unit_map.add_aircraft(group, flight)

    def create_and_configure_flight(
        self, flight: Flight, country: Country, dynamic_runways: Dict[str, RunwayData]
    ) -> FlyingGroup[Any]:
        """Creates and configures the flight group in the mission."""
        group = FlightGroupSpawner(
            flight,
            country,
            self.mission,
            self.helipads,
            self.ground_spawns_roadbase,
            self.ground_spawns_large,
            self.ground_spawns,
            self.mission_data,
        ).create_flight_group()

        # Hornet/Tomcat squadrons wear sequenced board numbers (§62); tasked
        # flights are generated first, so they take the low modexes (X00 up).
        self.modex_allocator.assign(flight.squadron, group, country, flight)

        flight_data = FlightGroupConfigurator(
            flight,
            group,
            self.game,
            self.mission,
            self.time,
            self.radio_registry,
            self.tacan_registy,
            self.datalink_registry,
            self.mission_data,
            dynamic_runways,
            self.use_client,
            self.livery_allocator,
        ).configure()

        self.flights.append(flight_data)

        if not self.mission_data.packages.get(id(flight.package)):
            self.mission_data.packages[id(flight.package)] = []
        self.mission_data.packages[id(flight.package)].append(flight_data)

        dcs_type = flight.unit_type.dcs_unit_type
        if dcs_type.networked_datalink:
            self.setup_internal_datalink_network(group)

        return group

    def _spawn_ai_twin(
        self,
        flight: Flight,
        country: Country,
        dynamic_runways: Dict[str, RunwayData],
        client_group: FlyingGroup[Any],
    ) -> None:
        """Build the late-activated AI copy of the flight's player seats (§113).

        The aifill plugin activates it if nobody takes a player seat. It is not
        on the kneeboard, and its aircraft map to the same pilots as the seats it
        replaces, so a loss lands on whoever was rostered.
        """
        client_data = self.flights[-1]
        client_units = player_units(flight, client_group)
        with ai_twin_view(flight, self.time):
            twin = FlightGroupSpawner(
                flight,
                country,
                self.mission,
                self.helipads,
                self.ground_spawns_roadbase,
                self.ground_spawns_large,
                self.ground_spawns,
                self.mission_data,
            ).create_flight_group(twin_group_name(str(client_group.name)))
            copy_identity(client_units, twin)
            twin_data = FlightGroupConfigurator(
                flight,
                twin,
                self.game,
                self.mission,
                self.time,
                self.radio_registry,
                self.tacan_registy,
                self.datalink_registry,
                self.mission_data,
                dynamic_runways,
                self.use_client,
                self.livery_allocator,
                activation_by_script=True,
            ).configure()
            twin.late_activation = True
            twin.set_frequency(client_data.intra_flight_channel.mhz)
            if flight.unit_type.dcs_unit_type.networked_datalink:
                self.setup_internal_datalink_network(twin)
            self.unit_map.add_aircraft(twin, flight)

        client_data.ai_fill = True
        self.mission_data.ai_fill_pairs.append(
            AiFillPair(
                client_group=str(client_group.name),
                twin_group=str(twin.name),
                coalition="blue" if flight.blue.is_blue else "red",
                activate_after=max(0, int(twin_data.departure_delay.total_seconds())),
                client_activation=(
                    0
                    if client_data.activation_delay is None
                    else max(0, int(client_data.activation_delay.total_seconds()))
                ),
                message=(
                    f"{client_data.callsign} has no players. AI flies its tasking "
                    f"({len(twin.units)} x {flight.unit_type.display_name})."
                ),
            )
        )

    def _hand_escorts_to_twin(
        self, package: Package, spawned: list[Flight], first_pair: int
    ) -> None:
        """Give a primary flight's twin the package's AI escorts (§113).

        Their Escort tasks name the client group's id, so the aifill plugin pushes
        each one a fresh task on the twin when it launches.
        """
        pairs = self.mission_data.ai_fill_pairs
        primary = package.primary_flight
        if primary is None or len(pairs) == first_pair:
            return
        client = self.mission.find_group_by_id(primary.group_id)
        if client is None:
            return
        escorts: list[AiFillEscort] = []
        for flight in spawned:
            if flight is primary or not flight.flight_type.is_escort_type:
                continue
            group = self.mission.find_group_by_id(flight.group_id)
            if group is None:
                continue
            # A player escort flies its own; its AI twin, if any, needs the task.
            groups = [] if flight.client_count else [group]
            twin = self.mission.find_group(twin_group_name(str(group.name)))
            if twin is not None:
                groups.append(twin)
            for escort_group in groups:
                if not isinstance(escort_group, FlyingGroup):
                    continue
                escort = escort_task_of(escort_group)
                if escort is not None:
                    escorts.append(escort)
        if not escorts:
            return
        for index in range(first_pair, len(pairs)):
            if pairs[index].client_group == str(client.name):
                pairs[index] = replace(pairs[index], escorts=tuple(escorts))

    @staticmethod
    def setup_internal_datalink_network(group: FlyingGroup[Any]) -> None:
        link = group.units[0].datalink
        if not link:
            return
        if isinstance(link.settings, DataLinkSettingsWithFlightLead):
            link.settings.flight_lead = True
        for u1 in group.units:
            assert u1.datalink is not None
            for u2 in group.units:
                if u1 is u2:
                    continue
                u1.datalink.network.add_member(u2.id)
            net = u1.datalink.network
            if (
                isinstance(net, Link16Network)
                and net.member_link_type == ViperLink16NetworkMemberLink
            ):
                for member_link in net.team_members:
                    assert isinstance(member_link, ViperLink16NetworkMemberLink)
                    member_link.tdoa = True

    def _reserve_frequencies_and_tacan(self, ato: AirTaskingOrder) -> None:
        for package in ato.packages:
            pfreq = package.frequency
            if pfreq and pfreq not in self.radio_registry.allocated_channels:
                self.radio_registry.reserve(pfreq)
            for f in package.flights:
                if (
                    f.frequency
                    and f.frequency not in self.radio_registry.allocated_channels
                ):
                    self.radio_registry.reserve(f.frequency)
                if f.tacan and f.tacan not in self.tacan_registy.allocated_channels:
                    self.tacan_registy.mark_unavailable(f.tacan)
                self._reserve_typed_datalink_identifiers(f)

    def _reserve_typed_datalink_identifiers(self, flight: Flight) -> None:
        """Keep the allocator off every STN a player typed in the payload editor."""
        if not flight.unit_type.dcs_unit_type.datalink_networkable():
            return
        for member in flight.iter_members():
            identifier = typed_identifier(flight.unit_type, member.properties)
            if identifier is None:
                continue
            if identifier in self.datalink_registry.allocated_identifiers:
                logging.warning(
                    "Datalink identifier %s is set on more than one aircraft; "
                    "%s keeps it as typed",
                    identifier.id,
                    flight,
                )
            self.datalink_registry.mark_unavailable(identifier)
