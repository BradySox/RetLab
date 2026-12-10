"""Recon and KICAS fly the edge of their search box (upstream #1004).

No engagement task is created: finding targets is the player's job, and KICAS
wingmen attack only on the player's F10 order. See
docs/dev/design/retlab-recon-kicas-notes.md.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Type

from game.theater.searcharea import SearchArea
from game.utils import Distance, Speed, meters
from .ibuilder import IBuilder
from .invalidobjectivelocation import InvalidObjectiveLocation
from .patrolling import PatrollingFlightPlan, PatrollingLayout
from .uizonedisplay import UiZone
from .waypointbuilder import WaypointBuilder

if TYPE_CHECKING:
    from ..flightwaypoint import FlightWaypoint


@dataclass
class SearchAreaLayout(PatrollingLayout):
    patrol_corners: list[FlightWaypoint]

    def iter_waypoints(self) -> Iterator[FlightWaypoint]:
        yield self.departure
        yield from self.nav_to
        yield self.patrol_start
        yield from self.patrol_corners
        yield self.patrol_end
        yield from self.nav_from
        yield self.arrival
        if self.divert is not None:
            yield self.divert
        yield self.bullseye
        yield from self.custom_waypoints


class SearchAreaFlightPlan(PatrollingFlightPlan[SearchAreaLayout]):
    """Enters the box at a corner, flies its edge, leaves from the last corner."""

    @staticmethod
    def builder_type() -> Type[Builder]:
        return Builder

    @property
    def patrol_duration(self) -> timedelta:
        return self.flight.coalition.game.settings.desired_player_mission_duration

    @property
    def patrol_speed(self) -> Speed:
        return self.flight.unit_type.preferred_patrol_speed(
            self.layout.patrol_start.alt
        )

    @property
    def engagement_distance(self) -> Distance:
        # No Search Then Engage task is built; the interface needs a value.
        return meters(0)

    def ui_zone(self) -> UiZone:
        corners = [
            self.layout.patrol_start,
            *self.layout.patrol_corners,
            self.layout.patrol_end,
        ]
        return UiZone(
            [waypoint.position for waypoint in corners], meters(0), polygon=True
        )


class Builder(IBuilder[SearchAreaFlightPlan, SearchAreaLayout]):
    def layout(self) -> SearchAreaLayout:
        target = self.package.target
        if not isinstance(target, SearchArea):
            raise InvalidObjectiveLocation(self.flight.flight_type, target)

        builder = WaypointBuilder(self.flight)
        altitude = builder.get_patrol_altitude
        corners = target.corners()
        patrol_start = builder.search_area_corner(corners[0], altitude)
        patrol_corners = [
            builder.search_area_corner(position, altitude) for position in corners[1:]
        ]
        # Close the box: the last leg returns to the corner it started from.
        patrol_end = builder.search_area_corner(corners[0], altitude)

        return SearchAreaLayout(
            departure=builder.takeoff(self.flight.departure),
            nav_to=builder.nav_path(
                self.flight.departure.position, patrol_start.position, altitude
            ),
            nav_from=builder.nav_path(
                patrol_end.position, self.flight.arrival.position, altitude
            ),
            patrol_start=patrol_start,
            patrol_corners=patrol_corners,
            patrol_end=patrol_end,
            arrival=builder.land(self.flight.arrival),
            divert=builder.divert(self.flight.divert),
            bullseye=builder.bullseye(),
            custom_waypoints=list(),
        )

    def build(self, dump_debug_info: bool = False) -> SearchAreaFlightPlan:
        return SearchAreaFlightPlan(self.flight, self.layout())
