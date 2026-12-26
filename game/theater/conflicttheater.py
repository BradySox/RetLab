from __future__ import annotations

import logging
import math
from datetime import date, timezone
from pathlib import Path
from typing import Iterator, List, Optional, TYPE_CHECKING, Tuple, Any
from uuid import UUID

from dcs.mapping import Point
from dcs.terrain.terrain import Terrain
from dcs.triggers import TriggerZone
from shapely import geometry, ops

from .daytimemap import DaytimeMap
from .frontline import FrontLine
from .iadsnetwork.iadsnetwork import IadsNetwork
from .landmap import poly_contains, load_landmap
from .maplabels import MapLabel
from .neutralborder import NeutralBorderZone, pin_postures
from .player import Player
from .seasonalconditions import SeasonalConditions
from ..utils import Heading

if TYPE_CHECKING:
    from .controlpoint import ControlPoint, MissionTarget
    from .theatergroundobject import TheaterGroundObject


THEATER_RESOURCE_DIR = Path("resources/theaters")


class ConflictTheater:
    iads_network: IadsNetwork

    def __init__(
        self,
        terrain: Terrain,
        landmap_path: Path,
        time_zone: timezone,
        seasonal_conditions: SeasonalConditions,
        daytime_map: DaytimeMap,
    ) -> None:
        self.terrain = terrain
        self.landmap_path = landmap_path
        self.landmap = load_landmap(self.landmap_path)
        self.timezone = time_zone
        self.seasonal_conditions = seasonal_conditions
        self.daytime_map = daytime_map
        self.controlpoints: list[ControlPoint] = []
        self.rebel_zones: list[TriggerZone] = []
        self.neutral_border_zones: list[NeutralBorderZone] = []
        #: The campaign's ``neutral_border_postures:``, re-pinned on every re-read.
        self.neutral_border_postures: dict[str, str] = {}
        #: §136: the campaign's Common-layer text, drawn on every mission's F10 map.
        self.map_labels: list[MapLabel] = []
        #: §111: the campaign's ``front_on_border:``. A new game's sectors start with
        #: the country they are in, not with the nearest base.
        self.front_on_border = False

    def __setstate__(self, state: dict[str, Any]) -> None:
        if "landmap_path" not in state:
            state["landmap_path"] = self.landmap_path_for_terrain_name(
                state["terrain"].name
            )
        # §98: a save with no borders picks up the terrain's shipped ones. That
        # covers both the save made before the feature existed and the one made
        # on a campaign that authors none -- which is 52 of the 54 campaigns on
        # real-world maps, so without this the feature reaches almost nobody
        # already mid-campaign.
        #
        # A terrain list is also REFRESHED, not just filled: it is a cache of a
        # shipped file, and freezing it would leave a campaign in progress with
        # whatever borders happened to ship the day it was rolled. The 2026-08-26
        # host-nation fix is exactly that case -- an existing save would never
        # have seen Iraq or Syria. A campaign that authors its own is campaign
        # state and is never touched; that is what `from_terrain` distinguishes.
        # An unmarked list predates the flag, so it is left alone.
        state.setdefault("neutral_border_postures", {})
        state.setdefault("map_labels", [])
        state.setdefault("front_on_border", False)
        existing = state.get("neutral_border_zones")
        if not existing or all(
            getattr(zone, "from_terrain", False) for zone in existing
        ):
            state["neutral_border_zones"] = self._terrain_border_zones(
                state["terrain"].name, postures=state["neutral_border_postures"]
            )
        self.__dict__ = state
        self.landmap = load_landmap(self.landmap_path)

    def date_borders(self, on: date) -> None:
        """Re-read the terrain's zones as they stood on ``on`` (the GDR is
        Germany's after Oct 1990). A campaign's own borders are left alone."""
        existing = getattr(self, "neutral_border_zones", None) or []
        if all(getattr(zone, "from_terrain", False) for zone in existing):
            self.neutral_border_zones = self._terrain_border_zones(
                self.terrain.name, on, getattr(self, "neutral_border_postures", {})
            )

    @staticmethod
    def _terrain_border_zones(
        terrain_name: str,
        on: Optional[date] = None,
        postures: Optional[dict[str, str]] = None,
    ) -> list[NeutralBorderZone]:
        """Shipped border zones for a terrain. Never raises: a bad file costs
        the borders, never the save."""
        from game.theater.terrainborders import load_terrain_borders

        zones = []
        try:
            for entry in load_terrain_borders(terrain_name, on=on):
                zone = NeutralBorderZone.from_yaml(entry, from_terrain=True)
                if zone is not None:
                    zones.append(zone)
        except Exception:
            logging.warning(
                "Could not load shipped borders for %s.", terrain_name, exc_info=True
            )
        return pin_postures(zones, postures or {})

    @staticmethod
    def landmap_path_for_terrain_name(terrain_name: str) -> Path:
        theather_mapping = {  # map Pydcs name to respective directory name
            "PersianGulf": "persian gulf",
            "TheChannel": "the channel",
            "MarianaIslands": "marianaislands",
            # Mandatory, not cosmetic: the loop below matches by substring, and
            # "marianaislands" is a substring of "marianaislandswwii", so without
            # this the WWII theater silently loads the modern Marianas landmap.
            "MarianaIslandsWWII": "marianaswwii",
        }
        if terrain_name in theather_mapping:
            terrain_name = theather_mapping[terrain_name]
        for theater_dir in THEATER_RESOURCE_DIR.iterdir():
            if theater_dir.name.lower() in terrain_name.lower():
                return theater_dir / "landmap.p"
        raise RuntimeError(f"Could not determine landmap path for {terrain_name}")

    def add_rebel_zones(self, zones: List[TriggerZone]) -> None:
        self.rebel_zones.extend(zones)

    @property
    def opfor_rebel_zones(self) -> Iterator[TriggerZone]:
        for rz in self.rebel_zones:
            if {1: 1, 2: 0, 3: 0} == {
                k: v for k, v in rz.color.items() if k in [1, 2, 3]
            }:
                yield rz

    @property
    def ownfor_rebel_zones(self) -> Iterator[TriggerZone]:
        for rz in self.rebel_zones:
            if {1: 0, 2: 0, 3: 1} == {
                k: v for k, v in rz.color.items() if k in [1, 2, 3]
            }:
                yield rz

    def add_controlpoint(self, point: ControlPoint) -> None:
        self.controlpoints.append(point)

    @property
    def ground_objects(self) -> Iterator[TheaterGroundObject]:
        for cp in self.controlpoints:
            for go in cp.ground_objects:
                yield go

    def find_ground_objects_by_obj_name(
        self, obj_name: str
    ) -> list[TheaterGroundObject]:
        found = []
        for cp in self.controlpoints:
            for g in cp.ground_objects:
                if g.obj_name == obj_name:
                    found.append(g)
        return found

    def is_in_sea(self, point: Point) -> bool:
        if not self.landmap:
            return False

        if self.is_on_land(point):
            return False

        # Test the prepared MultiPolygons as a whole rather than looping their
        # .geoms: shp.prepare() (Landmap.__post_init__) builds a spatial index on
        # the MultiPolygon, so a single .contains() is O(log n) instead of a Python
        # loop over every polygon (which also rebuilt a shapely Point per geom).
        # Profiled: ~6.4k exclusion zones -> 5.9M contains/Point calls was ~430s of
        # the ground-conflict phase; this collapses it to one indexed call per zone set.
        if poly_contains(point.x, point.y, self.landmap.exclusion_zones):
            return False

        if poly_contains(point.x, point.y, self.landmap.sea_zones):
            return True

        return False

    def is_on_land(self, point: Point, ignore_exclusion: bool = False) -> bool:
        if not self.landmap:
            return True

        is_point_included = False
        if poly_contains(point.x, point.y, self.landmap.inclusion_zones):
            is_point_included = True

        if not is_point_included:
            return False

        if not ignore_exclusion:
            # Single indexed contains on the prepared MultiPolygon (see is_in_sea)
            # rather than a per-polygon loop — this is the hot path in flotgenerator.
            if poly_contains(point.x, point.y, self.landmap.exclusion_zones):
                return False

        return True

    def nearest_land_pos(self, near: Point, extend_dist: int = 50) -> Point:
        """Returns the nearest point inside a land exclusion zone from point
        `extend_dist` determines how far inside the zone the point should be placed"""
        if self.is_on_land(near):
            return near
        point = geometry.Point(near.x, near.y)
        nearest_points = []
        if not self.landmap:
            raise RuntimeError("Landmap not initialized")
        for inclusion_zone in self.landmap.inclusion_zones.geoms:
            nearest_pair = ops.nearest_points(point, inclusion_zone)
            nearest_points.append(nearest_pair[1])
        min_distance = point.distance(nearest_points[0])  # type: geometry.Point
        nearest_point = nearest_points[0]  # type: geometry.Point
        for pt in nearest_points[1:]:
            distance = point.distance(pt)
            if distance < min_distance:
                min_distance = distance
                nearest_point = pt
        assert isinstance(nearest_point, geometry.Point)
        point = Point(point.x, point.y, self.terrain)
        nearest_point = Point(nearest_point.x, nearest_point.y, self.terrain)
        new_point = point.point_from_heading(
            point.heading_between_point(nearest_point),
            point.distance_to_point(nearest_point) + extend_dist,
        )
        return new_point

    def control_points_for(
        self, player: Player, state_check: bool = False
    ) -> Iterator[ControlPoint]:
        for point in self.controlpoints:
            if point.captured is player:
                if not state_check:
                    yield point
                elif point.is_carrier and point.runway_is_operational():
                    yield point
                elif not point.is_carrier:
                    yield point

    def player_points(self, state_check: bool = False) -> List[ControlPoint]:
        return list(
            self.control_points_for(player=Player.BLUE, state_check=state_check)
        )

    def conflicts(self) -> Iterator[FrontLine]:
        for cp in self.player_points():
            yield from cp.front_lines.values()

    def enemy_points(self, state_check: bool = False) -> List[ControlPoint]:
        return list(self.control_points_for(player=Player.RED, state_check=state_check))

    def neutral_points(self, state_check: bool = False) -> List[ControlPoint]:
        return list(
            self.control_points_for(player=Player.NEUTRAL, state_check=state_check)
        )

    def closest_control_point(
        self,
        point: Point,
        allow_naval: bool = False,
        include_neutral: bool = True,
    ) -> ControlPoint:
        closest: Optional[ControlPoint] = None
        closest_distance = math.inf
        for control_point in self.controlpoints:
            if control_point.is_fleet and not allow_naval:
                continue
            # Flag first: while a campaign loads, control points have no side yet.
            if not include_neutral and control_point.captured.is_neutral:
                continue
            distance = point.distance_to_point(control_point.position)
            if distance < closest_distance:
                closest = control_point
                closest_distance = distance
        if closest is None:
            # Nothing passed the filters; callers expect a control point.
            return self.controlpoints[0]
        return closest

    def closest_target(self, point: Point) -> MissionTarget:
        closest: MissionTarget = self.controlpoints[0]
        closest_distance = point.distance_to_point(closest.position)
        for control_point in self.controlpoints[1:]:
            distance = point.distance_to_point(control_point.position)
            if distance < closest_distance:
                closest = control_point
                closest_distance = distance
            for tgo in control_point.ground_objects:
                distance = point.distance_to_point(tgo.position)
                if distance < closest_distance:
                    closest = tgo
                    closest_distance = distance
        for conflict in self.conflicts():
            distance = conflict.position.distance_to_point(point)
            if distance < closest_distance:
                closest = conflict
                closest_distance = distance
        return closest

    @staticmethod
    def _closest_opposing_pair(
        blue_points: List[ControlPoint], red_points: List[ControlPoint]
    ) -> Tuple[ControlPoint, ControlPoint]:
        min_distance = math.inf
        closest_blue = None
        closest_red = None
        for blue_cp in blue_points:
            for red_cp in red_points:
                dist = red_cp.position.distance_to_point(blue_cp.position)
                if dist < min_distance:
                    closest_red = red_cp
                    closest_blue = blue_cp
                    min_distance = dist

        assert closest_blue is not None
        assert closest_red is not None
        return closest_blue, closest_red

    def closest_opposing_control_points(self) -> Tuple[ControlPoint, ControlPoint]:
        """
        Returns a tuple of the two nearest opposing ControlPoints in theater.
        (player_cp, enemy_cp)
        """
        return self._closest_opposing_pair(self.player_points(), self.enemy_points())

    def bullseye_anchors(self) -> Tuple[ControlPoint, ControlPoint]:
        """The (blue, red) control points the two bullseyes anchor on.

        The nearest-opposing-pair rule above, minus the points that cannot serve
        as a memorized reference: a fleet sails (measured on a Marianas save,
        blue's bullseye was a red carrier in open water, and a blue carrier is
        player-draggable) and an off-map spawn sits outside the theater. A side
        with nothing else falls back to its full list -- a bullseye on a boat
        beats no bullseye at all.
        """
        from .controlpoint import OffMapSpawn

        def anchorable(points: List[ControlPoint]) -> List[ControlPoint]:
            usable = [
                cp
                for cp in points
                if not cp.is_fleet and not isinstance(cp, OffMapSpawn)
            ]
            return usable or points

        return self._closest_opposing_pair(
            anchorable(self.player_points()), anchorable(self.enemy_points())
        )

    def closest_friendly_control_points_to(
        self, cp: ControlPoint
    ) -> List[ControlPoint]:
        """
        Returns a list of the friendly ControlPoints in theater to ControlPoint cp, sorted closest to farthest.
        """
        closest_cps = list()
        distances_to_cp = dict()
        if cp.captured.is_blue:
            control_points = self.player_points()
        elif cp.captured.is_red:
            control_points = self.enemy_points()
        elif cp.captured.is_neutral:
            control_points = self.neutral_points()
        for other_cp in control_points:
            if cp == other_cp:
                continue

            dist = other_cp.position.distance_to_point(cp.position)
            distances_to_cp[dist] = other_cp
        for i in sorted(distances_to_cp.keys()):
            closest_cps.append(distances_to_cp[i])

        return closest_cps

    def find_control_point_by_id(self, cp_id: UUID) -> ControlPoint:
        for i in self.controlpoints:
            if i.id == cp_id:
                return i
        raise KeyError(f"Cannot find ControlPoint with ID {cp_id}")

    def find_control_point_by_airport_id(self, airport_id: int) -> ControlPoint:
        for cp in self.controlpoints:
            if cp.dcs_airport is not None and cp.dcs_airport.id == airport_id:
                return cp
        raise KeyError(f"Cannot find ControlPoint with airport ID {airport_id}")

    def control_point_named(self, name: str) -> ControlPoint:
        for cp in self.controlpoints:
            if cp.name == name:
                return cp
        raise KeyError(f"Cannot find ControlPoint named {name}")

    def control_point_by_full_name(self, full_name: str) -> ControlPoint:
        for cp in self.controlpoints:
            if cp.full_name == full_name:
                return cp
        raise KeyError(f"Cannot find ControlPoint with full name {full_name}")

    def find_carriers(self) -> List[ControlPoint]:
        try:
            carriers = [cp for cp in self.controlpoints if cp.is_carrier]
            return carriers
        except:
            return []

    def find_lhas(self) -> List[ControlPoint]:
        try:
            lhas = [cp for cp in self.controlpoints if cp.is_lha]
            return lhas
        except:
            return []

    def heading_to_conflict_from(self, position: Point) -> Optional[Heading]:
        # Heading for a Group to the enemy.
        # Should be the point between the nearest and the most distant conflict
        conflicts: dict[MissionTarget, float] = {}

        for conflict in self.conflicts():
            conflicts[conflict] = conflict.position.distance_to_point(position)

        if len(conflicts) == 0:
            return None

        sorted_conflicts = [
            k for k, v in sorted(conflicts.items(), key=lambda item: item[1])
        ]
        last = len(sorted_conflicts) - 1

        conflict_center = sorted_conflicts[0].position.midpoint(
            sorted_conflicts[last].position
        )

        return Heading.from_degrees(position.heading_between_point(conflict_center))
