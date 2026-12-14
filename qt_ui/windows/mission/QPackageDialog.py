"""Dialogs for creating and editing ATO packages."""

import logging
from datetime import datetime, time as datetime_time, timedelta
from typing import Optional

from PySide6.QtCore import QItemSelection, QTime, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QTimeEdit,
    QVBoxLayout,
    QLineEdit,
)

from game.flightplan.samdetour import package_ring_warnings
from game.ato import packageroute, prerequisites
from game.ato.flight import Flight
from game.ato.flighttype import FlightType
from game.ato.flightplans.planningerror import PlanningError
from game.ato.package import Package
from game.commander.supportfill import fill_package_support
from game.game import Game
from game.radio.radios import RadioFrequency
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.theater.missiontarget import MissionTarget
from game.theater.player import Player
from qt_ui.models import GameModel, PackageModel
from qt_ui.uiconstants import EVENT_ICONS
from qt_ui.widgets.QFrequencyWidget import QFrequencyWidget
from qt_ui.widgets.ato import QFlightList
from qt_ui.windows.QRadioFrequencyDialog import QRadioFrequencyDialog
from qt_ui.windows.mission.QAutoCreateDialog import QAutoCreateDialog
from qt_ui.windows.mission.QPackageRouteDialog import QPackageRouteDialog
from qt_ui.windows.mission.flight.QFlightCreator import QFlightCreator


def datetime_for_time_of_day(current: datetime, selected: datetime_time) -> datetime:
    candidate = current.replace(
        hour=selected.hour,
        minute=selected.minute,
        second=selected.second,
        microsecond=0,
    )
    difference = candidate - current
    if difference > timedelta(hours=12):
        candidate -= timedelta(days=1)
    elif difference < -timedelta(hours=12):
        candidate += timedelta(days=1)
    return candidate


class QPackageDialog(QDialog):
    """Base package management dialog.

    The dialogs for creating a new package and editing an existing dialog are
    very similar, and this implements the shared behavior.
    """

    #: Emitted when a change is made to the package.
    package_changed = Signal()

    def __init__(self, game_model: GameModel, model: PackageModel, parent=None) -> None:
        super().__init__(parent)
        self.game_model = game_model
        self.package_model = model
        self.add_flight_dialog: Optional[QFlightCreator] = None
        # Pre-selected task for the add-flight dialog (set by QNewPackageDialog for an
        # interdiction frag). None -> the picker defaults to its first task.
        self.default_task: Optional[FlightType] = None

        self.setMinimumSize(1000, 440)
        self.setWindowTitle(
            f"Mission Package: {self.package_model.mission_target.name}"
        )
        self.setWindowIcon(EVENT_ICONS["strike"])

        self.layout = QVBoxLayout()

        self.summary_row = QHBoxLayout()
        self.layout.addLayout(self.summary_row)

        self.package_type_column = QVBoxLayout()
        self.summary_row.addLayout(self.package_type_column)

        package_type_row = QHBoxLayout()
        self.package_type_label = QLabel("Package Type:")
        self.package_type_text = QLabel(self.package_model.description)
        # noinspection PyUnresolvedReferences
        self.package_changed.connect(self.on_package_changed)
        package_type_row.addWidget(self.package_type_label)
        package_type_row.addWidget(self.package_type_text)
        self.package_type_column.addLayout(package_type_row)

        self.summary_row.addStretch(1)

        self.package_name_column = QHBoxLayout()
        self.summary_row.addLayout(self.package_name_column)
        self.package_name_label = QLabel("Package Name:")
        self.package_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.package_name_text = QLineEdit(self.package_model.package.custom_name)
        self.package_name_text.textChanged.connect(self.on_change_name)
        self.package_name_column.addWidget(self.package_name_label)
        self.package_name_column.addWidget(self.package_name_text)

        self.summary_row.addStretch(1)

        self.tot_column = QHBoxLayout()
        self.summary_row.addLayout(self.tot_column)

        self.tot_label = QLabel("Time Over Target:")
        self.tot_column.addWidget(self.tot_label)

        self.tot_spinner = QTimeEdit(self.tot_qtime())
        self.tot_spinner.setMinimumTime(QTime(0, 0))
        self.tot_spinner.setDisplayFormat("hh:mm:ss")
        self.tot_spinner.timeChanged.connect(self.save_tot)
        self.tot_spinner.setToolTip("Time over target (mission clock)")
        self.tot_spinner.setEnabled(
            self.tot_is_typed()
            and self.package_model.package.all_flights_waiting_for_start()
        )
        self.tot_column.addWidget(self.tot_spinner)

        self.auto_asap = QCheckBox("ASAP")
        self.auto_asap.setToolTip(
            "Sets the package TOT to the earliest time that all flights can "
            "arrive at the target."
        )
        self.auto_asap.setChecked(self.package_model.package.auto_asap)
        self.auto_asap.setEnabled(
            self.package_model.package.all_flights_waiting_for_start()
        )
        self.auto_asap.toggled.connect(self.set_asap)
        self.tot_column.addWidget(self.auto_asap)

        self.tot_help_label = QLabel(
            '<a href="https://github.com/dcs-retribution/dcs-retribution/wiki/Mission-planning"><span style="color:#FFFFFF;">Help</span></a>'
        )
        self.tot_help_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tot_help_label.setOpenExternalLinks(True)
        self.tot_column.addWidget(self.tot_help_label)

        self.package_context = QLabel()
        self.package_context.setWordWrap(True)
        self.package_context.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.layout.addWidget(self.package_context)

        self.tot_warnings = QLabel()
        self.tot_warnings.setWordWrap(True)
        self.tot_warnings.setStyleSheet("color: #ff6b6b;")
        self.tot_warnings.setVisible(False)
        self.layout.addWidget(self.tot_warnings)

        self.build_prerequisites()

        self.package_view = QFlightList(self.game_model, self.package_model)
        self.package_view.selectionModel().selectionChanged.connect(
            self.on_selection_changed
        )
        self.layout.addWidget(self.package_view)

        self.button_layout = QHBoxLayout()
        self.layout.addLayout(self.button_layout)

        self.add_flight_button = QPushButton("Add Flight")
        self.add_flight_button.clicked.connect(self.on_add_flight)
        self.button_layout.addWidget(self.add_flight_button)

        self.delete_flight_button = QPushButton("Delete Selected")
        self.delete_flight_button.setProperty("style", "btn-danger")
        self.delete_flight_button.clicked.connect(self.on_delete_flight)
        self.delete_flight_button.setEnabled(model.rowCount() > 0)
        self.button_layout.addWidget(self.delete_flight_button)

        self.auto_create_button = QPushButton("Auto Create")
        self.auto_create_button.setDisabled(len(list(self.package_model.flights)) > 0)
        self.auto_create_button.clicked.connect(self.on_auto_create)
        self.button_layout.addWidget(self.auto_create_button)

        self.fill_support_button = QPushButton("Fill support")
        self.fill_support_button.setToolTip(
            "Adds the support your route needs, using free jets in range: a 2-ship "
            "fighter escort if it crosses enemy fighter cover, one 2-ship SEAD "
            "flight if it crosses a SAM ring on your map. Add your own main flight "
            "first."
        )
        self.fill_support_button.setEnabled(len(list(self.package_model.flights)) > 0)
        self.fill_support_button.clicked.connect(self.on_fill_support)
        self.button_layout.addWidget(self.fill_support_button)

        self.route_dialog: Optional[QPackageRouteDialog] = None
        self.route_button = QPushButton("Package route")
        self.route_button.setToolTip(
            "The way in and out that every flight in this package flies together: "
            "add, delete or reorder its NAV points for all of them at once."
        )
        self.route_button.clicked.connect(self.on_package_route)
        self.button_layout.addWidget(self.route_button)
        self.update_route_button()

        self.button_layout.addStretch()

        self.freq_widget = QFrequencyWidget(self.package_model.package, game_model)
        self.button_layout.addWidget(self.freq_widget)

        self.button_layout.addStretch()

        self.setLayout(self.layout)

        self.package_model.tot_changed.connect(self.update_tot)
        self.package_model.tot_changed.connect(self.update_package_context)
        self.package_model.tot_changed.connect(self.refresh_prerequisites)

        self.accepted.connect(self.on_save)
        self.finished.connect(self.on_close)
        self.rejected.connect(self.on_cancel)
        self.update_package_context()

    @property
    def game(self) -> Game:
        return self.game_model.game

    def tot_is_typed(self) -> bool:
        package = self.package_model.package
        return not package.auto_asap

    def tot_qtime(self) -> QTime:
        tot = self.package_model.package.time_over_target
        return QTime(tot.hour, tot.minute, tot.second)

    def on_cancel(self) -> None:
        pass

    def on_close(self, _result) -> None:
        EventStream.put_nowait(
            GameUpdateEvents().update_flights_in_package(self.package_model.package)
        )

    def on_save(self) -> None:
        # TODO: Cache package start state and only update if valid
        if not self.package_valid():
            return
        self.save_tot()

    def save_tot(self) -> None:
        time = self.tot_spinner.time()
        when = datetime_for_time_of_day(
            self.package_model.package.time_over_target,
            datetime_time(time.hour(), time.minute(), time.second()),
        )
        if not self.allow_tot_change(when):
            self.update_tot()
            return
        self.package_model.set_tot(when)

    # §137 flight prerequisites (Juan's #767-#774): the waits-for list, the
    # add menu with its TOT fix, and the guard on TOT edits.
    def build_prerequisites(self) -> None:
        row = QHBoxLayout()
        title = QLabel("Waits for:")
        title.setToolTip(
            "SEAD, DEAD or Fighter Sweep flights of other packages. This package "
            "circles at its WAIT point until every one succeeds, and goes home if "
            "one fails. A SEAD or DEAD succeeds when every tracking radar at its "
            "target is dead; a Fighter Sweep when it ends its sweep with no enemy "
            "fighters left in its box."
        )
        row.addWidget(title)
        self.prerequisite_list = QListWidget()
        self.prerequisite_list.setMaximumHeight(60)
        row.addWidget(self.prerequisite_list, 1)
        self.add_prerequisite_button = QPushButton("Add...")
        self.add_prerequisite_button.setAutoDefault(False)
        self.add_prerequisite_button.clicked.connect(self.choose_prerequisite)
        row.addWidget(self.add_prerequisite_button)
        self.remove_prerequisite_button = QPushButton("Remove")
        self.remove_prerequisite_button.setAutoDefault(False)
        self.remove_prerequisite_button.clicked.connect(self.remove_prerequisite)
        row.addWidget(self.remove_prerequisite_button)
        self.fix_prerequisite_tot_button = QPushButton("Fix TOT")
        self.fix_prerequisite_tot_button.setAutoDefault(False)
        self.fix_prerequisite_tot_button.setToolTip(
            "Moves the TOT of this package and any package that waits on it to "
            "the earliest time after the flights they wait for."
        )
        self.fix_prerequisite_tot_button.clicked.connect(self.fix_prerequisite_tot)
        row.addWidget(self.fix_prerequisite_tot_button)
        self.prerequisite_row = QLabel()
        self.prerequisite_row.setWordWrap(True)
        self.prerequisite_row.setStyleSheet("color: #ff6b6b;")
        self.layout.addLayout(row)
        self.layout.addWidget(self.prerequisite_row)
        self.prerequisite_widgets = [
            title,
            self.prerequisite_list,
            self.add_prerequisite_button,
            self.remove_prerequisite_button,
        ]
        # Red never waits: the outside AI plans red, and red is never hand-linked.
        for widget in self.prerequisite_widgets:
            widget.setVisible(self.game_model.is_ownfor)
        self.refresh_prerequisites()

    def prerequisite_packages(self) -> list[Package]:
        coalition = self.game.blue if self.game_model.is_ownfor else self.game.red
        packages = list(coalition.ato.packages)
        if self.package_model.package not in packages:
            packages.append(self.package_model.package)
        return packages

    def prerequisite_problem(self) -> Optional[ValueError]:
        package = self.package_model.package
        if not package.prerequisite_flights:
            return None
        try:
            prerequisites.validate(self.prerequisite_packages())
        except ValueError as error:
            return error
        return None

    def refresh_prerequisites(self) -> None:
        package = self.package_model.package
        self.prerequisite_list.clear()
        for key in package.prerequisite_flights:
            item = QListWidgetItem(prerequisites.describe(package, key) or "Deleted")
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.prerequisite_list.addItem(item)
        editable = package.all_flights_waiting_for_start()
        self.add_prerequisite_button.setEnabled(editable)
        self.remove_prerequisite_button.setEnabled(
            editable and bool(package.prerequisite_flights)
        )
        problem = self.prerequisite_problem()
        self.prerequisite_row.setText(f"Prerequisite: {problem}" if problem else "")
        self.prerequisite_row.setVisible(problem is not None)
        self.fix_prerequisite_tot_button.setVisible(
            isinstance(problem, prerequisites.TimingConflict) and editable
        )

    def choose_prerequisite(self) -> None:
        package = self.package_model.package
        menu = QMenu(self)
        choices = {}
        for flight in prerequisites.candidates(package, self.prerequisite_packages()):
            action = menu.addAction(prerequisites.dependency_label(flight))
            choices[action] = flight
        if not choices:
            QMessageBox.information(
                self,
                "No flight to wait for",
                "Plan a SEAD, DEAD or Fighter Sweep flight in another package first.",
            )
            return
        selected = menu.exec(
            self.add_prerequisite_button.mapToGlobal(
                self.add_prerequisite_button.rect().bottomLeft()
            )
        )
        if selected in choices:
            self.add_selected_prerequisite(choices[selected])

    def add_selected_prerequisite(self, flight: Flight) -> None:
        package = self.package_model.package
        packages = self.prerequisite_packages()
        try:
            try:
                prerequisites.add(package, flight, packages)
            except prerequisites.TimingConflict as conflict:
                moves = "\n".join(
                    f"{prerequisites.package_name(changed)}: "
                    f"{changed.time_over_target:%H:%M:%S} -> {when:%H:%M:%S}"
                    for changed, when in conflict.adjustments.items()
                )
                answer = QMessageBox.question(
                    self,
                    "Move the TOT?",
                    f"{conflict}\n\nWait for this flight and move these TOTs?"
                    f"\n\n{moves}",
                )
                if answer != QMessageBox.StandardButton.Yes:
                    return
                prerequisites.add(
                    package, flight, packages, approved_times=conflict.adjustments
                )
        except ValueError as error:
            QMessageBox.warning(self, "Cannot wait for this flight", str(error))
            return
        self.on_prerequisites_changed()

    def remove_prerequisite(self) -> None:
        package = self.package_model.package
        for item in self.prerequisite_list.selectedItems():
            key = item.data(Qt.ItemDataRole.UserRole)
            if key in package.prerequisite_flights:
                package.prerequisite_flights.remove(key)
        self.on_prerequisites_changed()

    def fix_prerequisite_tot(self) -> None:
        problem = self.prerequisite_problem()
        if not isinstance(problem, prerequisites.TimingConflict):
            return
        if not all(p.all_flights_waiting_for_start() for p in problem.adjustments):
            QMessageBox.warning(
                self,
                "Cannot move the TOT",
                "A package that needs a later TOT has already started.",
            )
            return
        for changed, when in problem.adjustments.items():
            changed.time_over_target = when
            changed.auto_asap = False
        self.sync_tot_mode()
        self.on_prerequisites_changed()

    def on_prerequisites_changed(self) -> None:
        self.package_model.update_tot()
        self.refresh_prerequisites()
        self.update_package_context()
        self.package_changed.emit()

    def allow_tot_change(self, when: datetime) -> bool:
        """A typed TOT that breaks a link asks first, and drops the link if OK."""
        package = self.package_model.package
        conflicts = prerequisites.conflicting_links(
            self.prerequisite_packages(), package, when
        )
        if not conflicts:
            return True
        links = "\n".join(
            f"{prerequisites.package_name(owner)} waits for "
            f"{prerequisites.dependency_label(flight)}"
            for owner, flight in conflicts
        )
        answer = QMessageBox.question(
            self,
            "Drop these prerequisites?",
            f"A TOT of {when:%H:%M:%S} is too early for these links. Use the new TOT "
            f"and remove them?\n\n{links}",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return False
        for owner, flight in conflicts:
            if flight.id in owner.prerequisite_flights:
                owner.prerequisite_flights.remove(flight.id)
        self.refresh_prerequisites()
        return True

    def set_asap(self, checked: bool) -> None:
        self.package_model.set_asap(checked)
        self.sync_tot_mode()

    def sync_tot_mode(self) -> None:
        package = self.package_model.package
        self.auto_asap.blockSignals(True)
        self.auto_asap.setChecked(package.auto_asap)
        self.auto_asap.blockSignals(False)
        self.tot_spinner.setEnabled(self.tot_is_typed())
        self.update_tot()

    def update_tot(self) -> None:
        # Showing the package's TOT is not the player choosing one. Let through,
        # timeChanged re-saved it, re-ran ASAP and came back here: RecursionError.
        self.tot_spinner.blockSignals(True)
        try:
            self.tot_spinner.setTime(self.tot_qtime())
        finally:
            self.tot_spinner.blockSignals(False)

    def on_selection_changed(
        self, selected: QItemSelection, _deselected: QItemSelection
    ) -> None:
        """Updates the state of the delete button."""
        self.delete_flight_button.setEnabled(not selected.empty())

    def on_add_flight(self) -> None:
        """Opens the new flight dialog."""
        self.add_flight_dialog = QFlightCreator(
            self.game,
            self.package_model.package,
            is_ownfor=self.game_model.is_ownfor,
            default_task=self.default_task,
            parent=self.window(),
        )
        self.add_flight_dialog.created.connect(self.add_flight)
        self.add_flight_dialog.show()

    def add_flight(self, flight: Flight) -> None:
        """Adds the new flight to the package."""
        self.package_model.add_flight(flight)
        try:
            flight.recreate_flight_plan()
            self.package_model.update_tot()
            EventStream.put_nowait(GameUpdateEvents().new_flight(flight))
        except PlanningError as ex:
            self.package_model.delete_flight(flight)
            logging.exception("Could not create flight")
            QMessageBox.critical(
                self, "Could not create flight", str(ex), QMessageBox.StandardButton.Ok
            )
        self.auto_create_button.setDisabled(True)
        self.fill_support_button.setEnabled(True)
        # noinspection PyUnresolvedReferences
        self.package_changed.emit()

    def on_delete_flight(self) -> None:
        """Removes the selected flight from the package."""
        flight = self.package_view.selected_item
        if flight is None:
            logging.error(f"Cannot delete flight when no flight is selected.")
            return
        self.package_model.cancel_or_abort_flight(flight)
        if len(list(self.package_model.flights)) == 0:
            self.auto_create_button.setDisabled(False)
            self.fill_support_button.setEnabled(False)
        # noinspection PyUnresolvedReferences
        self.package_changed.emit()

    def on_auto_create(self) -> None:
        """Opens the new flight dialog."""
        auto_create_dialog = QAutoCreateDialog(
            self.game,
            self.package_model,
            self.game_model.is_ownfor,
            parent=self.window(),
        )
        if auto_create_dialog.exec_() == QDialog.DialogCode.Accepted:
            for f in self.package_model.package.flights:
                EventStream.put_nowait(GameUpdateEvents().new_flight(f))
            self.package_model.update_tot()
            self.package_changed.emit()
            self.auto_create_button.setDisabled(True)
            self.fill_support_button.setEnabled(True)

    def on_fill_support(self) -> None:
        """Adds the escort and SEAD the package's route calls for (§130)."""
        coalition = self.game.coalition_for(
            Player.BLUE if self.game_model.is_ownfor else Player.RED
        )
        model = self.package_model
        with self.game_model.sim_controller.paused_sim():
            model.beginResetModel()
            try:
                result = fill_package_support(self.game, coalition, model.package)
            finally:
                model.endResetModel()
        for flight in result.added:
            EventStream.put_nowait(GameUpdateEvents().new_flight(flight))
        if result.added:
            model.update_tot()
            # noinspection PyUnresolvedReferences
            self.package_changed.emit()
        QMessageBox.information(self, "Fill support", result.summary())

    def on_change_name(self) -> None:
        self.package_model.package.custom_name = self.package_name_text.text()

    def on_open_radio(self) -> None:
        self.package_frequency_dialog = QRadioFrequencyDialog(
            parent=self.window(), container=self.package_model.package
        )
        self.package_frequency_dialog.accepted.connect(self.assign_frequency)
        self.package_frequency_dialog.show()

    def assign_frequency(self):
        hz = round(self.package_frequency_dialog.frequency_input.value() * 10**6)
        self.package_model.package.frequency = RadioFrequency(hertz=hz)
        self.package_changed.emit()

    def on_package_changed(self):
        self.package_type_text.setText(self.package_model.description)
        self.freq_widget.check_freq()
        self.update_package_context()
        self.update_route_button()

    def update_route_button(self) -> None:
        self.route_button.setEnabled(
            bool(packageroute.route_flights(self.package_model.package))
        )

    def on_package_route(self) -> None:
        if self.route_dialog is None or not self.route_dialog.isVisible():
            self.route_dialog = QPackageRouteDialog(self.package_model, parent=self)
        self.route_dialog.show()
        self.route_dialog.raise_()
        self.route_dialog.activateWindow()

    def update_package_context(self) -> None:
        package = self.package_model.package
        flights = list(package.flights)
        if not flights:
            self.package_context.setText(
                "No flights are assigned yet. Add flights manually or use Auto Create "
                "to let the planner build a package for this target."
            )
            self.tot_warnings.setVisible(False)
            return

        player_slots = sum(f.client_count for f in flights)
        missing_pilots = sum(f.missing_pilots for f in flights)
        departures = sorted({f.departure.name for f in flights})
        # Use the planning coalition's doctrine display name (Vietnam era renames, e.g.
        # "Alpha Strike") -- the package primary task is set only when flights exist, and
        # they share a coalition. Identical to the canonical value for stock doctrines.
        primary_task = (
            package.flights[0].coalition.doctrine.display_name_for(package.primary_task)
            if package.primary_task is not None
            else "Unknown"
        )
        tot_text = package.time_over_target.strftime("%H:%M:%S")
        timing_text = f"TOT: {tot_text}{self.tot_mode_text()}"

        summary = [
            f"Primary task: {primary_task}",
            f"Flights: {len(flights)}",
            f"Player slots: {player_slots}",
            timing_text,
            f"Departures: {', '.join(departures)}",
        ]
        if missing_pilots:
            summary.append(f"Missing pilots: {missing_pilots}")
        self.package_context.setText(" | ".join(summary))
        warnings = package_ring_warnings(package)
        self.tot_warnings.setText("\n".join(f"Warning: {w}" for w in warnings))
        self.tot_warnings.setVisible(bool(warnings))

    def tot_mode_text(self) -> str:
        return " (ASAP)" if self.package_model.package.auto_asap else ""

    def on_reset_radio(self):
        self.package_model.package.frequency = None
        self.package_freq_text.setText("AUTO")

    def package_valid(self) -> bool:
        """Validates the package before saving.

        Returns:
            True if the package is valid, False otherwise.
        """
        # Validate the package has more than just escort flights but allow empty packages
        if len(self.package_model.package.flights) == 0:
            return True
        if any(
            flight.flight_type.name not in {"ESCORT", "SEAD_ESCORT"}
            for flight in self.package_model.package.flights
        ):
            return True
        else:
            for flight in list(self.package_model.package.flights):
                self.package_model.cancel_or_abort_flight(flight)
            QMessageBox.critical(
                self,
                "Invalid Package",
                "Package cannot contain only escort flights.",
                QMessageBox.StandardButton.Ok,
            )
            return False


class QNewPackageDialog(QPackageDialog):
    """Dialog window for creating a new package.

    New packages do not affect the ATO model until they are saved.
    """

    def __init__(
        self,
        game_model: GameModel,
        target: MissionTarget,
        default_task: Optional[FlightType] = None,
        parent=None,
    ) -> None:
        super().__init__(
            game_model,
            PackageModel(
                Package(target, game_model.game.db.flights, auto_asap=True),
                game_model,
            ),
            parent=parent,
        )
        self.default_task = default_task
        self.ato_model = (
            game_model.ato_model if game_model.is_ownfor else game_model.red_ato_model
        )

        # In the *new* package dialog, a package has been created and may have aircraft
        # assigned to it, but it is not a part of the ATO until the user saves it.
        #
        # Other actions (modifying settings, closing some other dialogs like the base
        # menu) can cause a Game update which will forcibly close this window without
        # either accepting or rejecting it, so we neither save the package nor release
        # any allocated units.
        #
        # While it would be preferable to be able to update this dialog as needed in the
        # event of game updates, the quick fix is to just not allow interaction with
        # other UI elements until the new package has either been finalized or canceled.
        self.setModal(True)

        self.save_button = QPushButton("Save")
        self.save_button.setProperty("style", "start-button")
        self.save_button.clicked.connect(self.accept)
        self.button_layout.addWidget(self.save_button)

    def on_save(self) -> None:
        """Saves the created package.

        Empty packages may be created. They can be modified later, and will have
        no effect if empty when the mission is generated.
        """
        if not super().package_valid():
            return
        super().on_save()
        self.ato_model.add_package(self.package_model.package)

    def on_cancel(self) -> None:
        super().on_cancel()
        for flight in list(self.package_model.package.flights):
            self.package_model.cancel_or_abort_flight(flight)


class QEditPackageDialog(QPackageDialog):
    """Dialog window for editing an existing package.

    Changes to existing packages occur immediately.
    """

    def __init__(self, gm: GameModel, package: PackageModel) -> None:
        super().__init__(gm, package)
        self.package_model.deleted.connect(self.close)
        self.ato_model = gm.ato_model if gm.is_ownfor else gm.red_ato_model

        self.delete_button = QPushButton("Delete package")
        self.delete_button.setProperty("style", "btn-danger")
        self.delete_button.clicked.connect(self.on_delete)
        self.button_layout.addWidget(self.delete_button)

        self.done_button = QPushButton("Done")
        self.done_button.setProperty("style", "start-button")
        self.done_button.clicked.connect(self.accept)
        self.button_layout.addWidget(self.done_button)

    def on_delete(self) -> None:
        """Removes the viewed package from the ATO."""
        # The ATO model returns inventory for us when deleting a package.
        self.ato_model.cancel_or_abort_package(self.package_model.package)
        self.close()
