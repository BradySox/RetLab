"""A flight row's Qt index can outlive the flight (dcs-escalation #523).

Accepting mission results clears the ATO before the windows swap models; a stale
index used to raise IndexError from the package's flight list.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QModelIndex
from PySide6.QtWidgets import QApplication

from qt_ui.models import PackageModel


@pytest.fixture
def app() -> QApplication:
    return cast(QApplication, QApplication.instance() or QApplication([]))


def _model(flights: list[Any]) -> PackageModel:
    package: Any = SimpleNamespace(flights=flights)
    return PackageModel(package, cast(Any, MagicMock()))


def test_a_cleared_package_resolves_no_flight(app: QApplication) -> None:
    flight = object()
    model = _model([flight])
    index = model.index(0)
    assert model.flight_at_index(index) is flight
    model.package.flights.clear()
    assert model.flight_at_index(index) is None
    assert model.data(index) is None
    model.cancel_or_abort_flight_at_index(index)


def test_an_invalid_or_foreign_index_resolves_no_flight(app: QApplication) -> None:
    flight = object()
    model = _model([flight])
    other = _model([flight])
    assert model.flight_at_index(QModelIndex()) is None
    assert model.flight_at_index(other.index(0)) is None
