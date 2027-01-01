from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

from PySide6.QtCore import QFile, QIODevice, QUrl
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

from game.server.security import ApiKeyManager
from game.server.settings import ServerSettings
from qt_ui.liberation_install import server_port
from qt_ui.models import GameModel

if TYPE_CHECKING:
    from qt_ui.widgets.map.grounddestination import GroundDestinationBridge


class LoggingWebPage(QWebEnginePage):
    def javaScriptConsoleMessage(
        self,
        level: QWebEnginePage.JavaScriptConsoleMessageLevel,
        message: str,
        line_number: int,
        source: str,
    ) -> None:
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            logging.error(message)
        elif level == QWebEnginePage.JavaScriptConsoleMessageLevel.WarningMessageLevel:
            logging.warning(message)
        else:
            logging.info(message)


class QLiberationMap(QWebEngineView):
    def __init__(self, game_model: GameModel, dev: bool, parent) -> None:
        super().__init__(parent)
        self.game_model = game_model
        self._ground_bridge: GroundDestinationBridge | None = None
        self._ground_channel: QWebChannel | None = None
        self._ground_session: str | None = None
        self.setMinimumSize(800, 600)

        self.page = LoggingWebPage(self)
        # Required to allow "cross-origin" access from file:// scoped canvas.html to the
        # localhost HTTP backend.
        self.page.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        self.page.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True
        )

        # The coordinate picker copies through execCommand, which needs this.
        self.page.settings().setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True
        )

        if dev:
            url = QUrl("http://localhost:3000")
        else:
            build = Path("client/build").resolve()
            ApiKeyManager.check_map_client(build)
            url = QUrl.fromLocalFile(str(build / "index.html"))
        server_settings = ServerSettings.get(server_port())
        host = server_settings.server_bind_address
        if host.startswith("::"):
            host = f"[{host}]"
        port = server_settings.server_port
        # The key is how the page proves its requests are the map's own.
        url.setQuery(f"server={host}:{port}&key={ApiKeyManager.MAP_KEY}")
        self.page.load(url)
        self.setPage(self.page)

    # Adapted from juanjux/dcs-escalation (#578; LGPL-3.0). A fresh channel and
    # session id per pick, so a late answer from an old pick is ignored.
    def begin_ground_selection(self, bridge: GroundDestinationBridge) -> None:
        if self._ground_bridge is not None:
            raise RuntimeError("A destination is already being picked")
        library = QFile(":/qtwebchannel/qwebchannel.js")
        if not library.open(QIODevice.OpenModeFlag.ReadOnly):
            raise RuntimeError("Qt WebChannel is unavailable")
        source = bytes(library.readAll().data()).decode("utf-8")
        library.close()
        self._ground_bridge = bridge
        self._ground_session = str(uuid4())
        self._ground_channel = QWebChannel(self.page)
        self._ground_channel.registerObject("groundDestination", bridge)
        self.page.setWebChannel(self._ground_channel)
        self.loadStarted.connect(bridge.dismiss)
        self.renderProcessTerminated.connect(bridge.dismiss)
        session = json.dumps(self._ground_session)
        self.page.runJavaScript(
            source + "\nwindow.groundDestinationSession = " + session + ";"
            "new QWebChannel(qt.webChannelTransport, function(channel) {"
            f"if (window.groundDestinationSession !== {session}) return;"
            "const bridge = channel.objects.groundDestination;"
            "if (!window.groundDestinationModeReady) { bridge.dismiss(); return; }"
            "window.dispatchEvent(new CustomEvent('ground-destination-start',"
            f"{{detail: {{id: {session}, bridge: bridge}}}}));"
            "});"
        )

    def end_ground_selection(self, bridge: GroundDestinationBridge) -> None:
        if self._ground_bridge is not bridge:
            return
        session = json.dumps(self._ground_session)
        self.page.runJavaScript(
            f"if (window.groundDestinationSession === {session}) {{"
            "window.groundDestinationSession = null;"
            "window.dispatchEvent(new CustomEvent('ground-destination-end',"
            f"{{detail: {{id: {session}}}}}));}}"
        )
        self.loadStarted.disconnect(bridge.dismiss)
        self.renderProcessTerminated.disconnect(bridge.dismiss)
        self.page.setWebChannel(None)  # type: ignore[arg-type]
        if self._ground_channel is not None:
            self._ground_channel.deregisterObject(bridge)
            self._ground_channel.deleteLater()
        self._ground_bridge = None
        self._ground_channel = None
        self._ground_session = None
