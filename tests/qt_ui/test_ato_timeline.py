"""The Timeline tab draws every package and fixes an early SAM entry (§142)."""

from __future__ import annotations

from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, cast

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from game.ato import timeline
from game.ato.flighttype import FlightType
from game.flightplan.samdetour import SamRing
from qt_ui.widgets.atotimeline import ROW_HEIGHT, AtoTimeline, TimeAxis
from tests.ato.test_timeline import MINUTE, NOON, flight, package


@pytest.fixture
def app() -> QApplication:
    return cast(QApplication, QApplication.instance() or QApplication([]))


@pytest.fixture
def panel(app: QApplication, monkeypatch: pytest.MonkeyPatch) -> Any:
    ring = SamRing(50, 0, 10, "MASTODON")
    monkeypatch.setattr(timeline, "sam_rings", lambda _coalition: [ring])
    monkeypatch.setattr(AtoTimeline, "_flight_key", staticmethod(lambda f: f.id))
    dead = package("MASTODON", 60, x=50)
    flight(dead, FlightType.DEAD, [0, 50])
    bai = package("LYNX", 50)
    flight(bai, FlightType.BAI, [0, 100])
    game = SimpleNamespace(
        turn=1, blue=SimpleNamespace(ato=SimpleNamespace(packages=[dead, bai]))
    )
    model: Any = SimpleNamespace(
        game=game,
        get=lambda: game,
        sim_controller=SimpleNamespace(
            paused_sim=nullcontext, current_time_in_sim=NOON
        ),
        ato_model=SimpleNamespace(packages=[], redraw=lambda: None),
    )
    widget = AtoTimeline(model)
    widget.timer.stop()
    return widget


def test_the_fix_button_moves_the_tot_and_clears_the_warning(panel: Any) -> None:
    counts: list[int] = []
    panel.warning_count_changed.connect(counts.append)
    panel.refresh_if_changed()
    panel.resize(1200, 200)
    panel.grab()
    (button,) = panel.warnings.widget().findChildren(QPushButton)
    assert button.text() == "Move TOT to 14:00"
    button.click()
    bai = panel.game_model.game.blue.ato.packages[1]
    assert bai.time_over_target == NOON + 120 * MINUTE
    assert not bai.auto_asap
    assert counts == [1, 0]


def test_a_click_selects_the_package_lead(panel: Any) -> None:
    picked: list[Any] = []
    panel.flight_selected.connect(picked.append)
    panel.refresh_if_changed()
    bar = panel.canvas.bar_at(1)
    panel.canvas.package_clicked.emit(bar.package)
    assert picked == [bar.package.flights[0]]


def test_an_unchanged_plan_is_not_rebuilt(
    panel: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    panel.refresh_if_changed()
    monkeypatch.setattr(panel, "refresh", lambda: pytest.fail("rebuilt"))
    panel.refresh_if_changed()


def test_ticks_are_round_times_inside_the_axis(panel: Any) -> None:
    panel.refresh_if_changed()
    axis = TimeAxis(panel.canvas.bars, 1200)
    ticks = axis.ticks()
    assert len(ticks) > 2
    assert all(axis.start <= t <= axis.end and t.minute % 5 == 0 for t in ticks)
    assert ticks[1] - ticks[0] >= timedelta(minutes=5)


def _drag(panel: Any, row: int, pixels: int, *, drop: bool = True) -> None:
    canvas = panel.canvas
    y = row * ROW_HEIGHT + ROW_HEIGHT // 2
    left = Qt.MouseButton.LeftButton
    QTest.mousePress(canvas, left, pos=QPoint(600, y))
    QTest.mouseMove(canvas, QPoint(600 + pixels, y))
    if drop:
        QTest.mouseRelease(canvas, left, pos=QPoint(600 + pixels, y))


@pytest.fixture
def shown(panel: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(panel.canvas, "earliest_tot", lambda _p: NOON)
    panel.resize(1200, 200)
    panel.show()
    panel.refresh_if_changed()
    QApplication.processEvents()
    return panel


def test_dragging_a_bar_sets_a_whole_minute_and_undo_puts_it_back(shown: Any) -> None:
    bai = shown.game_model.game.blue.ato.packages[1]
    bai.auto_asap = True
    before = bai.time_over_target
    _drag(shown, 0, 100)
    assert bai.time_over_target > before and bai.time_over_target.second == 0
    assert not bai.auto_asap
    shown.header.undo_button.click()
    assert bai.time_over_target == before and bai.auto_asap
    assert not shown.header.undo_button.isEnabled()


def test_a_drag_stops_at_the_earliest_tot(shown: Any) -> None:
    bai = shown.game_model.game.blue.ato.packages[1]
    shown.canvas.earliest_tot = lambda _p: NOON + 45 * MINUTE
    _drag(shown, 0, -300)
    assert bai.time_over_target == NOON + 45 * MINUTE


def test_escape_and_a_small_twitch_change_nothing(shown: Any) -> None:
    bai = shown.game_model.game.blue.ato.packages[1]
    _drag(shown, 0, 3)
    _drag(shown, 0, 200, drop=False)
    assert shown.canvas.drag_tot is not None
    QTest.keyClick(shown.canvas, Qt.Key.Key_Escape)
    QTest.mouseRelease(shown.canvas, Qt.MouseButton.LeftButton, pos=QPoint(800, 9))
    assert bai.time_over_target == NOON + 50 * MINUTE


def test_a_started_package_cannot_be_dragged(shown: Any) -> None:
    bai = shown.game_model.game.blue.ato.packages[1]
    bai.flights[0].state.is_waiting_for_start = False
    _drag(shown, 0, 200)
    assert bai.time_over_target == NOON + 50 * MINUTE


def test_a_drag_that_breaks_a_link_asks_first(
    shown: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead, bai = shown.game_model.game.blue.ato.packages
    bai.time_over_target = NOON + 70 * MINUTE
    bai.prerequisite_flights.append(dead.flights[0].id)
    shown.refresh_if_changed()
    answers = [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
    monkeypatch.setattr(QMessageBox, "question", lambda *_a: answers.pop(0))
    shown.move_tot(bai, NOON + 30 * MINUTE)
    assert bai.time_over_target == NOON + 70 * MINUTE
    shown.move_tot(bai, NOON + 30 * MINUTE)
    assert bai.time_over_target == NOON + 65 * MINUTE


def test_undo_refuses_after_another_edit(
    shown: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    told: list[Any] = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: told.append(a))
    bai = shown.game_model.game.blue.ato.packages[1]
    shown.move_tot(bai, NOON + 90 * MINUTE)
    bai.time_over_target = NOON + 99 * MINUTE
    shown.undo()
    assert told and bai.time_over_target == NOON + 99 * MINUTE
