import logging
import traceback
import webbrowser
from datetime import date
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QIcon, QAction, QGuiApplication, QActionGroup
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import qt_ui.uiconstants as CONST
from game import Game, VERSION, persistency, Migrator
from game.ato import Flight
from game.ato.flighttype import FlightType
from game.debriefing import Debriefing
from game.game import TurnState
from game.layout import LAYOUTS
from game.server import EventStream, GameContext
from game.server.dependencies import QtCallbacks, QtContext
from game.theater import ControlPoint, MissionTarget, TheaterGroundObject
from game.theater.controlpoint import (
    motorpools_inside_capture_zone,
    ground_objects_beside_an_enemy_base,
)
from qt_ui import liberation_install
from qt_ui.dialogs import Dialog
from qt_ui.models import GameModel
from qt_ui.simcontroller import SimController
from qt_ui.uiconstants import URLS
from qt_ui.uiflags import UiFlags
from qt_ui.uncaughtexceptionhandler import UncaughtExceptionHandler
from qt_ui.widgets.QTopPanel import QTopPanel
from qt_ui.widgets.ato import QAirTaskingOrderPanel
from qt_ui.widgets.atotimeline import AtoTimeline
from qt_ui.widgets.flightpanel import FlightPanel
from qt_ui.widgets.map.QLiberationMap import QLiberationMap
from qt_ui.widgets.map.mappanel import MapPanel
from qt_ui.widgets.missionstatuspanel import MissionStatusPanel
from qt_ui.windows.GameUpdateSignal import GameUpdateSignal
from qt_ui.windows.QDebriefingWindow import QDebriefingWindow
from qt_ui.windows.basemenu.QBaseMenu2 import QBaseMenu2
from qt_ui.windows.groundobject.QGroundObjectMenu import QGroundObjectMenu
from qt_ui.windows.infos.QInfoPanel import QInfoPanel
from qt_ui.windows.kneeboards.QCustomKneeboardsWindow import QCustomKneeboardsWindow
from qt_ui.windows.logs.QLogsWindow import QLogsWindow
from qt_ui.windows.newgame.QNewGameWizard import NewGameWizard
from qt_ui.windows.notes.QNotesWindow import QNotesWindow
from qt_ui.windows.preferences.QLiberationPreferencesWindow import (
    QLiberationPreferencesWindow,
)
from qt_ui.windows.settings.QSettingsWindow import QSettingsWindow
from qt_ui.windows.stats.QStatsWindow import QStatsWindow
from qt_ui.windows.PilotProfilesDialog import PilotProfilesDialog
from qt_ui.windows.SquadronStandardsDialog import SquadronStandardsDialog
from qt_ui.windows.whatsnew.QWhatsNewWindow import QWhatsNewWindow
from qt_ui.windows.targetpriorities.QTargetPrioritiesWindow import (
    QTargetPrioritiesWindow,
)


class QLiberationWindow(QMainWindow):
    new_package_signal = Signal(MissionTarget)
    new_interdiction_package_signal = Signal(MissionTarget)
    tgo_info_signal = Signal(TheaterGroundObject)
    control_point_info_signal = Signal(ControlPoint)
    select_flight_signal = Signal(Flight)

    def __init__(self, game: Game | None, ui_flags: UiFlags) -> None:
        super().__init__()

        self._uncaught_exception_handler = UncaughtExceptionHandler(self)

        self.game = game
        self.sim_controller = SimController(self.game)
        self.sim_controller.sim_update.connect(EventStream.put_nowait)
        self.game_model = GameModel(game, self.sim_controller)
        GameContext.set_model(self.game_model)
        self.new_package_signal.connect(
            lambda target: Dialog.open_new_package_dialog(target, parent=self)
        )
        # Right-click an enemy supply route -> open the package dialog pre-selected on
        # Armed Recon (the convoy-interdiction frag, §35).
        self.new_interdiction_package_signal.connect(
            lambda target: Dialog.open_new_package_dialog(
                target, default_task=FlightType.ARMED_RECON, parent=self
            )
        )
        self.tgo_info_signal.connect(self.open_tgo_info_dialog)
        self.control_point_info_signal.connect(self.open_control_point_info_dialog)
        self.select_flight_signal.connect(self.on_select_flight)
        QtContext.set_callbacks(
            QtCallbacks(
                lambda target: self.new_package_signal.emit(target),
                lambda target: self.new_interdiction_package_signal.emit(target),
                lambda tgo: self.tgo_info_signal.emit(tgo),
                lambda cp: self.control_point_info_signal.emit(cp),
                lambda flight: self.select_flight_signal.emit(flight),
            )
        )
        Dialog.set_game(self.game_model)
        self.ato_panel = QAirTaskingOrderPanel(self.game_model)
        self.info_panel = QInfoPanel(self.game)
        self.timeline = AtoTimeline(self.game_model)
        self.timeline.flight_selected.connect(self.ato_panel.select_flight_on_map)
        self.timeline.package_opened.connect(self.ato_panel.open_package)
        self.timeline.plan_changed.connect(
            self.ato_panel.package_panel.filter_bar.refresh
        )
        self.timeline.warning_count_changed.connect(self._set_timeline_title)
        self.ato_panel.package_selected.connect(self.timeline.set_selected_package)
        self.flight_panel = FlightPanel(
            self.game_model,
            self.ato_panel.selected_flight,
            self.timeline.early_warnings,
        )
        self.flight_panel.tot_requested.connect(self.timeline.request_tot)
        self.ato_panel.flight_panel.flight_changed.connect(
            self.flight_panel.refresh_soon
        )
        panel_button = self.ato_panel.flight_panel.panel_button
        panel_button.setChecked(self.flight_panel.switched_on)
        panel_button.toggled.connect(self.flight_panel.set_switched_on)
        self.flight_panel.hidden.connect(lambda: panel_button.setChecked(False))
        # The strip under the map: the Info Panel and the timeline share it (§142).
        self.lower_tabs = QTabWidget()
        self.lower_tabs.addTab(self.timeline, "Timeline")
        self.lower_tabs.addTab(self.info_panel, "Info")
        self.map_panel = MapPanel(
            lambda: QLiberationMap(self.game_model, ui_flags.dev_ui_webserver, self)
        )

        self.setGeometry(300, 100, 270, 100)
        self.updateWindowTitle()
        self.setWindowIcon(QIcon("./resources/icon.png"))
        self.statusBar().showMessage("Ready")

        self.initUi(ui_flags)
        self.initActions()
        self.initToolbar()
        self.initMenuBar()
        self.connectSignals()

        # Default to maximized on the main display if we don't have any persistent
        # configuration.
        screen = QGuiApplication.primaryScreen().availableSize()
        self.setGeometry(0, 0, screen.width(), screen.height())
        self.setWindowState(Qt.WindowState.WindowMaximized)

        # But override it with the saved configuration if it exists.
        self._restore_window_geometry()

        if self.game is None:
            last_save_file = liberation_install.get_last_save_file()
            if last_save_file:
                logging.info("Loading last saved game : " + str(last_save_file))
                game = persistency.load_game(last_save_file)
                game = self.migrate_game(game, last_save_file)
                self.onGameGenerated(game)
                self.updateWindowTitle(last_save_file if game else None)
            else:
                logging.info("No existing save game")
        else:
            self.onGameGenerated(self.game)

    def initUi(self, ui_flags: UiFlags) -> None:
        hbox = QSplitter(Qt.Orientation.Horizontal)
        vbox = QSplitter(Qt.Orientation.Vertical)
        hbox.addWidget(self.ato_panel)
        hbox.addWidget(vbox)
        hbox.addWidget(self.flight_panel)
        hbox.setCollapsible(2, False)
        # The map gives up the width when the flight panel opens.
        hbox.setStretchFactor(1, 1)
        vbox.addWidget(self.map_panel)
        vbox.addWidget(self.lower_tabs)

        # Will make the ATO sidebar as small as necessary to fit the content. In
        # practice this means it is sized by the hints in the panel.
        hbox.setSizes([1, 10000000])
        vbox.setSizes([600, 100])

        self.top_panel = QTopPanel(self.game_model, self.sim_controller, ui_flags)
        self.top_panel.mission_launched.connect(self.begin_mission)
        vbox = QVBoxLayout()
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.addWidget(self.top_panel)
        vbox.addWidget(hbox)

        central_widget = QWidget()
        central_widget.setLayout(vbox)
        self.setCentralWidget(central_widget)

    def _set_timeline_title(self, warnings: int) -> None:
        index = self.lower_tabs.indexOf(self.timeline)
        plural = "" if warnings == 1 else "s"
        title = f"Timeline ({warnings} warning{plural})" if warnings else "Timeline"
        self.lower_tabs.setTabText(index, title)

    def connectSignals(self):
        GameUpdateSignal.get_instance().gameupdated.connect(self.setGame)
        GameUpdateSignal.get_instance().debriefingReceived.connect(self.onDebriefing)
        GameUpdateSignal.get_instance().game_state_changed.connect(self.onEndGame)

    def initActions(self):
        self.newGameAction = QAction("&New Game", self)
        self.newGameAction.setIcon(QIcon(CONST.ICONS["New"]))
        self.newGameAction.triggered.connect(self.newGame)
        self.newGameAction.setShortcut("CTRL+N")

        self.openAction = QAction("&Open", self)
        self.openAction.setIcon(QIcon(CONST.ICONS["Open"]))
        self.openAction.triggered.connect(self.openFile)
        self.openAction.setShortcut("CTRL+O")

        self.saveGameAction = QAction("&Save", self)
        self.saveGameAction.setIcon(QIcon(CONST.ICONS["Save"]))
        self.saveGameAction.triggered.connect(self.saveGame)
        self.saveGameAction.setShortcut("CTRL+S")

        self.saveAsAction = QAction("Save &As", self)
        self.saveAsAction.setIcon(QIcon(CONST.ICONS["Save"]))
        self.saveAsAction.triggered.connect(self.saveGameAs)
        self.saveAsAction.setShortcut("CTRL+A")

        self.showAboutDialogAction = QAction("&About DCS Retribution", self)
        self.showAboutDialogAction.setIcon(QIcon.fromTheme("help-about"))
        self.showAboutDialogAction.triggered.connect(self.showAboutDialog)

        self.showLiberationPrefDialogAction = QAction("&Preferences", self)
        self.showLiberationPrefDialogAction.setIcon(QIcon.fromTheme("help-about"))
        self.showLiberationPrefDialogAction.triggered.connect(self.showLiberationDialog)

        self.squadronStandardsAction = QAction("Squadron &standards...", self)
        self.squadronStandardsAction.triggered.connect(self.showSquadronStandardsDialog)

        self.openDiscordAction = QAction("&Discord Server", self)
        self.openDiscordAction.setIcon(CONST.ICONS["Discord"])
        self.openDiscordAction.triggered.connect(
            lambda: webbrowser.open_new_tab(
                "https://" + "discord.gg" + "/" + "b4x34Bg" + "4We"
            )
        )

        self.openGithubAction = QAction("&Github Repo", self)
        self.openGithubAction.setIcon(CONST.ICONS["Github"])
        self.openGithubAction.triggered.connect(
            lambda: webbrowser.open_new_tab(URLS["Repository"])
        )

        self.ukraineAction = QAction("&Ukraine", self)
        self.ukraineAction.setIcon(CONST.ICONS["Ukraine"])
        self.ukraineAction.triggered.connect(
            lambda: webbrowser.open_new_tab("https://shdwp.github.io/ukraine/")
        )

        self.openLogsAction = QAction("Show &logs", self)
        self.openLogsAction.triggered.connect(self.showLogsDialog)

        self.openSettingsAction = QAction("Settings", self)
        self.openSettingsAction.setIcon(CONST.ICONS["Settings"])
        self.openSettingsAction.triggered.connect(self.showSettingsDialog)

        self.openStatsAction = QAction("Stats", self)
        self.openStatsAction.setIcon(CONST.ICONS["Statistics"])
        self.openStatsAction.triggered.connect(self.showStatsDialog)

        self.openNotesAction = QAction("Notes", self)
        self.openNotesAction.setIcon(CONST.ICONS["Notes"])
        self.openNotesAction.triggered.connect(self.showNotesDialog)

        self.openCustomKneeboardsAction = QAction("Kneeboards", self)
        self.openCustomKneeboardsAction.setIcon(CONST.ICONS["Notes"])
        self.openCustomKneeboardsAction.triggered.connect(
            self.showCustomKneeboardsDialog
        )

        # Deliberately outside enable_game_actions: this describes the build, not
        # the campaign, so it is readable before a save is open.
        self.openTargetPrioritiesAction = QAction("Target Priorities", self)
        self.openTargetPrioritiesAction.setIcon(CONST.ICONS["Generator"])
        self.openTargetPrioritiesAction.triggered.connect(
            self.showTargetPrioritiesDialog
        )
        # §97: the lifetime logbook describes the pilot, not the campaign, so it
        # stays outside enable_game_actions like What's New below.
        self.openPilotLogbookAction = QAction("Pilot Logbook", self)
        self.openPilotLogbookAction.setIcon(CONST.ICONS["Hangar"])
        self.openPilotLogbookAction.triggered.connect(self.showPilotLogbookDialog)

        self.openWhatsNewAction = QAction("What's New", self)
        self.openWhatsNewAction.setIcon(CONST.ICONS["What's New"])
        self.openWhatsNewAction.triggered.connect(self.showWhatsNewDialog)

        self.importTemplatesAction = QAction("Import Layouts", self)
        self.importTemplatesAction.triggered.connect(self.import_templates)

        self.exportFootholdAction = QAction("Export to Foothold", self)
        self.exportFootholdAction.setToolTip(
            "Write this campaign into Leka's Foothold mission for its map"
        )
        self.exportFootholdAction.triggered.connect(self.exportFootholdMission)
        self.exportDksAction = QAction("Export for DKS", self)
        self.exportDksAction.setToolTip(
            "Save a copy of this turn's mission to import into Digital Kneeboard "
            "Simulator"
        )
        self.exportDksAction.triggered.connect(self.exportForDks)
        self.uploadDksAction = QAction("Upload to DKS", self)
        self.uploadDksAction.setToolTip(
            "Make this turn's player flights as a package on the Digital Kneeboard "
            "Simulator site"
        )
        self.uploadDksAction.triggered.connect(self.uploadToDks)
        self.updateFootholdAction = QAction("Update Foothold Missions", self)
        self.updateFootholdAction.triggered.connect(self.updateFootholdMissions)

        self.copyAiConnectLinkAction = QAction("Copy AI connect link", self)
        self.copyAiConnectLinkAction.triggered.connect(self.copy_ai_connect_link)

        self.enable_game_actions(False)

    def enable_game_actions(self, enabled: bool):
        self.openSettingsAction.setVisible(enabled)
        self.openStatsAction.setVisible(enabled)
        self.openNotesAction.setVisible(enabled)
        self.openCustomKneeboardsAction.setVisible(enabled)

        # Also Disable SaveAction to prevent Keyboard Shortcut
        self.saveGameAction.setEnabled(enabled)
        self.saveGameAction.setVisible(enabled)
        self.saveAsAction.setEnabled(enabled)
        self.saveAsAction.setVisible(enabled)
        self.exportFootholdAction.setEnabled(enabled)
        self.exportFootholdAction.setVisible(enabled)
        self.exportDksAction.setEnabled(enabled)
        self.exportDksAction.setVisible(enabled)
        self.uploadDksAction.setEnabled(enabled)
        self.uploadDksAction.setVisible(enabled)

    def initToolbar(self):
        # One toolbar, grouped by verb — campaign file, then the windows you
        # open during a turn.
        #
        # This replaces three separate toolbars, one of which held Discord,
        # Github and Ukraine: community links were carrying the same visual
        # weight as Settings and the campaign controls. They are unchanged in
        # the Help menu, which is where a link belongs.
        self.tool_bar = self.addToolBar("Main")
        # Toolbars need an object name or saveState()/restoreState() cannot
        # restore them and Qt warns on every close.
        self.tool_bar.setObjectName("MainToolBar")
        self.tool_bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        self.tool_bar.addAction(self.newGameAction)
        self.tool_bar.addAction(self.openAction)
        self.tool_bar.addAction(self.saveGameAction)
        self.tool_bar.addAction(self.exportFootholdAction)
        self.tool_bar.addSeparator()
        self.tool_bar.addAction(self.openSettingsAction)
        self.tool_bar.addAction(self.openStatsAction)
        self.tool_bar.addAction(self.openNotesAction)
        self.tool_bar.addAction(self.openCustomKneeboardsAction)
        self.tool_bar.addSeparator()
        self.tool_bar.addAction(self.openTargetPrioritiesAction)
        self.tool_bar.addAction(self.openPilotLogbookAction)
        self.tool_bar.addAction(self.openWhatsNewAction)

    def initMenuBar(self):
        self.menu = self.menuBar()

        file_menu = self.menu.addMenu("&File")
        file_menu.addAction(self.newGameAction)
        file_menu.addAction(self.openAction)
        file_menu.addSeparator()
        file_menu.addAction(self.saveGameAction)
        file_menu.addAction(self.saveAsAction)
        file_menu.addAction(self.uploadDksAction)
        file_menu.addAction(self.exportDksAction)
        file_menu.addAction(self.exportFootholdAction)
        file_menu.addAction(self.updateFootholdAction)
        file_menu.addSeparator()
        file_menu.addAction(self.showLiberationPrefDialogAction)
        file_menu.addAction(self.squadronStandardsAction)
        file_menu.addSeparator()
        file_menu.addAction("E&xit", self.close)

        tools_menu = self.menu.addMenu("&Developer tools")
        tools_menu.addAction(self.importTemplatesAction)
        tools_menu.addAction(self.copyAiConnectLinkAction)

        help_menu = self.menu.addMenu("&Help")
        help_menu.addAction(self.openDiscordAction)
        help_menu.addAction(self.openGithubAction)
        help_menu.addAction(self.ukraineAction)
        help_menu.addAction(
            "&Releases", lambda: webbrowser.open_new_tab(URLS["Releases"])
        )
        help_menu.addAction(
            "&Online Manual", lambda: webbrowser.open_new_tab(URLS["Manual"])
        )
        help_menu.addAction(
            "&ED Forum Thread", lambda: webbrowser.open_new_tab(URLS["ForumThread"])
        )
        help_menu.addAction(
            "Report an &issue", lambda: webbrowser.open_new_tab(URLS["Issues"])
        )
        help_menu.addAction(self.openLogsAction)

        help_menu.addSeparator()
        help_menu.addAction(self.showAboutDialogAction)

    @staticmethod
    def make_display_rule_action(
        display_rule, group: Optional[QActionGroup] = None
    ) -> QAction:
        def make_check_closure():
            def closure():
                display_rule.value = action.isChecked()

            return closure

        action = QAction(f"&{display_rule.menu_text}", group)

        if display_rule.menu_text in CONST.ICONS.keys():
            action.setIcon(CONST.ICONS[display_rule.menu_text])

        action.setCheckable(True)
        action.setChecked(display_rule.value)
        action.toggled.connect(make_check_closure())
        return action

    def newGame(self):
        wizard = NewGameWizard(self)
        wizard.show()
        wizard.accepted.connect(lambda: self.onGameGenerated(wizard.generatedGame))

    def openFile(self):
        if self.game is not None and self.game.savepath:
            save_dir = self.game.savepath
        else:
            save_dir = str(persistency.save_dir())
        file = QFileDialog.getOpenFileName(
            self,
            "Select game file to open",
            dir=save_dir,
            filter="*.retribution;;*.liberation",
        )
        if file is not None and file[0] != "":
            game = persistency.load_game(file[0])
            game = self.migrate_game(game, file[0])
            self._warn_motorpool_capture_zone(game)
            GameUpdateSignal.get_instance().game_loaded.emit(game)

            self.updateWindowTitle(file[0])

    def migrate_game(self, game, path):
        if game:
            is_liberation = ".liberation" in path
            try:
                Migrator(game, is_liberation)
                return game
            except Exception as e:
                logging.exception(e)
                self.incompatible_save_popup(path)
        else:
            self.incompatible_save_popup(path)
        return None

    def incompatible_save_popup(self, path):
        relative_path = Path(path)
        QMessageBox.critical(
            self,
            "Incompatible save",
            "Incompatible save file detected, please report the issue on GitHub or Discord.\n"
            f"Make sure to include the campaign that fails to load, i.e.:\n\n{relative_path}",
        )

    def saveGame(self):
        logging.info("Saving game")

        if self.game.savepath:
            if persistency.save_game(self.game):
                liberation_install.setup_last_save_file(self.game.savepath)
                liberation_install.save_config()
            else:
                self._show_save_error(self.game.savepath)
        else:
            self.saveGameAs()

    def updateFootholdMissions(self) -> None:
        """§133: copy Leka's missions into RetLab's library; only when asked."""
        from game.servercampaign.foothold.library import (
            import_missions,
            library_dir,
            search_folders,
        )

        title = "Update Foothold Missions"
        try:
            imported = import_missions(search_folders())
        except Exception:
            logging.exception("Foothold mission import failed")
            QMessageBox.critical(
                self, title, "The update failed. Show logs (Help menu) has the details."
            )
            return
        if not imported:
            QMessageBox.information(
                self,
                title,
                "No Foothold missions found in Downloads or Saved Games\\DCS\\Missions.",
            )
            return
        lines = "\n".join(f"{i.theatre}: {i.file}" for i in imported)
        QMessageBox.information(self, title, f"Copied into {library_dir()}:\n\n{lines}")

    def exportForDks(self) -> None:
        from qt_ui.windows.dksexport import run_dks_export

        if self.game is not None:
            run_dks_export(self, self.game)

    def uploadToDks(self) -> None:
        from qt_ui.windows.dksupload import run_dks_upload

        if self.game is not None:
            run_dks_upload(self, self.game)

    def exportFootholdMission(self) -> None:
        """§133: the campaign as a mission for Leka's Foothold, from his mission."""
        from game.servercampaign.foothold.export import (
            NotAFootholdMission,
            export_foothold,
        )
        from game.servercampaign.foothold.library import library_dir, stored_mission
        from game.servercampaign.foothold.model import foothold_zones
        from game.servercampaign.foothold.options import (
            blue_airfields,
            load_options,
            save_options,
        )
        from qt_ui.windows.FootholdExportDialog import FootholdExportDialog

        if self.game is None:
            return
        title = "Export Foothold Mission"
        source = stored_mission(self.game.theater.terrain.name)
        if source is None:
            QMessageBox.information(
                self,
                title,
                f"RetLab has no Foothold mission for {self.game.theater.terrain.name}. "
                "Use File > Update Foothold Missions to copy Leka's missions in from "
                "Downloads or Saved Games\\DCS\\Missions.",
            )
            return
        campaign = self.game.campaign_name or "Campaign"
        options = load_options(library_dir(), campaign, self.game.conditions.start_time)
        blue_bases = [z.name for z in blue_airfields(foothold_zones(self.game))]
        dialog = FootholdExportDialog(self, options, blue_bases)
        if not dialog.exec():
            return
        options = dialog.options()
        save_options(library_dir(), campaign, options)
        target = QFileDialog.getSaveFileName(
            self,
            title,
            dir=str(
                persistency.mission_path_for(
                    f"Foothold - {self.game.campaign_name or 'Campaign'}.miz".replace(
                        ":", ""
                    )
                )
            ),
            filter="*.miz",
        )
        if not target[0]:
            return
        try:
            report = export_foothold(
                self.game, source, Path(target[0]), options=options
            )
        except NotAFootholdMission as error:
            QMessageBox.warning(self, title, str(error))
            return
        except Exception:
            logging.exception("Foothold export failed")
            QMessageBox.critical(
                self, title, "The export failed. Show logs (Help menu) has the details."
            )
            return
        QMessageBox.information(
            self,
            title,
            f"Saved the mission to:\n{target[0]}\n\n"
            f"Built from {source.label}.\n"
            f"{report.zones} zones, {report.fixed_groups} SAM and ground sites.",
        )

    def saveGameAs(self):
        if self.game is not None and self.game.savepath:
            save_dir = self.game.savepath
        elif self.game is not None:
            save_dir = str(persistency.suggested_save_path(self.game, date.today()))
        else:
            save_dir = str(persistency.save_dir())
        file = QFileDialog.getSaveFileName(
            self,
            "Save As",
            dir=save_dir,
            filter="*.retribution;;*.liberation",
        )
        if file[0]:
            save_path = file[0]
            if not persistency.save_game(self.game, save_path):
                self._show_save_error(save_path)
                return

            liberation_install.setup_last_save_file(save_path)
            liberation_install.save_config()
            self.updateWindowTitle(save_path)

    def _show_save_error(self, save_path: str) -> None:
        QMessageBox.critical(
            self,
            "Save failed",
            f"The campaign could not be saved to:\n\n{save_path}\n\n"
            "The currently loaded campaign has not been replaced.",
        )

    def updateWindowTitle(self, save_path: Optional[str] = None) -> None:
        """
        Window title format: DCS Retribution - vX.X.X - campaign_name - file_name
        Campaign name is shown if a game is loaded and has a campaign_name.
        File name is appended only if save_path is provided.
        """
        window_title = f"DCS Retribution - v{VERSION}"

        if self.game and self.game.campaign_name:
            window_title += f" - {self.game.campaign_name}"

        if save_path:
            file_name = Path(save_path).stem
            window_title += f" - {file_name}"

        self.setWindowTitle(window_title)

    def onGameGenerated(self, game: Game):
        logging.info("On Game generated")
        self.game = game
        self._warn_motorpool_capture_zone(game)
        self.updateWindowTitle()
        GameUpdateSignal.get_instance().game_loaded.emit(self.game)

    def _warn_motorpool_capture_zone(self, game: Optional[Game]) -> None:
        if game is None or not game.settings.motorpool_enabled:
            return
        self._warn_ground_objects_beside_an_enemy_base(game)
        violations = motorpools_inside_capture_zone(game.theater.controlpoints)
        if not violations:
            return
        # Defer so the modal lands on top of the main window rather than racing
        # window setup during the startup auto-load.
        QTimer.singleShot(
            0,
            lambda: QMessageBox.warning(
                self,
                "Motorpool placement problem",
                "These motorpools are inside their control point's 3 km capture "
                "zone, so their parked reserve vehicles will block base capture. "
                "Move each Garage_A marker outside the capture radius:\n\n"
                + "\n".join(str(v) for v in violations),
            ),
        )

    def _warn_ground_objects_beside_an_enemy_base(self, game: Game) -> None:
        violations = ground_objects_beside_an_enemy_base(game.theater.controlpoints)
        if not violations:
            return
        QTimer.singleShot(
            0,
            lambda: QMessageBox.warning(
                self,
                "Ground object placement problem",
                "These groups spawn on an enemy base's doorstep: each is nearer "
                "a hostile control point than the one that owns it. The campaign "
                "loader binds a marker by influence zone and falls back to the "
                "closest UNZONED control point, so a marker just outside a zoned "
                "base is thrown to a distant field instead. Either move the marker "
                "or widen the near base's influence zone to cover it:\n\n"
                + "\n".join(str(v) for v in violations),
            ),
        )

    def onEndGame(self, state: TurnState):
        if state == TurnState.CONTINUE:
            return

        for window in QApplication.topLevelWidgets():
            if window is not self:
                window.close()

        GameUpdateSignal.get_instance().updateGame(None)

        self.top_panel.setControls(False)

        title = "Victory!" if state == TurnState.WIN else "Defeat!"
        msgvar = "won" if state == TurnState.WIN else "lost"
        msg = f"You have {msgvar} the campaign, do you wish to start a new one?"
        result = QMessageBox.information(
            QApplication.focusWidget(),
            title,
            msg,
            QMessageBox.StandardButton.Yes,
            QMessageBox.StandardButton.No,
        )

        if result is not None and result == QMessageBox.StandardButton.Yes:
            self.newGame()

    def setGame(self, game: Optional[Game]):
        try:
            self.game = game
            if self.info_panel is not None:
                self.info_panel.setGame(game)
            self.sim_controller.set_game(game)
            self.game_model.set(self.game)
            self.game_model.init_comms_registry()
        except AttributeError:
            logging.exception("Incompatible save game")
            QMessageBox.critical(
                self,
                "Could not load save game",
                "The save game you have loaded is incompatible with this "
                "version of DCS Retribution.\n"
                "\n"
                f"{traceback.format_exc()}",
                QMessageBox.StandardButton.Ok,
            )
            GameUpdateSignal.get_instance().updateGame(None)
        finally:
            self.enable_game_actions(self.game is not None)

    def showAboutDialog(self):
        contributors = [
            "shdwp",
            "Khopa",
            "ColonelPanic",
            "RndName",
            "Roach",
            "Malakhit",
            "Wrycu",
            "calvinmorrow",
            "JohanAberg",
            "Deus",
            "SiKruger",
            "Mustang-25",
            "bgreman",
            "magwo",
            "SnappyComebacks",
            "kavinsky",
            "Schneefl0cke",
            "pbzweihander",
            "Raskil",
            "nosv1",
            "jake-lewis",
            "teamMOYA",
            "benedikt-wegmann",
            "movq",
            "bbirchnz",
            "eddiwood",
            "root0fall",
            "UKayeF",
            "Captain Cody",
            "steveveepee",
            "pedromagueija",
            "parithon",
            "TheCandianVendingMachine",
            "bwRavencl",
            "davidp57",
            "Plob",
            "Hawkmoon",
            "alrik11es",
            "Starfire13",
            "Hornet2041/Lion",
            "SgtFuzzle17",
            "Doc_of_Mur",
            "NickJZX",
            "Sith1144",
            "Raffson",
            "MetalStormGhost",
            "HolyOrangeJuice (WRL)",
            "Adecarcer",
            "pande4360",
            "zhexu14",
            "ColonelAkirNakesh",
            "Nosajthedevil",
            "kivipe",
            "Turbolious",
            "ingax01",
            "M-Chimiste",
            "tmz42",
            "Drexyl",
            "Druss99",
            "Biggus22",
            "StillClock1",
        ]
        text = (
            "<h3>DCS Retribution " + VERSION + "</h3>" + "<b>Source code : </b>"
            "<a href='https://github.com/BradySox/RetLab' style='color:white'>"
            "https://github.com/BradySox/RetLab </a>"
            + "<h4>Authors</h4>"
            + "<p>DCS Retribution is an (independent) fork of DCS Liberation, "
            "which was originally developed by <b>shdwp</b>. "
            "DCS Liberation 2.0 is a partial rewrite based on this work by <b>Khopa</b>. "
            "DCS Retribution was forked during development of "
            "DCS Liberation v6.0.0 in 2022 by <b>Raffson</b> & <b>MetalStormGhost</b>."
            "<h4>Contributors</h4>"
            + ", ".join(contributors)
            + "<h4>Special Thanks  :</h4>"
            "<b>rp-</b> <i>for the pydcs framework</i><br/>"
            "<b>Grimes (mrSkortch)</b> & <b>Speed</b> <i>for the MIST framework</i><br/>"
            "<b>Ciribob </b> <i>for the JTACAutoLase.lua script</i><br/>"
            "<b>Walder </b> <i>for the Skynet-IADS script</i><br/>"
            '<a href="https://www.flaticon.com/free-icons/bug" title="bug icons" style="color: #ffffff">Bug icons created by Freepik - Flaticon</a><br />'
            'Contains information from <a href="https://osmdata.openstreetmap.de/" style="color: #ffffff">OpenStreetMap © OpenStreetMap contributors</a>, which is made available here under the <a href="https://opendatacommons.org/licenses/odbl/1-0/" style="color: #ffffff">Open Database License (ODbL)</a>.<br />'
            '<a href="https://download.geofabrik.de/index.html/" style="color: #ffffff">OpenStreetMap Data Extracts from Geofabrik</a><br />'
            '<a href="https://www.earthdata.nasa.gov/" style="color: #ffffff">NASA EarthData</a><br />'
        )
        about = QMessageBox()
        about.setWindowTitle("About DCS Retribution")
        about.setIcon(QMessageBox.Icon.Information)
        about.setText(text)
        logging.info(about.textFormat())
        about.exec_()

    def showLiberationDialog(self):
        self.subwindow = QLiberationPreferencesWindow()
        self.subwindow.show()

    def showSquadronStandardsDialog(self) -> None:
        self.squadron_standards_dialog = SquadronStandardsDialog(self)
        self.squadron_standards_dialog.show()

    def showSettingsDialog(self) -> None:
        # Each auxiliary window keeps its own reference: sharing one `self.dialog`
        # let opening a second window drop the only reference to the first, so Qt
        # could garbage-collect and close it out from under the user.
        self.settings_dialog = QSettingsWindow(self.game)
        # Re-sync transfer visibility so RED rows follow enable_enemy_buy_sell.
        self.settings_dialog.settings_applied.connect(
            self.game_model.transfer_model.sync_game_and_visibility
        )
        self.settings_dialog.show()

    def showStatsDialog(self):
        self.stats_dialog = QStatsWindow(self.game)
        self.stats_dialog.show()

    def showNotesDialog(self):
        self.notes_dialog = QNotesWindow(self.game)
        self.notes_dialog.show()

    def showTargetPrioritiesDialog(self) -> None:
        if self.game is None:
            return
        self.target_priorities_dialog = QTargetPrioritiesWindow(self.game, self)
        self.target_priorities_dialog.show()

    def showPilotLogbookDialog(self) -> None:
        self.pilot_logbook_dialog = PilotProfilesDialog(self)
        self.pilot_logbook_dialog.show()

    def showWhatsNewDialog(self) -> None:
        self.whats_new_dialog = QWhatsNewWindow()
        self.whats_new_dialog.show()

    def showCustomKneeboardsDialog(self):
        self.kneeboards_dialog = QCustomKneeboardsWindow(self.game)
        self.kneeboards_dialog.show()

    def import_templates(self):
        LAYOUTS.import_templates()

    def copy_ai_connect_link(self) -> None:
        from game.agent import service

        url = service.connect_url()
        QGuiApplication.clipboard().setText(url)
        QMessageBox.information(
            self,
            "AI connect link copied",
            "Paste this link to an AI that can read web pages on this PC (Claude "
            'Code, for example), then tell it "review the turn". It reads the '
            "enemy's turn and reports problems. It can change red's plan only with "
            "Settings > Campaign Management > Outside AI plans red ticked.\n\n"
            "The link works until Retribution closes.\n\n" + url,
        )

    def showLogsDialog(self):
        self.logs_dialog = QLogsWindow(self)
        self.logs_dialog.show()

    def begin_mission(self) -> None:
        """Shows the mission's status where the map was, until it is accepted or aborted.

        The rest of the window is locked meanwhile, as the old modal window locked it.
        The map's video memory goes to DCS until then (row B267).
        """
        if self.game is None:
            return
        status = MissionStatusPanel(self.game, self.sim_controller)
        status.finished.connect(lambda: self._end_mission(status))
        self._set_planning_enabled(False)
        self.map_panel.release(status)

    def _end_mission(self, status: MissionStatusPanel) -> None:
        logging.info("Map rebuilt after the mission")
        self.map_panel.restore()
        status.deleteLater()
        self._set_planning_enabled(True)

    def _set_planning_enabled(self, enabled: bool) -> None:
        for widget in (
            self.menuBar(),
            self.tool_bar,
            self.ato_panel,
            self.lower_tabs,
            self.flight_panel,
            self.top_panel,
        ):
            widget.setEnabled(enabled)

    def onDebriefing(self, debrief: Debriefing):
        logging.info("On Debriefing")
        self.debriefing = QDebriefingWindow(debrief)
        self.debriefing.show()
        self.game_model.init_comms_registry()

    def open_tgo_info_dialog(self, tgo: TheaterGroundObject) -> None:
        QGroundObjectMenu(self, tgo, tgo.control_point, self.game_model).show()

    def open_control_point_info_dialog(self, cp: ControlPoint) -> None:
        self._cp_dialog = QBaseMenu2(None, cp, self.game_model)
        self._cp_dialog.show()

    def on_select_flight(self, flight: Flight) -> None:
        self.ato_panel.select_flight_on_map(flight)

    def _qsettings(self) -> QSettings:
        return QSettings("DCS Retribution", "Qt UI")

    def _restore_window_geometry(self) -> None:
        settings = self._qsettings()
        self.restoreGeometry(settings.value("geometry"))
        self.restoreState(settings.value("windowState"))

    def _save_window_geometry(self) -> None:
        settings = self._qsettings()
        settings.setValue("geometry", self.saveGeometry())
        settings.setValue("windowState", self.saveState())

    def closeEvent(self, event: QCloseEvent) -> None:
        result = QMessageBox.question(
            self,
            "Quit Retribution?",
            "Would you like to save before quitting?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if result in [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No]:
            if result == QMessageBox.StandardButton.Yes:
                self.saveGame()
            self._save_window_geometry()
            super().closeEvent(event)
            self.dialog = None
            self.debriefing = None
            for window in QApplication.topLevelWidgets():
                window.close()
        else:
            event.ignore()
