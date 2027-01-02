"""Sorting and filtering the Packages list leaves the ATO alone (§143)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QItemSelectionModel, QSettings
from PySide6.QtWidgets import QApplication

from qt_ui.models import AtoModel
from qt_ui.widgets import packagefilter
from qt_ui.widgets.ato import QPackageList
from qt_ui.widgets.packagefilter import ALL_TYPES, PackageFilterBar


@pytest.fixture
def app() -> QApplication:
    return cast(QApplication, QApplication.instance() or QApplication([]))


def _package(name: str, task: str, hour: int, start: int, players: bool) -> Any:
    plan = SimpleNamespace(startup_time=lambda: datetime(2000, 1, 1, start))
    return SimpleNamespace(
        target=SimpleNamespace(name=name),
        custom_name=None,
        package_description=task,
        time_over_target=datetime(2000, 1, 1, hour),
        has_players=players,
        flights=[SimpleNamespace(flight_plan=plan)],
    )


@pytest.fixture
def view(app: QApplication, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Any:
    ini = str(tmp_path / "ui.ini")
    monkeypatch.setattr(
        packagefilter,
        "QSettings",
        lambda *_: QSettings(ini, QSettings.Format.IniFormat),
    )
    packages = [
        _package("LYNX", "BAI", 14, 9, False),
        _package("Zulu", "BARCAP", 12, 11, True),
        _package("alpha", "DEAD", 13, 10, False),
    ]
    ato: Any = SimpleNamespace(packages=packages)
    game_model: Any = MagicMock()
    model = AtoModel(game_model, ato)
    packages_list = QPackageList(game_model, model)
    return packages_list, PackageFilterBar(packages_list.proxy)


def _shown(packages_list: Any) -> list[str]:
    proxy = packages_list.proxy
    return [
        packages_list.package_at(proxy.index(row, 0)).target.name
        for row in range(proxy.rowCount())
    ]


@pytest.mark.parametrize(
    "order, expected",
    [
        ("Planned order", ["LYNX", "Zulu", "alpha"]),
        ("TOT", ["Zulu", "alpha", "LYNX"]),
        ("Start time", ["LYNX", "alpha", "Zulu"]),
        ("Name", ["alpha", "LYNX", "Zulu"]),
        ("Type", ["LYNX", "Zulu", "alpha"]),
    ],
)
def test_sorting(view: Any, order: str, expected: list[str]) -> None:
    packages_list, bar = view
    bar.sort_box.setCurrentText(order)
    assert _shown(packages_list) == expected
    planned = [p.target.name for p in packages_list.ato_model.ato.packages]
    assert planned == ["LYNX", "Zulu", "alpha"]
    # The sort is remembered, a filter is not.
    assert PackageFilterBar(packages_list.proxy).sort_box.currentText() == order


def test_filters_and_the_count(view: Any) -> None:
    packages_list, bar = view
    bar.players_box.setChecked(True)
    assert _shown(packages_list) == ["Zulu"]
    assert bar.count.text() == "1 of 3 shown"
    bar.type_box.setCurrentText("DEAD")
    assert _shown(packages_list) == []
    bar.players_box.setChecked(False)
    assert _shown(packages_list) == ["alpha"]


def test_selecting_a_hidden_package_clears_the_filter(view: Any) -> None:
    packages_list, bar = view
    bar.type_box.setCurrentText("DEAD")
    packages_list.select_package_row(
        0, QItemSelectionModel.SelectionFlag.ClearAndSelect
    )
    assert packages_list.selected_item.target.name == "LYNX"
    assert bar.type_box.currentText() == ALL_TYPES
    assert bar.count.text() == ""


def test_a_changed_tot_moves_the_row_and_keeps_the_selection(view: Any) -> None:
    packages_list, bar = view
    bar.sort_box.setCurrentText("TOT")
    packages_list.select_package_row(
        0, QItemSelectionModel.SelectionFlag.ClearAndSelect
    )
    packages_list.ato_model.ato.packages[0].time_over_target = datetime(2000, 1, 1, 1)
    bar.refresh()
    assert _shown(packages_list) == ["LYNX", "Zulu", "alpha"]
    assert packages_list.currentIndex().row() == 0
    assert packages_list.selected_item.target.name == "LYNX"


def test_a_redraw_keeps_the_sorted_lists_indexes(view: Any) -> None:
    """A bare layoutChanged freed them under the selection and crashed the app."""
    packages_list, bar = view
    bar.sort_box.setCurrentText("TOT")
    packages_list.select_package_row(0, QItemSelectionModel.SelectionFlag.Select)
    layouts: list[int] = []
    packages_list.ato_model.layoutChanged.connect(lambda: layouts.append(1))
    packages_list.ato_model.ato.packages[0].time_over_target = datetime(2000, 1, 1, 6)
    packages_list.ato_model.redraw()
    bar.refresh()
    assert not layouts
    assert packages_list.selected_item.target.name == "LYNX"
    assert _shown(packages_list)[0] == "LYNX"
