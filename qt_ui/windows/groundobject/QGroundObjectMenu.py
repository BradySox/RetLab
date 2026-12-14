import logging

from PySide6.QtGui import QTransform
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QSpinBox,
    QWidget,
    QCheckBox,
)
from dcs import Point

from game.config import REWARDS
from game.data.building_data import FORTIFICATION_BUILDINGS
from game.retlab.cruise_raids import tgo_magazines
from game.retlab.hq_priorities import why_it_matters
from game.retlab.hq_requests import intel_line as hq_request_line
from game.retlab.region_priorities import RegionPriority, family_of
from game.server import EventStream
from game.sim.gameupdateevents import GameUpdateEvents
from game.theater import ControlPoint, TheaterGroundObject, Player
from game import missiletargets
from game.groundmovement.dispatch import active_transit, stop_armor
from game.groundmovement.report import destination_label, movement_reports
from game.groundmovement.settings import METERS_PER_MILE
from game.groundmovement.settings import enabled as ground_movement_enabled
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    MissileSiteGroundObject,
    SamGroundObject,
    VehicleGroupGroundObject,
)
from game.utils import Distance, meters
from game.utils import Heading
from qt_ui.models import GameModel
from qt_ui.uiconstants import EVENT_ICONS, ICONS
from qt_ui.widgets.QBudgetBox import QBudgetBox
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.groundobject.QBuildingInfo import QBuildingInfo
from qt_ui.windows.groundobject.QGroundObjectBuyMenu import QGroundObjectBuyMenu


class HeadingIndicator(QLabel):
    def __init__(self, initial_heading: Heading, parent: QWidget) -> None:
        super().__init__(parent)
        self.set_heading(initial_heading)
        self.setFixedSize(32, 32)

    def set_heading(self, heading: Heading) -> None:
        self.setPixmap(
            ICONS["heading"].transformed(QTransform().rotate(heading.degrees))
        )


class SamIndicator(QLabel):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(32, 32)
        self.setPixmap(ICONS["blue-sam"])


class QGroundObjectMenu(QDialog):
    def __init__(
        self,
        parent,
        ground_object: TheaterGroundObject,
        cp: ControlPoint,
        gm: GameModel,
    ):
        super().__init__(parent)
        self.setMinimumWidth(350)
        self.ground_object = ground_object
        self.cp = cp
        self.game_model = gm
        self.game = gm.game
        self.viewer = Player.BLUE if gm.is_ownfor else Player.RED
        self.setWindowTitle(
            f"Location - {self.ground_object.obj_name} ({self.cp.name})"
        )
        self.setWindowIcon(EVENT_ICONS["capture"])
        self.intelBox = QGroupBox("Units :")
        self.buildingBox = QGroupBox("Buildings :")
        self.orientationBox = QGroupBox("Orientation :")
        self.targetIntelBox = QGroupBox("Target Intel :")
        self.cruiseMissilesBox = QGroupBox("Cruise missiles :")
        self.intelLayout = QGridLayout()
        self.buildingsLayout = QGridLayout()
        self.targetIntelLayout = QGridLayout()
        self.cruise_missile_rows: list[tuple[str, int]] = []
        self.sell_all_button = None
        self.total_value = 0
        self.init_ui()

    def init_ui(self):
        self.mainLayout = QVBoxLayout()
        self.budget = QBudgetBox(self.game)
        self.budget.setGame(self.game)

        self.doLayout()

        self.mainLayout.addWidget(self.targetIntelBox)
        if self.show_priority_control:
            self.mainLayout.addWidget(self.priorityBox)
        if isinstance(self.ground_object, BuildingGroundObject):
            self.mainLayout.addWidget(self.buildingBox)
            if self.cp.captured.is_blue:
                self.mainLayout.addWidget(self.financesBox)
        else:
            self.mainLayout.addWidget(self.intelBox)
            if self.cruise_missile_rows:
                self.mainLayout.addWidget(self.cruiseMissilesBox)
            if self.show_missile_target_control:
                self.mainLayout.addWidget(self.missileTargetBox)
            self.mainLayout.addWidget(self.orientationBox)
            if self.ground_object.is_iads and self.cp.is_friendly(to_player=Player.RED):
                self.mainLayout.addWidget(self.hiddenBox)
            if (movement := self.movement_box()) is not None:
                self.mainLayout.addWidget(movement)

        self.actionLayout = QHBoxLayout()

        self.sell_all_button = QPushButton("Disband (+$" + str(self.total_value) + "M)")
        self.sell_all_button.clicked.connect(self.sell_all)
        self.sell_all_button.setProperty("style", "btn-danger")

        self.buy_replace = QPushButton("Buy/Replace")
        self.buy_replace.clicked.connect(self.buy_group)
        self.buy_replace.setProperty("style", "btn-success")

        if self.ground_object.purchasable:
            # if not purchasable but is_iads => naval unit
            if self.total_value > 0:
                self.actionLayout.addWidget(self.sell_all_button)
            self.actionLayout.addWidget(self.buy_replace)

        if self.show_buy_sell_actions and self.ground_object.purchasable:
            # if not purchasable but is_iads => naval unit
            self.mainLayout.addLayout(self.actionLayout)
        self.setLayout(self.mainLayout)

    @property
    def show_buy_sell_actions(self) -> bool:
        if self.cp.captured.is_neutral:
            return False
        buysell_allowed = self.game.settings.enable_enemy_buy_sell
        buysell_allowed |= self.cp.captured.is_blue
        return buysell_allowed

    def doLayout(self):
        self.update_total_value()
        self.targetIntelBox = QGroupBox("Target Intel :")
        self.targetIntelLayout = QGridLayout()
        self.intelBox = QGroupBox("Units :")
        self.intelLayout = QGridLayout()
        i = 0
        if not self.ground_object.known_for(self.viewer):
            # Recon intel-fog: composition stays hidden until the site is engaged.
            self.intelLayout.addWidget(
                QLabel("<i>Not yet engaged — composition unknown.</i>"), 0, 0
            )
            i = 1
        else:
            for g in self.ground_object.groups:
                for unit in g.units:
                    self.intelLayout.addWidget(
                        QLabel(f"<b>Unit {str(unit.display_name)}</b>"),
                        i,
                        0,
                    )

                    if not unit.alive and unit.repairable and self.cp.captured.is_blue:
                        price = unit.unit_type.price if unit.unit_type else 0
                        repair = QPushButton(f"Repair [{price}M]")
                        repair.setProperty("style", "btn-success")
                        repair.clicked.connect(
                            lambda u=unit, p=price: self.repair_unit(u, p)
                        )
                        self.intelLayout.addWidget(repair, i, 1)
                    elif unit.alive and unit.health < 1:
                        # §124 carry-over ship damage.
                        self.intelLayout.addWidget(
                            QLabel(f"Health {round(unit.health * 100)}%"), i, 1
                        )
                    i += 1

        stretch = QVBoxLayout()
        stretch.addStretch()
        self.intelLayout.addLayout(stretch, i, 0)

        # Cruise missile magazine, friendly launching ships only -- enemy
        # residual stock is not intel a click should hand out.
        self.cruise_missile_rows = self.friendly_cruise_missile_magazines()
        self.cruiseMissilesBox = QGroupBox("Cruise missiles :")
        cruiseMissilesLayout = QGridLayout()
        for row, (group_name, remaining) in enumerate(self.cruise_missile_rows):
            cruiseMissilesLayout.addWidget(QLabel(f"<b>{group_name}</b>"), row, 0)
            cruiseMissilesLayout.addWidget(
                QLabel(f"{remaining} missile(s) remaining (no rearm)"), row, 1
            )
        self.cruiseMissilesBox.setLayout(cruiseMissilesLayout)

        self.missileTargetBox = QGroupBox("Missile target :")
        if self.show_missile_target_control:
            self.missileTargetBox.setLayout(self.missile_target_layout())

        self.buildingBox = QGroupBox("Buildings :")
        self.buildingsLayout = QGridLayout()

        j = 0
        total_income = 0
        received_income = 0
        engaged = self.ground_object.known_for(self.viewer)
        if not engaged:
            # Recon intel-fog: hide the building composition until the site is engaged.
            self.buildingsLayout.addWidget(
                QLabel("<i>Not yet engaged — composition unknown.</i>"), 0, 0
            )
        for static in self.ground_object.statics:
            if engaged and static not in FORTIFICATION_BUILDINGS:
                self.buildingsLayout.addWidget(
                    QBuildingInfo(static, self.ground_object, self.viewer),
                    j / 3,
                    j % 3,
                )
                j = j + 1

            if self.ground_object.category in REWARDS.keys():
                total_income += REWARDS[self.ground_object.category]
                if static.alive:
                    received_income += REWARDS[self.ground_object.category]
            else:
                logging.warning(self.ground_object.category + " not in REWARDS")

        self.financesBox = QGroupBox("Finances: ")
        self.financesBoxLayout = QGridLayout()
        self.financesBoxLayout.addWidget(
            QLabel("Available: " + str(total_income) + "M"), 2, 1
        )
        self.financesBoxLayout.addWidget(
            QLabel("Receiving: " + str(received_income) + "M"), 2, 2
        )

        # Orientation Box
        self.orientationBox = QGroupBox("Orientation :")
        self.orientationBoxLayout = QHBoxLayout()

        self.heading_image = HeadingIndicator(self.ground_object.heading, self)
        self.orientationBoxLayout.addWidget(self.heading_image)
        self.headingLabel = QLabel("Heading:")
        self.orientationBoxLayout.addWidget(self.headingLabel)
        self.headingSelector = QSpinBox()
        self.headingSelector.setRange(0, 359)
        self.headingSelector.setWrapping(True)
        self.headingSelector.setSingleStep(5)
        self.headingSelector.setValue(self.ground_object.heading.degrees)
        self.headingSelector.valueChanged.connect(
            lambda degrees: self.rotate_tgo(Heading(degrees))
        )
        self.orientationBoxLayout.addWidget(self.headingSelector)
        can_adjust_heading = self.cp.is_friendly(
            to_player=Player.BLUE if self.game_model.is_ownfor else Player.RED
        )
        if can_adjust_heading:
            self.head_to_conflict_button = QPushButton("Head to conflict")
            heading = (
                self.game.theater.heading_to_conflict_from(self.ground_object.position)
                or self.ground_object.heading
            )
            self.head_to_conflict_button.clicked.connect(
                lambda: self.headingSelector.setValue(heading.degrees)
            )
            self.orientationBoxLayout.addWidget(self.head_to_conflict_button)
        else:
            self.headingSelector.setEnabled(False)

        # Hidden Box
        self.hiddenBox = QGroupBox()
        self.hiddenBoxLayout = QHBoxLayout()
        self.hiddenBoxLayout.addWidget(SamIndicator(self))
        self.hiddenBoxLayout.addWidget(QLabel("Hidden on MFD:"))
        self.hiddenCheckBox = QCheckBox()
        self.hiddenCheckBox.setChecked(self.ground_object.hide_on_mfd)
        self.hiddenCheckBox.stateChanged.connect(self.update_hidden_on_mfd)
        self.hiddenBoxLayout.addWidget(self.hiddenCheckBox)

        for row, (label, value) in enumerate(self.target_intel_rows()):
            self.targetIntelLayout.addWidget(QLabel(f"<b>{label}</b>"), row, 0)
            value_label = QLabel(value)
            value_label.setWordWrap(True)
            self.targetIntelLayout.addWidget(value_label, row, 1)

        # Set the layouts
        self.targetIntelBox.setLayout(self.targetIntelLayout)
        self.financesBox.setLayout(self.financesBoxLayout)
        self.buildingBox.setLayout(self.buildingsLayout)
        self.intelBox.setLayout(self.intelLayout)
        self.orientationBox.setLayout(self.orientationBoxLayout)
        self.hiddenBox.setLayout(self.hiddenBoxLayout)

        # §93 per-target planning priority. "Inherit" is a distinct choice from
        # "Normal": inside an IGNORED base only an explicit value keeps one target
        # plannable, which is the whole reason the override exists.
        self.priorityBox = QGroupBox("Auto-planner :")
        priority_layout = QHBoxLayout()
        family = family_of(self.ground_object)
        priority_layout.addWidget(
            QLabel(f"Priority ({family}):" if family else "Priority:")
        )
        self.priority_combo = QComboBox()
        self.priority_combo.addItem("Inherit from base", None)
        for priority in RegionPriority:
            self.priority_combo.addItem(priority.value.capitalize(), priority)
        current = self.ground_object.blue_region_priority
        self.priority_combo.setCurrentIndex(
            0 if current is None else 1 + list(RegionPriority).index(current)
        )
        self.priority_combo.currentIndexChanged.connect(self.on_priority_changed)
        priority_layout.addWidget(self.priority_combo)
        priority_layout.addStretch()
        self.priorityBox.setLayout(priority_layout)

    @property
    def show_missile_target_control(self) -> bool:
        return self.viewer.is_blue and missiletargets.can_pick(
            self.game, self.ground_object
        )

    def missile_target_layout(self) -> QVBoxLayout:
        layout = QVBoxLayout()
        site = self.ground_object
        assert isinstance(site, MissileSiteGroundObject)
        self.missile_target_combo = QComboBox()
        self.missile_target_combo.addItem("Random enemy base", None)
        current = site.missile_target
        for choice in missiletargets.choices(self.game, site):
            self.missile_target_combo.addItem(
                f"{choice.name} ({meters(choice.distance_m).nautical_miles:.0f} NM)",
                choice.pick,
            )
        index = next(
            (
                i
                for i in range(self.missile_target_combo.count())
                if self.missile_target_combo.itemData(i) == current
            ),
            -1,
        )
        if index < 0 and current is not None:
            # Saved but out of reach this turn: keep it listed so it is not lost.
            name = missiletargets.target_name(self.game, current) or "Saved target"
            self.missile_target_combo.addItem(f"{name} (out of range)", current)
            index = self.missile_target_combo.count() - 1
        self.missile_target_combo.setCurrentIndex(index)
        self.missile_target_combo.currentIndexChanged.connect(
            self.on_missile_target_changed
        )
        layout.addWidget(self.missile_target_combo)
        note = QLabel(
            "Kept until the target is destroyed or captured. Only targets on your"
            " map and in range are listed."
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        if not self.game.settings.generate_fire_tasks_for_missile_sites:
            layout.addWidget(
                QLabel(
                    "<i>Generate fire tasks for missile sites is off: no site fires.</i>"
                )
            )
        return layout

    def on_missile_target_changed(self, index: int) -> None:
        site = self.ground_object
        assert isinstance(site, MissileSiteGroundObject)
        site.missile_target = self.missile_target_combo.itemData(index)

    def friendly_cruise_missile_magazines(self) -> list[tuple[str, int]]:
        if not self.cp.is_friendly(to_player=self.viewer):
            return []
        return tgo_magazines(self.game, self.ground_object)

    @property
    def show_priority_control(self) -> bool:
        return (
            self.game.settings.region_priorities
            and not self.cp.is_friendly(to_player=Player.BLUE)
            and family_of(self.ground_object) is not None
        )

    def on_priority_changed(self, index: int) -> None:
        self.ground_object.blue_region_priority = self.priority_combo.itemData(index)

    def update_hidden_on_mfd(self, state: bool) -> None:
        self.ground_object.hide_on_mfd = bool(state)

    def do_refresh_layout(self):
        try:
            for i in reversed(range(self.mainLayout.count())):
                item = self.mainLayout.itemAt(i)
                if item is not None and item.widget() is not None:
                    item.widget().setParent(None)
            self.sell_all_button.setParent(None)
            self.buy_replace.setParent(None)
            self.actionLayout.setParent(None)

            self.doLayout()
            self.mainLayout.addWidget(self.targetIntelBox)
            if self.show_priority_control:
                self.mainLayout.addWidget(self.priorityBox)
            if isinstance(self.ground_object, BuildingGroundObject):
                self.mainLayout.addWidget(self.buildingBox)
            else:
                self.mainLayout.addWidget(self.intelBox)
                if self.cruise_missile_rows:
                    self.mainLayout.addWidget(self.cruiseMissilesBox)
                if self.show_missile_target_control:
                    self.mainLayout.addWidget(self.missileTargetBox)
                self.mainLayout.addWidget(self.orientationBox)
                if (movement := self.movement_box()) is not None:
                    self.mainLayout.addWidget(movement)

            self.actionLayout = QHBoxLayout()
            if self.total_value > 0:
                self.actionLayout.addWidget(self.sell_all_button)
            self.actionLayout.addWidget(self.buy_replace)

            if self.show_buy_sell_actions and self.ground_object.purchasable:
                self.mainLayout.addLayout(self.actionLayout)
        except Exception as e:
            logging.exception(e)
        self.update_total_value()

    def target_intel_rows(self) -> list[tuple[str, str]]:
        mission_types = []
        for mission_type in self.ground_object.mission_types(for_player=self.viewer):
            value = str(mission_type)
            if value not in mission_types:
                mission_types.append(value)

        engaged = self.ground_object.known_for(self.viewer)
        detection = self.ground_object.max_detection_range()
        threat = self.ground_object.max_threat_range()
        known_alive = self.ground_object.alive_unit_count()
        total_units = self.ground_object.unit_count
        destroyed_known = len(self.ground_object.dead_units())
        allegiance = (
            "Friendly"
            if self.ground_object.is_friendly(self.viewer)
            else "Neutral" if self.cp.captured.is_neutral else "Hostile"
        )
        behavior = []
        if self.ground_object.is_iads:
            behavior.append("IADS network member")
        if self.ground_object.hide_on_mfd:
            behavior.append("Hidden on MFD")
        if self.ground_object.should_head_to_conflict:
            behavior.append("Reorients toward conflict")

        type_label = str(self.ground_object)
        band = self.ground_object.air_defense_band
        if band:
            # Range band comes from the site's designated role, not its live units,
            # so we surface the threat tier even before the site is engaged.
            type_label = f"{type_label} ({band})"

        rows = [
            ("Type", type_label),
            ("Allegiance", allegiance),
            (
                "Mission types",
                (
                    ", ".join(mission_types)
                    if mission_types
                    else "No mission types for current side"
                ),
            ),
            (
                "Known live units",
                f"{known_alive}/{total_units}" if engaged else "Unknown (not engaged)",
            ),
            (
                "Known destroyed units",
                str(destroyed_known) if engaged else "Unknown (not engaged)",
            ),
            (
                "Detection range",
                (
                    "Unknown (not engaged)"
                    if not engaged
                    else (
                        f"{Distance.from_meters(detection.meters).nautical_miles:.0f} NM"
                        if detection.meters > 0
                        else "None observed"
                    )
                ),
            ),
            (
                "Threat range",
                (
                    "Unknown (not engaged)"
                    if not engaged
                    else (
                        f"{Distance.from_meters(threat.meters).nautical_miles:.0f} NM"
                        if threat.meters > 0
                        else "No known threat"
                    )
                ),
            ),
            (
                "Special status",
                ", ".join(behavior) if behavior else "No special handling",
            ),
            ("Capturable", "Yes" if self.ground_object.capturable else "No"),
            ("Purchasable", "Yes" if self.ground_object.purchasable else "No"),
        ]
        if self.game is not None:
            why = why_it_matters(self.ground_object, self.game, self.viewer)
            if why is not None:
                rows.append(("Why it matters", why))
            request = hq_request_line(self.game, self.ground_object)
            if request is not None and self.viewer is Player.BLUE:
                rows.append(("HQ request", request))
        return rows

    def update_total_value(self):
        if not self.ground_object.purchasable:
            return
        self.total_value = self.ground_object.value
        if self.sell_all_button is not None:
            self.sell_all_button.setText("Disband (+$" + str(self.total_value) + "M)")

    def repair_unit(self, unit, price):
        if self.game.blue.budget > price:
            self.game.blue.budget -= price
            unit.alive = True
            GameUpdateSignal.get_instance().updateGame(self.game)

            # Remove destroyed units in the vicinity. Iterate a COPY: removing from
            # the list being iterated skips the element after each removal, so nearby
            # wrecks were left behind.
            destroyed_units = self.game.get_destroyed_units()
            for d in list(destroyed_units):
                p = Point(d["x"], d["z"], self.game.theater.terrain)
                if p.distance_to_point(unit.position) < 15:
                    destroyed_units.remove(d)
                    logging.info("Removed destroyed units " + str(d))
            logging.info(f"Repaired unit: {unit.unit_name}")

        self.update_game()

    def rotate_tgo(self, heading: Heading) -> None:
        self.ground_object.rotate(heading)
        self.heading_image.set_heading(heading)

    def movement_box(self) -> QGroupBox | None:
        """§131: send this armor group somewhere, or follow it on the road."""
        tgo = self.ground_object
        owner = tgo.control_point.captured
        movable = isinstance(tgo, (VehicleGroupGroundObject, SamGroundObject))
        if not movable or not owner.is_blue:
            return None
        reports = [
            r
            for r in movement_reports(self.game, tgo.id, owner)
            if r.status in ("moving", "paused")
        ]
        if not ground_movement_enabled(self.game.settings) and not reports:
            return None
        box = QGroupBox("Ground movement")
        column = QVBoxLayout()
        for report in reports:
            text = (
                f"To {destination_label(self.game, report.destination)}: "
                f"{report.remaining_distance_m / METERS_PER_MILE:.0f} mi to go"
            )
            if report.remaining_turns is not None:
                text += f", about {report.remaining_turns} turn(s)"
            if report.pause_reason:
                text += f". Waiting: {report.pause_reason}"
            label = QLabel(text)
            label.setWordWrap(True)
            column.addWidget(label)
            stop = QPushButton("Stop here")
            stop.setToolTip("The column halts where it is and stays as its own group")
            stop.clicked.connect(lambda _=False, r=report: self.stop_movement(r))
            column.addWidget(stop)
        if active_transit(self.game, tgo.id) is None and tgo.alive_unit_count():
            move = QPushButton("Move...")
            move.clicked.connect(self.open_movement)
            column.addWidget(move)
        box.setLayout(column)
        return box

    def open_movement(self) -> None:
        from qt_ui.windows.groundobject.movementdialog import ArmorMovementDialog

        dialog = ArmorMovementDialog(
            self.game,
            self.ground_object.id,
            self.ground_object.control_point.captured,
            self,
        )
        if dialog.exec():
            GameUpdateSignal.get_instance().updateGame(self.game)
            self.do_refresh_layout()

    def stop_movement(self, report: object) -> None:
        events = GameUpdateEvents()
        stop_armor(
            self.game,
            getattr(report, "order_id"),
            self.ground_object.control_point.captured,
            events,
        )
        EventStream.put_nowait(events)
        GameUpdateSignal.get_instance().updateGame(self.game)
        self.do_refresh_layout()

    def sell_all(self):
        self.update_total_value()
        coalition = self.ground_object.coalition
        coalition.budget += self.total_value
        self.ground_object.groups = []
        if isinstance(self.ground_object, MissileSiteGroundObject):
            # A rebuilt battery starts with no pick (dcs-escalation #600).
            self.ground_object.missile_target = None
        self.update_game()

    def buy_group(self) -> None:
        self.subwindow = QGroundObjectBuyMenu(
            self, self.ground_object, self.game, self.total_value
        )
        if self.subwindow.exec_():
            self.update_game()

    def update_game(self) -> None:
        events = GameUpdateEvents()
        events.update_tgo(self.ground_object)
        self.game.theater.iads_network.update_tgo(self.ground_object, events)
        if any(
            package.target == self.ground_object
            for package in self.game.ato_for(player=Player.RED).packages
        ):
            # Replan if the tgo was a target of the redfor
            coalition = self.ground_object.coalition
            self.game.initialize_turn(
                events,
                for_red=coalition.player.is_blue,
                for_blue=coalition.player.opponent.is_blue,
            )
        EventStream.put_nowait(events)
        GameUpdateSignal.get_instance().updateGame(self.game)
        # Refresh the dialog
        self.do_refresh_layout()
