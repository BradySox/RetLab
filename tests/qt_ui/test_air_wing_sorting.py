"""The Air Wing window lists aircraft A to Z, and each row opens its own page."""

from __future__ import annotations

import os
from types import SimpleNamespace
from typing import Any

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication, QWidget

from qt_ui.windows import AirWingConfigurationDialog as module


class Aircraft:
    def __init__(self, name: str) -> None:
        self.display_name = name
        self.dcs_id = name


class Page(QWidget):
    remove_squadron_page = Signal(object)

    def __init__(self, _game: Any, _coalition: Any, squadrons: Any, *_: Any) -> None:
        super().__init__()
        self.squadrons = squadrons

    def apply(self) -> Any:
        return self.squadrons


def _rows(types: Any) -> list[str]:
    model = types.item_model
    return [model.item(row).text() for row in range(model.rowCount())]


def _pages(panel: Any) -> list[str]:
    return [panel.widget(index).squadrons[0] for index in range(panel.count())]


def test_rows_and_pages_sort_together(monkeypatch: pytest.MonkeyPatch) -> None:
    _app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(module, "AircraftSquadronsPage", Page)
    names = ["UH-60L", "F-16C", "a-10C", "KC-135"]
    wing: Any = SimpleNamespace(squadrons={Aircraft(n): [n] for n in names})
    types: Any = module.AircraftTypeList(wing)
    panel: Any = module.AircraftSquadronsPanel(
        None, SimpleNamespace(air_wing=wing), None, False  # type: ignore[arg-type]
    )
    expected = ["a-10C", "F-16C", "KC-135", "UH-60L"]
    assert _rows(types) == _pages(panel) == expected
    assert panel.currentIndex() == 0

    added: Any = Aircraft("E-3A")
    types.add_aircraft_type(added)
    panel.new_page_for_type(added, ["E-3A"])
    expected.insert(1, "E-3A")
    assert _rows(types) == _pages(panel) == expected

    # Sorting is for the eye only: the wing keeps its own order.
    panel.apply()
    assert [a.display_name for a in wing.squadrons] == [*names, "E-3A"]

    types.revert()
    panel.revert()
    assert _rows(types) == _pages(panel) == expected
