"""The MOOSE forces a server campaign mission carries (§133 step 2).

Python places what MOOSE cannot make at run time: a warehouse static per air
wing and brigade, a late-activation template per squadron task (with RetLab's
loadout for that task), and a platoon template per frontline armor type. The war
script (resources/plugins/base/servercampaign_war.lua) builds the legions from them.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterator, Optional

from dcs import Point
from dcs.country import Country
from dcs.statics import Fortification
from dcs.unitgroup import FlyingGroup

from game.ato.flight import Flight
from game.ato.flightstate import Completed
from game.ato.flighttype import FlightType
from game.ato.package import Package
from game.ato.starttype import StartType
from game.data.units import UnitClass
from game.missiongenerator.aircraft.flightgroupspawner import arm_template
from game.servercampaign.laydown import (
    base_kind,
    exported_bases,
    is_capturable,
    side_of,
)
from game.theater.airfieldclearance import clear_of_field, qra_anchor_position
from game.theater.controlpoint import Airfield, ControlPoint

if TYPE_CHECKING:
    from game.game import Game
    from game.servercampaign.generator import ServerCampaignGenerator
    from game.squadrons import Squadron

#: Each RetLab task a squadron flies, and the MOOSE AUFTRAG.Type keys its fit serves.
AUFTRAG_FOR_TASK: dict[FlightType, tuple[str, ...]] = {
    FlightType.BARCAP: ("GCICAP", "CAP", "INTERCEPT", "ESCORT"),
    FlightType.CAS: ("CAS", "CASENHANCED", "BAI", "GROUNDATTACK"),
    FlightType.STRIKE: ("STRIKE", "BOMBING"),
    FlightType.OCA_RUNWAY: ("BOMBRUNWAY",),
    FlightType.SEAD: ("SEAD",),
    FlightType.REFUELING: ("TANKER",),
    FlightType.AEWC: ("AWACS",),
}
SUPPORT_TASKS = {FlightType.REFUELING, FlightType.AEWC}
ARMOR_CLASSES = (UnitClass.TANK, UnitClass.IFV, UnitClass.APC)
PLATOON_TYPES = 3
PLATOON_SIZE = 4
TEMPLATE_ALTITUDE_M = 3000
TEMPLATE_SPEED_KPH = 700
MAX_CAP_ZONES = 2
#: Fractions of the way from a side's base toward the enemy base.
CAP_FRACTION = 0.35
TANKER_BACK_M = 40 * 1852.0
AWACS_BACK_M = 60 * 1852.0
BRIGADE_RINGS_M = (1200.0, 1800.0, 2400.0, 3000.0, 3600.0)
STATIC_SPACING_M = 150.0
DEPOT_STATIC = Fortification.Container_brown


@dataclass
class ServerForces:
    air_wings: list[dict[str, Any]] = field(default_factory=list)
    brigades: list[dict[str, Any]] = field(default_factory=list)
    stations: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: A cleared spot per airfield for the air wing a capturing side builds there.
    depots: dict[str, dict[str, int]] = field(default_factory=dict)
    countries: dict[str, int] = field(default_factory=dict)

    def to_lua(self) -> dict[str, Any]:
        return {
            "airwings": self.air_wings,
            "brigades": self.brigades,
            "stations": self.stations,
            "depots": self.depots,
            "countries": self.countries,
            "depot_type": DEPOT_STATIC.id,
        }


def heading_deg(x0: float, y0: float, x1: float, y1: float) -> int:
    """DCS heading: x is north, y is east."""
    return round(math.degrees(math.atan2(y1 - y0, x1 - x0))) % 360


def front_pairs(game: Game, side: str) -> list[tuple[ControlPoint, ControlPoint]]:
    """(own base, other base) for each link from the side's ground to anyone else's."""
    bases = {cp.name: cp for cp in exported_bases(game)}
    pairs = []
    for cp in sorted(bases.values(), key=lambda c: c.name):
        if side_of(cp) != side or not is_capturable(cp):
            continue
        for other in sorted(cp.connected_points, key=lambda c: c.name):
            if other.name in bases and side_of(other) != side:
                pairs.append((cp, other))
    return pairs


def stations_for(game: Game, side: str) -> dict[str, Any]:
    pairs = front_pairs(game, side)
    if not pairs:
        return {"cap": []}
    caps = []
    for own, other in pairs[:MAX_CAP_ZONES]:
        ox, oy = own.position.x, own.position.y
        tx, ty = other.position.x, other.position.y
        caps.append(
            {
                "x": round(ox + (tx - ox) * CAP_FRACTION),
                "y": round(oy + (ty - oy) * CAP_FRACTION),
                "heading": heading_deg(ox, oy, tx, ty),
            }
        )
    own, other = pairs[0]
    ox, oy = own.position.x, own.position.y
    dist = math.hypot(other.position.x - ox, other.position.y - oy) or 1.0
    ux, uy = (other.position.x - ox) / dist, (other.position.y - oy) / dist
    toward = heading_deg(ox, oy, other.position.x, other.position.y)
    return {
        "cap": caps,
        "tanker": {
            "x": round(ox - ux * TANKER_BACK_M),
            "y": round(oy - uy * TANKER_BACK_M),
            "heading": (toward + 90) % 360,
        },
        "awacs": {
            "x": round(ox - ux * AWACS_BACK_M),
            "y": round(oy - uy * AWACS_BACK_M),
            "heading": (toward + 90) % 360,
        },
    }


class ForcesBuilder:
    def __init__(self, generator: ServerCampaignGenerator) -> None:
        self.gen = generator
        self.game = generator.game
        self.mission = generator.mission
        self.taken: list[tuple[float, float]] = [
            (unit.position.x, unit.position.y)
            for tgo in self.game.theater.ground_objects
            for unit in tgo.units
        ]

    def build(self) -> ServerForces:
        forces = ServerForces()
        forces.countries = {"blue": self.gen.p_country.id, "red": self.gen.e_country.id}
        for cp in exported_bases(self.game):
            if isinstance(cp, Airfield) and side_of(cp) != "neutral":
                wing = self._air_wing(cp)
                if wing is not None:
                    forces.air_wings.append(wing)
        for side in ("blue", "red"):
            forces.stations[side] = stations_for(self.game, side)
            templates = self._platoon_templates(side)
            if not templates:
                continue
            for cp in sorted(
                {own.name: own for own, _ in front_pairs(self.game, side)}.values(),
                key=lambda c: c.name,
            ):
                brigade = self._brigade(cp, templates)
                if brigade is not None:
                    forces.brigades.append(brigade)
        for cp in exported_bases(self.game):
            if isinstance(cp, Airfield):
                spot = self._free_spot(cp)
                if spot is not None:
                    self.taken.append(spot)
                    forces.depots[cp.name] = {"x": round(spot[0]), "y": round(spot[1])}
        return forces

    def _country(self, side: str) -> Country:
        return self.gen.p_country if side == "blue" else self.gen.e_country

    def _place_static(self, name: str, side: str, x: float, y: float) -> str:
        group = self.mission.static_group(
            country=self._country(side),
            name=name,
            _type=DEPOT_STATIC,
            position=Point(x, y, self.mission.terrain),
            heading=0,
            hidden=True,
        )
        # MOOSE finds a static by its unit name; pydcs appends " object" to it.
        group.units[0].name = name
        self.taken.append((x, y))
        return name

    def _air_wing(self, cp: Airfield) -> Optional[dict[str, Any]]:
        squadrons = []
        for squadron in cp.squadrons:
            entry = self._squadron(squadron)
            if entry is not None:
                squadrons.append(entry)
        if not squadrons:
            return None
        spot = qra_anchor_position(self.game.theater, cp)
        if spot is None or self._crowded(*spot):
            spot = self._free_spot(cp)
        if spot is None:
            logging.warning("Server campaign: no clear warehouse spot at %s", cp.name)
            return None
        side = side_of(cp)
        return {
            "base": cp.name,
            "side": side,
            "warehouse": self._place_static(f"Air Wing {cp.name}", side, *spot),
            "squadrons": squadrons,
        }

    def _tasks_for(self, squadron: Squadron) -> list[FlightType]:
        return [
            task
            for task in AUFTRAG_FOR_TASK
            if task in squadron.auto_assignable_mission_types
            and squadron.capable_of(task)
        ]

    def _squadron(self, squadron: Squadron) -> Optional[dict[str, Any]]:
        tasks = self._tasks_for(squadron)
        if not tasks or squadron.owned_aircraft <= 0:
            return None
        support_only = all(task in SUPPORT_TASKS for task in tasks)
        grouping = 1 if support_only else 2
        payloads = []
        for task in tasks:
            name = f"SC {squadron.id} {task.name}"
            if self._payload_template(squadron, task, grouping, name) is not None:
                payloads.append(
                    {"template": name, "missions": list(AUFTRAG_FOR_TASK[task])}
                )
        if not payloads:
            return None
        missions = sorted({m for p in payloads for m in p["missions"]})
        return {
            "name": f"{squadron.name} ({squadron.id})",
            "type": squadron.aircraft.dcs_unit_type.id,
            "template": payloads[0]["template"],
            "groups": max(1, squadron.owned_aircraft // grouping),
            "grouping": grouping,
            "missions": missions,
            "payloads": payloads,
        }

    def _payload_template(
        self, squadron: Squadron, task: FlightType, size: int, name: str
    ) -> Optional[FlyingGroup[Any]]:
        flight = Flight(
            Package(squadron.location, self.game.db.flights),
            squadron,
            size,
            task,
            StartType.COLD,
            divert=None,
            claim_inv=False,
        )
        flight.state = Completed(flight, self.game.settings)
        try:
            cp = squadron.location
            group = self.mission.flight_group(
                country=self.gen.country_assigner.for_squadron(squadron),
                name=name,
                aircraft_type=squadron.aircraft.dcs_unit_type,
                airport=None,
                position=Point(cp.position.x, cp.position.y, self.mission.terrain),
                altitude=TEMPLATE_ALTITUDE_M,
                speed=TEMPLATE_SPEED_KPH,
                maintask=None,
                group_size=size,
            )
            arm_template(group, flight)
            group.late_activation = True
            return group
        except Exception:
            logging.exception("Server campaign: no template for %s %s", squadron, task)
            return None
        finally:
            flight.roster.clear()

    def _platoon_templates(self, side: str) -> list[str]:
        coalition = self.game.blue if side == "blue" else self.game.red
        armor = [
            unit
            for cls in ARMOR_CLASSES
            for unit in sorted(
                coalition.faction.frontline_units, key=lambda u: u.variant_id
            )
            if unit.unit_class is cls
        ][:PLATOON_TYPES]
        anchor = next(
            (cp for cp in exported_bases(self.game) if side_of(cp) == side), None
        )
        if anchor is None:
            return []
        names = []
        for i, unit in enumerate(armor, start=1):
            name = f"SC Platoon {side} {i}"
            group = self.mission.vehicle_group(
                country=self._country(side),
                name=name,
                _type=unit.dcs_unit_type,
                position=Point(
                    anchor.position.x, anchor.position.y, self.mission.terrain
                ),
                group_size=PLATOON_SIZE,
            )
            group.late_activation = True
            names.append(name)
        return names

    def _brigade(
        self, cp: ControlPoint, templates: list[str]
    ) -> Optional[dict[str, Any]]:
        spot = self._free_spot(cp)
        if spot is None:
            logging.warning("Server campaign: no clear brigade spot at %s", cp.name)
            return None
        side = side_of(cp)
        return {
            "base": cp.name,
            "side": side,
            "kind": base_kind(cp),
            "warehouse": self._place_static(f"Brigade {cp.name}", side, *spot),
            "platoons": templates,
        }

    def _crowded(self, x: float, y: float) -> bool:
        return any(
            math.hypot(x - tx, y - ty) < STATIC_SPACING_M for tx, ty in self.taken
        )

    def _free_spot(self, cp: ControlPoint) -> Optional[tuple[float, float]]:
        airport = cp.airport if isinstance(cp, Airfield) else None
        for x, y in self._ring_points(cp):
            if airport is not None and not clear_of_field(airport, x, y):
                continue
            if self._crowded(x, y):
                continue
            if not self.game.theater.is_on_land(Point(x, y, self.mission.terrain)):
                continue
            return x, y
        return None

    @staticmethod
    def _ring_points(cp: ControlPoint) -> Iterator[tuple[float, float]]:
        for radius in BRIGADE_RINGS_M:
            for step in range(12):
                bearing = math.radians(step * 30.0)
                yield (
                    cp.position.x + radius * math.cos(bearing),
                    cp.position.y + radius * math.sin(bearing),
                )
