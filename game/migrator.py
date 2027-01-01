from __future__ import annotations

import typing
from datetime import timedelta
import logging
from itertools import chain
from typing import TYPE_CHECKING, Any, Optional

from dcs.countries import countries_by_name
from dcs.terrain import Airport, Terrain

from game.ato import FlightType
from game.campaignloader.campaign import campaign_yaml_named
from game.ato.flightplans.formation import FormationLayout
from game.ato.flightplans.waypointbuilder import WaypointBuilder
from game.ato.packagewaypoints import PackageWaypoints
from game.ato.starttype import StartType
from game.data.carrier_comms import is_retired_curated_link4
from game.data.doctrine import MODERN_DOCTRINE, COLDWAR_DOCTRINE, WWII_DOCTRINE
from game.radio.Link4Container import Link4Container
from game.theater import ParkingType, SeasonalConditions, Airfield
from game.theater.neutralborder import campaign_postures
from game.theater.theatergroundobject import ShipGroundObject, TheaterGroundObject

if TYPE_CHECKING:
    from game import Game
    from game.ato import Flight


def try_set_attr(obj: Any, attr_name: str, val: Any = None) -> None:
    if not hasattr(obj, attr_name):
        setattr(obj, attr_name, val)


class Migrator:
    def __init__(self, game: Game, is_liberation: bool):
        self.game = game
        self.is_liberation = is_liberation
        self._migrate_game()

    def _migrate_game(self) -> None:
        self._update_doctrine()
        self._update_control_points()
        self._update_packagewaypoints()
        self._update_package_attributes()
        self._update_factions()
        self._drop_abccc_flights()
        self._update_flights()
        self._update_squadrons()
        self._update_transfers()
        self._release_untasked_flights()
        self._update_weather()
        self._update_tgos()
        self._remove_convoy_ambush_teams()
        try_set_attr(self.game.settings, "motorpool_enabled", True)
        try_set_attr(self.game.settings, "motorpool_spawn_cap", 10)
        try_set_attr(self.game.settings, "csar_enabled", True)
        try_set_attr(self.game.settings, "csar_enabled_red", True)
        try_set_attr(self.game.settings, "csar_ejection_chance", 40)
        try_set_attr(self.game.settings, "csar_control_point_radius", 15)
        try_set_attr(self.game.settings, "csar_capture_radius", 30)
        try_set_attr(self.game.settings, "csar_cluster_radius", 1000)
        try_set_attr(self.game.settings, "csar_survival_turns", 3)
        try_set_attr(self.game.settings, "csar_survival_turns_hostile", 2)
        try_set_attr(self.game.settings, "csar_ai_recovery_turns", 2)
        try_set_attr(self.game.settings, "csar_player_recovery_turns", 1)
        try_set_attr(self.game.settings, "csar_start_type", StartType.WARM)
        try_set_attr(self.game.settings, "csar_rescue_ai_pilots", True)
        try_set_attr(self.game.settings, "csar_require_open_doors", False)
        try_set_attr(self.game.settings, "csar_player_hover_height", 20)
        try_set_attr(self.game.settings, "csar_player_hover_distance", 10)
        try_set_attr(self.game.settings, "csar_single_flight", False)
        try_set_attr(self.game.settings, "max_csar_flights", 2)
        try_set_attr(self.game.settings, "csar_hover_extraction", False)
        self._ensure_motorpool_tgos()
        self._drop_stray_iads_config_entries()
        self._unwire_iads_ships()
        self._wire_iads_sites_that_arrived_late()
        self._reload_terrain()
        self._update_theater()
        self._update_campaign_name()
        self._restore_neutral_border_postures()

        from game.missiongenerator.motorpoolpopulator import MotorpoolPopulator

        populator = MotorpoolPopulator(self.game)
        populator._rehome_motorpools()

    def _update_doctrine(self) -> None:
        doctrines = [
            MODERN_DOCTRINE,
            COLDWAR_DOCTRINE,
            WWII_DOCTRINE,
        ]
        for c in self.game.coalitions:
            if c.faction.doctrine.__dict__ in [d.__dict__ for d in doctrines]:
                continue
            found = False
            for d in doctrines:
                if c.faction.doctrine.max_patrol_altitude == d.max_patrol_altitude:
                    c.faction.doctrine = d
                    found = True
                    break
            if not found:
                c.faction.doctrine = MODERN_DOCTRINE

    def _update_packagewaypoints(self) -> None:
        for c in self.game.coalitions:
            for p in c.ato.packages:
                if p.waypoints and not hasattr(p.waypoints, "initial"):
                    p.waypoints = PackageWaypoints.create(p, c, False)

    def _update_package_attributes(self) -> None:
        for c in self.game.coalitions:
            # §137: drop a link to a flight that is gone or in the same package.
            flight_ids = {f.id for p in c.ato.packages for f in p.flights}
            for p in c.ato.packages:
                try_set_attr(p, "custom_name")
                try_set_attr(p, "frequency")
                p.prerequisite_flights = [
                    key for key in p.external_prerequisites() if key in flight_ids
                ]
                if isinstance(p.time_over_target, timedelta):  # type: ignore
                    p.time_over_target = (  # type: ignore
                        p.time_over_target + self.game.conditions.start_time
                    )

    def _update_control_points(self) -> None:
        is_sinai = self.game.theater.terrain.name == "SinaiMap"
        for cp in self.game.theater.controlpoints:
            cp.release_parking_slots()
            is_carrier = cp.is_carrier
            is_lha = cp.is_lha
            is_fob = cp.category == "fob"
            radio_configurable = is_carrier or is_lha or is_fob
            if radio_configurable:
                try_set_attr(cp, "frequency")
            if is_carrier or is_lha:
                try_set_attr(cp, "tacan")
                try_set_attr(cp, "tcn_name")
                try_set_attr(cp, "icls_channel")
                try_set_attr(cp, "icls_name")
                try_set_attr(cp, "link4")
                if isinstance(cp, Link4Container) and is_retired_curated_link4(
                    cp.link4
                ):
                    cp.link4 = None
            try_set_attr(cp, "convoy_spawns", {})
            try_set_attr(cp, "rail_lines", {})
            try_set_attr(cp, "ground_spawns", [])
            try_set_attr(cp, "ground_spawns_roadbase", [])
            try_set_attr(cp, "helipads_quad", [])
            try_set_attr(cp, "helipads_invisible", [])
            try_set_attr(cp, "ground_spawns_large", [])
            try_set_attr(cp.preset_locations, "motorpools", [])
            if (
                cp.dcs_airport and is_sinai and cp.dcs_airport.id == 20
            ):  # fix for Hatzor
                beacons = cp.dcs_airport.beacons
                faulty_beacon = [x for x in beacons if x.id == "airfield20_0"]
                if faulty_beacon:
                    beacons.remove([x for x in beacons if x.id == "airfield20_0"][0])
            if isinstance(cp, Airfield) and issubclass(cp.airport.__class__, Airport):
                cp.airport = cp.airport.__class__(self.game.theater.terrain)  # type: ignore

    def _update_flight_plan(self, f: Flight) -> None:
        layout = f.flight_plan.layout
        try_set_attr(layout, "nav_to", [])
        try_set_attr(layout, "nav_from", [])
        try_set_attr(layout, "custom_waypoints", [])
        if f.flight_type == FlightType.CAS:
            try_set_attr(layout, "ingress", None)
        if isinstance(layout, FormationLayout):
            if not layout.join and f.package.waypoints:
                builder = WaypointBuilder(f, [])
                layout.join = builder.join(f.package.waypoints.join)

    def _drop_abccc_flights(self) -> None:
        """§117's ABCCC (2026-12-06) and §118's Vacuum ELINT (2026-12-08) are gone;
        a saved one unpickles as a Transport (``_LEGACY_FLIGHT_TYPE_VALUES``) and is
        dropped, DM call. Nothing else puts a Transport in an AWACS package."""
        for coalition in getattr(self.game, "coalitions", ()):
            for package in list(coalition.ato.packages):
                if package.primary_task is not FlightType.AEWC:
                    continue
                for flight in list(package.flights):
                    if flight.flight_type is FlightType.TRANSPORT:
                        package.remove_flight(flight)

    def _update_flights(self) -> None:
        to_remove = []
        for f in self.game.db.flights.objects.values():
            try_set_attr(f, "frequency")
            try_set_attr(f, "tacan")
            try_set_attr(f, "tcn_name")
            try_set_attr(f, "fuel", f.unit_type.max_fuel)
            try_set_attr(f, "plane_altitude_offset", 0)
            try_set_attr(f, "use_same_livery_for_all_members", True)
            if f.package in f.squadron.coalition.ato.packages:
                self._update_flight_plan(f)
            else:
                to_remove.append(f.id)
            for m in f.roster.members:
                try_set_attr(m, "livery", None)
        for fid in to_remove:
            self.game.db.flights.remove(fid)

    def _release_untasked_flights(self) -> None:
        for cp in self.game.theater.controlpoints:
            for s in cp.squadrons:
                count = 0
                for f in s.flight_db.objects.values():
                    if f.squadron == s:
                        count += f.count
                s.return_all_pilots_and_aircraft()
                # Claim against untasked_aircraft, not owned_aircraft: QRA squadrons
                # hold intercept_reserve airframes back (untasked = owned - reserve).
                new_claim = min(count, s.untasked_aircraft)
                s.claim_inventory(new_claim)
                for i in range(new_claim):
                    s.claim_available_pilot()

    def _update_squadrons(self) -> None:
        country_dict = {
            "Netherlands": "The Netherlands",
            "CHN": "China",
        }
        # Squadrons
        for cp in self.game.theater.controlpoints:
            for s in cp.squadrons:
                preferred_task = max(
                    s.aircraft.task_priorities,
                    key=lambda x: s.aircraft.task_priorities[x],
                )
                try_set_attr(s, "primary_task", preferred_task)
                try_set_attr(s, "max_size", 12)
                try_set_attr(s, "radio_presets", {})
                try_set_attr(s, "livery_set", [])
                try_set_attr(s, "_livery_pool", [])
                if isinstance(s.country, str):
                    c = country_dict.get(s.country, s.country)
                    s.country = countries_by_name[c]()

                # code below is used to fix corruptions wrt overpopulation
                parking_type = ParkingType().from_squadron(s)
                if (
                    s.owned_aircraft < 0
                    or s.location.unclaimed_parking(parking_type) < 0
                ):
                    s.owned_aircraft = max(
                        0, s.location.unclaimed_parking(parking_type) + s.owned_aircraft
                    )

                # One-time opt-in of existing squadrons to CSAR. Guarded by a flag
                # so a player who later turns CSAR off for a squadron doesn't get
                # it re-enabled on every subsequent load.
                try_set_attr(s, "csar_auto_assign_seeded", False)
                if not s.csar_auto_assign_seeded:
                    s.enable_csar_if_capable()
                    s.csar_auto_assign_seeded = True
        # SquadronDefs
        for coa in self.game.coalitions:
            for ac, sdefs in coa.air_wing.squadron_defs.items():
                for sdef in sdefs:
                    try_set_attr(sdef, "radio_presets", {})
        self._drop_auto_assign_tasks_the_airframe_lost()

    def _drop_auto_assign_tasks_the_airframe_lost(self) -> None:
        # A task removed from a unit yaml (#1218: BAI and DEAD off the Tu-160 and
        # H-6J) stays in an old save's auto-assign set, and the planner reads only
        # that set. The setter keeps only tasks the airframe can fly.
        for cp in self.game.theater.controlpoints:
            for s in cp.squadrons:
                s.set_auto_assignable_mission_types(s.auto_assignable_mission_types)

    def _update_transfers(self) -> None:
        # Track transfers across all coalitions to detect the same object in
        # more than one coalition's containers.
        global_seen: set[int] = set()
        for coalition in self.game.coalitions:
            self._normalize_transfers_for_coalition(coalition, global_seen)

    def _normalize_transfers_for_coalition(
        self, coalition: Any, global_seen: set[int]
    ) -> None:
        """Normalize transfer player ownership for a coalition's transfers.

        Traverses the pending list plus convoy/cargo aliases, deduplicating
        transfer objects by identity. Missing and legacy-boolean owners are set
        from the containing coalition. An existing enum owner that conflicts
        with its sole container, or the same transfer reachable from more than
        one coalition, fails with a diagnostic.
        """
        transfers = coalition.transfers
        aliased = chain.from_iterable(c.transfers for c in transfers.convoys)
        shipped = chain.from_iterable(c.transfers for c in transfers.cargo_ships)
        seen: set[int] = set()
        all_transfers: list[Any] = []
        for transfer in chain(transfers.pending_transfers, aliased, shipped):
            if id(transfer) not in seen:
                seen.add(id(transfer))
                all_transfers.append(transfer)

        for transfer in all_transfers:
            if id(transfer) in global_seen:
                raise RuntimeError(
                    f"Transfer {transfer} is reachable from more than one coalition"
                )
            global_seen.add(id(transfer))

        for transfer in all_transfers:
            self._normalize_single_transfer_player(transfer, coalition)

    @staticmethod
    def _normalize_single_transfer_player(transfer: Any, coalition: Any) -> None:
        owner = getattr(transfer, "player", None)
        if owner is None:
            transfer.player = coalition.player
            return
        if isinstance(owner, bool):
            transfer.player = coalition.player
        if transfer.player != coalition.player:
            # An old save can hold one (a split airlift whose origin fell). The
            # coalition holding the order owns it; new orders are still checked
            # by PendingTransfers.validate_transfer.
            logging.warning(
                "Transfer %s had owner %s but is in the %s coalition; repaired",
                transfer,
                transfer.player,
                coalition.player,
            )
            transfer.player = coalition.player

    @typing.no_type_check
    def _update_factions(self) -> None:
        for c in self.game.coalitions:
            if isinstance(c.faction.country, str):
                c.faction.country = countries_by_name[c.faction.country]()
            if getattr(c.faction, "aircraft", None) and isinstance(
                c.faction.aircraft, list
            ):
                c.faction.aircraft = set(c.faction.aircraft)
            elif getattr(c.faction, "aircrafts", None) and isinstance(
                c.faction.aircrafts, list
            ):
                c.faction.aircraft = set(c.faction.aircrafts)
            if isinstance(c.faction.awacs, list):
                c.faction.awacs = set(c.faction.awacs)
            if isinstance(c.faction.tankers, list):
                c.faction.tankers = set(c.faction.tankers)
            if isinstance(c.faction.frontline_units, list):
                c.faction.frontline_units = set(c.faction.frontline_units)
            if isinstance(c.faction.artillery_units, list):
                c.faction.artillery_units = set(c.faction.artillery_units)
            if isinstance(c.faction.infantry_units, list):
                c.faction.infantry_units = set(c.faction.infantry_units)
            if isinstance(c.faction.logistics_units, list):
                c.faction.logistics_units = set(c.faction.logistics_units)
            if isinstance(c.faction.air_defense_units, list):
                c.faction.air_defense_units = set(c.faction.air_defense_units)
            if isinstance(c.faction.missiles, list):
                c.faction.missiles = set(c.faction.missiles)
            if isinstance(c.faction.naval_units, list):
                c.faction.naval_units = set(c.faction.naval_units)
            if isinstance(c.faction.building_set, list):
                c.faction.building_set = set(c.faction.building_set)

    def _update_weather(self) -> None:
        a = self.game.conditions.weather.atmospheric
        try_set_attr(a, "turbulence_per_10cm", 0.1)
        sc = self.game.theater.seasonal_conditions
        if not hasattr(
            self.game.theater.seasonal_conditions, "high_avg_yearly_turbulence_per_10cm"
        ):
            self.game.theater.seasonal_conditions = SeasonalConditions(
                summer_avg_pressure=sc.summer_avg_pressure,
                winter_avg_pressure=sc.winter_avg_pressure,
                summer_avg_temperature=sc.summer_avg_temperature,
                winter_avg_temperature=sc.winter_avg_temperature,
                temperature_day_night_difference=sc.temperature_day_night_difference,
                high_avg_yearly_turbulence_per_10cm=1.2,
                low_avg_yearly_turbulence_per_10cm=0.1,
                solar_noon_turbulence_per_10cm=0.8,
                midnight_turbulence_per_10cm=0.4,
                weather_type_chances=sc.weather_type_chances,
            )

    def _update_tgos(self) -> None:
        for go in self.game.theater.ground_objects:
            try_set_attr(go, "task", None)
            try_set_attr(go, "hide_on_mfd", False)
            # Movable-ship state added after some saves were written; pickle
            # bypasses __init__, so back-fill it or finish_turn's movement pass
            # raises AttributeError on pre-feature saves.
            if isinstance(go, ShipGroundObject):
                try_set_attr(go, "target_position", None)

    def _remove_convoy_ambush_teams(self) -> None:
        """Delete the hidden ambush teams a save from before 2026-10-11 may hold.

        The convoy ambush (§50) is gone; nothing sweeps its teams any more and
        nothing hides them, so one left in a save would stand on a blue supply
        road as an ordinary red group.
        """
        state = self.game.__dict__.pop("convoy_ambush_state", None) or {}
        team_ids = {
            str(record.get("tgo_id"))
            for record in state.get("ambushes", [])
            if isinstance(record, dict)
        }
        for cp in self.game.theater.controlpoints:
            for tgo in list(cp.connected_objectives):
                hidden = tgo.__dict__.pop("map_hidden", False)
                if not hidden and str(tgo.id) not in team_ids:
                    continue
                cp.connected_objectives.remove(tgo)
                try:
                    self.game.db.tgos.remove(tgo.id)
                except KeyError:
                    pass
                logging.info("Removed convoy ambush team %s from the save", tgo.name)

    def _ensure_motorpool_tgos(self) -> None:
        from game.data.groups import GroupTask
        from game.naming import namegen
        from game.theater.controlpoint import warn_if_motorpool_inside_capture_zone
        from game.theater.theatergroundobject import MotorpoolGroundObject

        control_points = self.game.theater.controlpoints
        if not self.game.settings.motorpool_enabled:
            self._register_motorpools()
            return
        from game.missiongenerator.motorpoolpopulator import motorpool_identity

        authored = {
            motorpool_identity(location.original_name, location)
            for cp in control_points
            for location in getattr(cp.preset_locations, "motorpools", [])
        }
        existing: dict[tuple[str, float, float, float], MotorpoolGroundObject] = {}
        identity: tuple[str, float, float, float]
        for cp in control_points:
            for tgo in cp.ground_objects:
                if not isinstance(tgo, MotorpoolGroundObject):
                    continue
                identity = (
                    tgo.original_name,
                    tgo.position.x,
                    tgo.position.y,
                    tgo.heading.degrees,
                )
                if identity in authored:
                    existing.setdefault(identity, tgo)  # type: ignore[unreachable]

        # Remove stale and duplicate persisted references before ensuring every
        # current authored marker has exactly one surviving TGO.
        seen: set[MotorpoolGroundObject] = set()
        for cp in control_points:
            retained: list[TheaterGroundObject] = []
            for tgo in cp.connected_objectives:
                if not isinstance(tgo, MotorpoolGroundObject):
                    retained.append(tgo)
                    continue
                identity = (
                    tgo.original_name,
                    tgo.position.x,
                    tgo.position.y,
                    tgo.heading.degrees,
                )
                if existing.get(identity) is tgo and tgo not in seen:
                    retained.append(tgo)
                    seen.add(tgo)
            cp.connected_objectives[:] = retained

        for cp in control_points:
            for location in getattr(cp.preset_locations, "motorpools", []):
                identity = motorpool_identity(location.original_name, location)
                if identity in existing:
                    continue
                name = namegen.random_objective_name()
                warn_if_motorpool_inside_capture_zone(name, location, cp)
                tgo = MotorpoolGroundObject(
                    # Codename like every other TGO; the "motorpool" category
                    # label already says what it is.
                    name,
                    location,
                    cp,
                    GroupTask.MOTORPOOL,
                )
                cp.connected_objectives.append(tgo)
                existing[identity] = tgo
        self._register_motorpools()

    def _register_motorpools(self) -> None:
        # Only begin_turn_0 fills db.tgos, so a motorpool added on load raised
        # KeyError when clicked. Runs with motorpools off too: they stay on the map.
        from game.theater.theatergroundobject import MotorpoolGroundObject

        registry = self.game.db.tgos
        for cp in self.game.theater.controlpoints:
            for tgo in cp.connected_objectives:
                if (
                    isinstance(tgo, MotorpoolGroundObject)
                    and tgo.id not in registry.objects
                ):
                    registry.add(tgo.id, tgo)

    def _drop_stray_iads_config_entries(self) -> None:
        # Must run before the late wiring, which skips every config key.
        network = self.game.theater.iads_network
        if not network.empty_config_entries():
            return
        written = _campaign_iads_config_names(getattr(self.game, "campaign_name", None))
        if written is None:
            # Without the campaign an authored bare entry cannot be told from a
            # stray one, so nothing is dropped.
            return
        dropped = network.drop_config_entries_not_in(written)
        if dropped:
            logging.info("IADS: unnamed again: %s", ", ".join(sorted(dropped)))

    def _unwire_iads_ships(self) -> None:
        unwired = self.game.theater.iads_network.unwire_ships()
        if unwired:
            logging.info("IADS: ships off the grid: %s", ", ".join(sorted(unwired)))

    def _wire_iads_sites_that_arrived_late(self) -> None:
        # The network is built once, at New Game; a site its config never named
        # was outside it for the rest of the campaign until 2026-09-21.
        network = self.game.theater.iads_network
        enrolled = network.enrol_sites_that_arrived_late(
            self.game.theater.ground_objects
        )
        if enrolled:
            logging.info("IADS: wired %s", ", ".join(sorted(enrolled)))

    def _reload_terrain(self) -> None:
        t = self.game.theater.terrain
        if issubclass(t.__class__, Terrain):
            self.game.theater.terrain = type(t)()  # type: ignore

    def _update_theater(self) -> None:
        if not hasattr(self.game.theater, "rebel_zones"):
            self.game.theater.rebel_zones = []

    def _update_campaign_name(self) -> None:
        if not hasattr(self.game, "campaign_name"):
            self.game.campaign_name = None

    def _restore_neutral_border_postures(self) -> None:
        # Saves before test 66 lost the campaign's postures on the first border
        # re-read, so Fulda's NATO neighbours read neutral again.
        theater = getattr(self.game, "theater", None)
        if theater is None or getattr(theater, "neutral_border_postures", None):
            return
        data = campaign_yaml_named(getattr(self.game, "campaign_name", None))
        postures = campaign_postures((data or {}).get("neutral_border_postures"))
        if postures:
            theater.neutral_border_postures = postures
            theater.date_borders(self.game.date)


def _campaign_iads_config_names(campaign_name: Optional[str]) -> Optional[set[str]]:
    """The site names the campaign's own ``iads_config`` writes, or None if unknown."""
    data = campaign_yaml_named(campaign_name)
    if data is None:
        return None
    names: set[str] = set()
    for element in data.get("iads_config") or []:
        if isinstance(element, str):
            names.add(element)
        elif isinstance(element, dict):
            names.update(element)
    return names
