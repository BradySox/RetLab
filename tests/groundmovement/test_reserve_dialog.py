"""§131 stage 4: the Deploy reserve window previews and sends a reserve group."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any, Iterator
from unittest.mock import patch

import pytest
from dcs import Point

from game.groundmovement.journey import GroundPosition

from tests.groundmovement.test_armor_movement_planning import world  # noqa: F401
from tests.groundmovement.test_base_reserve_groups import stock  # noqa: F401


@pytest.fixture(scope="module")
def app() -> Iterator[Any]:
    from PySide6.QtWidgets import QApplication

    yield QApplication.instance() or QApplication([])


def test_a_reserve_previews_then_sends(app: Any, stock: Any) -> None:
    from qt_ui.windows.basemenu.reservedialog import ReserveDeployDialog

    dialog = ReserveDeployDialog(stock.game, stock.a)
    dialog.counts[stock.units[7]].setValue(1)
    at = Point(80, 10, stock.game.theater.terrain).latlng()
    dialog.coordinates.setText(f"{at.lat:.10f}, {at.lng:.10f}")
    dialog.calculate()
    assert dialog.send_button.isEnabled(), dialog.details.text()
    with patch("qt_ui.windows.basemenu.reservedialog.EventStream"):
        dialog.send()
    assert stock.game.ground_movements.transits


def test_no_coordinates_is_blocked(app: Any, stock: Any) -> None:
    from qt_ui.windows.basemenu.reservedialog import ReserveDeployDialog

    dialog = ReserveDeployDialog(stock.game, stock.a)
    dialog.counts[stock.units[7]].setValue(1)
    dialog.calculate()
    assert not dialog.send_button.isEnabled()
    assert dialog.details.text().startswith("Can't deploy:")


class FakePicker:
    """Stands in for the main map: checks the hover preview, then picks."""

    def __init__(self, game: Any, origin: Any, name: str, preview: Any, owner: Any):
        self.at = Point(80, 10, game.theater.terrain)
        self.route = preview(GroundPosition(self.at.x, self.at.y))
        self.selected = self.at.latlng()

    def exec(self) -> Any:
        from PySide6.QtWidgets import QDialog

        return QDialog.DialogCode.Accepted

    def deleteLater(self) -> None:
        pass


def test_pick_on_map_fills_the_point_and_previews(app: Any, stock: Any) -> None:
    from qt_ui.windows.basemenu.reservedialog import ReserveDeployDialog

    dialog = ReserveDeployDialog(stock.game, stock.a)
    dialog.counts[stock.units[7]].setValue(1)
    with patch(
        "qt_ui.widgets.map.grounddestination.GroundDestinationPicker", FakePicker
    ):
        dialog.pick_on_map()
    assert dialog.coordinates.text()
    assert dialog.send_button.isEnabled(), dialog.details.text()


def test_pick_on_map_needs_units_first(app: Any, stock: Any) -> None:
    from qt_ui.windows.basemenu.reservedialog import ReserveDeployDialog

    dialog = ReserveDeployDialog(stock.game, stock.a)
    with patch(
        "qt_ui.widgets.map.grounddestination.GroundDestinationPicker", FakePicker
    ):
        dialog.pick_on_map()
    assert dialog.details.text() == (
        "Can't deploy: pick units before choosing a destination"
    )
