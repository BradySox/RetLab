from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QAbstractScrollArea,
    QComboBox,
    QFrame,
    QGroupBox,
    QLabel,
    QHBoxLayout,
    QInputDialog,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QSpinBox,
    QSlider,
    QCheckBox,
    QScrollArea,
)

from game import Game
from game.ato.flight import Flight
from game.ato.flightmember import FlightMember
from game.ato.loadouts import Loadout
from game.retlab import saved_loadouts
from game.missiongenerator.aircraft.modex import (
    MIN_BOARD_NUMBER,
    is_modex_flight,
    max_board_number_lead,
    take_board_number,
)
from game.retlab.fuel_brief import fuel_brief_for, fuel_brief_text
from game.utils import KG_TO_LBS
from qt_ui.blocksignals import block_signals
from qt_ui.widgets.QLabeledWidget import QLabeledWidget
from qt_ui.widgets.combos.QSquadronLiverySelector import SquadronLiverySelector
from qt_ui.widgets.dropdownwidth import bound_dropdown_width
from .QLoadoutEditor import QLoadoutEditor
from .ownlasercodeinfo import OwnLaserCodeInfo
from .propertyeditor import PropertyEditor
from .weaponlasercodeselector import WeaponLaserCodeSelector


def report_saved_fit_changes(parent: QWidget, flight: Flight, name: str) -> None:
    """Say what had to change in a saved loadout (§128) to fit this campaign."""
    if not saved_loadouts.is_saved_name(name):
        return
    fit = saved_loadouts.load(flight.unit_type, name[len(saved_loadouts.PREFIX) :])
    if fit is None or not fit.notes:
        return
    QMessageBox.information(parent, "Saved loadout changed", "\n".join(fit.notes))


class DcsLoadoutSelector(QComboBox):
    def __init__(self, flight: Flight, member: FlightMember) -> None:
        super().__init__()
        self.flight = flight
        self.fill()
        self.setDisabled(member.loadout.is_custom)
        if member.loadout.is_custom:
            self.setCurrentText(Loadout.default_for(flight).name)
        else:
            self.setCurrentText(member.loadout.name)

    def fill(self) -> None:
        """The shipped presets, then the player's saved fits (§128) below them."""
        with block_signals(self):
            self.clear()
            for loadout in Loadout.iter_for(self.flight):
                self.addItem(loadout.name, loadout)
            self.model().sort(0)
            for loadout in saved_loadouts.all_for(self.flight.unit_type):
                self.addItem(loadout.name, loadout)


class FlightMemberSelector(QSpinBox):
    def __init__(self, flight: Flight, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.flight = flight
        self.setMinimum(1)
        self.setMaximum(flight.count)

    @property
    def selected_member(self) -> FlightMember:
        return self.flight.roster.members[self.value() - 1]


class BoardNumberSelector(QVBoxLayout):
    """Pins the flight's board number: the lead's, with the wingmen following.

    Taking a number another flight of the coalition has pinned moves that
    flight to the next free run, so no two packages wear the same modex.
    """

    def __init__(self, flight: Flight) -> None:
        super().__init__()
        self.flight = flight
        self._moves: list[tuple[Flight, int, int | None]] = []

        row = QHBoxLayout()
        self.enabled = QCheckBox("Set board number")
        self.enabled.setToolTip(
            "Pin the lead's board number (modex). The rest of the flight follows "
            "in order: 105, 106, 107, 108. Unticked, the mission generator "
            "numbers the flight."
        )
        row.addWidget(self.enabled)
        self.number = QSpinBox()
        self.number.setRange(MIN_BOARD_NUMBER, max_board_number_lead(flight.count))
        row.addWidget(self.number)
        row.addStretch(1)
        self.addLayout(row)

        self.summary = QLabel()
        _wrap_without_widening(self.summary)
        self.addWidget(self.summary)

        pinned = getattr(flight, "board_number", None)
        with block_signals(self.enabled), block_signals(self.number):
            self.enabled.setChecked(pinned is not None)
            self.number.setValue(pinned if pinned is not None else 100)
        self.number.setEnabled(pinned is not None)
        self.enabled.toggled.connect(self.apply)
        self.number.valueChanged.connect(self.apply)
        self.refresh()

    def _other_flights(self) -> list[Flight]:
        return [
            flight
            for package in self.flight.squadron.coalition.ato.packages
            for flight in package.flights
            if flight is not self.flight
        ]

    def _fit_range(self) -> None:
        with block_signals(self.number):
            self.number.setMaximum(max_board_number_lead(self.flight.count))

    def apply(self) -> None:
        self._fit_range()
        self.number.setEnabled(self.enabled.isChecked())
        self._moves = []
        if not self.enabled.isChecked():
            self.flight.board_number = None
        else:
            self._moves = take_board_number(
                self.flight, self.number.value(), self._other_flights()
            )
        self.refresh()

    def refresh(self) -> None:
        self._fit_range()
        if not self.enabled.isChecked():
            self.summary.setText("Numbered automatically at mission generation.")
            return
        lead = self.number.value()
        numbers = ", ".join(
            f"{lead + offset:03}" for offset in range(self.flight.count)
        )
        lines = [f"Flight: {numbers}."]
        for other, old, new in self._moves:
            where = "automatic" if new is None else f"{new:03}"
            lines.append(
                f"{other} ({other.package.package_description} package, "
                f"{other.package.target.name}) moved from {old:03} to {where}."
            )
        if self.flight.unit_type.dcs_unit_type.id.startswith("F-14"):
            lines.append(
                "The Tomcat's painted number is its livery: a jet shows this "
                "number only where the squadron has a livery painted with it."
            )
        self.summary.setText("\n".join(lines))


class DcsFuelSelector(QHBoxLayout):
    def __init__(self, flight: Flight) -> None:
        super().__init__()
        self.flight = flight
        self.unit_changing = False

        self.label = QLabel("Internal Fuel Quantity: ")
        self.addWidget(self.label)

        # The slider is whole kg; the true full load can carry a fraction (the
        # F-4E holds 5,510.5 kg), so the top of the slider stands for it.
        self.full_fuel_kg = float(flight.unit_type.dcs_unit_type.fuel_max)
        self.max_fuel = int(self.full_fuel_kg)
        self.fuel = QSlider(Qt.Orientation.Horizontal)
        self.fuel.setRange(0, self.max_fuel)
        self.fuel.setValue(min(round(self.flight.fuel), self.max_fuel))
        self.fuel.valueChanged.connect(self.on_fuel_change)
        self.addWidget(self.fuel, 1)

        self.fuel_spinner = QSpinBox()
        self.fuel_spinner.setRange(0, self.max_fuel)
        self.fuel_spinner.setValue(self.fuel.value())
        self.fuel_spinner.valueChanged.connect(self.update_fuel_slider)
        self.addWidget(self.fuel_spinner)

        self.unit = QComboBox()
        self.unit.insertItems(0, ["kg", "lbs"])
        self.unit.currentIndexChanged.connect(self.on_unit_change)
        self.unit.setCurrentIndex(1)
        self.addWidget(self.unit)

    def on_fuel_change(self, value: int) -> None:
        self.flight.fuel = self.full_fuel_kg if value >= self.max_fuel else value
        if self.unit.currentIndex() == 0:
            self.fuel_spinner.setValue(value)
        elif self.unit.currentIndex() == 1 and not self.unit_changing:
            self.fuel_spinner.setValue(self.kg2lbs(self.flight.fuel))

    def update_fuel_slider(self, value: int) -> None:
        if self.unit_changing:
            return
        if self.unit.currentIndex() == 0:
            self.fuel.setValue(value)
        elif self.unit.currentIndex() == 1:
            self.unit_changing = True
            self.fuel.setValue(self.lbs2kg(value))
            self.unit_changing = False

    def on_unit_change(self, index: int) -> None:
        self.unit_changing = True
        if index == 0:
            self.fuel_spinner.setMaximum(self.max_fuel)
            self.fuel_spinner.setValue(round(self.model_fuel_kg()))
        elif index == 1:
            self.fuel_spinner.setMaximum(self.kg2lbs(self.full_fuel_kg))
            self.fuel_spinner.setValue(self.kg2lbs(self.model_fuel_kg()))
        self.unit_changing = False

    def model_fuel_kg(self) -> float:
        """The flight's fuel, which is what every other readout converts from.

        Deliberately *not* ``self.fuel.value()``: the slider is integer kg, so
        reading the display off it rounds a second time from a different source and
        the spinner ends up disagreeing with the §46 fuel-plan line beside it (a
        flight sitting on 5510.4 kg showed "12147 lbs" next to "12,149 internal").
        Both now convert the same float with the same constant.
        """
        fuel = getattr(self.flight, "fuel", None)
        if fuel is None:
            return self.full_fuel_kg
        return min(float(fuel), self.full_fuel_kg)

    def kg2lbs(self, value: float) -> int:
        return round(value * KG_TO_LBS)

    def lbs2kg(self, value: float) -> int:
        return round(value / KG_TO_LBS)


def _wrap_without_widening(label: QLabel) -> None:
    """Let ``label`` wrap into its column instead of demanding one long line.

    A wrapping ``QLabel`` still hints at its full unwrapped width. Ignoring the
    hint horizontally is only half of it: the layout must also be told to ask the
    label how tall it is *at the width it got*, or the wrapped lines below the
    first are clipped.
    """
    label.setWordWrap(True)
    policy = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Minimum)
    policy.setHeightForWidth(True)
    label.setSizePolicy(policy)


class QFlightPayloadTab(QFrame):
    #: Width, in characters, the tab's long-named dropdowns ask for. See
    #: :func:`bound_dropdown_width`: loadout names, liveries and laser-code
    #: descriptions all run long enough to widen the dialog on their own.
    DROPDOWN_HINT_CHARS = 34

    #: Ceiling on the aircraft-property list before it scrolls. The properties
    #: share a column with nothing else now, so this is only a backstop against a
    #: future airframe with a very long property list making the column the tall
    #: one again -- the busiest today (the F-4E, 23 properties) fits inside it.
    PROPERTY_LIST_MAX_HEIGHT = 560

    def __init__(self, flight: Flight, game: Game):
        super(QFlightPayloadTab, self).__init__()
        self.flight = flight
        self.payload_editor = QLoadoutEditor(
            flight, self.flight.roster.members[0], game
        )
        self.payload_editor.toggled.connect(self.on_custom_toggled)

        # Two columns, not one tall stack. Stacked, this tab asked for more height
        # than a 1440p panel at 150% scaling has (the screen-fit clamp then had to
        # squeeze it until the pylon rows clipped) while leaving ~600 px of the
        # dialog's width empty. The aircraft knobs and the loadout are independent,
        # so they sit side by side: the tab is now as tall as the taller column
        # instead of as tall as both.
        layout = QHBoxLayout()
        left_column = QVBoxLayout()
        right_column = QVBoxLayout()
        layout.addLayout(left_column, 1)
        layout.addLayout(right_column, 1)

        members_box = QGroupBox("Flight members")
        members_layout = QVBoxLayout(members_box)

        self.member_selector = FlightMemberSelector(self.flight, self)
        self.member_selector.valueChanged.connect(self.rebind_to_selected_member)
        members_layout.addLayout(QLabeledWidget("Flight member:", self.member_selector))
        self.same_loadout_for_all_checkbox = QCheckBox(
            "Use same loadout for all flight members"
        )
        self.same_loadout_for_all_checkbox.setChecked(
            self.flight.use_same_loadout_for_all_members
        )
        self.same_loadout_for_all_checkbox.toggled.connect(self.on_same_loadout_toggled)
        members_layout.addWidget(self.same_loadout_for_all_checkbox)
        self.ai_loadout_warning = QLabel(
            "<strong>Warning: AI flights should use the same loadout for all "
            "members.</strong>"
        )
        _wrap_without_widening(self.ai_loadout_warning)
        self.ai_loadout_warning.setVisible(
            not self.flight.use_same_loadout_for_all_members
        )
        members_layout.addWidget(self.ai_loadout_warning)

        hbox = QHBoxLayout()
        self.same_livery_for_all_checkbox = QCheckBox(
            "Use same livery for all flight members"
        )
        self.same_livery_for_all_checkbox.setChecked(
            self.flight.use_same_livery_for_all_members
        )
        self.same_livery_for_all_checkbox.toggled.connect(self.on_same_livery_toggled)
        hbox.addWidget(self.same_livery_for_all_checkbox)
        self.livery_selector = SquadronLiverySelector(
            self.flight.squadron, update_squadron=False
        )
        self.sync_livery_selector()
        self.livery_selector.currentIndexChanged.connect(self.on_livery_change)
        bound_dropdown_width(self.livery_selector, self.DROPDOWN_HINT_CHARS)
        hbox.addWidget(self.livery_selector, stretch=1)
        members_layout.addLayout(hbox)

        # Navy only: the Hornets and Tomcats that wear sequenced modexes (§62).
        self.board_number_selector: BoardNumberSelector | None = None
        if is_modex_flight(self.flight):
            self.board_number_selector = BoardNumberSelector(self.flight)
            members_layout.addLayout(self.board_number_selector)

        left_column.addWidget(members_box)

        aircraft_box = QGroupBox("Aircraft settings")
        aircraft_layout = QVBoxLayout(aircraft_box)

        scroll_content = QWidget()
        scrolling_layout = QVBoxLayout()
        scroll_content.setLayout(scrolling_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(scroll_content)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        # Size the settings area to its content -- so an AI flight (all F-4-style
        # properties are player-only, so the editor is empty) stays compact instead
        # of leaving a big gap -- but cap it so a very long property list scrolls
        # rather than making this the column that sets the tab's height.
        scroll.setSizeAdjustPolicy(
            QAbstractScrollArea.SizeAdjustPolicy.AdjustToContents
        )
        scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        scroll.setMaximumHeight(self.PROPERTY_LIST_MAX_HEIGHT)
        self.aircraft_scroll = scroll
        aircraft_layout.addWidget(scroll)

        # Both laser rows live in one container so they can be hidden together when
        # the loadout has no use for a code -- the same judgment the kneeboard
        # already makes via Loadout.uses_laser_code(). An F-4E on Snakeyes and
        # Rockeyes was being shown an "Assigned TGP laser code" for a pod it does
        # not carry, costing two rows of a cramped list to say nothing.
        self.laser_code_box = QWidget()
        laser_code_layout = QVBoxLayout(self.laser_code_box)
        laser_code_layout.setContentsMargins(0, 0, 0, 0)

        self.own_laser_code_info = OwnLaserCodeInfo(
            game, self.member_selector.selected_member
        )
        laser_code_layout.addLayout(self.own_laser_code_info)

        self.weapon_laser_code_selector = WeaponLaserCodeSelector(
            game, self.member_selector.selected_member, self
        )
        self.own_laser_code_info.assigned_laser_code_changed.connect(
            self.weapon_laser_code_selector.rebuild
        )
        bound_dropdown_width(self.weapon_laser_code_selector, self.DROPDOWN_HINT_CHARS)
        laser_code_layout.addLayout(
            QLabeledWidget(
                "Preset laser code for weapons:",
                self.weapon_laser_code_selector,
                tooltip=(
                    "Equipped weapons will be pre-configured to the selected laser "
                    "code at mission start."
                ),
            )
        )
        scrolling_layout.addWidget(self.laser_code_box)

        self.property_editor = PropertyEditor(
            self.flight, self.member_selector.selected_member, game
        )
        scrolling_layout.addLayout(self.property_editor)
        # Keep the property list packed at the top of the scroll viewport instead
        # of spreading rows out when the viewport is taller than the content.
        scrolling_layout.addStretch(1)

        self.fuel_selector = DcsFuelSelector(flight)
        aircraft_layout.addLayout(self.fuel_selector)

        # RetLab (§46): the live fuel-plan readout -- the planner's own sortie
        # numbers (burn vs carried, tanker passes, RTB margin) recomputed as the
        # fuel slider, loadout, or pylons change, so the payload screen shows why
        # the jet carries its bags and whether the sortie gets home.
        self.fuel_brief_label = QLabel()
        _wrap_without_widening(self.fuel_brief_label)
        aircraft_layout.addWidget(self.fuel_brief_label)

        # RetLab (§43): remember the fuel + aircraft properties above as this
        # airframe's default so every new flight of the type starts pre-configured.
        # (Laser code has a global setting.)
        aircraft_layout.addLayout(self._build_flight_defaults_row())

        # No stretch on the box itself: it sizes to its (content-bounded, capped)
        # height. The trailing stretch keeps the column packed at the top so the
        # boxes do not spread out when the loadout column is the taller one.
        left_column.addWidget(aircraft_box)
        left_column.addStretch(1)

        loadout_row = QHBoxLayout()
        loadout_row.addWidget(QLabel("Loadout:"))
        self.loadout_selector = DcsLoadoutSelector(
            flight, self.member_selector.selected_member
        )
        self.loadout_selector.currentIndexChanged.connect(self.on_new_loadout)
        bound_dropdown_width(self.loadout_selector, self.DROPDOWN_HINT_CHARS)
        loadout_row.addWidget(self.loadout_selector, stretch=1)
        # A custom loadout is named "Custom" and is not one of the selectable
        # presets, so the (disabled) box keeps showing a preset name -- reading as
        # though the stock fit were loaded while the pylons beside it say otherwise.
        # The selection is load-bearing (unticking "Use custom loadout" adopts it),
        # so flag the state rather than change what is selected.
        self.custom_loadout_note = QLabel("(customized)")
        self.custom_loadout_note.setToolTip(
            "The stations below are a custom loadout. The preset named here is what "
            'unticking "Use custom loadout" would load.'
        )
        loadout_row.addWidget(self.custom_loadout_note)
        self.custom_loadout_note.setVisible(
            self.member_selector.selected_member.loadout.is_custom
        )
        right_column.addLayout(loadout_row)
        right_column.addLayout(self._build_saved_loadouts_row())
        self.squadron_fit_label = QLabel()
        _wrap_without_widening(self.squadron_fit_label)
        right_column.addWidget(self.squadron_fit_label)
        right_column.addWidget(self.payload_editor, stretch=1)

        docsText = QLabel(
            '<a href="https://github.com/BradySox/RetLab/wiki/Custom-Loadouts"><span style="color:#FFFFFF;">How saved loadouts work</span></a>'
        )
        docsText.setAlignment(Qt.AlignmentFlag.AlignCenter)
        docsText.setOpenExternalLinks(True)
        right_column.addWidget(docsText)

        self.setLayout(layout)

        # §46 fuel-plan refresh triggers: the fuel slider, a loadout swap (wired
        # in on_new_loadout/on_custom_toggled), and every pylon edit.
        self.fuel_selector.fuel.valueChanged.connect(self.refresh_fuel_brief)
        for pylon_editor in self.payload_editor.iter_pylon_editors():
            pylon_editor.pylon_changed.connect(self.refresh_loadout_readouts)
        self.refresh_loadout_readouts()

    def refresh_loadout_readouts(self) -> None:
        """Refresh everything derived from the selected member's loadout."""
        self.refresh_fuel_brief()
        self.refresh_laser_code_visibility()
        self.refresh_saved_loadout_buttons()

    def refresh_laser_code_visibility(self) -> None:
        """Hide the laser-code rows when this loadout has no use for a code.

        Reuses the predicate the kneeboard gates its Laser Code page on, so the
        editor and the printed brief agree on when a code is meaningful: a
        laser-guided weapon to drop, or a pod to designate with.
        """
        member = self.member_selector.selected_member
        self.laser_code_box.setVisible(member.loadout.uses_laser_code())

    def sync_loadout_selector(self) -> None:
        """Point the selector at a real preset and flag a custom loadout as custom.

        Signals are blocked because selecting an item fires ``on_new_loadout``,
        which would overwrite the member's custom loadout with the preset.
        """
        member = self.member_selector.selected_member
        is_custom = member.loadout.is_custom
        with block_signals(self.loadout_selector):
            if is_custom:
                # The custom loadout itself is not in the list; show what unticking
                # "Use custom loadout" would adopt, which is what that path reads.
                self.loadout_selector.setCurrentText(
                    Loadout.default_for(self.flight).name
                )
            else:
                self.loadout_selector.setCurrentText(member.loadout.name)
        self.custom_loadout_note.setVisible(is_custom)

    def sync_livery_selector(self) -> None:
        """Show the selected member's livery, not the squadron default.

        Signals are blocked so showing a choice never writes one back.
        """
        member = self.member_selector.selected_member
        with block_signals(self.livery_selector):
            self.livery_selector.select_livery(member.livery, member.use_livery_set)

    def refresh_fuel_brief(self) -> None:
        brief = fuel_brief_for(
            self.flight, self.member_selector.selected_member.loadout
        )
        self.fuel_brief_label.setText(fuel_brief_text(brief))
        if brief is not None and brief.is_short:
            self.fuel_brief_label.setStyleSheet("color: #E8A33D;")
        else:
            self.fuel_brief_label.setStyleSheet("")

    def showEvent(self, event: QShowEvent) -> None:
        # Waypoint edits happen on other tabs; recompute whenever this tab shows.
        super().showEvent(event)
        self.refresh_loadout_readouts()

    def resize_for_flight(self) -> None:
        self.member_selector.setMaximum(self.flight.count - 1)
        if self.board_number_selector is not None:
            # A longer run can overlap another pin; re-taking it moves that one.
            self.board_number_selector.apply()

    def reload_from_flight(self) -> None:
        self.sync_loadout_selector()
        self.refresh_loadout_readouts()

    def rebind_to_selected_member(self) -> None:
        member = self.member_selector.selected_member
        self.property_editor.set_flight_member(member)
        self.sync_loadout_selector()
        self.loadout_selector.setDisabled(member.loadout.is_custom)
        self.sync_livery_selector()
        self.payload_editor.set_flight_member(member)
        self.weapon_laser_code_selector.set_flight_member(member)
        self.own_laser_code_info.set_flight_member(member)
        self.refresh_loadout_readouts()
        if self.member_selector.value() != 1:
            self.loadout_selector.setDisabled(
                self.flight.use_same_loadout_for_all_members
            )
            self.payload_editor.setDisabled(
                self.flight.use_same_loadout_for_all_members
            )
            self.livery_selector.setDisabled(
                self.flight.use_same_livery_for_all_members
            )
        else:
            self.loadout_selector.setEnabled(True)
            self.payload_editor.setEnabled(True)
            self.livery_selector.setEnabled(True)

    def loadout_at(self, index: int) -> Loadout:
        loadout = self.loadout_selector.itemData(index)
        if loadout is None:
            return Loadout.empty_loadout()
        return loadout

    def current_loadout(self) -> Loadout:
        loadout = self.loadout_selector.currentData()
        if loadout is None:
            return Loadout.empty_loadout()
        return loadout

    def on_new_loadout(self, index: int) -> None:
        loadout = self.loadout_at(index)
        self.member_selector.selected_member.loadout = loadout
        if self.flight.use_same_loadout_for_all_members:
            self.flight.roster.use_same_loadout_for_all_members()
        self.payload_editor.reset_pylons()
        self.refresh_loadout_readouts()
        report_saved_fit_changes(self, self.flight, loadout.name)

    def on_custom_toggled(self, use_custom: bool) -> None:
        self.loadout_selector.setDisabled(use_custom)
        member = self.member_selector.selected_member
        member.use_custom_loadout = use_custom
        if use_custom:
            member.loadout = member.loadout.derive_custom("Custom")
        else:
            member.loadout = self.current_loadout()
            self.payload_editor.reset_pylons()
        if self.flight.use_same_loadout_for_all_members:
            self.flight.roster.use_same_loadout_for_all_members()
        self.sync_loadout_selector()
        self.refresh_loadout_readouts()

    def on_same_loadout_toggled(self, checked: bool) -> None:
        self.flight.use_same_loadout_for_all_members = checked
        self.ai_loadout_warning.setVisible(not checked)
        if self.member_selector.value():
            self.loadout_selector.setDisabled(checked)
            self.payload_editor.setDisabled(checked)
        if checked:
            self.flight.roster.use_same_loadout_for_all_members()
            if self.member_selector.value():
                self.rebind_to_selected_member()
        else:
            self.flight.roster.use_distinct_loadouts_for_each_member()

    def on_same_livery_toggled(self, checked: bool) -> None:
        self.flight.use_same_livery_for_all_members = checked
        if self.member_selector.value():
            self.livery_selector.setDisabled(checked)
        if checked:
            self.flight.roster.use_same_livery_for_all_members()
            if self.member_selector.value():
                self.rebind_to_selected_member()

    def on_livery_change(self) -> None:
        livery = self.livery_selector.currentData()
        use_livery_set = self.livery_selector.using_livery_set
        if self.flight.use_same_livery_for_all_members:
            for m in self.flight.roster.members:
                m.livery = livery
                m.use_livery_set = use_livery_set
        else:
            self.member_selector.selected_member.livery = livery
            self.member_selector.selected_member.use_livery_set = use_livery_set

    # RetLab (§43): per-aircraft "save flight defaults" -- persist the fuel +
    # property-editor knobs so a new flight of this type starts pre-configured.
    def _build_flight_defaults_row(self) -> QHBoxLayout:
        from game.retlab import flight_defaults

        row = QHBoxLayout()
        row.addWidget(
            QLabel(f"Defaults for {self.flight.unit_type.display_name}:"),
        )
        row.addStretch(1)

        self.save_defaults_btn = QPushButton("Save as default")
        self.save_defaults_btn.setToolTip(
            "Remember the current internal fuel, aircraft settings (condition, "
            "wear & tear, spawn type, etc.) and a tanker's orbit speed as the "
            "default for every new "
            f"{self.flight.unit_type.display_name} flight."
        )
        self.save_defaults_btn.clicked.connect(self._on_save_flight_defaults)
        row.addWidget(self.save_defaults_btn)

        self.clear_defaults_btn = QPushButton("Clear default")
        self.clear_defaults_btn.setToolTip(
            f"Forget the saved default for {self.flight.unit_type.display_name}."
        )
        self.clear_defaults_btn.clicked.connect(self._on_clear_flight_defaults)
        self.clear_defaults_btn.setEnabled(
            flight_defaults.has_defaults_for(self.flight.unit_type.dcs_unit_type.id)
        )
        row.addWidget(self.clear_defaults_btn)
        return row

    def _on_save_flight_defaults(self) -> None:
        from game.retlab import flight_defaults

        name = self.flight.unit_type.display_name
        flight_defaults.save_defaults_for(
            self.flight.unit_type.dcs_unit_type.id,
            self.flight.fuel,
            self.member_selector.selected_member.properties,
            self.flight.orbit_speed_kias,
        )
        self.clear_defaults_btn.setEnabled(True)
        QMessageBox.information(
            self,
            "Flight defaults saved",
            f"Saved the current fuel and aircraft settings as the default for "
            f"{name}.\nNew {name} flights will start pre-configured with these "
            f"values (loadout and laser code are set separately).",
        )

    def _on_clear_flight_defaults(self) -> None:
        from game.retlab import flight_defaults

        name = self.flight.unit_type.display_name
        flight_defaults.clear_defaults_for(self.flight.unit_type.dcs_unit_type.id)
        self.clear_defaults_btn.setEnabled(False)
        QMessageBox.information(
            self,
            "Flight defaults cleared",
            f"Removed the saved default for {name}. New {name} flights will use the "
            f"stock values again.",
        )

    # RetLab (§128): the player's saved loadouts, kept for every campaign, and a
    # blue squadron's saved fit for a task in this save.
    def _build_saved_loadouts_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.save_loadout_btn = QPushButton("Save loadout as...")
        self.save_loadout_btn.setToolTip(
            "Save this member's stations under a name of your own. It is listed as "
            '"Saved: <name>" for every '
            f"{self.flight.unit_type.display_name} flight in every campaign, and "
            "only flies on a flight you pick it for."
        )
        self.save_loadout_btn.clicked.connect(self._on_save_loadout)
        row.addWidget(self.save_loadout_btn)

        self.delete_loadout_btn = QPushButton("Delete saved")
        self.delete_loadout_btn.setToolTip(
            "Delete the saved loadout picked in the Loadout list, for every "
            "campaign. Flights already planned keep their stations."
        )
        self.delete_loadout_btn.clicked.connect(self._on_delete_loadout)
        row.addWidget(self.delete_loadout_btn)

        task = self.flight.flight_type.value
        self.squadron_fit_btn = QPushButton(f"Use for squadron's {task}")
        self.squadron_fit_btn.setToolTip(
            f"Every {task} flight {self.flight.squadron} plans from now on takes "
            "the saved loadout picked in the Loadout list, AI and player. This "
            "campaign only."
        )
        self.squadron_fit_btn.clicked.connect(self._on_use_for_squadron)
        row.addWidget(self.squadron_fit_btn)

        self.clear_squadron_fit_btn = QPushButton("Clear")
        self.clear_squadron_fit_btn.setToolTip(
            f"{self.flight.squadron}'s {task} flights go back to the shipped "
            "loadout from now on."
        )
        self.clear_squadron_fit_btn.clicked.connect(self._on_clear_squadron_fit)
        row.addWidget(self.clear_squadron_fit_btn)
        row.addStretch(1)

        blue = self.flight.squadron.player.is_blue
        self.squadron_fit_btn.setVisible(blue)
        self.clear_squadron_fit_btn.setVisible(blue)
        return row

    def _selected_saved_name(self) -> str | None:
        """The saved fit picked in the Loadout list, while it is what is loaded."""
        if self.member_selector.selected_member.loadout.is_custom:
            return None
        name = self.loadout_selector.currentText()
        if not saved_loadouts.is_saved_name(name):
            return None
        return name[len(saved_loadouts.PREFIX) :]

    def refresh_saved_loadout_buttons(self) -> None:
        if not hasattr(self, "squadron_fit_label"):
            return
        picked = self._selected_saved_name()
        self.delete_loadout_btn.setEnabled(picked is not None)
        squadron = self.flight.squadron
        task = self.flight.flight_type
        current = saved_loadouts.squadron_fit_name(squadron, task)
        self.squadron_fit_btn.setEnabled(picked is not None and picked != current)
        self.clear_squadron_fit_btn.setEnabled(current is not None)
        if not squadron.player.is_blue:
            self.squadron_fit_label.setVisible(False)
            return
        if current is None:
            text = f"{squadron}'s {task.value} flights take the shipped loadout."
        elif saved_loadouts.exists(self.flight.unit_type, current):
            text = (
                f"{squadron}'s {task.value} flights take "
                f"{saved_loadouts.display_name(current)}."
            )
        else:
            text = (
                f"{squadron}'s {task.value} loadout "
                f"{saved_loadouts.display_name(current)} was deleted, so its "
                "flights take the shipped loadout."
            )
        self.squadron_fit_label.setText(text)
        self.squadron_fit_label.setVisible(True)

    def _on_save_loadout(self) -> None:
        member = self.member_selector.selected_member
        name, ok = QInputDialog.getText(
            self,
            "Save loadout",
            "Name for this loadout:",
            text=self._selected_saved_name() or "",
        )
        if not ok:
            return
        name = saved_loadouts.clean_name(name)
        if not name:
            QMessageBox.warning(self, "Save loadout", "Type a name for the loadout.")
            return
        aircraft = self.flight.unit_type
        if saved_loadouts.exists(aircraft, name):
            answer = QMessageBox.question(
                self, "Save loadout", f'Replace the saved loadout "{name}"?'
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        if not saved_loadouts.save(aircraft, name, member.loadout):
            QMessageBox.warning(
                self,
                "Save loadout",
                "Could not write the saved loadouts file in Saved Games.",
            )
            return
        self.loadout_selector.fill()
        self.sync_loadout_selector()
        self.refresh_saved_loadout_buttons()
        QMessageBox.information(
            self,
            "Loadout saved",
            f'Saved as "{saved_loadouts.display_name(name)}". Pick it in the '
            f"Loadout list on any {aircraft.display_name} flight.",
        )

    def _on_delete_loadout(self) -> None:
        name = self._selected_saved_name()
        if name is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete saved loadout",
            f'Delete the saved loadout "{name}" for every campaign? Flights '
            "already planned keep their stations.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        saved_loadouts.delete(self.flight.unit_type, name)
        self.loadout_selector.fill()
        self.sync_loadout_selector()
        self.refresh_saved_loadout_buttons()

    def _on_use_for_squadron(self) -> None:
        name = self._selected_saved_name()
        if name is None:
            return
        self.flight.squadron.saved_loadouts[self.flight.flight_type] = name
        self.refresh_saved_loadout_buttons()

    def _on_clear_squadron_fit(self) -> None:
        self.flight.squadron.saved_loadouts.pop(self.flight.flight_type, None)
        self.refresh_saved_loadout_buttons()
