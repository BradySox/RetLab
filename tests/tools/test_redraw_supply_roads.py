"""The road reader and the redraw, on made-up road networks (no DCS needed)."""

import math

import numpy as np

from tools.dcs_roads import RoadGraph, drop_loops, drop_overrun, length
from tools.redraw_supply_roads import MAX_OFF, MILE, XY, campaign_check, redraw

TYPES = ["motorway", "secondary", "track", "rail_main"]


def _graph(pieces: list[tuple[int, int, int, list[XY]]]) -> RoadGraph:
    """(junction a, junction b, type, line) per road piece."""
    lines = [line for _, _, _, line in pieces]
    return RoadGraph(
        np.array([p for line in lines for p in line], np.float64),
        np.cumsum([0] + [len(line) for line in lines]),
        np.array([p[0] for p in pieces], np.int64),
        np.array([p[1] for p in pieces], np.int64),
        np.array([p[2] for p in pieces], np.int64),
        TYPES,
        min_network=1,
    )


def _bent_road() -> list[tuple[int, int, int, list[XY]]]:
    """A road from (0, 0) to (40 km, 0) by way of a corner 12 km north."""
    up = [(x * 1000.0, x * 600.0) for x in range(21)]
    down = [(20000 + x * 1000.0, 12000 - x * 600.0) for x in range(21)]
    return [(1, 2, 1, up), (2, 3, 1, down)]


def _no_check(start: XY, end: XY, way: list[XY]) -> str:
    return ""


def test_an_id_shared_by_far_apart_roads_is_not_a_junction() -> None:
    # Junction 7 ends both roads, 50 km apart: following it would jump the gap.
    pieces = [
        (1, 3, 1, [(0.0, 0.0), (1000.0, 0.0)]),
        (3, 7, 1, [(1000.0, 0.0), (5000.0, 0.0)]),
        (7, 4, 1, [(55000.0, 0.0), (59000.0, 0.0)]),
        (4, 2, 1, [(59000.0, 0.0), (60000.0, 0.0)]),
    ]
    graph = _graph(pieces)
    assert 7 in graph.shared_ids
    start = next(iter(graph.nearest((0, 0)).values()))
    end = next(iter(graph.nearest((60000, 0)).values()))
    assert graph.route(start, end) == []


def test_a_rail_line_is_not_a_road() -> None:
    graph = _graph([*_bent_road(), (8, 9, 3, [(0.0, 50.0), (40000.0, 50.0)])])
    hit = next(iter(graph.nearest((20000, 11000)).values()))
    assert graph.kind_at(hit.edge) == "secondary"


def test_the_route_does_not_jump() -> None:
    graph = _graph(_bent_road())
    start = next(iter(graph.nearest((0, 0)).values()))
    end = next(iter(graph.nearest((40000, 0)).values()))
    way = graph.route(start, end)
    assert max(math.dist(a, b) for a, b in zip(way, way[1:])) < 1200
    assert math.isclose(length(way), 2 * math.hypot(20000, 12000), rel_tol=0.001)


def test_overrun_is_dropped_and_a_bend_is_kept() -> None:
    overrun = [(0.0, 0.0), (1000.0, 0.0), (900.0, 0.0), (2000.0, 0.0)]
    assert math.isclose(length(drop_overrun(overrun)), 2000)
    bend = [(0.0, 0.0), (1000.0, 0.0), (1000.0, 1000.0)]
    assert drop_overrun(bend) == bend


def test_an_out_and_back_spur_is_cut() -> None:
    spur = [(0.0, 0.0), (1.0, 0.0), (1.0, 5.0), (1.0, 0.0), (2.0, 0.0)]
    assert drop_loops(spur) == [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]


def test_a_redrawn_road_keeps_its_ends_and_follows_the_road() -> None:
    old = [(0.0, 100.0), (40000.0, 100.0)]
    [road] = redraw(_graph(_bent_road()), {"road": old}, _no_check)
    assert not road.legs[0].rejected
    assert (road.new[0], road.new[-1]) == (old[0], old[-1])
    assert len(road.new) > 8
    assert max(math.dist(a, b) for a, b in zip(road.new, road.new[1:])) < 4 * MILE
    # The corner is reached, not cut.
    assert min(math.dist(p, (20000, 12000)) for p in road.new) < 2 * MAX_OFF


def test_a_leg_without_a_road_stays_as_drawn() -> None:
    old = [(0.0, 90000.0), (40000.0, 90000.0)]
    [road] = redraw(_graph(_bent_road()), {"road": old}, _no_check)
    assert road.legs[0].rejected == "DCS has no road link"
    assert road.new == old


def test_a_leg_past_another_base_or_border_stays_as_drawn() -> None:
    from shapely.geometry import box

    old = [(0.0, 0.0), (40000.0, 0.0)]
    graph = _graph(_bent_road())
    for bases, borders, why in (
        ({"Third": (20000.0, 12000.0)}, {}, "passes Third"),
        ({}, {"Abroad": box(10000, 8000, 30000, 20000)}, "enters Abroad"),
    ):
        check = campaign_check(bases, borders)
        [road] = redraw(graph, {"road": old}, check)
        assert road.legs[0].rejected.startswith(why)
        assert road.new == old


def test_two_roads_that_join_share_a_waypoint() -> None:
    # Ground movement only treats roads as joined at a point both of them have.
    graph = _graph(
        [*_bent_road(), (2, 4, 1, [(20000.0, 12000.0 + 1000 * y) for y in range(21)])]
    )
    roads = {
        "through": [(0.0, 0.0), (40000.0, 0.0)],
        "branch": [(0.0, 0.0), (20000.0, 32000.0)],
    }
    through, branch = redraw(graph, roads, _no_check)
    assert set(through.new[1:-1]) & set(branch.new[1:-1])
