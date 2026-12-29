"""Fewer waypoints for a column that follows a finely drawn road.

A supply road drawn on DCS's own roads has a point at every bend, hundreds in all. DCS
finds its way along the road by itself between On Road waypoints, so a column needs only
enough of them to keep it on the drawn road.
"""

from __future__ import annotations

from typing import Sequence, TypeVar

from dcs.mapping import Point
from shapely.geometry import LineString, Point as MapPoint

METERS_PER_MILE = 1609.344

#: A waypoint about this often along the road.
WAYPOINT_SPACING_M = 3 * METERS_PER_MILE

#: And one wherever the road strays this far from the straight line between two
#: waypoints, or DCS could take a shorter road instead of the drawn one.
MAX_STRAY_M = 0.25 * METERS_PER_MILE

T = TypeVar("T", bound=Point)


def thin_road_points(points: Sequence[T]) -> list[T]:
    """The first and last point, and those between that hold a column on the road.

    Only drops points: a road drawn with long legs comes back as it was.
    """
    if len(points) <= 2:
        return list(points)
    kept = [points[0]]
    start = 0
    last = len(points) - 1
    while start < last:
        end = start + 1
        driven = points[start].distance_to_point(points[end])
        while end < last:
            driven += points[end].distance_to_point(points[end + 1])
            if driven > WAYPOINT_SPACING_M or _strays(points, start, end + 1):
                break
            end += 1
        kept.append(points[end])
        start = end
    return kept


def _strays(points: Sequence[Point], start: int, end: int) -> bool:
    a, b = points[start], points[end]
    chord = LineString([(a.x, a.y), (b.x, b.y)])
    return any(
        chord.distance(MapPoint(p.x, p.y)) > MAX_STRAY_M
        for p in points[start + 1 : end]
    )
