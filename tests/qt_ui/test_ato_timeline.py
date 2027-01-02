"""The Timeline tab draws every package and fixes an early SAM entry (§142)."""

from __future__ import annotations

from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace
from typing import Any, cast

import pytest
from PySide6.QtWidgets import QApplication, QPushButton

from game.ato import timeline
from game.ato.flighttype import FlightType
from game.flightplan.samdetour import SamRing
from qt_ui.widgets.atotimeline import AtoTimeline, TimeAxis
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
        sim_controller=SimpleNamespace(paused_sim=nullcontext),
        ato_model=SimpleNamespace(
            packages=[], layoutChanged=SimpleNamespace(emit=lambda: None)
        ),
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
