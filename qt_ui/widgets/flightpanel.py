"""The flight panel right of the map: quick edits to the selected flight (§144).

It follows the Flights list, which the map and the timeline also drive. Everything it
does not hold (pylons, DTC, comms, squadron) is in the Edit flight window.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from PySide6.QtCore import QSettings, Qt, QTime, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTimeEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from game.ato import routeedit
from game.ato.flight import Flight
from game.ato.flightmember import reconcile_player_laser_codes
from game.ato.flightplans.navinsert import identity_index
from game.ato.flightwaypoint import FlightWaypoint
from game.ato.package import Package
from game.ato.timeline import is_movable, timed_route
from game.flightplan.samdetour import rings_crossed
from game.server import EventStream
from game.sim import GameUpdateEvents
from qt_ui.models import GameModel, PackageModel
from qt_ui.theme.tokens import RETRIBUTION_DARK as COLORS
from qt_ui.windows.mission.flight.payload.QFlightPayloadTab import (
    DcsLoadoutSelector,
    report_saved_fit_changes,
)
from qt_ui.windows.mission.flight.settings.QFlightSlotEditor import FlightRosterEditor
from qt_ui.windows.mission.flight.settings.QFlightStartType import (
    apply_default_start_type,
)

POLL_MS = 500
WIDTH = 360
MAX_PLANES = 4
SETTINGS_KEY = "flightPanel"

Selection = Optional[tuple[PackageModel, Flight]]


def nearest_time(anchor: datetime, clock: QTime) -> datetime:
    """The date and time nearest ``anchor`` that reads ``clock``, across midnight."""
    when = anchor.replace(
        hour=clock.hour(), minute=clock.minute(), second=clock.second(), microsecond=0
    )
    half_day = timedelta(hours=12)
    if when - anchor > half_day:
        return when - timedelta(days=1)
    if anchor - when > half_day:
        return when + timedelta(days=1)
    return when


def other_loadout_note(flight: Flight) -> str:
    """Why the loadout list cannot be used for this flight, or an empty string."""
    if any(member.loadout.is_custom for member in flight.iter_members()):
        return "Custom loadout. Change it in the full editor."
    if not flight.use_same_loadout_for_all_members:
        return "Each plane has its own loadout. Change them in the full editor."
    return ""


class FlightPanel(QWidget):
    #: A new TOT for the package. The timeline moves it, so its undo covers it too.
    tot_requested = Signal(object, object)
    #: Hide was pressed.
    hidden = Signal()

    def __init__(
        self,
        game_model: GameModel,
        selection: Callable[[], Selection],
        early_warnings: Callable[[Package], list[str]],
    ) -> None:
        super().__init__()
        self.game_model = game_model
        self._selection = selection
        self._early_warnings = early_warnings
        self._seen: Any = None
        self.package_model: Optional[PackageModel] = None
        self.flight: Optional[Flight] = None
        self.switched_on = bool(self._qsettings().value(SETTINGS_KEY, True, type=bool))

        self.title = QLabel()
        self.title.setWordWrap(True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.editor_button = QPushButton("Full editor...")
        self.editor_button.setToolTip("Pylons, DTC, comms, squadron and the rest.")
        self.editor_button.clicked.connect(self.open_editor)
        self.hide_button = QPushButton("Hide")
        self.hide_button.clicked.connect(self.hidden)

        buttons = QHBoxLayout()
        buttons.addWidget(self.editor_button, 1)
        buttons.addWidget(self.hide_button)
        box = QGroupBox("Flight")
        inner = QVBoxLayout(box)
        inner.addWidget(self.title)
        inner.addWidget(self.scroll, 1)
        inner.addLayout(buttons)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(box)
        self.setMinimumWidth(WIDTH)
        self.setVisible(False)

        # The map, the full editor and the planner all change flights without a
        # signal that reaches here, so the panel watches the flight itself.
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_if_changed)
        self.timer.start(POLL_MS)

    @staticmethod
    def _qsettings() -> QSettings:
        return QSettings("DCS Retribution", "Qt UI")

    def set_switched_on(self, on: bool) -> None:
        self.switched_on = on
        self._qsettings().setValue(SETTINGS_KEY, on)
        self.refresh_if_changed()

    def refresh_if_changed(self) -> None:
        try:
            selection = self._selection() if self.switched_on else None
            if selection is not None and selection[1] is self.flight and self._busy():
                return
            seen = self._fingerprint(selection)
            if seen == self._seen:
                return
            self._show(selection)
            self._seen = seen
        except Exception:
            # The web map edits routes on the server's thread; a half-made edit is
            # read again on the next poll.
            logging.debug("Flight panel not refreshed", exc_info=True)

    @staticmethod
    def _busy() -> bool:
        """A rebuild would close an open list or drop a button held down."""
        return (
            QApplication.activePopupWidget() is not None
            or QApplication.mouseButtons() != Qt.MouseButton.NoButton
        )

    def refresh_soon(self) -> None:
        """After the click handler returns: the rebuild deletes the clicked button."""
        QTimer.singleShot(0, self.refresh_if_changed)

    def _fingerprint(self, selection: Selection) -> Any:
        if selection is None:
            return None
        model, flight = selection
        return (
            id(model),
            flight.id,
            str(flight),
            flight.package.time_over_target,
            flight.package.auto_asap,
            is_movable(flight.package),
            flight.state.is_waiting_for_start,
            flight.squadron.untasked_aircraft,
            tuple(id(pilot) for pilot in flight.squadron.available_pilots),
            flight.use_same_loadout_for_all_members,
            tuple(
                (
                    id(member.pilot),
                    member.is_player,
                    member.loadout.name,
                    member.loadout.is_custom,
                )
                for member in flight.iter_members()
            ),
            tuple(
                (id(w), w.display_name, w.position.x, w.position.y, when)
                for w, when in timed_route(flight)
            ),
            tuple(self._early_warnings(flight.package)),
        )

    def _show(self, selection: Selection) -> None:
        if selection is None:
            self.package_model = self.flight = None
            self.setVisible(False)
            return
        same_flight = self.flight is selection[1]
        self.package_model, self.flight = selection
        flight = self.flight
        focused = QApplication.focusWidget()
        focus_name = focused.objectName() if focused is not None else ""
        scrolled = self.scroll.verticalScrollBar().value() if same_flight else 0

        self.title.setText(
            f"<b>{flight.count} x {flight.unit_type}, {flight.task_display_name}</b>"
            f"<br>{flight.squadron}<br>{flight.departure.name}"
        )
        content = QWidget()
        layout = QVBoxLayout(content)
        for warning in self._warnings(flight):
            label = QLabel(warning)
            label.setWordWrap(True)
            label.setStyleSheet(f"color: {COLORS.warning};")
            layout.addWidget(label)
        edits = QWidget()
        # A started flight keeps its planes, pilots and route.
        edits.setEnabled(flight.state.is_waiting_for_start)
        edits_layout = QVBoxLayout(edits)
        edits_layout.setContentsMargins(0, 0, 0, 0)
        edits_layout.addLayout(self._planes_and_loadout(flight))
        edits_layout.addWidget(QLabel("<b>Pilots</b>"))
        edits_layout.addLayout(self._pilots(flight))
        edits_layout.addWidget(QLabel("<b>Flight plan</b>"))
        edits_layout.addLayout(self._times(flight))
        edits_layout.addLayout(self._waypoints(flight))
        layout.addWidget(edits)
        layout.addStretch()
        self.scroll.setWidget(content)
        self.setVisible(True)
        if same_flight:
            content.adjustSize()
            self.scroll.verticalScrollBar().setValue(scrolled)
            if focus_name:
                again: Any = content.findChild(QWidget, focus_name)
                if again is not None:
                    again.setFocus()

    def _warnings(self, flight: Flight) -> list[str]:
        warnings = list(self._early_warnings(flight.package))
        sites = rings_crossed(flight)
        if sites:
            warnings.append(f"The route crosses the SAM ring at {', '.join(sites)}.")
        return warnings

    def _planes_and_loadout(self, flight: Flight) -> QGridLayout:
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        self.planes = QSpinBox()
        self.planes.setObjectName("flightPanelPlanes")
        self.planes.setMinimum(1)
        self.planes.setMaximum(
            max(
                flight.count,
                min(MAX_PLANES, flight.count + flight.squadron.untasked_aircraft),
            )
        )
        self.planes.setValue(flight.count)
        self.planes.valueChanged.connect(self._resize_flight)
        grid.addWidget(QLabel("Planes"), 0, 0)
        grid.addWidget(self.planes, 0, 1)

        self.loadout = DcsLoadoutSelector(flight, flight.roster.members[0])
        fitted = flight.roster.members[0].loadout
        if not fitted.is_custom and self.loadout.findText(fitted.name) < 0:
            # A fit no longer on the list: show it, not the list's first entry.
            self.loadout.setPlaceholderText(fitted.name)
            self.loadout.setCurrentIndex(-1)
        self.loadout.setToolTip(fitted.name)
        self._keep_narrow(self.loadout)
        self.loadout.currentIndexChanged.connect(self._set_loadout)
        grid.addWidget(QLabel("Loadout"), 1, 0)
        grid.addWidget(self.loadout, 1, 1)
        note = other_loadout_note(flight)
        if note:
            self.loadout.setEnabled(False)
            label = QLabel(note)
            label.setWordWrap(True)
            grid.addWidget(label, 2, 0, 1, 2)
        return grid

    @staticmethod
    def _keep_narrow(box: QComboBox) -> None:
        """Long loadout and pilot names must not push the buttons out of view."""
        box.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        box.setMinimumContentsLength(14)
        box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def _pilots(self, flight: Flight) -> FlightRosterEditor:
        self.roster = FlightRosterEditor(flight.squadron, flight.roster)
        for index, controls in enumerate(self.roster.pilot_controls):
            controls.player_toggled.connect(self._player_toggled)
            self._keep_narrow(controls.selector)
            if index >= flight.count:
                controls.selector.hide()
                controls.player_checkbox.hide()
        self.roster.pilots_changed.connect(self._pilots_changed)
        return self.roster

    def _times(self, flight: Flight) -> QGridLayout:
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        plan = flight.flight_plan
        package = flight.package
        self.tot = QTimeEdit()
        self.tot.setObjectName("flightPanelTot")
        self.tot.setDisplayFormat("HH:mm:ss")
        tot = package.time_over_target
        self.tot.setTime(QTime(tot.hour, tot.minute, tot.second))
        self.tot.setEnabled(flight.blue.is_blue and is_movable(package))
        self.tot.setToolTip("The whole package's TOT. Press Enter to apply it.")
        self.tot.editingFinished.connect(self._tot_edited)
        grid.addWidget(QLabel("Package TOT"), 0, 0)
        grid.addWidget(self.tot, 0, 1)
        text = f"Start {plan.startup_time():%H:%M}, takeoff {plan.takeoff_time():%H:%M}"
        route = timed_route(flight)
        if route:
            text += f", landing {route[-1][1]:%H:%M}"
        grid.addWidget(QLabel(text), 1, 0, 1, 2)
        return grid

    def _waypoints(self, flight: Flight) -> QGridLayout:
        grid = QGridLayout()
        grid.setColumnStretch(0, 1)
        grid.setVerticalSpacing(2)
        sequences = flight.flight_plan.layout.nav_sequences()
        for row, (waypoint, when) in enumerate(timed_route(flight)):
            name = QLabel(waypoint.display_name or waypoint.name)
            name.setWordWrap(True)
            grid.addWidget(name, row, 0)
            grid.addWidget(QLabel(f"{when:%H:%M:%S}"), row, 1)
            if not routeedit.is_deletable(flight, waypoint):
                continue
            for sequence in sequences:
                at = identity_index(sequence, waypoint)
                if at is not None:
                    self._add_move(grid, row, 2, waypoint, -1, at > 0)
                    self._add_move(grid, row, 3, waypoint, 1, at < len(sequence) - 1)
                    break
            delete = self._small_button("×", f"Delete {name.text()}")
            delete.clicked.connect(
                lambda _checked=False, w=waypoint: self.delete_waypoint(w)
            )
            grid.addWidget(delete, row, 4)
        return grid

    @staticmethod
    def _small_button(text: str, tip: str) -> QToolButton:
        button = QToolButton()
        button.setText(text)
        button.setToolTip(tip)
        return button

    def _add_move(
        self,
        grid: QGridLayout,
        row: int,
        column: int,
        waypoint: FlightWaypoint,
        direction: int,
        enabled: bool,
    ) -> None:
        earlier = direction < 0
        button = self._small_button(
            "↑" if earlier else "↓", "Fly it earlier" if earlier else "Fly it later"
        )
        button.setEnabled(enabled)
        button.clicked.connect(
            lambda _checked=False: self.move_waypoint(waypoint, direction)
        )
        grid.addWidget(button, row, column)

    def _resize_flight(self, count: int) -> None:
        assert self.flight is not None
        try:
            self.flight.resize(count)
        except ValueError:
            # Another flight took the plane since the limit was read.
            logging.warning("No aircraft left to add to %s", self.flight)
            self._seen = None
        self._pilots_changed()

    def _set_loadout(self, index: int) -> None:
        assert self.flight is not None
        loadout = self.loadout.itemData(index)
        if loadout is None:
            return
        self.flight.roster.members[0].loadout = loadout
        self.flight.roster.use_same_loadout_for_all_members()
        report_saved_fit_changes(self, self.flight, loadout.name)
        self._changed([self.flight])

    def _player_toggled(self) -> None:
        assert self.flight is not None
        reconcile_player_laser_codes(self.flight)

    def _pilots_changed(self) -> None:
        assert self.flight is not None
        # The player-only points first: they change the time the start type is
        # planned with.
        self.flight.refresh_player_route()
        apply_default_start_type(self.flight)
        self._changed([self.flight])
        self.game_model.ato_model.client_slots_changed.emit()

    def _tot_edited(self) -> None:
        # Also fires when the field loses focus, and again for a dialog it opens.
        if self.flight is None or self.sender() is not self.tot:
            return
        package = self.flight.package
        when = nearest_time(package.time_over_target, self.tot.time())
        if when == package.time_over_target.replace(microsecond=0):
            return
        self.tot.blockSignals(True)
        self.tot_requested.emit(package, when)
        # The move may have been refused; show the TOT the package really has.
        self._seen = None
        self.refresh_soon()

    def move_waypoint(self, waypoint: FlightWaypoint, direction: int) -> None:
        assert self.flight is not None
        if self.flight.flight_plan.move_waypoint(waypoint, direction):
            self._changed([self.flight])

    def delete_waypoint(self, waypoint: FlightWaypoint) -> None:
        assert self.flight is not None
        try:
            changed = routeedit.delete_nav(self.flight, waypoint)
        except routeedit.RouteEditRefused as refused:
            QMessageBox.information(self, "Cannot delete this waypoint", str(refused))
            return
        self._changed(changed)

    def _changed(self, flights: list[Flight]) -> None:
        assert self.package_model is not None
        self.package_model.update_tot()
        events = GameUpdateEvents()
        for flight in flights:
            events.update_flight(flight)
        EventStream.put_nowait(events)
        self.refresh_soon()

    def open_editor(self) -> None:
        from qt_ui.dialogs import Dialog

        if self.package_model is not None and self.flight is not None:
            Dialog.open_edit_flight_dialog(
                self.package_model, self.flight, parent=self.window()
            )
