"""Sorting and filtering for the Packages list (§143). A view only: the ATO's own
order is unchanged, because mission generation and the planner read it.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from PySide6.QtCore import (
    QModelIndex,
    QPersistentModelIndex,
    QSettings,
    QSortFilterProxyModel,
    Signal,
)
from PySide6.QtWidgets import QCheckBox, QComboBox, QGridLayout, QLabel, QWidget

from game.ato.package import Package
from game.ato.prerequisites import package_name
from qt_ui.models import AtoModel

PLANNED = "Planned order"
TOT = "TOT"
START = "Start time"
NAME = "Name"
TYPE = "Type"
SORTS = [PLANNED, TOT, START, NAME, TYPE]
ALL_TYPES = "All types"
SETTINGS_KEY = "packageSort"

AnyIndex = QModelIndex | QPersistentModelIndex


def start_time(package: Package) -> datetime:
    try:
        return min(f.flight_plan.startup_time() for f in package.flights)
    except (ArithmeticError, NotImplementedError, RuntimeError, ValueError):
        # No flights, no TOT yet, or a plan that failed: sort it last.
        logging.debug("No start time for %s", package.target.name)
        return datetime.max


def sort_key(package: Package, order: str) -> Any:
    if order == START:
        return start_time(package)
    if order == NAME:
        return package_name(package).casefold(), package.time_over_target
    if order == TYPE:
        return package.package_description.casefold(), package.time_over_target
    return package.time_over_target


class PackageSortFilter(QSortFilterProxyModel):
    filter_cleared = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.order = PLANNED
        self.package_type: Optional[str] = None
        self.players_only = False
        self.sort(0)

    def _package(self, row: int) -> Package:
        model = self.sourceModel()
        package: Package = model.data(model.index(row, 0), AtoModel.PackageRole)
        return package

    def packages(self) -> list[Package]:
        model = self.sourceModel()
        return [self._package(row) for row in range(model.rowCount())]

    def set_view(
        self, order: str, package_type: Optional[str], players_only: bool
    ) -> None:
        self.order = order
        self.package_type = package_type
        self.players_only = players_only
        self.invalidate()

    def clear_filter(self) -> None:
        self.set_view(self.order, None, False)
        self.filter_cleared.emit()

    def lessThan(self, left: AnyIndex, right: AnyIndex) -> bool:
        if self.order != PLANNED:
            a = sort_key(self._package(left.row()), self.order)
            b = sort_key(self._package(right.row()), self.order)
            if a != b:
                return bool(a < b)
        return left.row() < right.row()

    def filterAcceptsRow(self, row: int, _parent: AnyIndex) -> bool:
        package = self._package(row)
        if self.players_only and not package.has_players:
            return False
        return self.package_type in (None, package.package_description)


class PackageFilterBar(QWidget):
    """Sort, type and player pickers above the Packages list."""

    def __init__(self, proxy: PackageSortFilter) -> None:
        super().__init__()
        self.proxy = proxy
        self.settings = QSettings("DCS Retribution", "Qt UI")

        self.sort_box = QComboBox()
        self.sort_box.addItems(SORTS)
        self.sort_box.setToolTip("Order of the list. It does not change the mission.")
        saved = str(self.settings.value(SETTINGS_KEY, PLANNED))
        self.sort_box.setCurrentText(saved if saved in SORTS else PLANNED)
        self.type_box = QComboBox()
        self.type_box.addItem(ALL_TYPES)
        self.players_box = QCheckBox("Player flights")
        self.players_box.setToolTip("Show only packages with a player in them.")
        self.count = QLabel()

        layout = QGridLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.sort_box, 0, 0)
        layout.addWidget(self.type_box, 0, 1)
        layout.addWidget(self.players_box, 1, 0)
        layout.addWidget(self.count, 1, 1)
        self.setLayout(layout)

        self.sort_box.currentTextChanged.connect(self.on_sort_picked)
        self.type_box.currentTextChanged.connect(self.apply)
        self.players_box.toggled.connect(self.apply)
        proxy.filter_cleared.connect(self.on_filter_cleared)
        proxy.rowsInserted.connect(self.update_count)
        proxy.rowsRemoved.connect(self.update_count)
        proxy.modelReset.connect(self.refresh)
        self.refresh()

    def on_sort_picked(self, order: str) -> None:
        self.settings.setValue(SETTINGS_KEY, order)
        self.apply()

    def apply(self, *_args: object) -> None:
        picked = self.type_box.currentText()
        self.proxy.set_view(
            self.sort_box.currentText(),
            None if picked == ALL_TYPES else picked,
            self.players_box.isChecked(),
        )
        self.update_count()

    def refresh(self) -> None:
        """Re-reads the types and re-sorts. A type no longer planned is dropped."""
        types = sorted({p.package_description for p in self.proxy.packages()})
        picked = self.type_box.currentText()
        self.type_box.blockSignals(True)
        self.type_box.clear()
        self.type_box.addItems([ALL_TYPES, *types])
        self.type_box.setCurrentText(picked if picked in types else ALL_TYPES)
        self.type_box.blockSignals(False)
        self.apply()

    def on_filter_cleared(self) -> None:
        for box in (self.type_box, self.players_box):
            box.blockSignals(True)
        self.type_box.setCurrentText(ALL_TYPES)
        self.players_box.setChecked(False)
        for box in (self.type_box, self.players_box):
            box.blockSignals(False)
        self.update_count()

    def update_count(self, *_args: object) -> None:
        shown, total = self.proxy.rowCount(), self.proxy.sourceModel().rowCount()
        self.count.setText(f"{shown} of {total} shown" if shown != total else "")
