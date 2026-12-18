"""The Squadron standards window (§138).

One set of comm-card values for every campaign: support callsigns, support
frequencies, tanker TACANs, the preferred supercarrier, the first laser code and
the modex pattern. Opens with no campaign loaded; the values live in
``squadron_standards.json`` (``game/retlab/squadron_standards.py``). A blank box
keeps the random pick.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from game.retlab import squadron_standards as standards_store
from game.retlab.squadron_standards import (
    AWACS_SLOTS,
    CARRIER_HULLS,
    JTAC_CALLSIGNS,
    JTAC_SLOTS,
    STOCK_AWACS_CALLSIGNS,
    STOCK_TANKER_CALLSIGNS,
    STRIKE_SLOTS,
    TANKER_SLOTS,
    TANKER_TACAN_SLOTS,
    SquadronStandards,
    is_valid_laser_code,
    parse_frequency,
    parse_tacan,
)

BLANK = "(random)"


def _callsign_box(stock: tuple[str, ...], editable: bool) -> QComboBox:
    box = QComboBox()
    box.addItem(BLANK)
    box.addItems(list(stock))
    box.setEditable(editable)
    return box


def _boxes(count: int, placeholder: str, caption: str, tip: str) -> list[QLineEdit]:
    """``caption`` and ``tip`` take the box's number: "Tanker {n}"."""
    boxes = []
    for index in range(count):
        box = QLineEdit()
        if index == 0:
            box.setPlaceholderText(placeholder)
        box.setMinimumWidth(100)
        box.setAccessibleName(caption.format(n=index + 1))
        box.setToolTip(tip.format(n=index + 1))
        boxes.append(box)
    return boxes


def _captioned(box: QLineEdit) -> QWidget:
    """The box with its station name above it."""
    cell = QWidget()
    column = QVBoxLayout(cell)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(2)
    label = QLabel(box.accessibleName())
    label.setProperty("style", "small")
    font = label.font()
    font.setPointSizeF(font.pointSizeF() * 0.85)
    label.setFont(font)
    column.addWidget(label)
    column.addWidget(box)
    return cell


class SquadronStandardsDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Squadron standards")
        self.setMinimumWidth(620)

        layout = QVBoxLayout()
        self.setLayout(layout)
        intro = QLabel(
            "Your squadron's numbers for every campaign you generate. Blue only. "
            "Leave a box blank to keep the random pick. A campaign's own callsign "
            "or carrier name wins, and anything you set on a flight wins over both."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        callsigns = QGroupBox("Support callsigns")
        form = QFormLayout()
        callsigns.setLayout(form)
        self.awacs_callsign = _callsign_box(STOCK_AWACS_CALLSIGNS, True)
        self.boom_callsign = _callsign_box(STOCK_TANKER_CALLSIGNS, True)
        self.basket_callsign = _callsign_box(STOCK_TANKER_CALLSIGNS, True)
        self.jtac_callsign = _callsign_box(JTAC_CALLSIGNS, False)
        form.addRow("AWACS", self.awacs_callsign)
        form.addRow("Boom tanker", self.boom_callsign)
        form.addRow("Basket tanker", self.basket_callsign)
        form.addRow("JTAC", self.jtac_callsign)
        note = QLabel(
            "The AI says only DCS's own names (the ones in each list). A name you "
            "type shows on the kneeboard and comm card, but the AI cannot say it."
        )
        note.setWordWrap(True)
        form.addRow(note)
        layout.addWidget(callsigns)

        frequencies = QGroupBox("Support frequencies (MHz)")
        grid = QGridLayout()
        frequencies.setLayout(grid)
        mhz = "Type a frequency in MHz, like 251.000. Blank keeps the random pick."
        self.awacs_freqs = _boxes(
            AWACS_SLOTS,
            "251.000",
            "AWACS {n}",
            "The frequency of AWACS number {n} in the mission. " + mhz,
        )
        self.tanker_freqs = _boxes(
            TANKER_SLOTS,
            "277.000",
            "Tanker {n}",
            "The frequency of tanker number {n} in the mission, boom or basket. " + mhz,
        )
        self.jtac_freqs = _boxes(
            JTAC_SLOTS,
            "133.000",
            "JTAC {n}",
            "The frequency of JTAC number {n} (one JTAC per front line). " + mhz,
        )
        self.strike_freqs = _boxes(
            STRIKE_SLOTS,
            "264.000",
            "Package {n}",
            "The Strike frequency of package number {n}: the package's own net, "
            "named Strike on the comm card. " + mhz,
        )
        self.tanker_tacans = _boxes(
            TANKER_TACAN_SLOTS,
            "51Y",
            "Tanker {n}",
            "The TACAN of tanker number {n}, a channel and band like 51Y. Blank "
            "keeps the random pick.",
        )
        rows: list[tuple[str, list[QLineEdit]]] = [
            ("AWACS", self.awacs_freqs),
            ("Tankers", self.tanker_freqs),
            ("JTAC", self.jtac_freqs),
            ("Strike (one per package)", self.strike_freqs),
            ("Tanker TACANs", self.tanker_tacans),
        ]
        for row, (label, boxes) in enumerate(rows):
            row_label = QLabel(label)
            row_label.setContentsMargins(0, 0, 0, 4)
            # Level with the first box, below its caption.
            grid.addWidget(row_label, row * 2, 0, Qt.AlignmentFlag.AlignBottom)
            for index, box in enumerate(boxes):
                grid.addWidget(_captioned(box), row * 2 + index // 4, 1 + index % 4)
        more = QLabel(
            "Type each number in MHz, like 251.000 (TACANs like 51Y). Stations "
            "take the boxes in order: the first tanker in the mission gets Tanker "
            "1, the second Tanker 2. A blank box, or a station past the last "
            "filled box, gets a random number."
        )
        more.setWordWrap(True)
        grid.addWidget(more, len(rows) * 2, 0, 1, 5)
        layout.addWidget(frequencies)

        other = QGroupBox("Carrier, laser codes and modex")
        other_form = QFormLayout()
        other.setLayout(other_form)
        self.carrier_hull = QComboBox()
        self.carrier_hull.addItem("(faction's choice)")
        self.carrier_hull.addItems(list(CARRIER_HULLS))
        other_form.addRow("Preferred carrier", self.carrier_hull)
        carrier_note = QLabel(
            "Used when a new campaign is generated. CVN-71, 72, 73 and 75 need the "
            "Use supercarrier module setting; CVN-74 needs it off."
        )
        carrier_note.setWordWrap(True)
        other_form.addRow(carrier_note)
        self.first_laser_code = QLineEdit()
        self.first_laser_code.setPlaceholderText("e.g. 1511")
        self.first_laser_code.setMaximumWidth(90)
        other_form.addRow("First player laser code", self.first_laser_code)
        self.first_modex_block = QComboBox()
        self.first_modex_block.addItem("(100)")
        self.first_modex_block.addItems([str(n * 100) for n in range(1, 10)])
        other_form.addRow("First modex block", self.first_modex_block)
        self.modex_every_squadron = QCheckBox(
            "Give every squadron a modex block, not only Hornets and Tomcats"
        )
        other_form.addRow(self.modex_every_squadron)
        layout.addWidget(other)

        buttons = QHBoxLayout()
        import_button = QPushButton("Import...")
        import_button.clicked.connect(self.import_file)
        export_button = QPushButton("Export...")
        export_button.clicked.connect(self.export_file)
        clear_button = QPushButton("Clear all")
        clear_button.clicked.connect(lambda: self.show_standards(SquadronStandards()))
        buttons.addWidget(import_button)
        buttons.addWidget(export_button)
        buttons.addWidget(clear_button)
        buttons.addStretch()
        save_button = QPushButton("Save")
        save_button.setProperty("style", "start-button")
        save_button.clicked.connect(self.save_and_close)
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)
        layout.addLayout(buttons)

        self.show_standards(standards_store.load())

    def show_standards(self, standards: SquadronStandards) -> None:
        def set_callsign(box: QComboBox, value: Optional[str]) -> None:
            if value is None:
                box.setCurrentIndex(0)
            elif (index := box.findText(value)) >= 0:
                box.setCurrentIndex(index)
            else:
                box.setEditText(value)

        set_callsign(self.awacs_callsign, standards.awacs_callsign)
        set_callsign(self.boom_callsign, standards.tanker_boom_callsign)
        set_callsign(self.basket_callsign, standards.tanker_basket_callsign)
        set_callsign(self.jtac_callsign, standards.jtac_callsign)

        def fill(boxes: list[QLineEdit], values: list[str]) -> None:
            for index, box in enumerate(boxes):
                box.setText(values[index] if index < len(values) else "")

        data = standards.to_dict()
        fill(self.awacs_freqs, data["awacs_frequencies"])
        fill(self.tanker_freqs, data["tanker_frequencies"])
        fill(self.jtac_freqs, data["jtac_frequencies"])
        fill(self.strike_freqs, data["strike_frequencies"])
        fill(self.tanker_tacans, data["tanker_tacans"])
        set_callsign(self.carrier_hull, standards.carrier_hull)
        self.first_laser_code.setText(
            str(standards.first_laser_code) if standards.first_laser_code else ""
        )
        block = standards.first_modex_block
        self.first_modex_block.setCurrentIndex(block if block else 0)
        self.modex_every_squadron.setChecked(standards.modex_every_squadron)

    def read_standards(self) -> tuple[SquadronStandards, list[str]]:
        """The values on screen, and a line for each box that could not be read."""
        problems: list[str] = []

        def callsign(box: QComboBox) -> Optional[str]:
            text = box.currentText().strip()
            return None if not text or text == BLANK else text

        def frequencies(label: str, boxes: list[QLineEdit]) -> list[str]:
            values = []
            for box in boxes:
                text = box.text().strip()
                if not text:
                    continue
                if parse_frequency(text) is None:
                    problems.append(f"{label}: {text} is not 30 to 400 MHz")
                    continue
                values.append(text)
            return values

        tacans = []
        for box in self.tanker_tacans:
            text = box.text().strip()
            if not text:
                continue
            if parse_tacan(text) is None:
                problems.append(f"Tanker TACAN: {text} is not a channel like 51Y")
                continue
            tacans.append(text)

        laser: Optional[int] = None
        laser_text = self.first_laser_code.text().strip()
        if laser_text:
            if laser_text.isdigit() and is_valid_laser_code(int(laser_text)):
                laser = int(laser_text)
            else:
                problems.append(
                    f"Laser code: {laser_text} is not a code like 1511 (1, then "
                    "5 to 7, then two digits 1 to 8)"
                )

        hull = self.carrier_hull.currentText()
        data = {
            "awacs_callsign": callsign(self.awacs_callsign),
            "tanker_boom_callsign": callsign(self.boom_callsign),
            "tanker_basket_callsign": callsign(self.basket_callsign),
            "jtac_callsign": callsign(self.jtac_callsign),
            "awacs_frequencies": frequencies("AWACS", self.awacs_freqs),
            "tanker_frequencies": frequencies("Tankers", self.tanker_freqs),
            "jtac_frequencies": frequencies("JTAC", self.jtac_freqs),
            "strike_frequencies": frequencies("Strike", self.strike_freqs),
            "tanker_tacans": tacans,
            "carrier_hull": hull if hull in CARRIER_HULLS else None,
            "first_laser_code": laser,
            "first_modex_block": self.first_modex_block.currentIndex() or None,
            "modex_every_squadron": self.modex_every_squadron.isChecked(),
        }
        return SquadronStandards.from_dict(data), problems

    def _checked(self) -> Optional[SquadronStandards]:
        standards, problems = self.read_standards()
        if problems:
            QMessageBox.warning(
                self,
                "Squadron standards",
                "Fix these boxes first:\n\n" + "\n".join(problems),
            )
            return None
        return standards

    def save_and_close(self) -> None:
        standards = self._checked()
        if standards is None:
            return
        try:
            standards_store.save(standards)
        except OSError as error:
            QMessageBox.critical(self, "Squadron standards", f"Could not save: {error}")
            return
        self.accept()

    def export_file(self) -> None:
        standards = self._checked()
        if standards is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export squadron standards", "squadron_standards.json", "*.json"
        )
        if not path:
            return
        try:
            standards_store.write_file(Path(path), standards)
        except OSError as error:
            QMessageBox.critical(
                self, "Squadron standards", f"Could not export: {error}"
            )

    def import_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import squadron standards", "", "*.json"
        )
        if not path:
            return
        try:
            standards = standards_store.read_file(Path(path))
        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self, "Squadron standards", f"Could not import: {error}"
            )
            return
        # Shown, not saved: Save keeps it.
        self.show_standards(standards)
