"""§131 stage 3: the Move window previews a route and sends the column."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any, Iterator
from unittest.mock import patch

import pytest

from game.groundmovement.orders import DestinationKind
from game.theater.player import Player
from tests.groundmovement.test_armor_movement_dispatch import prepare
from tests.groundmovement.test_armor_movement_planning import world  # noqa: F401


@pytest.fixture(scope="module")
def app() -> Iterator[Any]:
    from PySide6.QtWidgets import QApplication

    yield QApplication.instance() or QApplication([])


def _dialog(world: Any) -> Any:
    from qt_ui.windows.groundobject.movementdialog import ArmorMovementDialog

    return ArmorMovementDialog(world.game, world.source.id, Player.BLUE)


def test_a_base_move_previews_then_sends(app: Any, world: Any) -> None:
    prepare(world)
    dialog = _dialog(world)
    first = next(i for i, box in dialog.units.items() if box.isEnabled())
    dialog.units[first].setChecked(True)
    dialog.kind.setCurrentIndex(dialog.kind.findData(DestinationKind.BASE))
    assert dialog.target.count() >= 1
    dialog.calculate()
    assert dialog.dispatch_button.isEnabled(), dialog.details.text()
    with patch("qt_ui.windows.groundobject.movementdialog.EventStream"):
        dialog.dispatch()
    assert world.game.ground_movements.transits


def test_nothing_selected_is_blocked_with_a_reason(app: Any, world: Any) -> None:
    dialog = _dialog(world)
    dialog.kind.setCurrentIndex(dialog.kind.findData(DestinationKind.BASE))
    dialog.calculate()
    assert not dialog.dispatch_button.isEnabled()
    assert dialog.details.text().startswith("Can't move:")
    assert not world.game.ground_movements.transits


def test_pick_on_map_fills_the_point_and_previews(app: Any, world: Any) -> None:
    from dcs import Point
    from PySide6.QtWidgets import QDialog

    from game.groundmovement.journey import GroundPosition

    class FakePicker:
        def __init__(self, game: Any, origin: Any, name: str, preview: Any, _: Any):
            at = Point(90, 10, game.theater.terrain)
            self.route = preview(GroundPosition(at.x, at.y))
            self.selected = at.latlng()

        def exec(self) -> Any:
            return QDialog.DialogCode.Accepted

        def deleteLater(self) -> None:
            pass

    prepare(world)
    dialog = _dialog(world)
    assert dialog.kind.currentData() is DestinationKind.POSITION
    dialog.units[1].setChecked(True)
    with patch(
        "qt_ui.widgets.map.grounddestination.GroundDestinationPicker", FakePicker
    ):
        dialog.pick_on_map()
    assert dialog.coordinates.text()
    assert dialog.dispatch_button.isEnabled(), dialog.details.text()
