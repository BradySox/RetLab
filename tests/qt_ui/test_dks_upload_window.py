"""The Upload to DKS window picks a squadron and talks to DKS off the GUI thread."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import threading
import time
from pathlib import Path
from typing import Any, Callable
from unittest.mock import MagicMock

import pytest
from PySide6.QtWidgets import QApplication

from game import persistency
from game.retlab.dks_client import SignInRequired
from game.retlab.dks_upload import UploadReport
from qt_ui.windows.dksupload import DksUploadDialog, _drawings_steps


class Client:
    signed_in = True

    def __init__(self, answer: Any) -> None:
        self.answer = answer
        self.thread = 0

    def call(self, tool: str, **asked: Any) -> Any:
        self.thread = threading.get_ident()
        if isinstance(self.answer, Exception):
            raise self.answer
        return {"squadrons": self.answer}


@pytest.fixture
def opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[[Client], DksUploadDialog]:
    _app = QApplication.instance() or QApplication([])
    remembered = tmp_path / "wing.txt"
    remembered.write_text("b", encoding="utf-8")
    monkeypatch.setattr(persistency, "dks_wing_path", lambda: remembered)

    def make(client: Client) -> DksUploadDialog:
        dialog = DksUploadDialog(None, MagicMock(), tmp_path, client)  # type: ignore[arg-type]
        limit = time.monotonic() + 10
        while dialog.job is not None and time.monotonic() < limit:
            QApplication.processEvents()
        assert dialog.job is None
        return dialog

    return make


def test_the_last_squadron_is_picked(
    opened: Callable[[Client], DksUploadDialog],
) -> None:
    client = Client(
        [
            {"id": "a", "name": "First", "canEdit": True},
            {"id": "b", "name": "Second", "canEdit": True},
            {"id": "c", "name": "Third", "canEdit": False},
        ]
    )
    dialog = opened(client)
    assert dialog.wing.count() == 2
    assert dialog.wing.currentText() == "Second"
    assert "Third" in dialog.status.text()
    assert client.thread != threading.get_ident()


def test_a_lost_sign_in_asks_again(
    opened: Callable[[Client], DksUploadDialog],
) -> None:
    dialog = opened(Client(SignInRequired("Sign in to DKS again.")))
    assert not dialog.sign_in.isHidden()
    assert dialog.upload.isHidden()


def test_no_editor_role_leaves_nothing_to_press(
    opened: Callable[[Client], DksUploadDialog],
) -> None:
    dialog = opened(Client([{"id": "c", "name": "Third", "canEdit": False}]))
    assert dialog.upload.isHidden()
    assert "editor" in dialog.status.text()


def test_the_last_step_names_the_file_and_the_overlay() -> None:
    report = UploadReport("Turn 1", drawings=Path("turn1.kmz"), overlay="Turn 1")
    assert "turn1.kmz" in _drawings_steps(report)
    assert 'the overlay named "Turn 1"' in _drawings_steps(report)
    report.overlay = ""
    assert "a new overlay" in _drawings_steps(report)
