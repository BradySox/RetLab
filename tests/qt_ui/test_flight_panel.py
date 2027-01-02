"""The flight panel follows the picked flight and edits it in place (§144)."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional, cast

import pytest
from PySide6.QtCore import QSettings, QTime
from PySide6.QtWidgets import QApplication, QComboBox, QToolButton

from game.ato.starttype import StartType
from qt_ui.widgets import flightpanel
from qt_ui.widgets.flightpanel import FlightPanel, nearest_time, other_loadout_note

TOT = datetime(1985, 6, 1, 12, 0, 30)


class FakeLoadoutSelector(QComboBox):
    def __init__(self, _flight: Any, member: Any) -> None:
        super().__init__()
        for name in ("Bombs", "Missiles"):
            self.addItem(name, SimpleNamespace(name=name, is_custom=False))
        self.setCurrentText(member.loadout.name)


class FakeRoster(SimpleNamespace):
    def use_same_loadout_for_all_members(self) -> None:
        for member in self.members:
            member.loadout = self.members[0].loadout


class FakePilot(SimpleNamespace):
    def __hash__(self) -> int:  # type: ignore[override]
        return id(self)


def _waypoint(name: str) -> Any:
    return SimpleNamespace(
        display_name=name, name=name, position=SimpleNamespace(x=0.0, y=0.0)
    )


class FakeFlight:
    def __init__(self, count: int = 2) -> None:
        self.id = object()
        self.unit_type = "F-4E"
        self.task_display_name = "BAI"
        self.departure = SimpleNamespace(name="Incirlik")
        self.start_type = StartType.WARM
        self.blue = SimpleNamespace(is_blue=True)
        self.state = SimpleNamespace(is_waiting_for_start=True)
        self.manually_timed = False
        self.use_same_loadout_for_all_members = True
        self.squadron = SimpleNamespace(
            untasked_aircraft=1,
            available_pilots=[],
            aircraft=SimpleNamespace(flyable=True),
        )
        self.navs = [_waypoint("Nav 1"), _waypoint("Nav 2")]
        layout = SimpleNamespace(nav_sequences=lambda: [self.navs])
        self.flight_plan = SimpleNamespace(
            layout=layout,
            startup_time=lambda: TOT - timedelta(minutes=40),
            takeoff_time=lambda: TOT - timedelta(minutes=30),
            move_waypoint=self._move,
        )
        members: list[Any] = [
            SimpleNamespace(
                pilot=FakePilot(name=f"Pilot {n}", player=False),
                is_player=False,
                loadout=SimpleNamespace(name="Bombs", is_custom=False),
            )
            for n in range(count)
        ]
        self.roster = FakeRoster(
            members=members,
            squadron=self.squadron,
            pilot_at=lambda n: members[n].pilot,
        )
        self.roster.max_size = count
        self.package = SimpleNamespace(
            time_over_target=TOT,
            auto_asap=False,
            flights=[self],
            all_flights_waiting_for_start=lambda: self.state.is_waiting_for_start,
        )

    @property
    def count(self) -> int:
        return len(self.roster.members)

    def iter_members(self) -> Any:
        return iter(self.roster.members)

    def resize(self, count: int) -> None:
        del self.roster.members[count:]
        self.roster.max_size = count

    def refresh_player_route(self) -> None:
        pass

    def _move(self, waypoint: Any, direction: int) -> bool:
        at = self.navs.index(waypoint)
        self.navs.insert(at + direction, self.navs.pop(at))
        return True


@pytest.fixture
def app() -> QApplication:
    return cast(QApplication, QApplication.instance() or QApplication([]))


class Rig:
    def __init__(self) -> None:
        self.flight: Any = FakeFlight()
        self.updates = 0
        self.picked = True
        model: Any = SimpleNamespace(
            ato_model=SimpleNamespace(
                client_slots_changed=SimpleNamespace(emit=lambda: None)
            )
        )
        self.package_model: Any = SimpleNamespace(update_tot=self._count)
        self.panel = FlightPanel(model, self._selection, lambda _p: ["Early"])
        self.panel.timer.stop()

    def _count(self) -> None:
        self.updates += 1

    def _selection(self) -> Optional[tuple[Any, Any]]:
        return (self.package_model, self.flight) if self.picked else None


@pytest.fixture
def rig(app: QApplication, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Rig:
    ini = str(tmp_path / "ui.ini")
    monkeypatch.setattr(
        FlightPanel,
        "_qsettings",
        staticmethod(lambda: QSettings(ini, QSettings.Format.IniFormat)),
    )
    monkeypatch.setattr(flightpanel, "DcsLoadoutSelector", FakeLoadoutSelector)
    monkeypatch.setattr(flightpanel, "report_saved_fit_changes", lambda *_a: None)
    monkeypatch.setattr(flightpanel, "apply_default_start_type", lambda _f: None)
    monkeypatch.setattr(flightpanel, "rings_crossed", lambda _f: [])
    monkeypatch.setattr(
        flightpanel, "timed_route", lambda f: [(w, TOT) for w in f.navs]
    )
    monkeypatch.setattr(
        flightpanel, "EventStream", SimpleNamespace(put_nowait=lambda _e: None)
    )
    monkeypatch.setattr(
        flightpanel,
        "GameUpdateEvents",
        lambda: SimpleNamespace(update_flight=lambda _f: None),
    )
    made = Rig()
    made.panel.refresh_if_changed()
    return made


def test_it_opens_for_a_picked_flight_and_closes_without_one(rig: Rig) -> None:
    assert not rig.panel.isHidden()
    rig.picked = False
    rig.panel.refresh_if_changed()
    assert rig.panel.isHidden()
    assert rig.panel.flight is None


def test_hide_lasts_over_another_pick_and_a_restart(rig: Rig) -> None:
    rig.panel.set_switched_on(False)
    rig.flight = FakeFlight()
    rig.panel.refresh_if_changed()
    assert rig.panel.isHidden()
    assert not Rig().panel.switched_on
    rig.panel.set_switched_on(True)
    assert rig.panel.flight is rig.flight


def test_an_unchanged_flight_is_not_rebuilt(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(rig.panel, "_show", lambda _s: pytest.fail("rebuilt"))
    rig.panel.refresh_if_changed()


def test_planes_stop_at_what_the_squadron_has(rig: Rig) -> None:
    assert rig.panel.planes.maximum() == 3
    rig.panel.planes.setValue(1)
    assert rig.flight.count == 1
    assert rig.updates == 1


def test_a_loadout_goes_on_every_plane(rig: Rig) -> None:
    rig.panel.loadout.setCurrentText("Missiles")
    assert [m.loadout.name for m in rig.flight.iter_members()] == ["Missiles"] * 2


def test_a_fit_missing_from_the_list_is_named_not_replaced(rig: Rig) -> None:
    for member in rig.flight.iter_members():
        member.loadout = SimpleNamespace(name="Old fit", is_custom=False)
    rig.panel.refresh_if_changed()
    assert rig.panel.loadout.currentIndex() == -1
    assert rig.panel.loadout.placeholderText() == "Old fit"


def test_a_custom_loadout_is_left_to_the_full_editor(rig: Rig) -> None:
    rig.flight.roster.members[1].loadout = SimpleNamespace(name="X", is_custom=True)
    rig.panel.refresh_if_changed()
    assert "full editor" in other_loadout_note(rig.flight)
    assert not rig.panel.loadout.isEnabled()


def test_only_nav_points_move_or_delete(rig: Rig) -> None:
    first, second = rig.flight.navs
    scroll: Any = rig.panel.scroll
    buttons = scroll.widget().findChildren(QToolButton)
    assert [b.isEnabled() for b in buttons] == [False, True, True, True, False, True]
    rig.panel.move_waypoint(first, 1)
    assert rig.flight.navs == [second, first]


def test_a_started_flight_cannot_be_edited(rig: Rig) -> None:
    rig.flight.state.is_waiting_for_start = False
    rig.panel.refresh_if_changed()
    assert not rig.panel.planes.isEnabled()
    assert not rig.panel.tot.isEnabled()
    assert rig.panel.editor_button.isEnabled()


def test_a_typed_tot_is_asked_for_once(rig: Rig) -> None:
    asked: list[Any] = []
    rig.panel.tot_requested.connect(lambda _p, when: asked.append(when))
    rig.panel.tot.editingFinished.emit()
    assert asked == []
    rig.panel.tot.setTime(QTime(12, 10, 0))
    rig.panel.tot.editingFinished.emit()
    assert asked == [TOT.replace(minute=10, second=0)]


def test_a_typed_time_crosses_midnight_to_the_near_side() -> None:
    late = datetime(1985, 6, 1, 23, 50)
    assert nearest_time(late, QTime(0, 10)) == datetime(1985, 6, 2, 0, 10)
    early = datetime(1985, 6, 2, 0, 10)
    assert nearest_time(early, QTime(23, 50)) == datetime(1985, 6, 1, 23, 50)
