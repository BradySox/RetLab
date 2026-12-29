"""A front line faces the way the road runs, not the way one bend of it does."""

from itertools import pairwise

from dcs.mapping import Point

from game.theater.frontline import HEADING_SPAN, FrontLine, FrontLineSegment


def _front(points: list[tuple[float, float]]) -> FrontLine:
    front = object.__new__(FrontLine)
    route = [Point(x, y, None) for x, y in points]  # type: ignore[arg-type]
    front.segments = [FrontLineSegment(a, b) for a, b in pairwise(route)]
    front.blue_cp = type("Base", (), {"position": route[0]})()
    return front


def test_a_zigzag_road_faces_along_the_road() -> None:
    # Every short leg is 45 degrees off; the road runs straight along x.
    front = _front([(i * 300.0, 300.0 * (i % 2)) for i in range(101)])
    for distance in (12000.0, 20000.0, 30000.0):
        heading = front.blue_forward_heading_at(distance).degrees
        assert min(heading, 360 - heading) <= 3


def test_a_long_leg_keeps_its_own_heading_right_up_to_the_bend() -> None:
    leg = HEADING_SPAN * 2
    front = _front([(0, 0), (leg, 0), (leg, leg)])
    for distance in (0.0, leg / 2, leg - 1):
        assert front.blue_forward_heading_at(distance).degrees == 0
    assert front.blue_forward_heading_at(leg + 1).degrees == 90


def test_a_hairpin_falls_back_to_its_own_leg() -> None:
    out = [(i * 1000.0, 0.0) for i in range(51)]
    front = _front([*out, *((x, 1.0) for x, _ in reversed(out))])
    assert front.blue_forward_heading_at(50000.5).degrees == 90


def test_a_short_road_is_averaged_over_a_fifth_of_it() -> None:
    # 10 km with a corner halfway: 1 km from the corner is outside the average.
    leg = [(i * 250.0, 0.0) for i in range(21)]
    front = _front([*leg, *((5000.0, i * 250.0) for i in range(1, 21))])
    assert front.blue_forward_heading_at(3900.0).degrees == 0
    assert front.blue_forward_heading_at(5000.0).degrees == 45
    assert front.blue_forward_heading_at(6100.0).degrees == 90


def test_the_ends_of_the_road_do_not_raise() -> None:
    front = _front([(i * 500.0, 0) for i in range(5)])
    for distance in (0.0, front.route_length, front.route_length + 10):
        assert front.blue_forward_heading_at(distance).degrees == 0
