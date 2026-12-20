"""The TOT is called out beside the Mission Info title, clear of the bookmark tabs."""

from __future__ import annotations

import datetime
from types import SimpleNamespace
from typing import Any, Optional

from game.missiongenerator.aircraft.flightgroupconfigurator import (
    flight_time_on_target,
)
from game.missiongenerator.kneeboard import BriefingPage, KneeboardPageWriter

TOT = datetime.datetime(2026, 12, 19, 17, 52, 0)
PUSH = datetime.datetime(2026, 12, 19, 17, 32, 51)
CET = datetime.timezone(datetime.timedelta(hours=1))


def _page(
    tot: Optional[datetime.datetime] = TOT,
    push: Optional[datetime.datetime] = PUSH,
    zulu_tz: Optional[datetime.tzinfo] = None,
) -> BriefingPage:
    page = BriefingPage.__new__(BriefingPage)
    page.flight = SimpleNamespace(tot=tot, push_time=push)  # type: ignore[assignment]
    page.zulu_tz = zulu_tz
    return page


def _draw(page: BriefingPage, title: str) -> tuple[KneeboardPageWriter, int]:
    """The writer after the title and callout, and where the title left the cursor."""
    writer = KneeboardPageWriter()
    top = writer.y
    writer.title(title)
    after_title = writer.y
    page._draw_timing_callout(writer, title, top)
    return writer, after_title


def test_tot_leads_and_push_follows() -> None:
    assert _page()._timing_callout() == ["TOT 17:52:00", "PUSH 17:32:51"]


def test_a_flight_with_no_hold_has_no_push_line() -> None:
    assert _page(push=None)._timing_callout() == ["TOT 17:52:00"]


def test_zulu_is_the_big_figure_with_local_under_it() -> None:
    assert _page(zulu_tz=CET)._timing_callout() == [
        "TOT 16:52:00Z",
        "17:52:00L   PUSH 16:32:51Z (17:32:51L)",
    ]


def test_no_tot_draws_nothing() -> None:
    writer, after_title = _draw(_page(tot=None), "Uzi 4 Mission Info")
    assert writer.y == after_title
    assert "PUSH" not in writer.get_text_string()


def test_beside_the_title_it_moves_nothing_below() -> None:
    writer, after_title = _draw(_page(zulu_tz=CET), "Uzi 4 Mission Info")
    assert writer.y == after_title
    assert "TOT 16:52:00Z" in writer.get_text_string()


def test_the_tot_is_highlighted_on_day_and_night_pages() -> None:
    for dark in (False, True):
        writer = KneeboardPageWriter(dark_theme=dark)
        _page()._draw_timing_callout(writer, "Uzi 4 Mission Info", writer.y)
        colors = writer.image.getcolors(maxcolors=1 << 20)
        assert colors is not None
        assert writer.highlight_fill in {color for _, color in colors}


def test_a_long_custom_name_sends_it_under_the_title() -> None:
    writer, after_title = _draw(_page(), 'Uzi 4 Mission Info ("Thunder over Eagle")')
    assert writer.y > after_title


def _plan(waypoint_tot: Optional[datetime.datetime], **kwargs: Any) -> Any:
    takeoff = SimpleNamespace(tot=datetime.datetime(2026, 12, 19, 17, 26, 27))
    target = SimpleNamespace(tot=waypoint_tot)
    plan = SimpleNamespace(
        package=SimpleNamespace(time_over_target=TOT),
        tot=TOT - datetime.timedelta(minutes=2),
        tot_waypoint=target,
        waypoints=[takeoff, target],
    )
    for name, value in kwargs.items():
        setattr(plan, name, value)
    return plan


def test_the_flight_tot_is_the_time_its_table_prints() -> None:
    own = TOT - datetime.timedelta(minutes=3)
    assert flight_time_on_target(_plan(own)) == own


def test_an_untimed_waypoint_falls_back_to_the_planned_tot() -> None:
    plan = _plan(None)
    assert flight_time_on_target(plan) == plan.tot


def test_a_plan_anchored_on_its_departure_does_not_print_the_takeoff() -> None:
    plan = _plan(TOT)
    plan.tot_waypoint = plan.waypoints[0]
    assert flight_time_on_target(plan) == plan.tot


def test_a_package_with_no_tot_has_none() -> None:
    package = SimpleNamespace(time_over_target=datetime.datetime.min)
    assert flight_time_on_target(_plan(None, package=package)) is None
