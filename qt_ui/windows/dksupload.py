"""§139: the Upload to DKS window, shared by the main window and the mission panel."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any, Callable, Optional, TYPE_CHECKING

from PySide6.QtCore import QObject, Qt, QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from game import persistency
from game.retlab.dks_client import (
    SITE,
    DksClient,
    DksError,
    SignInRequired,
    TokenStore,
)
from game.retlab.dks_export import NotThisCampaignError, latest_mission
from game.retlab.dks_upload import UploadReport, Wing, prepare_upload, wings

if TYPE_CHECKING:
    from game import Game

TITLE = "Upload to DKS"


def run_dks_upload(parent: QWidget, game: Game) -> None:
    source = latest_mission(game)
    if source is None:
        QMessageBox.information(
            parent,
            TITLE,
            "This turn has no mission yet. Press Take Off to make one, then upload.",
        )
        return
    client = DksClient(TokenStore(persistency.dks_sign_in_path()))
    DksUploadDialog(parent, game, source, client).exec()


class _Job(QThread):
    """Talks to DKS off the GUI thread."""

    said = Signal(str)
    worked = Signal(object)
    failed = Signal(object)

    def __init__(self, work: Callable[[_Job], Any], parent: QObject) -> None:
        super().__init__(parent)
        self.work = work
        self.stop = threading.Event()

    def run(self) -> None:
        try:
            result = self.work(self)
        except Exception as error:
            if not isinstance(error, DksError):
                logging.exception("The DKS upload failed")
            self.failed.emit(error)
        else:
            self.worked.emit(result)


class DksUploadDialog(QDialog):
    def __init__(
        self, parent: Optional[QWidget], game: Game, source: Path, client: DksClient
    ) -> None:
        super().__init__(parent)
        self.game = game
        self.source = source
        self.client = client
        self.job: Optional[_Job] = None
        self.closing = False

        self.setWindowTitle(TITLE)
        self.setMinimumWidth(460)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.wing_label = QLabel("Squadron to upload to")
        self.wing = QComboBox()
        self.wing_label.setBuddy(self.wing)
        self.sign_in = QPushButton("Sign in to DKS")
        self.sign_in.clicked.connect(self.start_sign_in)
        self.upload = QPushButton("Upload")
        self.upload.clicked.connect(self.start_upload)
        self.sign_out = QPushButton("Sign out")
        self.sign_out.clicked.connect(self.start_sign_out)
        self.cancel = QPushButton("Cancel")
        self.cancel.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addWidget(self.sign_out)
        buttons.addStretch()
        for button in (self.sign_in, self.upload, self.cancel):
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        for row in (self.status, self.wing_label, self.wing):
            layout.addWidget(row)
        layout.addLayout(buttons)

        if client.signed_in:
            self.load_wings()
        else:
            self.ask_to_sign_in()

    # What the window shows ---------------------------------------------------

    def ask_to_sign_in(self, text: str = "") -> None:
        self.show_state(
            text
            or "RetLab needs your permission to make packages on Digital Kneeboard "
            "Simulator. Your browser opens, you sign in there and approve RetLab. "
            "RetLab never sees your password.",
            sign_in=True,
        )

    def show_state(
        self, text: str, sign_in: bool = False, choose: bool = False
    ) -> None:
        self.status.setText(text)
        self.sign_in.setVisible(sign_in)
        for widget in (self.wing_label, self.wing, self.upload, self.sign_out):
            widget.setVisible(choose)
        self.upload.setDefault(choose)
        self.adjustSize()

    # Steps -------------------------------------------------------------------

    def start_sign_in(self) -> None:
        self.show_state("Waiting for you to approve RetLab in your browser.")
        self.start(
            lambda job: self.client.sign_in(
                job.stop.is_set, lambda url: job.said.emit(url)
            ),
            lambda _: self.load_wings(),
            # The browser is opened from the GUI thread.
            said=lambda url: QDesktopServices.openUrl(QUrl(url)),
        )

    def load_wings(self) -> None:
        self.show_state("Asking DKS for your squadrons.")
        self.start(lambda job: wings(self.client), self.show_wings)

    def show_wings(self, found: tuple[list[Wing], list[str]]) -> None:
        ours, others = found
        if not ours:
            self.show_state(
                "You are not an editor in any DKS squadron, so there is nowhere to "
                "upload to. Ask a squadron's admin for the editor role."
            )
            self.sign_out.setVisible(True)
            return
        self.wing.clear()
        for wing in ours:
            self.wing.addItem(wing.name, wing.id)
        last = self.wing.findData(_last_wing())
        self.wing.setCurrentIndex(max(last, 0))
        text = (
            "Makes one new package with every flight that has a player seat, the front "
            "line and the nearest AI flights, and an overlay for the map picture. "
            "Your squadron's editors see them. Nothing is announced."
        )
        if others:
            text += f"\n\nYou cannot upload to {_listed(others)}: you are not an editor there."
        self.show_state(text, choose=True)

    def start_upload(self) -> None:
        wing = Wing(self.wing.currentData(), self.wing.currentText())
        _remember_wing(wing.id)
        self.show_state("Reading the mission.")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            upload = prepare_upload(self.game, self.source, self.client)
        except NotThisCampaignError:
            self.stop_with(
                "The newest mission for this turn is from another playthrough of this "
                "campaign. Press Take Off to make a new one, then upload."
            )
            return
        except DksError as error:
            self.stop_with(str(error))
            return
        except Exception:
            logging.exception("The DKS upload could not read the mission")
            self.stop_with(_LOGS)
            return
        finally:
            QApplication.restoreOverrideCursor()
        self.start(
            lambda job: upload.run(wing, job.said.emit, job.stop.is_set),
            lambda report: self.finish(report, wing),
            said=lambda text: self.status.setText(f"{text}."),
        )

    def finish(self, report: UploadReport, wing: Wing) -> None:
        if report.url.startswith(f"{SITE}/"):
            QDesktopServices.openUrl(QUrl(report.url))
        box = QMessageBox(self)
        box.setWindowTitle(TITLE)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(
            f'Made "{report.name}" in {wing.name}.\n\n'
            f"Flights filled in: {report.flights}. "
            f"Front lines drawn: {report.fronts}. "
            f"AI flights on the map: {report.ai_flights}. "
            f"AI flights listed on the Notes page: {report.listed}. "
            f"Known enemy sites: {report.threats}."
        )
        if report.skipped:
            box.setInformativeText(
                f"{len(report.skipped)} things need a look in DKS. "
                "Show Details lists them."
            )
            box.setDetailedText("\n".join(report.skipped))
        show = None
        mission = report.mission_file
        if mission is not None:
            box.setText(f"{box.text()}\n\n{_import_steps(report)}")
            show = box.addButton("Show mission file", QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()
        if mission is not None and box.clickedButton() is show:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(mission.parent)))
        self.accept()

    def start_sign_out(self) -> None:
        self.show_state("Signing out.")
        self.start(lambda job: self.client.sign_out(), lambda _: self.ask_to_sign_in())

    def stop_with(self, text: str) -> None:
        self.show_state(text)
        self.cancel.setText("Close")

    # The job -----------------------------------------------------------------

    def start(
        self,
        work: Callable[[_Job], Any],
        done: Callable[[Any], None],
        said: Callable[[str], Any] = lambda text: None,
    ) -> None:
        self.job = _Job(work, self)
        self.on_done, self.on_said = done, said
        self.outcome: Optional[Callable[[], None]] = None
        # Bound methods, not lambdas: Qt runs these on the GUI thread.
        self.job.said.connect(self.job_said)
        self.job.worked.connect(self.job_worked)
        self.job.failed.connect(self.job_failed)
        self.job.finished.connect(self.job_ended)
        self.job.start()

    def job_said(self, text: str) -> None:
        if not self.closing:
            self.on_said(text)

    def job_worked(self, found: Any) -> None:
        self.outcome = lambda: self.on_done(found)

    def job_failed(self, error: Exception) -> None:
        self.outcome = lambda: self.on_error(error)

    def job_ended(self) -> None:
        if self.job is not None:
            self.job.wait()
            self.job.deleteLater()
            self.job = None
        if self.closing:
            super().reject()
        elif self.outcome is not None:
            self.outcome()

    def on_error(self, error: Exception) -> None:
        if isinstance(error, SignInRequired) or not self.client.signed_in:
            self.ask_to_sign_in(str(error) if isinstance(error, DksError) else _LOGS)
        else:
            self.stop_with(str(error) if isinstance(error, DksError) else _LOGS)

    def reject(self) -> None:
        if self.job is None:
            super().reject()
            return
        self.closing = True
        self.job.stop.set()
        self.cancel.setEnabled(False)
        self.status.setText("Stopping. This can take a moment.")


_LOGS = "The upload failed. Show logs (Help menu) has the details."


def _import_steps(report: UploadReport) -> str:
    """DKS draws the whole map only from an imported mission, so this is by hand."""
    assert report.mission_file is not None
    text = (
        "For the whole map (front lines, territory, supply lines, your side's air "
        "defenses and the enemy sites you have found), import this mission into your "
        f"DKS campaign:\n{report.mission_file.name}"
    )
    if report.overlay:
        text += (
            f'\n\nThe first time, choose the overlay named "{report.overlay}". It is '
            "already on for this package."
        )
    return text


def _listed(names: list[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} or {names[-1]}"


def _last_wing() -> str:
    try:
        return persistency.dks_wing_path().read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _remember_wing(wing_id: str) -> None:
    try:
        persistency.dks_wing_path().write_text(wing_id, encoding="utf-8")
    except OSError:
        logging.warning("The DKS squadron could not be remembered")
