"""Pick a ground-movement destination on the main map (§131).

Adapted from juanjux/dcs-escalation qt_ui/widgets/map/grounddestination.py
(#578, #801; LGPL-3.0). The pick only fills the dialog's coordinates; the
dialog still previews and sends. Missile-site targeting is not ported.
"""

from __future__ import annotations

import json
import logging
import math
from typing import Callable, TYPE_CHECKING, Union

import numpy as np
import shapely
from dcs import Point
from dcs.mapping import LatLng
from pyproj import Transformer
from PySide6.QtCore import QEvent, QEventLoop, QObject, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QDialog, QWidget
from shiboken6 import isValid

from game.groundmovement.journey import GroundPosition
from game.groundmovement.terrain import movement_landmap

if TYPE_CHECKING:
    from game import Game
    from game.groundmovement.base import BaseMovementPreview
    from game.groundmovement.planning import ArmorMovementPreview
    from qt_ui.widgets.map.QLiberationMap import QLiberationMap

RoutePreviewer = Callable[
    [GroundPosition], Union["ArmorMovementPreview", "BaseMovementPreview"]
]


def movement_mask_rings(game: Game) -> list[list[list[float]]] | None:
    """Lat/lon rings that shade everything but drivable land (even-odd fill)."""
    theater = game.theater
    mask = movement_landmap(theater)
    if mask is None or mask is theater.landmap:
        return None
    rings = shapely.get_rings(shapely.get_parts(mask.inclusion_zones))
    xy, indices = shapely.get_coordinates(rings, return_index=True)
    project = Transformer.from_crs(
        theater.terrain.projection_parameters.to_crs(), "EPSG:4326"
    )
    lat, lng = project.transform(xy[:, 0], xy[:, 1])
    coordinates = np.column_stack((lat, lng)).round(6)
    south, west = coordinates.min(axis=0) - 0.1
    north, east = coordinates.max(axis=0) + 0.1
    outer = [[south, west], [north, west], [north, east], [south, east]]
    return [
        outer,
        *(
            ring.tolist()
            for ring in np.split(coordinates, np.flatnonzero(np.diff(indices)) + 1)
        ),
    ]


class GroundDestinationBridge(QObject):
    """The page's only way into the campaign while picking. It never dispatches."""

    connected = Signal()

    def __init__(
        self,
        game: Game,
        origin: Point,
        name: str,
        preview: RoutePreviewer,
        choose: Callable[[LatLng], None],
        cancel: Callable[[], None],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.game = game
        self.turn = game.turn
        self.origin = origin
        self.name = name
        self.calculate = preview
        self.choose = choose
        self.cancel = cancel
        self.closed = False

    @Slot()
    def ready(self) -> None:
        if not self.closed:
            self.connected.emit()

    @Slot(result=str)
    def initial(self) -> str:
        at = self.origin.latlng()
        data: dict[str, object] = {
            "origin": {"lat": at.lat, "lng": at.lng},
            "name": self.name,
        }
        mask = movement_mask_rings(self.game)
        if mask is not None:
            data["movement_mask"] = mask
        return json.dumps(data, separators=(",", ":"))

    def evaluate(self, lat: float, lng: float) -> dict[str, object]:
        if self.closed:
            raise ValueError("The destination picker is closed")
        if self.game.turn != self.turn:
            raise ValueError("The turn changed. Close and reopen the window")
        if not (math.isfinite(lat) and math.isfinite(lng)) or not (
            -90 <= lat <= 90 and -180 <= lng <= 180
        ):
            raise ValueError("Invalid latitude or longitude")
        point = Point.from_latlng(LatLng(lat, lng), self.game.theater.terrain)
        result = self.calculate(GroundPosition(point.x, point.y))

        def coordinates(position: GroundPosition) -> dict[str, float]:
            at = Point(position.x, position.z, self.game.theater.terrain).latlng()
            return {"lat": at.lat, "lng": at.lng}

        return {
            "valid": True,
            "position": {"lat": lat, "lng": lng},
            "road_distance_m": result.road_distance_m,
            "offroad_distance_m": result.offroad_distance_m,
            "arrival_in_turns": result.arrival_in_turns,
            "segments": [
                {
                    "start": coordinates(segment.start),
                    "end": coordinates(segment.end),
                    "on_road": segment.on_road,
                }
                for segment in result.route.segments
            ],
        }

    @Slot(float, float, result=str)
    def preview(self, lat: float, lng: float) -> str:
        try:
            return json.dumps(self.evaluate(lat, lng))
        except (ValueError, PermissionError) as exc:
            return json.dumps({"valid": False, "error": str(exc)})
        except Exception:
            logging.exception("Cannot preview the ground destination")
            return json.dumps(
                {"valid": False, "error": "Could not calculate this route"}
            )

    @Slot(float, float, result=str)
    def pick(self, lat: float, lng: float) -> str:
        # Revalidate at click time, even if the hover preview was valid.
        response = self.preview(lat, lng)
        if json.loads(response)["valid"]:
            self.closed = True
            self.choose(LatLng(lat, lng))
        return response

    @Slot()
    def dismiss(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.cancel()


def main_window() -> QWidget:
    for widget in QApplication.topLevelWidgets():
        if hasattr(widget, "map_panel"):
            return widget
    raise RuntimeError("The main campaign map is unavailable")


class GroundDestinationPicker(QObject):
    """Lend the main map to a movement window until a point is picked or Escape."""

    def __init__(
        self,
        game: Game,
        origin: Point,
        name: str,
        preview: RoutePreviewer,
        owner: QWidget,
    ) -> None:
        super().__init__()
        self.owner = owner
        self.window = main_window()
        view = getattr(self.window, "map_panel").map_view
        if view is None:
            raise RuntimeError("The main map is closed while a mission runs")
        self.map: QLiberationMap = view
        self.selected: LatLng | None = None
        self.loop = QEventLoop(self)
        self.finished = False
        self.closing: set[QObject] = set()
        self.error: str | None = None
        self.bridge = GroundDestinationBridge(
            game, origin, name, preview, self.choose, self.reject, self
        )
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.connection_failed)
        self.bridge.connected.connect(self.timeout.stop)
        self.owner.destroyed.connect(self.reject)

    def exec(self) -> QDialog.DialogCode:
        hidden: list[QDialog] = []
        disabled: list[QWidget] = []
        actions = [a for a in self.window.findChildren(QAction) if a.isEnabled()]
        focus = QApplication.focusWidget()
        escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), self.window)
        escape.setContext(Qt.ShortcutContext.WindowShortcut)
        escape.activated.connect(self.reject)
        self.window.installEventFilter(self)
        self.owner.installEventFilter(self)
        from qt_ui.windows.GameUpdateSignal import GameUpdateSignal

        signals = GameUpdateSignal.get_instance()
        signals.gameupdated.connect(self.reject)
        try:
            for action in actions:
                action.setEnabled(False)
            # Disable the map's siblings, not the map: pan and zoom still work,
            # nothing else in the campaign can change while picking.
            child: QWidget = self.map
            while child is not self.window:
                container = child.parentWidget()
                if container is None:
                    raise RuntimeError("The main campaign map is unavailable")
                for sibling in container.findChildren(
                    QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
                ):
                    if sibling is not child and not sibling.isWindow():
                        if sibling.isEnabled():
                            disabled.append(sibling)
                            sibling.setEnabled(False)
                child = container
            # Base and site menus are not always parented to the main window,
            # so hide every open dialog, not only the main window's children.
            for widget in QApplication.topLevelWidgets():
                if isinstance(widget, QDialog) and widget.isVisible():
                    hidden.append(widget)
                    widget.hide()
            self.timeout.start(10000)
            self.map.begin_ground_selection(self.bridge)
            self.map.setFocus()
            if not self.finished:
                self.loop.exec()
        finally:
            self.bridge.closed = True
            self.timeout.stop()
            if isValid(self.map):
                self.map.end_ground_selection(self.bridge)
            if isValid(escape):
                escape.setEnabled(False)
                escape.deleteLater()
            if isValid(self.window):
                self.window.removeEventFilter(self)
            if isValid(self.owner):
                self.owner.removeEventFilter(self)
            if isValid(signals):
                signals.gameupdated.disconnect(self.reject)
            for action in actions:
                if isValid(action):
                    action.setEnabled(True)
            for widget in disabled:
                if isValid(widget):
                    widget.setEnabled(True)
            if isValid(self.window) and self.window.isVisible():
                for dialog in hidden:
                    if isValid(dialog) and dialog not in self.closing:
                        dialog.show()
                if isValid(self.owner) and self.owner.isVisible():
                    self.owner.raise_()
                    self.owner.activateWindow()
                if focus is not None and isValid(focus):
                    focus.setFocus()
        if self.error:
            raise RuntimeError(self.error)
        return (
            QDialog.DialogCode.Accepted
            if self.selected is not None
            else QDialog.DialogCode.Rejected
        )

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Close:
            self.closing.add(watched)
            self.reject()
        return False

    def reject(self) -> None:
        self.finished = True
        self.bridge.closed = True
        self.loop.quit()

    def connection_failed(self) -> None:
        self.error = "The main map did not respond. Close and reopen the window"
        self.reject()

    def choose(self, position: LatLng) -> None:
        self.selected = position
        # Let WebChannel return the click response before releasing this bridge.
        QTimer.singleShot(0, self, self.reject)
