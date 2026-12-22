"""Mission data for the reconkicas plugin (§135, from upstream #1004).

Two tables under ``dcsRetribution``:

* ``ReconReporting``: every enemy site unit by its exact DCS name, with the
  site's campaign id and a coarse threat class, and the blue Recon/KICAS
  flights that have a player seat. The runtime never guesses a site by
  distance; it reads these names.
* ``Collateral``: which aircraft fly KICAS, which units belong to a neutral
  base, and which buildings and scenery are red targets (never collateral).

Both are emitted only when a blue Recon or KICAS flight has a player seat, so
the plugin stays out of every other mission. Design note:
docs/dev/design/retlab-recon-kicas-notes.md.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final
from uuid import UUID

from game.ato.flighttype import FlightType
from game.data.units import UnitClass

if TYPE_CHECKING:
    from game.missiongenerator.aircraft.flightdata import FlightData
    from game.missiongenerator.luagenerator import LuaItem
    from game.missiongenerator.missiondata import MissionData
    from game.unitmap import UnitMap

SEARCH_ROLES: Final = (FlightType.RECON, FlightType.KICAS)

AAA_UNIT_CLASSES: Final = frozenset({UnitClass.AAA, UnitClass.AAA_RADAR})
SAM_UNIT_CLASSES: Final = frozenset(
    {
        UnitClass.SHORAD,
        UnitClass.MANPAD,
        UnitClass.LAUNCHER,
        UnitClass.TELAR,
        UnitClass.TRACK_RADAR,
        UnitClass.SEARCH_RADAR,
        UnitClass.SEARCH_TRACK_RADAR,
        UnitClass.OPTICAL_TRACKER,
    }
)
ARMOR_UNIT_CLASSES: Final = frozenset(
    {
        UnitClass.TANK,
        UnitClass.APC,
        UnitClass.IFV,
        UnitClass.ATGM,
        UnitClass.RECON,
        UnitClass.ARTILLERY,
    }
)


def threat_category(unit_class: UnitClass | None) -> str:
    """aaa, sam, armor or other. KICAS wingmen attack only the first three."""
    if unit_class in AAA_UNIT_CLASSES:
        return "aaa"
    if unit_class in SAM_UNIT_CLASSES:
        return "sam"
    if unit_class in ARMOR_UNIT_CLASSES:
        return "armor"
    return "other"


def reporting_flights(mission_data: MissionData) -> list[FlightData]:
    """Blue Recon/KICAS flights with a player seat: the ones that get menus."""
    return [
        flight
        for flight in mission_data.flights
        if flight.friendly.is_blue
        and flight.flight_type in SEARCH_ROLES
        and flight.client_units
    ]


@dataclass(frozen=True)
class SiteUnitMetadata:
    dcs_name: str
    theater_unit_id: int
    dcs_unit_id: int
    dcs_type: str
    unit_class: str
    category: str
    sam: bool


@dataclass
class SiteMetadata:
    site_id: UUID
    x: float
    z: float
    units: list[SiteUnitMetadata] = field(default_factory=list)


@dataclass(frozen=True)
class FlightUnitMetadata:
    dcs_name: str
    client: bool


@dataclass
class FlightMetadata:
    group_id: int
    callsign: str
    role: str
    units: list[FlightUnitMetadata] = field(default_factory=list)


class ReportingMetadataGenerator:
    def __init__(self, mission_data: MissionData, unit_map: UnitMap) -> None:
        self.mission_data = mission_data
        self.unit_map = unit_map
        self.sites: dict[UUID, SiteMetadata] = {}
        self.flights: list[FlightMetadata] = []

    def generate(self) -> None:
        self._collect_sites()
        for flight_data in reporting_flights(self.mission_data):
            self._collect_flight(flight_data)

    def _collect_sites(self) -> None:
        for mapping in self.unit_map.theater_objects.values():
            theater_unit = mapping.theater_unit
            ground_object = theater_unit.ground_object
            # Neutral sites are left out on purpose: only red is reported.
            if not ground_object.control_point.captured.is_red:
                continue
            site = self.sites.get(ground_object.id)
            if site is None:
                site = SiteMetadata(
                    ground_object.id,
                    ground_object.position.x,
                    ground_object.position.y,
                )
                self.sites[ground_object.id] = site
            unit_type = theater_unit.unit_type
            unit_class = unit_type.unit_class if unit_type is not None else None
            site.units.append(
                SiteUnitMetadata(
                    dcs_name=str(mapping.dcs_unit.name),
                    theater_unit_id=theater_unit.id,
                    dcs_unit_id=mapping.dcs_unit.id,
                    dcs_type=theater_unit.type.id,
                    unit_class=unit_class.value if unit_class is not None else "",
                    category=threat_category(unit_class),
                    sam=theater_unit.is_anti_air,
                )
            )

    def _collect_flight(self, flight_data: FlightData) -> None:
        if not flight_data.units:
            return
        first = self.unit_map.flight(str(flight_data.units[0].name))
        if first is None:
            logging.warning(
                "%s flight %s has no unit map entry; it gets no report menu",
                flight_data.flight_type.value,
                flight_data.callsign,
            )
            return
        self.flights.append(
            FlightMetadata(
                group_id=first.flight.group_id,
                callsign=flight_data.callsign,
                role=flight_data.flight_type.value,
                units=[
                    FlightUnitMetadata(str(unit.name), unit.is_human())
                    for unit in flight_data.units
                ],
            )
        )

    def add_to(self, lua_data: LuaItem) -> None:
        root = lua_data.add_item("ReconReporting")
        sites = root.add_item("Sites")
        for site in self.sites.values():
            site_item = sites.add_item()
            site_item.add_key_value("uuid", str(site.site_id))
            site_item.add_key_value("x", str(site.x))
            site_item.add_key_value("z", str(site.z))
            units_item = site_item.add_item("units")
            for unit in site.units:
                unit_item = units_item.add_item()
                unit_item.add_key_value("name", unit.dcs_name)
                unit_item.add_key_value("id", str(unit.theater_unit_id))
                unit_item.add_key_value("unitId", str(unit.dcs_unit_id))
                unit_item.add_key_value("type", unit.dcs_type)
                unit_item.add_key_value("class", unit.unit_class)
                unit_item.add_key_value("threatClass", unit.category)
                unit_item.add_key_value("sam", "true" if unit.sam else "false")
        flights = root.add_item("Flights")
        for flight in self.flights:
            flight_item = flights.add_item()
            flight_item.add_key_value("groupId", str(flight.group_id))
            flight_item.add_key_value("name", flight.callsign)
            flight_item.add_key_value("role", flight.role)
            units_item = flight_item.add_item("units")
            for flight_unit in flight.units:
                unit_item = units_item.add_item()
                unit_item.add_key_value("name", flight_unit.dcs_name)
                unit_item.add_key_value(
                    "client", "true" if flight_unit.client else "false"
                )


@dataclass(frozen=True)
class CollateralMetadata:
    flight_role_by_unit: dict[str, str]
    group_id_by_unit: dict[str, str]
    neutral_asset_names: tuple[str, ...]
    opposing_asset_names: tuple[str, ...]


class CollateralMetadataGenerator:
    """Exact runtime names only; ownership is never inferred from location."""

    def __init__(self, unit_map: UnitMap) -> None:
        self.unit_map = unit_map

    def generate(self) -> CollateralMetadata:
        roles: dict[str, str] = {}
        group_ids: dict[str, str] = {}
        for name, mapped in self.unit_map.aircraft.items():
            if mapped.flight.flight_type is FlightType.KICAS:
                roles[name] = FlightType.KICAS.value
                group_ids[name] = str(mapped.flight.group_id)
        neutral: set[str] = set()
        opposing: set[str] = set()
        for unit_name, theater in self.unit_map.theater_objects.items():
            owner = theater.theater_unit.ground_object.control_point.captured
            if owner.is_neutral:
                neutral.add(unit_name)
            elif owner.is_red:
                opposing.add(unit_name)
        for scenery_name, scenery in self.unit_map.scenery_objects.items():
            captured = scenery.ground_unit.ground_object.control_point.captured
            if captured.is_neutral:
                neutral.add(scenery_name)
            elif captured.is_red:
                opposing.add(scenery_name)
        return CollateralMetadata(
            roles, group_ids, tuple(sorted(neutral)), tuple(sorted(opposing))
        )

    def add_to(self, lua_data: LuaItem) -> None:
        metadata = self.generate()
        root = lua_data.add_item("Collateral")
        roles = root.add_item("flightRoleByUnit")
        for name, role in sorted(metadata.flight_role_by_unit.items()):
            item = roles.add_item()
            item.add_key_value("name", name)
            item.add_key_value("role", role)
            item.add_key_value("groupId", metadata.group_id_by_unit[name])
        for key, names in (
            ("neutralAssets", metadata.neutral_asset_names),
            ("opposingAssets", metadata.opposing_asset_names),
        ):
            entries = root.add_item(key)
            for name in names:
                entries.add_item().set_value(name)


def populate_recon_kicas_lua(
    lua_data: LuaItem, mission_data: MissionData, unit_map: UnitMap | None
) -> None:
    """Emit both tables when a player Recon/KICAS flight is in the mission."""
    if unit_map is None or not reporting_flights(mission_data):
        return
    reporting = ReportingMetadataGenerator(mission_data, unit_map)
    reporting.generate()
    reporting.add_to(lua_data)
    CollateralMetadataGenerator(unit_map).add_to(lua_data)
