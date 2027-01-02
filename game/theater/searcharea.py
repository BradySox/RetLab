"""Rectangular search boxes for the player-only Recon and KICAS roles.

Ported from upstream dcs-retribution#1004 (Geoff Franks). RetLab plans them by
hand only: the auto-planner never frags a search box. Design note:
docs/dev/design/retlab-recon-kicas-notes.md.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterator

from dcs.mapping import LatLng, Point, Vector2

from game.ato.flighttype import FlightType
from game.utils import Distance, nautical_miles
from .missiontarget import MissionTarget

if TYPE_CHECKING:
    from dcs.terrain.terrain import Terrain

    from game.coalition import Coalition
    from game.theater import ConflictTheater, Player


#: Side length of the square a Recon flight searches.
RECON_SEARCH_AREA_SIZE = nautical_miles(100)

#: Side length of the square a KICAS flight searches.
KICAS_SEARCH_AREA_SIZE = nautical_miles(50)

#: How far past the outermost airfields a box's center may be.
MAP_MARGIN = nautical_miles(100)

#: The box size each search-area role is planned with.
SEARCH_AREA_SIZES: dict[FlightType, Distance] = {
    FlightType.RECON: RECON_SEARCH_AREA_SIZE,
    FlightType.KICAS: KICAS_SEARCH_AREA_SIZE,
}


def _on_the_map(center: Point, terrain: Terrain) -> bool:
    """Whether a point is inside the terrain's bounds or near its airfields.

    The bounds alone are not enough: they run upside down on five maps, so nothing
    was ever inside them, and they leave out real airfields on others.
    """
    bounds = terrain.bounds
    margin = MAP_MARGIN.meters
    fields = [airport.position for airport in terrain.airports.values()]
    xs = [field.x for field in fields]
    ys = [field.y for field in fields]
    return min(bounds.bottom, bounds.top, min(xs) - margin) <= center.x <= max(
        bounds.bottom, bounds.top, max(xs) + margin
    ) and min(bounds.left, bounds.right, min(ys) - margin) <= center.y <= max(
        bounds.left, bounds.right, max(ys) + margin
    )


def manual_search_area(
    theater: ConflictTheater,
    position: LatLng,
    role: FlightType,
    coalition: Coalition,
) -> SearchArea | None:
    """A box of the role's size centered on a map position.

    Sea centers are valid. Returns None when the center lies outside the
    terrain, so the caller can tell the player instead of clamping.
    """
    size = SEARCH_AREA_SIZES.get(role)
    if size is None:
        raise ValueError(f"{role} is not a search-area role")
    center = Point.from_latlng(position, theater.terrain)
    if not _on_the_map(center, theater.terrain):
        return None
    return SearchArea(
        f"{role.value} box {position.format_dms()}",
        center,
        size,
        size,
        coalition,
        role=role,
    )


class SearchArea(MissionTarget):
    """A north-aligned rectangular search box.

    Pure geometry: it is never derived from where enemy units are, so planning
    against it reveals nothing. It belongs to no control point; the package
    holds it and it is saved with the package.
    """

    def __init__(
        self,
        name: str,
        center: Point,
        width: Distance,
        length: Distance,
        coalition: Coalition,
        *,
        role: FlightType,
    ) -> None:
        super().__init__(name, center)
        #: East-west extent.
        self.width = width
        #: North-south extent.
        self.length = length
        #: The one role that may target this box, so a 100 NM Recon box is
        #: never flown as a 50 NM KICAS box or the other way round.
        self.role = role
        self._coalition = coalition

    def corners(self) -> list[Point]:
        """The four corners, clockwise from the northeast."""
        half_width = self.width.meters / 2
        half_length = self.length.meters / 2
        return [
            self.position + Vector2(half_length, half_width),
            self.position + Vector2(-half_length, half_width),
            self.position + Vector2(-half_length, -half_width),
            self.position + Vector2(half_length, -half_width),
        ]

    def is_friendly(self, to_player: Player) -> bool:
        return False

    def mission_types(self, for_player: Player) -> Iterator[FlightType]:
        yield self.role

    @property
    def coalition(self) -> Coalition:
        return self._coalition
