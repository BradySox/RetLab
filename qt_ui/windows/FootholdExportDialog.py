"""§133: the choices for one Foothold export."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from game.servercampaign.foothold.options import (
    ERAS,
    STARTS,
    FootholdOptions,
)


def _spin(value: int, low: int, high: int, step: int, tip: str) -> QSpinBox:
    box = QSpinBox()
    box.setRange(low, high)
    box.setSingleStep(step)
    box.setValue(max(low, min(high, int(value))))
    box.setToolTip(tip)
    return box


class FootholdExportDialog(QDialog):
    def __init__(self, parent, options: FootholdOptions, blue_bases: list[str]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export to Foothold")
        self.setModal(True)
        self.setMinimumWidth(460)

        self.start = QComboBox()
        for key, label in STARTS.items():
            self.start.addItem(label, key)
        self.start.setCurrentIndex(max(0, self.start.findData(options.start)))

        self.blue_base = QComboBox()
        for name in blue_bases:
            self.blue_base.addItem(name, name)
        if options.blue_base in blue_bases:
            self.blue_base.setCurrentIndex(self.blue_base.findData(options.blue_base))
        self.blue_base.setToolTip(
            "Blue's starting base and supply hub. The first one is blue's rearmost "
            "airfield."
        )

        self.era = QComboBox()
        for key, label in ERAS.items():
            self.era.addItem(label, key)
        self.era.setCurrentIndex(max(0, self.era.findData(options.era)))
        self.era.setToolTip(
            "Sets which aircraft Leka's AI flies. Defaults from the campaign date."
        )

        self.credits_blue = _spin(
            options.credits_blue, 0, 100000, 500, "Blue's starting credits."
        )
        self.credits_red = _spin(
            options.credits_red, 0, 100000, 500, "Red's starting credits."
        )
        self.max_red = _spin(
            options.max_red_groups, 1, 30, 1, "Most red ground groups in one zone."
        )
        self.max_blue = _spin(
            options.max_blue_groups, 1, 30, 1, "Most blue ground groups in one zone."
        )

        form = QFormLayout()
        form.addRow("Start", self.start)
        form.addRow("Blue starting base", self.blue_base)
        form.addRow("Era", self.era)
        form.addRow("Blue starting credits", self.credits_blue)
        form.addRow("Red starting credits", self.credits_red)
        form.addRow("Red ground groups per zone", self.max_red)
        form.addRow("Blue ground groups per zone", self.max_blue)

        note = QLabel(
            "A base that starts on a side other than its campaign owner gets Leka's "
            "standard defenses. A host's own Foothold Config.lua in "
            "Missions\\Saves overrides the credits, era and ground group limits."
        )
        note.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Export")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addWidget(buttons)

    def options(self) -> FootholdOptions:
        return FootholdOptions(
            start=self.start.currentData(),
            blue_base=self.blue_base.currentData(),
            era=self.era.currentData(),
            credits_blue=self.credits_blue.value(),
            credits_red=self.credits_red.value(),
            max_red_groups=self.max_red.value(),
            max_blue_groups=self.max_blue.value(),
        )
