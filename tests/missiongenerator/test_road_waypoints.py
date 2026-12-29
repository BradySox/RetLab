"""A column on a finely drawn road gets a waypoint every few miles, not at every bend."""

import math

from dcs.mapping import Point

from game.missiongenerator.roadwaypoints import (
    MAX_STRAY_M,
    WAYPOINT_SPACING_M,
    thin_road_points,
)


def _p(x: float, y: float) -> Point:
    return Point(x, y, None)  # type: ignore[arg-type]


def test_a_straight_dense_road_gets_a_point_every_few_miles() -> None:
    road = [_p(x * 200.0, 0) for x in range(400)]
    thinned = thin_road_points(road)
    assert thinned[0] is road[0] and thinned[-1] is road[-1]
    gaps = [a.distance_to_point(b) for a, b in zip(thinned, thinned[1:])]
    assert max(gaps) <= WAYPOINT_SPACING_M
    assert len(thinned) == math.ceil(399 * 200 / 4800) + 1


def test_a_corner_is_kept_so_dcs_cannot_cut_it() -> None:
    corner = _p(2000, 0)
    road = [_p(x * 200.0, 0) for x in range(10)] + [corner]
    road += [_p(2000, y * 200.0) for y in range(1, 11)]
    thinned = thin_road_points(road)
    assert min(p.distance_to_point(corner) for p in thinned) <= 2 * MAX_STRAY_M
    assert len(thinned) < 6


def test_a_road_with_long_legs_is_unchanged() -> None:
    road = [_p(0, 0), _p(9000, 0), _p(18000, 5000), _p(30000, 0)]
    assert thin_road_points(road) == road


def test_short_routes_are_unchanged() -> None:
    assert thin_road_points([]) == []
    one = [_p(1, 1)]
    assert thin_road_points(one) == one
    assert thin_road_points([_p(0, 0), _p(10, 0)]) == [_p(0, 0), _p(10, 0)]
