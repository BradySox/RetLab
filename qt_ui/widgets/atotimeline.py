"""The Timeline tab under the map: one bar per blue package (§142)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any, Optional

from PySide6.QtCore import QEvent, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QHelpEvent, QMouseEvent, QPainter, QPolygon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from game.ato.flight import Flight
from game.ato.package import Package
from game.ato.prerequisites import package_name
from game.ato.timeline import PackageBar, apply_tot_moves, build_timeline, tot_moves
from game.server import EventStream
from game.sim import GameUpdateEvents
from qt_ui.models import GameModel
from qt_ui.theme.tokens import RETRIBUTION_DARK as COLORS

LABEL_WIDTH = 250
ROW_HEIGHT = 18
AXIS_HEIGHT = 18
MARGIN = 12
WARNINGS_WIDTH = 330
POLL_MS = 500
TICKS = [timedelta(minutes=m) for m in (5, 10, 20, 30, 60, 120)]
MIN_TICK_PX = 60


def bar_title(bar: PackageBar) -> str:
    return f"{bar.package.package_description} {package_name(bar.package)}"


class TimeAxis:
    """Maps planned times to pixels. Support orbits do not stretch it."""

    def __init__(self, bars: list[PackageBar], width: int) -> None:
        timed = [b for b in bars if not b.is_support] or bars
        self.start = min(b.start for b in bars).replace(second=0, microsecond=0)
        self.end = max(b.end for b in timed)
        self.left = LABEL_WIDTH
        self.right = max(width - MARGIN, LABEL_WIDTH + 1)

    def x(self, when: datetime) -> int:
        share = (when - self.start) / max(self.end - self.start, timedelta(minutes=1))
        return self.left + round(min(max(share, 0), 1) * (self.right - self.left))

    def ticks(self) -> list[datetime]:
        fits = (self.right - self.left) // MIN_TICK_PX or 1
        step = next(
            (t for t in TICKS if (self.end - self.start) / t <= fits), TICKS[-1]
        )
        midnight = self.start.replace(hour=0, minute=0)
        tick = midnight - (midnight - self.start) // step * step
        ticks = []
        while tick <= self.end:
            if tick >= self.start:
                ticks.append(tick)
            tick += step
        return ticks


class AxisHeader(QWidget):
    """The clock along the top. Outside the scroll area, so it stays in view."""

    def __init__(self) -> None:
        super().__init__()
        self.axis: Optional[TimeAxis] = None
        self.setFixedHeight(AXIS_HEIGHT)

    def paintEvent(self, _event: Any) -> None:
        if self.axis is None:
            return
        painter = QPainter(self)
        painter.setPen(QColor(COLORS.text_dim))
        for tick in self.axis.ticks():
            x = self.axis.x(tick)
            box = QRect(x - 30, 0, 60, AXIS_HEIGHT)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, f"{tick:%H:%M}")


class TimelineCanvas(QWidget):
    package_clicked = Signal(object)
    package_double_clicked = Signal(object)
    axis_changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.bars: list[PackageBar] = []
        self.selected: Optional[Package] = None

    def set_bars(self, bars: list[PackageBar]) -> None:
        self.bars = bars
        self.setMinimumHeight(max(len(bars), 1) * ROW_HEIGHT)
        self.axis_changed.emit(self.axis())
        self.update()

    def set_selected(self, package: Optional[Package]) -> None:
        self.selected = package
        self.update()

    def axis(self) -> Optional[TimeAxis]:
        return TimeAxis(self.bars, self.width()) if self.bars else None

    def sizeHint(self) -> QSize:
        return QSize(LABEL_WIDTH * 3, max(len(self.bars), 1) * ROW_HEIGHT)

    def resizeEvent(self, _event: Any) -> None:
        self.axis_changed.emit(self.axis())

    def bar_at(self, y: float) -> Optional[PackageBar]:
        row = int(y) // ROW_HEIGHT
        return self.bars[row] if 0 <= row < len(self.bars) else None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        bar = self.bar_at(event.position().y())
        if bar is not None and event.button() == Qt.MouseButton.LeftButton:
            self.package_clicked.emit(bar.package)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        bar = self.bar_at(event.position().y())
        if bar is not None and event.button() == Qt.MouseButton.LeftButton:
            self.package_double_clicked.emit(bar.package)

    def event(self, event: QEvent) -> bool:
        if isinstance(event, QHelpEvent) and event.type() == QEvent.Type.ToolTip:
            bar = self.bar_at(event.pos().y())
            if bar is None:
                QToolTip.hideText()
            else:
                QToolTip.showText(event.globalPos(), self.tooltip(bar), self)
            return True
        return super().event(event)

    @staticmethod
    def tooltip(bar: PackageBar) -> str:
        lines = [
            bar_title(bar),
            f"Start {bar.start:%H:%M:%S}, TOT {bar.tot:%H:%M:%S}, "
            f"landing {bar.end:%H:%M:%S}",
        ]
        if bar.on_station is not None:
            arrive, leave = bar.on_station
            lines.append(f"On station {arrive:%H:%M} to {leave:%H:%M}")
        lines.extend(f"{m.time:%H:%M:%S}  {m.name}" for m in bar.markers)
        lines.extend(entry.text for entry in bar.early)
        return "\n".join(lines)

    def paintEvent(self, _event: Any) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        axis = self.axis()
        if axis is None:
            painter.setPen(QColor(COLORS.text_dim))
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "No packages are planned."
            )
            return
        painter.setPen(QColor(COLORS.line_strong))
        for tick in axis.ticks():
            painter.drawLine(axis.x(tick), 0, axis.x(tick), self.height())
        for row, bar in enumerate(self.bars):
            self._paint_bar(painter, axis, bar, row * ROW_HEIGHT)

    def _paint_bar(
        self, painter: QPainter, axis: TimeAxis, bar: PackageBar, top: int
    ) -> None:
        selected = bar.package is self.selected
        if selected:
            row = QRect(0, top, self.width(), ROW_HEIGHT)
            painter.fillRect(row, QColor(COLORS.raised))
        painter.setPen(QColor(COLORS.accent if selected else COLORS.text))
        name = painter.fontMetrics().elidedText(
            bar_title(bar), Qt.TextElideMode.ElideRight, LABEL_WIDTH - 78
        )
        middle = Qt.AlignmentFlag.AlignVCenter
        painter.drawText(QRect(4, top, LABEL_WIDTH - 74, ROW_HEIGHT), middle, name)
        clock = QRect(LABEL_WIDTH - 66, top, 56, ROW_HEIGHT)
        painter.drawText(clock, middle, f"{bar.tot:%H:%M:%S}")

        def span(begin: datetime, finish: datetime) -> QRect:
            x = axis.x(begin)
            return QRect(x, top + 4, max(axis.x(finish) - x, 2), ROW_HEIGHT - 8)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(
            QColor(COLORS.accent_press if selected else COLORS.line_strong)
        )
        painter.drawRoundedRect(span(bar.start, bar.end), 2, 2)
        if bar.on_station is not None:
            painter.setBrush(QColor(COLORS.accent if selected else COLORS.text_faint))
            painter.drawRect(span(*bar.on_station))
        for entry in bar.early:
            danger = QColor(COLORS.danger)
            painter.setBrush(QBrush(danger, Qt.BrushStyle.BDiagPattern))
            painter.setPen(danger)
            painter.drawRect(span(entry.entry, entry.suppressed_at))
            painter.setPen(Qt.PenStyle.NoPen)
        centre = top + ROW_HEIGHT // 2
        painter.setBrush(QColor(COLORS.text))
        for marker in bar.markers:
            if axis.start <= marker.time <= axis.end:
                painter.drawEllipse(axis.x(marker.time) - 2, centre - 2, 4, 4)
        if bar.tot <= axis.end:
            x = axis.x(bar.tot)
            points = [x, centre - 6, x + 6, centre, x, centre + 6, x - 6, centre]
            diamond = QPolygon()
            for px, py in zip(points[::2], points[1::2]):
                diamond.append(QRect(px, py, 1, 1).topLeft())
            painter.setBrush(QColor(COLORS.warning))
            painter.drawPolygon(diamond)


class AtoTimeline(QWidget):
    """Blue's plan on a clock, with the packages that fly into a SAM ring too early.

    It polls a cheap fingerprint of the ATO: a waypoint dragged on the web map
    changes times without any Qt signal.
    """

    flight_selected = Signal(object)
    package_opened = Signal(object)
    warning_count_changed = Signal(int)
    #: A time, route or flight changed since the last poll.
    plan_changed = Signal()

    def __init__(self, game_model: GameModel) -> None:
        super().__init__()
        self.game_model = game_model
        self._seen: Any = None

        self.canvas = TimelineCanvas()
        self.header = AxisHeader()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(self.canvas)
        self.canvas.axis_changed.connect(self._set_axis)
        self.canvas.package_clicked.connect(self._select)
        self.canvas.package_double_clicked.connect(self.package_opened.emit)
        chart = QVBoxLayout()
        chart.setSpacing(0)
        chart.addWidget(self.header)
        chart.addWidget(self.scroll)

        self.warnings = QScrollArea()
        self.warnings.setWidgetResizable(True)
        self.warnings.setFixedWidth(WARNINGS_WIDTH)
        self.warnings.setVisible(False)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(chart, 1)
        layout.addWidget(self.warnings)
        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_if_changed)
        self.timer.start(POLL_MS)

    def _set_axis(self, axis: Optional[TimeAxis]) -> None:
        self.header.axis = axis
        self.header.update()

    def set_selected_package(self, package: Optional[Package]) -> None:
        self.canvas.set_selected(package)

    def _select(self, package: Package) -> None:
        flight = package.primary_flight
        if flight is not None:
            self.flight_selected.emit(flight)

    def _fingerprint(self) -> Any:
        game = self.game_model.game
        if game is None:
            return None
        return (
            id(game),
            game.turn,
            tuple(
                (
                    id(package),
                    package.time_over_target,
                    package.custom_name,
                    tuple(self._flight_key(flight) for flight in package.flights),
                )
                for package in game.blue.ato.packages
            ),
        )

    @staticmethod
    def _flight_key(flight: Flight) -> Any:
        plan = flight.flight_plan
        return (
            flight.id,
            flight.flight_type,
            flight.start_type,
            flight.count,
            flight.client_count,
            flight.manual_takeoff_time,
            flight.state.is_waiting_for_start,
            plan.tot_offset,
            tuple(
                (w.position.x, w.position.y, w.alt.meters, w.manual_tot_offset)
                for w in plan.waypoints
            ),
        )

    def refresh_if_changed(self) -> None:
        try:
            seen = self._fingerprint()
            if seen == self._seen:
                return
            self.refresh()
            self._seen = seen
            self.plan_changed.emit()
        except Exception:
            # The web map edits routes on the server's thread; a half-made edit is
            # read again on the next poll.
            logging.debug("Timeline not refreshed", exc_info=True)

    def refresh(self) -> None:
        game = self.game_model.game
        bars = build_timeline(game.blue) if game is not None else []
        self.canvas.set_bars(bars)
        self._show_warnings([bar for bar in bars if bar.early])

    def _show_warnings(self, bars: list[PackageBar]) -> None:
        content = QWidget()
        layout = QVBoxLayout()
        for bar in bars:
            label = QLabel("\n".join(entry.text for entry in bar.early))
            label.setWordWrap(True)
            layout.addWidget(label)
            if bar.fix_tot is not None:
                button = QPushButton(f"Move TOT to {bar.fix_tot:%H:%M}")
                button.setToolTip(
                    "Moves this package later, so it reaches the ring after the SEAD "
                    "or DEAD flight's TOT."
                )
                button.clicked.connect(
                    lambda _checked=False, b=bar: self.move_tot(b.package, b.fix_tot)
                )
                layout.addWidget(button)
        layout.addStretch()
        content.setLayout(layout)
        self.warnings.setWidget(content)
        self.warnings.setVisible(bool(bars))
        self.warning_count_changed.emit(len(bars))

    def move_tot(self, package: Package, when: datetime) -> None:
        packages = list(self.game_model.get().blue.ato.packages)
        if package not in packages:
            return
        try:
            moves = tot_moves(packages, package, when)
        except ValueError as error:
            QMessageBox.warning(self, "Cannot move the TOT", str(error))
            return
        others = {p: t for p, t in moves.items() if p is not package}
        if others and not self._confirm(others):
            return
        with self.game_model.sim_controller.paused_sim():
            apply_tot_moves(moves)
            events = GameUpdateEvents()
            for moved in moves:
                events.update_flights_in_package(moved)
            EventStream.put_nowait(events)
        for model in self.game_model.ato_model.packages:
            if model.package in moves:
                model.update_tot()
        self.game_model.ato_model.layoutChanged.emit()
        self.refresh_if_changed()

    def _confirm(self, others: dict[Package, datetime]) -> bool:
        lines = "\n".join(
            f"{package_name(p)}: {p.time_over_target:%H:%M:%S} -> {when:%H:%M:%S}"
            for p, when in others.items()
        )
        answer = QMessageBox.question(
            self,
            "Move these TOTs too?",
            f"These packages wait for it, so they move as well:\n\n{lines}",
        )
        return answer == QMessageBox.StandardButton.Yes
