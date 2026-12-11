import logging
from copy import deepcopy
from typing import Callable, Iterator, Optional, Type

from PySide6.QtCore import QItemSelection, QItemSelectionModel, QModelIndex, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListView,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QInputDialog,
    QLineEdit,
    QMessageBox,
)
from dcs.unittype import FlyingType

from game.ato.flightplans.custom import CustomFlightPlan
from game.ato.flighttype import FlightType
from game.ato.flightwaypointtype import FlightWaypointType
from game.dcs.aircrafttype import AircraftType
from game.purchaseadapter import AircraftPurchaseAdapter, TransactionError
from game.server import EventStream
from game.sim import GameUpdateEvents
from game.squadrons import Pilot, Squadron
from game.squadrons.intercept_reserve import max_intercept_reserve
from game.squadrons.pilot import PilotStatus
from game.theater import ConflictTheater, ControlPoint, ParkingType
from qt_ui.delegates import TwoColumnRowDelegate
from qt_ui.errorreporter import report_errors
from qt_ui.models import AtoModel, SquadronModel
from qt_ui.simcontroller import SimController
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.widgets.combos.QSquadronLiverySelector import SquadronLiverySelector
from qt_ui.widgets.combos.primarytaskselector import PrimaryTaskSelector
from qt_ui.windows.PilotLogbookDialog import PilotLogbookDialog


class PilotDelegate(TwoColumnRowDelegate):
    def __init__(self, squadron_model: SquadronModel) -> None:
        super().__init__(rows=2, columns=2, font_size=12)
        self.squadron_model = squadron_model

    @staticmethod
    def pilot(index: QModelIndex) -> Pilot:
        return index.data(SquadronModel.PilotRole)

    def text_for(self, index: QModelIndex, row: int, column: int) -> str:
        pilot = self.pilot(index)
        if (row, column) == (0, 0):
            return self.squadron_model.data(index, Qt.ItemDataRole.DisplayRole)
        elif (row, column) == (0, 1):
            flown = pilot.record.missions_flown
            missions = "missions" if flown != 1 else "mission"
            return f"{flown} {missions} flown"
        elif (row, column) == (1, 0):
            who = "Player" if pilot.player else "AI"
            skill = self.squadron_model.squadron.pilot_skill(pilot)
            return f"{who} - Level: {skill.value}"
        elif (row, column) == (1, 1):
            # Dead pilots have their own list and active pilots need no label, so
            # surface any other state (on leave, downed awaiting CSAR, recovering).
            return pilot.status.value if pilot.status is not PilotStatus.Active else ""
        return ""


class PilotList(QListView):
    """List view for displaying a squadron's pilots."""

    def __init__(self, squadron_model: SquadronModel) -> None:
        super().__init__()
        self.squadron_model = squadron_model

        self.setItemDelegate(PilotDelegate(self.squadron_model))
        self.setModel(self.squadron_model)
        self.selectionModel().setCurrentIndex(
            self.squadron_model.index(0, 0, QModelIndex()),
            QItemSelectionModel.SelectionFlag.Select,
        )

        # self.setIconSize(QSize(91, 24))
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)


class AutoAssignedTaskControls(QVBoxLayout):
    def __init__(self, squadron_model: SquadronModel) -> None:
        super().__init__()
        self.squadron_model = squadron_model

        self.addWidget(QLabel("Auto-assignable mission types"))

        def make_callback(toggled_task: FlightType) -> Callable[[bool], None]:
            def callback(checked: bool) -> None:
                self.on_toggled(toggled_task, checked)

            return callback

        for task in FlightType:
            if self.squadron_model.squadron.capable_of(task):
                checkbox = QCheckBox(
                    text=self.squadron_model.squadron.coalition.doctrine.display_name_for(
                        task
                    )
                )
                checkbox.setChecked(squadron_model.is_auto_assignable(task))
                checkbox.toggled.connect(make_callback(task))
                self.addWidget(checkbox)

        self.addStretch()

    def on_toggled(self, task: FlightType, checked: bool) -> None:
        self.squadron_model.set_auto_assignable(task, checked)


class SquadronDestinationComboBox(QComboBox):
    def __init__(self, squadron: Squadron, theater: ConflictTheater) -> None:
        super().__init__()
        self.squadron = squadron
        self.theater = theater
        #: Bases with squadrons that don't fit, collected while building the
        #: combo so the dialog can show a single consolidated warning.
        self.parking_overflow: dict[str, list[tuple[Squadron, str]]] = {}

        parking_type = ParkingType().from_squadron(squadron)
        room = squadron.location.unclaimed_parking(parking_type)
        self.addItem(
            f"Remain at {squadron.location} (room for {room} more aircraft)",
            squadron.location,
        )
        selected_index: Optional[int] = None
        for idx, destination in enumerate(sorted(self.iter_destinations(), key=str), 1):
            if destination == squadron.destination:
                selected_index = idx
            room = self.calculate_parking_slots(
                destination, squadron.aircraft.dcs_unit_type
            )
            self.addItem(
                f"Transfer to {destination} (room for {room} more aircraft)",
                destination,
            )
            if room < squadron.owned_aircraft or room == 0:
                diff = squadron.owned_aircraft - room
                text = (
                    f"Transfer to {destination} not possible "
                    f"({diff} additional slots required)"
                )
                if squadron.owned_aircraft == 0 and room == 0:
                    text = (
                        f"Transfer to {destination} not possible "
                        f"(no fitting slots found)"
                    )
                self.setItemText(idx, text)
                self.model().item(idx).setEnabled(False)

        if squadron.destination is None:
            selected_index = 0

        if selected_index is not None:
            self.setCurrentIndex(selected_index)

    def iter_destinations(self) -> Iterator[ControlPoint]:
        size = self.squadron.expected_size_next_turn
        parking_type = ParkingType().from_squadron(self.squadron)
        for control_point in self.theater.control_points_for(self.squadron.player):
            if control_point == self.squadron.location:
                continue
            if not control_point.can_operate(self.squadron.aircraft):
                continue
            ac_type = self.squadron.aircraft.dcs_unit_type
            if (
                self.squadron.destination is not control_point
                and control_point.unclaimed_parking(parking_type) < size
                and self.calculate_parking_slots(control_point, ac_type) < size
            ):
                continue
            yield control_point

    def calculate_parking_slots(
        self, cp: ControlPoint, dcs_unit_type: Type[FlyingType]
    ) -> int:
        if cp.dcs_airport:
            ap = deepcopy(cp.dcs_airport)
            overflow = []

            parking_type = ParkingType(
                fixed_wing=False, fixed_wing_stol=False, rotary_wing=True
            )
            free_helicopter_slots = cp.total_aircraft_parking(parking_type)

            parking_type = ParkingType(
                fixed_wing=False, fixed_wing_stol=True, rotary_wing=False
            )
            free_ground_spawns = cp.total_aircraft_parking(parking_type)

            # Squadrons whose parking must be reserved at this base next turn:
            # every squadron currently based here (outgoing transfers included —
            # they may need to return if the destination is captured this turn)
            # plus any squadrons relocating in.
            occupants = list(cp.squadrons)
            occupants += [
                s for s in cp.coalition.air_wing.iter_squadrons() if s.destination == cp
            ]
            for s in occupants:
                for count in range(s.owned_aircraft):
                    is_heli = s.aircraft.helicopter
                    is_vtol = not is_heli and s.aircraft.lha_capable
                    count_ground_spawns = (
                        s.aircraft.flyable
                        or cp.coalition.game.settings.ground_start_ai_planes
                    )

                    if free_helicopter_slots > 0 and is_heli:
                        free_helicopter_slots -= 1
                    elif free_ground_spawns > 0 and (
                        is_heli or is_vtol or count_ground_spawns
                    ):
                        free_ground_spawns -= 1
                    else:
                        slot = ap.free_parking_slot(s.aircraft.dcs_unit_type)
                        if slot:
                            slot.unit_id = id(s) + count
                        else:
                            if s.aircraft.helicopter:
                                pk_label = "rotary-wing"
                            elif s.aircraft.lha_capable:
                                pk_label = "STOL/ground-spawn"
                            else:
                                pk_label = "fixed-wing"
                            overflow.append((s, pk_label))
                            break
            if overflow:
                self.parking_overflow[cp.name] = list(overflow)
            else:
                self.parking_overflow.pop(cp.name, None)
            return (
                len(ap.free_parking_slots(dcs_unit_type))
                + free_helicopter_slots
                + free_ground_spawns
            )
        else:
            parking_type = ParkingType().from_aircraft(
                next(AircraftType.for_dcs_type(dcs_unit_type)),
                cp.coalition.game.settings.ground_start_ai_planes,
            )
            return cp.unclaimed_parking(parking_type)


class SquadronDialog(QDialog):
    """Dialog window showing a squadron."""

    def __init__(
        self,
        ato_model: AtoModel,
        squadron_model: SquadronModel,
        theater: ConflictTheater,
        sim_controller: SimController,
        parent,
    ) -> None:
        super().__init__(parent)
        self.ato_model = ato_model
        self.squadron_model = squadron_model
        # The main list (and the action buttons) operate on living pilots only;
        # dead pilots get their own read-only list below.
        self.squadron_model.pilot_filter = "living"
        self.dead_squadron_model = SquadronModel(
            squadron_model.squadron, pilot_filter="dead"
        )
        self.sim_controller = sim_controller
        self.theater = theater
        self._child_dialogs: list[QDialog] = []

        self.setMinimumSize(1000, 440)
        self.setWindowTitle(str(squadron_model.squadron))
        # TODO: self.setWindowIcon()

        layout = QVBoxLayout()
        self.setLayout(layout)

        columns = QHBoxLayout()
        layout.addLayout(columns)

        left_column = QVBoxLayout()
        columns.addLayout(left_column)

        left_column.addWidget(
            QLabel(f"Aircraft: {self.squadron_model.squadron.aircraft.display_name}")
        )

        left_column.addWidget(QLabel("Primary task"))
        self.primary_task_selector = PrimaryTaskSelector.for_squadron(
            self.squadron_model.squadron
        )
        self.primary_task_selector.currentIndexChanged.connect(
            self.on_task_index_changed
        )
        left_column.addWidget(self.primary_task_selector)

        left_column.addWidget(QLabel("Livery"))
        self.livery_selector = SquadronLiverySelector(self.squadron_model.squadron)
        left_column.addWidget(self.livery_selector)

        left_column.addWidget(QLabel("Aircraft inventory"))
        self.aircraft_stats_label = QLabel(self._aircraft_stats_text())
        left_column.addWidget(self.aircraft_stats_label)

        # Buying aircraft is allowed for the player's own squadrons, and for OPFOR's
        # when the "Enable OPFOR Buy/Sell actions" cheat is on.
        if (
            self.squadron.player.is_blue
            or self.ato_model.game.settings.enable_enemy_buy_sell
        ):
            self.purchase_adapter: AircraftPurchaseAdapter = AircraftPurchaseAdapter(
                self.squadron.location
            )

            purchase_row = QHBoxLayout()
            self.sell_aircraft_button = QPushButton("-")
            self.sell_aircraft_button.setProperty("style", "btn-sell")
            self.sell_aircraft_button.setMaximumWidth(28)
            self.sell_aircraft_button.clicked.connect(self.sell_aircraft)
            purchase_row.addWidget(self.sell_aircraft_button)

            self.on_order_label = QLabel()
            purchase_row.addWidget(self.on_order_label)

            self.buy_aircraft_button = QPushButton("+")
            self.buy_aircraft_button.setProperty("style", "btn-buy")
            self.buy_aircraft_button.setMaximumWidth(28)
            self.buy_aircraft_button.clicked.connect(self.buy_aircraft)
            purchase_row.addWidget(self.buy_aircraft_button)

            self.price_label = QLabel()
            purchase_row.addWidget(self.price_label)
            purchase_row.addStretch()
            left_column.addLayout(purchase_row)

            self.parking_slots_label = QLabel()
            left_column.addWidget(self.parking_slots_label)

            self._refresh_aircraft_controls()

        left_column.addWidget(QLabel("QRA reserve"))
        self.qra_reserve_selector = QSpinBox()
        self.qra_reserve_selector.lineEdit().setEnabled(False)
        self.qra_reserve_selector.setToolTip(
            "Aircraft held on quick-reaction alert; scramble airborne to intercept. "
            "Capped at the airframes not already tasked to flights this turn."
        )
        self.qra_reserve_selector.setMinimum(0)
        # Aircraft already tasked to flights cannot be pulled onto QRA, so cap the
        # reserve at the unplanned airframes (owned - tasked = untasked + reserve).
        self.qra_reserve_selector.setMaximum(
            max_intercept_reserve(
                self.squadron.untasked_aircraft,
                self.squadron.intercept_reserve,
                self.squadron.max_size,
            )
        )
        self.qra_reserve_selector.setValue(self.squadron.intercept_reserve)
        if not self.squadron.capable_of(FlightType.BARCAP):
            self.qra_reserve_selector.setEnabled(False)
            self.qra_reserve_selector.setToolTip(
                "QRA is only available for fixed-wing squadrons capable of BARCAP."
            )
        self.qra_reserve_selector.valueChanged.connect(self.on_qra_reserve_changed)
        left_column.addWidget(self.qra_reserve_selector)

        left_column.addWidget(QLabel("…of which player-manned"))
        self.qra_player_manned_selector = QSpinBox()
        self.qra_player_manned_selector.lineEdit().setEnabled(False)
        self.qra_player_manned_selector.setToolTip(
            "How many of the QRA reserve you'll fly yourself. These spawn cold on "
            "the alert pad as a base-defense CAP each mission and are removed from "
            "the AI scramble pool; you decide when to scramble."
        )
        self.qra_player_manned_selector.setMinimum(0)
        self.qra_player_manned_selector.setMaximum(self.squadron.intercept_reserve)
        self.qra_player_manned_selector.setValue(self.squadron.qra_player_manned)
        if (
            not self.squadron.capable_of(FlightType.BARCAP)
            or not self.squadron.aircraft.flyable
        ):
            self.qra_player_manned_selector.setEnabled(False)
            self.qra_player_manned_selector.setToolTip(
                "Player-manned QRA needs a player-flyable squadron capable of BARCAP."
            )
        self.qra_player_manned_selector.valueChanged.connect(
            self.on_qra_player_manned_changed
        )
        left_column.addWidget(self.qra_player_manned_selector)

        self.qra_ai_wingman_checkbox = QCheckBox("Fly lead, rest are AI wingmen")
        self.qra_ai_wingman_checkbox.setToolTip(
            "On: you fly the alert flight's lead and the other airframes are AI "
            "wingmen (single-player). Off: every alert airframe is a client slot so "
            "multiple pilots can crew it (co-op). No effect on a single-ship alert."
        )
        self.qra_ai_wingman_checkbox.setChecked(self.squadron.qra_player_ai_wingman)
        if (
            not self.squadron.capable_of(FlightType.BARCAP)
            or not self.squadron.aircraft.flyable
        ):
            self.qra_ai_wingman_checkbox.setEnabled(False)
        self.qra_ai_wingman_checkbox.toggled.connect(self.on_qra_ai_wingman_toggled)
        left_column.addWidget(self.qra_ai_wingman_checkbox)

        auto_assigned_tasks = AutoAssignedTaskControls(squadron_model)
        left_column.addLayout(auto_assigned_tasks)

        right_column = QVBoxLayout()
        columns.addLayout(right_column)

        right_column.addWidget(QLabel("Pilots"))
        self.pilot_list = PilotList(squadron_model)
        self.pilot_list.selectionModel().selectionChanged.connect(
            self.on_selection_changed
        )
        right_column.addWidget(self.pilot_list, stretch=3)

        right_column.addWidget(QLabel("Killed in action"))
        self.dead_pilot_list = PilotList(self.dead_squadron_model)
        right_column.addWidget(self.dead_pilot_list, stretch=1)

        button_panel = QHBoxLayout()

        self.transfer_destination = SquadronDestinationComboBox(
            squadron_model.squadron, theater
        )
        self.transfer_destination.currentIndexChanged.connect(
            self.on_destination_changed
        )
        button_panel.addWidget(self.transfer_destination)

        button_panel.addStretch()
        layout.addLayout(button_panel)

        # §96: the career page. Hidden with the feature off rather than disabled --
        # an always-visible button onto a page of zeroes is worse than no button.
        if self.squadron.settings.pilot_career_logbook:
            self.logbook_button = QPushButton("Logbook")
            self.logbook_button.setProperty("style", "start-button")
            self.logbook_button.clicked.connect(self.open_logbook)
            button_panel.addWidget(
                self.logbook_button, alignment=Qt.AlignmentFlag.AlignRight
            )

        self.rename_button = QPushButton("Rename pilot")
        self.rename_button.setProperty("style", "start-button")
        self.rename_button.clicked.connect(self.rename_pilot)
        button_panel.addWidget(
            self.rename_button, alignment=Qt.AlignmentFlag.AlignRight
        )

        self.toggle_ai_button = QPushButton()
        self.reset_ai_toggle_state(self.pilot_list.currentIndex())
        self.toggle_ai_button.setProperty("style", "start-button")
        self.toggle_ai_button.clicked.connect(self.toggle_ai)
        button_panel.addWidget(
            self.toggle_ai_button, alignment=Qt.AlignmentFlag.AlignRight
        )

        self.toggle_leave_button = QPushButton()
        self.reset_leave_toggle_state(self.pilot_list.currentIndex())
        self.toggle_leave_button.setProperty("style", "start-button")
        self.toggle_leave_button.clicked.connect(self.toggle_leave)
        button_panel.addWidget(
            self.toggle_leave_button, alignment=Qt.AlignmentFlag.AlignRight
        )

        self._warn_parking_overflow()

    def _warn_parking_overflow(self) -> None:
        overflow = self.transfer_destination.parking_overflow
        if not overflow:
            return
        self._overflow_squadrons: dict[str, Squadron] = {}
        lines = [
            "Insufficient parking space was detected at the following "
            "bases:<br/><br/>"
        ]
        for cp_name, entries in overflow.items():
            lines.append(f"<b>{cp_name}</b>:<br/>")
            for s, pk_label in entries:
                href = str(s.id)
                self._overflow_squadrons[href] = s
                lines.append(
                    f'&nbsp;&nbsp;<a href="{href}"><b><u>{s.name}</u></b></a>'
                    f" - {s.aircraft.variant_id} "
                    f"(no free {pk_label} parking space)<br/>"
                )
            lines.append("<br/>")
        lines.append(
            "Consider moving these squadrons to a different airfield to "
            "avoid possible air-starts."
        )

        dialog = QDialog(self)
        dialog.setWindowTitle("Insufficient parking space detected!")
        dialog.setWindowModality(Qt.WindowModality.NonModal)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        layout = QVBoxLayout()

        label = QLabel("".join(lines))
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        label.setOpenExternalLinks(False)
        # Default Qt link blue is nearly unreadable on the dark theme.
        link_palette = label.palette()
        link_palette.setColor(QPalette.ColorRole.Link, QColor("#E0E0E0"))
        label.setPalette(link_palette)
        label.linkActivated.connect(self._open_overflow_squadron)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(label)
        layout.addWidget(scroll)

        ok_button = QPushButton("OK")
        ok_button.clicked.connect(dialog.close)
        layout.addWidget(ok_button, alignment=Qt.AlignmentFlag.AlignRight)

        dialog.setLayout(layout)
        dialog.resize(520, 360)
        self._parking_warning = dialog
        dialog.show()

    def _open_overflow_squadron(self, href: str) -> None:
        squadron = self._overflow_squadrons.get(href)
        if squadron is None:
            return
        dialog = SquadronDialog(
            self.ato_model,
            SquadronModel(squadron),
            self.theater,
            self.sim_controller,
            self,
        )
        self._child_dialogs.append(dialog)
        dialog.show()

    @property
    def squadron(self) -> Squadron:
        return self.squadron_model.squadron

    def on_qra_reserve_changed(self, value: int) -> None:
        # set_intercept_reserve also updates untasked_aircraft so the freed (or
        # newly reserved) jets are immediately available to the planner this turn,
        # rather than only after the next turn's return_all_pilots_and_aircraft.
        self.squadron.set_intercept_reserve(value)
        # The player can never man more of the reserve than exists; keep the
        # dependent spinbox bounded (its valueChanged clamps the model in turn).
        self.qra_player_manned_selector.setMaximum(value)

    def on_qra_player_manned_changed(self, value: int) -> None:
        self.squadron.qra_player_manned = value

    def on_qra_ai_wingman_toggled(self, checked: bool) -> None:
        self.squadron.qra_player_ai_wingman = checked

    def _aircraft_stats_text(self) -> str:
        s = self.squadron
        return (
            f"Initial: {s.initial_aircraft}\n"
            f"Current: {s.owned_aircraft}\n"
            f"Destroyed: {s.destroyed_aircraft}\n"
            f"Purchased: {s.purchased_aircraft}"
        )

    @staticmethod
    def _purchase_amount() -> int:
        modifiers = QApplication.keyboardModifiers()
        if modifiers == Qt.KeyboardModifier.ShiftModifier:
            return 10
        if modifiers == Qt.KeyboardModifier.ControlModifier:
            return 5
        return 1

    def _refresh_aircraft_controls(self) -> None:
        self.aircraft_stats_label.setText(self._aircraft_stats_text())
        self.on_order_label.setText(f"On order: {self.squadron.pending_deliveries}")
        self.price_label.setText(
            f"$ {self.purchase_adapter.price_of(self.squadron)} M  "
            f"(Budget: {self.squadron.coalition.budget:.0f} M)"
        )
        parking_type = ParkingType().from_squadron(self.squadron)
        free_slots = self.squadron.location.unclaimed_parking(parking_type)
        self.parking_slots_label.setText(
            f"{free_slots} additional parking "
            f"{'slot' if free_slots == 1 else 'slots'} available at "
            f"{self.squadron.location}"
        )
        can_buy = self.purchase_adapter.can_buy(self.squadron)
        self.buy_aircraft_button.setEnabled(can_buy)
        self.buy_aircraft_button.setToolTip(
            "Buy aircraft. Use Shift or Ctrl to buy 10 or 5 at once."
            if can_buy
            else "Cannot buy: insufficient budget, parking or squadron capacity."
        )
        can_sell = self.purchase_adapter.can_sell_or_cancel(self.squadron)
        self.sell_aircraft_button.setEnabled(can_sell)
        self.sell_aircraft_button.setToolTip(
            "Sell aircraft. Use Shift or Ctrl to sell 10 or 5 at once."
            if can_sell
            else "Cannot sell: no idle aircraft or pending orders."
        )

    def buy_aircraft(self) -> None:
        try:
            self.purchase_adapter.buy(self.squadron, self._purchase_amount())
        except TransactionError as ex:
            logging.exception("Aircraft purchase failed")
            QMessageBox.warning(
                self, "Purchase failed", str(ex), QMessageBox.StandardButton.Ok
            )
        finally:
            self._refresh_aircraft_controls()
            GameUpdateSignal.get_instance().updateBudget(self.ato_model.game)

    def sell_aircraft(self) -> None:
        try:
            self.purchase_adapter.sell(self.squadron, self._purchase_amount())
        except TransactionError as ex:
            logging.exception("Aircraft sale failed")
            QMessageBox.warning(
                self, "Sale failed", str(ex), QMessageBox.StandardButton.Ok
            )
        finally:
            self._refresh_aircraft_controls()
            GameUpdateSignal.get_instance().updateBudget(self.ato_model.game)

    def _instant_relocate(self, destination: ControlPoint) -> None:
        self.squadron.relocate_to(destination)
        for _, f in self.squadron.flight_db.objects.items():
            if f.squadron == self.squadron:
                if isinstance(f.flight_plan, CustomFlightPlan):
                    for wpt in f.flight_plan.waypoints:
                        if wpt.waypoint_type == FlightWaypointType.LANDING_POINT:
                            wpt.control_point = destination
                            wpt.position = wpt.control_point.position
                            break
                f.recreate_flight_plan()
                EventStream.put_nowait(GameUpdateEvents().update_flight(f))

    def on_destination_changed(self, index: int) -> None:
        with report_errors("Could not change squadron destination", self):
            destination = self.transfer_destination.itemData(index)
            if destination is self.squadron.location:
                self.squadron.cancel_relocation()
            elif self.ato_model.game.settings.enable_transfer_cheat:
                self._instant_relocate(destination)
            else:
                self.squadron.plan_relocation(
                    destination, self.sim_controller.current_time_in_sim
                )
            self.ato_model.replace_from_game(player=True)

    def check_disabled_button_states(
        self, button: QPushButton, index: QModelIndex
    ) -> bool:
        if not index.isValid():
            button.setText("No pilot selected")
            button.setDisabled(True)
            return True
        pilot = self.squadron_model.pilot_at_index(index)
        if not pilot.alive:
            button.setText("Pilot is dead")
            button.setDisabled(True)
            return True
        return False

    def rename_pilot(self) -> None:
        index = self.pilot_list.currentIndex()
        if not index.isValid():
            logging.error("Cannot toggle player/AI: no pilot is selected")
            return
        p = self.squadron_model.pilot_at_index(index)
        text, ok = QInputDialog.getText(
            self, "Rename pilot", "New name: ", QLineEdit.EchoMode.Normal
        )
        if ok:
            p.name = text

    def open_logbook(self) -> None:
        index = self.pilot_list.currentIndex()
        if not index.isValid():
            logging.error("Cannot open the logbook: no pilot is selected")
            return
        pilot = self.squadron_model.pilot_at_index(index)
        dialog = PilotLogbookDialog(pilot, self.squadron_model.squadron, self)
        # Held on the dialog like every other child here, or Python collects it
        # the moment this method returns and the window flashes shut.
        self._child_dialogs.append(dialog)
        dialog.show()

    def toggle_ai(self) -> None:
        index = self.pilot_list.currentIndex()
        if not index.isValid():
            logging.error("Cannot toggle player/AI: no pilot is selected")
            return
        self.squadron_model.toggle_ai_state(index)

    def reset_ai_toggle_state(self, index: QModelIndex) -> None:
        if self.check_disabled_button_states(self.toggle_ai_button, index):
            return
        if not self.squadron_model.squadron.aircraft.flyable:
            self.toggle_ai_button.setText("Not flyable")
            self.toggle_ai_button.setDisabled(True)
            return
        self.toggle_ai_button.setEnabled(True)
        pilot = self.squadron_model.pilot_at_index(index)
        self.toggle_ai_button.setText(
            "Convert to AI" if pilot.player else "Convert to player"
        )

    def toggle_leave(self) -> None:
        index = self.pilot_list.currentIndex()
        if not index.isValid():
            logging.error("Cannot toggle on leave state: no pilot is selected")
            return
        self.squadron_model.toggle_leave_state(index)

    def reset_leave_toggle_state(self, index: QModelIndex) -> None:
        if self.check_disabled_button_states(self.toggle_leave_button, index):
            return
        pilot = self.squadron_model.pilot_at_index(index)
        # Leave only applies to active/on-leave pilots. Downed, recovering and MIA
        # pilots cannot be toggled, so disable the button and label their state.
        if pilot.status not in (PilotStatus.Active, PilotStatus.OnLeave):
            self.toggle_leave_button.setEnabled(False)
            self.toggle_leave_button.setText(pilot.status.value)
            return
        self.toggle_leave_button.setEnabled(
            not pilot.on_leave or self.squadron_model.squadron.has_unfilled_pilot_slots
        )
        self.toggle_leave_button.setText(
            "Return from leave" if pilot.on_leave else "Send on leave"
        )

    def on_selection_changed(
        self, selected: QItemSelection, _deselected: QItemSelection
    ) -> None:
        index = selected.indexes()[0]
        self.reset_ai_toggle_state(index)
        self.reset_leave_toggle_state(index)

    def on_task_index_changed(self, index: int) -> None:
        task = self.primary_task_selector.itemData(index)
        if task is None:
            raise RuntimeError("Selected task cannot be None")
        self.squadron.primary_task = task
