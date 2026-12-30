"""The road reader and the redraw, on made-up road networks (no DCS needed)."""

import math
from typing import Sequence

import numpy as np
import pytest
from shapely.geometry import LineString, Point

from tools.dcs_roads import RoadGraph, drop_loops, drop_overrun, join, length
from tools.redraw_supply_roads import (
    Leg,
    MAX_OFF,
    Redraw,
    XY,
    campaign_check,
    cut_spurs,
    finish,
    follow,
    gates,
    redraw,
    thin_drawn,
    trim_zigzags,
)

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


def _no_check(drawn: Sequence[XY], way: list[XY]) -> str:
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
    # A straight road needs no points along it, and its corner is reached, not cut.
    assert len(road.new) < 8
    assert min(math.dist(p, (20000, 12000)) for p in road.new) < 1


def test_the_drawn_line_stays_within_500_ft_of_a_curve() -> None:
    curve = [
        (20000 - 20000 * math.cos(a / 100), 20000 * math.sin(a / 100))
        for a in range(315)
    ]
    [road] = redraw(_graph([(1, 2, 1, curve)]), {"r": [curve[0], curve[-1]]}, _no_check)
    drawn = LineString(road.new[1:-1])
    inner = [p for p in road.way[1:-1]]
    assert max(drawn.distance(Point(p)) for p in inner) <= MAX_OFF
    assert len(road.new) < len(road.way) / 2


def test_thinning_drops_points_and_keeps_the_route_and_the_junctions() -> None:
    one = [(100.0 * i, 60.0 * math.sin(i)) for i in range(200)]
    two = [(0.0, 9000.0), *one[50:120], (12000.0, 9000.0), (12000.0, 20000.0)]
    thin = thin_drawn({"one": one, "two": two})
    for name, old in (("one", one), ("two", two)):
        new = thin[name]
        assert (new[0], new[-1]) == (old[0], old[-1])
        assert set(new) <= set(old) and len(new) < len(old) / 5
        line = LineString(new)
        assert max(line.distance(Point(p)) for p in old) <= MAX_OFF
        assert {one[50], one[119]} <= set(new)


def test_a_junction_zigzag_is_trimmed_and_a_hairpin_is_kept() -> None:
    loop = [(0.0, 0.0), (1000.0, 0.0), (1150.0, 200.0), (1000.0, 20.0), (3000.0, 0.0)]
    assert trim_zigzags(loop) == [
        (0.0, 0.0),
        (1000.0, 0.0),
        (1000.0, 20.0),
        (3000.0, 0.0),
    ]
    hairpin = [(0.0, 0.0), (1500.0, 0.0), (1500.0, 100.0), (0.0, 100.0)]
    assert trim_zigzags(hairpin) == hairpin


def test_two_roads_on_the_same_pavement_draw_the_same_line() -> None:
    one = [(float(x), 0.0) for x in range(0, 9001, 500)]
    two = [(x, 12.0) for x in reversed([p[0] for p in one[4:14]])]
    joined = follow([(7000.0, 4000.0), *two, (1000.0, -4000.0)], one)
    shared = joined[1:-1]
    assert len(shared) >= 8 and set(shared) <= set(one)


def test_pieces_that_cross_are_joined_where_they_cross() -> None:
    way = [(0.0, 0.0), (1000.0, 0.0), (1300.0, 0.0)]
    piece = [(1000.0, -300.0), (1000.0, 2000.0)]
    assert length(join(way, piece)) == 3000.0


def test_a_join_that_does_not_touch_is_driven_round() -> None:
    # Junction 2 claims to link two roads 400 m apart; 5 and 6 are the real way.
    graph = _graph(
        [
            (1, 2, 1, [(0.0, 0.0), (5000.0, 0.0)]),
            (2, 3, 1, [(5400.0, 0.0), (10000.0, 0.0)]),
            (1, 5, 1, [(0.0, 0.0), (0.0, 300.0)]),
            (5, 6, 1, [(0.0, 300.0), (10000.0, 300.0)]),
            (6, 3, 1, [(10000.0, 300.0), (10000.0, 0.0)]),
        ]
    )
    start = next(iter(graph.nearest((0, 0)).values()))
    end = next(iter(graph.nearest((10000, 0)).values()))
    way = graph.route(start, end)
    assert max(p[1] for p in way) == 300.0


def test_a_leg_without_a_road_stays_as_drawn() -> None:
    old = [(0.0, 90000.0), (40000.0, 90000.0)]
    [road] = redraw(_graph(_bent_road()), {"road": old}, _no_check)
    assert road.legs[0].rejected == "DCS has no road link"
    assert road.new == old


def test_a_bend_with_no_road_near_it_is_skipped() -> None:
    # The drawn bend is 5 km off the road, too far to find it.
    old = [(0.0, 0.0), (12000.0, 13000.0), (40000.0, 0.0)]
    [road] = redraw(_graph(_bent_road()), {"road": old}, _no_check)
    assert [(leg.drawn, leg.rejected) for leg in road.legs] == [(old, "")]
    assert min(math.dist(p, (20000, 12000)) for p in road.new) < 1


def test_a_loose_line_does_not_pull_the_road_up_a_side_street() -> None:
    (_, _, _, up), down = _bent_road()
    side = [(10000.0, 6000.0 + y * 500.0) for y in range(7)]
    graph = _graph([(1, 4, 1, up[:11]), (4, 2, 1, up[10:]), down, (4, 5, 1, side)])
    # The bend lies at the end of the side street, 3 km off the through road.
    old = [(0.0, 0.0), side[-1], (40000.0, 0.0)]
    [bends] = redraw(graph, {"road": old}, _no_check)
    [loose] = redraw(graph, {"road": old}, _no_check, loose=True)
    assert LineString(bends.legs[0].way).distance(Point(side[-1])) < 1
    assert LineString(loose.legs[0].way).distance(Point(side[-1])) > 2000
    assert LineString(loose.new).distance(Point(20000, 12000)) < 1


def test_a_long_spur_on_a_divided_road_is_cut() -> None:
    out = [(x * 200.0, 0.0) for x in range(26)]
    # 3 km of the other carriageway, 20 m off, then on north.
    back = [(5000.0 - x * 200.0, 20.0) for x in range(16)]
    on = [(2000.0, 20.0 + y * 200.0) for y in range(1, 20)]
    way = cut_spurs([*out, *back, *on])
    assert max(p[0] for p in way) < 2400
    assert (way[0], way[-1]) == (out[0], on[-1])
    straight = [(x * 200.0, 0.0) for x in range(50)]
    assert cut_spurs(straight) == straight


def test_a_base_off_the_road_joins_the_nearest_one() -> None:
    old = [(0.0, -4000.0), (40000.0, 0.0)]
    [road] = redraw(_graph(_bent_road()), {"road": old}, _no_check)
    assert not road.legs[0].rejected
    assert road.new[0] == old[0]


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


def test_the_road_reaches_a_fob_but_stops_short_of_a_runway() -> None:
    way = [(float(x), 0.0) for x in range(0, 20001, 100)]
    road = Redraw("A - B", [way[0], way[-1]], [Leg([way[0], way[-1]], way)])
    done = finish(road, runways=[(500.0, 0.0)])
    assert done.way[1] == (1600.0, 0.0)
    assert done.way[-2] == (19700.0, 0.0)


def test_a_road_that_joins_another_still_ends_at_its_own_base() -> None:
    road: list[XY] = [(float(x), 0.0) for x in range(0, 20001, 100)]
    graph = _graph([(0, 1, 1, road)])
    drawn: dict[str, list[XY]] = {
        "A - B": [(0.0, 0.0), (20000.0, 0.0)],
        "C - B": [(5000.0, 30.0), (20000.0, 20.0)],
    }
    for done in redraw(graph, drawn, lambda *_: "", True, runways=[]):
        assert (done.new[0], done.new[-1]) == (done.old[0], done.old[-1])


def test_a_long_piece_is_cut_at_the_runway_mile_not_dropped() -> None:
    way: list[XY] = [(0.0, 0.0), (500.0, 0.0), (6000.0, 0.0), (6000.0, 9000.0)]
    way += [(6000.0, 19500.0), (6000.0, 20000.0)]
    done = finish(Redraw("A - B", [way[0], way[-1]], [Leg([way[0], way[-1]], way)]))
    assert math.dist(done.way[0], done.way[1]) == pytest.approx(1600.0, abs=1)
    assert done.way[1][1] == 0.0
    assert math.dist(done.way[-1], done.way[-2]) == pytest.approx(1600.0, abs=1)


def test_a_road_goes_round_a_bay_instead_of_across_it() -> None:
    # A pier points at the base from 3 km over the water; the road round is 11 km.
    pier = [(-20000.0 + 500 * i, 0.0) for i in range(35)]
    bay = [(-3000.0, 500.0 * i) for i in range(9)]
    bay += [(-3000.0 + 500 * i, 4000.0) for i in range(1, 7)]
    bay += [(0.0, 4000.0 - 500 * i) for i in range(1, 8)]
    drawn: list[XY] = [(-20000.0, 0.0), (0.0, 0.0)]
    graph = _graph([(1, 2, 1, pier), (2, 3, 1, bay)]).along(drawn)
    starts, ends = gates(graph, drawn[0]), list(graph.nearest(drawn[1], 5000).values())
    ends += [hit for hit in graph.nearest((-3000.0, 0.0), 300).values()]
    way = graph.best_route(drawn[0], starts, drawn[1], ends, 6.0)
    assert (0.0, 4000.0) in way
