"""Preferences turns a bad folder down and returns to the dialog."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox

from qt_ui import liberation_install
from qt_ui.windows.preferences import QLiberationPreferences as module


@pytest.fixture
def preferences(monkeypatch: pytest.MonkeyPatch) -> Any:
    app = QApplication.instance() or QApplication([])
    for name, value in {
        "get_dcs_install_directory": "",
        "get_saved_game_dir": "",
        "prefer_liberation_payloads": False,
        "setup_preferences_on_every_start": False,
        "server_port": 16880,
    }.items():
        monkeypatch.setattr(liberation_install, name, lambda value=value: value)
    monkeypatch.setattr(module, "get_theme_index", lambda: 0)
    monkeypatch.setattr(module, "set_theme_index", lambda index: None)
    monkeypatch.setattr(
        QMessageBox, "critical", lambda *a: QMessageBox.StandardButton.Ok
    )
    dialog = module.QLiberationPreferences()
    dialog.app = app
    return dialog


def test_a_missing_saved_games_folder_is_refused(
    preferences: Any, tmp_path: Path
) -> None:
    preferences.edit_saved_game_dir.setText(str(tmp_path / "missing"))
    assert preferences.apply() is False


def test_an_install_folder_without_the_script_is_refused(
    preferences: Any, tmp_path: Path
) -> None:
    saved = tmp_path / "saved"
    (saved / "Config").mkdir(parents=True)
    install = tmp_path / "install"
    install.mkdir()
    preferences.edit_saved_game_dir.setText(str(saved))
    preferences.edit_dcs_install_dir.setText(str(install))
    assert preferences.apply() is False


def test_an_unlikely_saved_games_folder_asks_first(
    preferences: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[str] = []

    def warning(parent: Any, title: str, *rest: Any) -> Any:
        asked.append(title)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "warning", warning)
    preferences.edit_saved_game_dir.setText(str(tmp_path))
    assert preferences.apply() is False
    assert len(asked) == 1
