"""§139: the Export for DKS action, shared by the main window and the mission panel."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from game import persistency
from game.retlab.dks_export import (
    NotThisCampaignError,
    export_for_dks,
    latest_mission,
    suggested_name,
)

if TYPE_CHECKING:
    from game import Game

TITLE = "Export for DKS"


def run_dks_export(parent: QWidget, game: Game) -> None:
    source = latest_mission(game)
    if source is None:
        QMessageBox.information(
            parent,
            TITLE,
            "This turn has no mission yet. Press Take Off to make one, then export.",
        )
        return
    target, _ = QFileDialog.getSaveFileName(
        parent,
        TITLE,
        dir=str(persistency.mission_path_for(suggested_name(source))),
        filter="*.miz",
    )
    if not target:
        return
    try:
        report = export_for_dks(game, source, Path(target))
    except NotThisCampaignError:
        QMessageBox.warning(
            parent,
            TITLE,
            "The newest mission for this turn is from another playthrough of this "
            "campaign. Press Take Off to make a new one, then export.",
        )
        return
    except Exception:
        logging.exception("DKS export failed")
        QMessageBox.critical(
            parent, TITLE, "The export failed. Show logs (Help menu) has the details."
        )
        return
    QMessageBox.information(
        parent,
        TITLE,
        f"Saved the copy to:\n{target}\n\n"
        f"Made from {source.name}.\n"
        f"{report.player_flights} player flights. "
        f"{report.sites_removed} enemy groups you have not found were left out.\n\n"
        "Import this copy into Digital Kneeboard Simulator. Do not host it: it has "
        "no scripts.",
    )
