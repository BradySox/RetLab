"""A flight whose every ARM is a Shrike works from inside the Shrike's reach.

From a HARM-sized standoff (18.6 NM from an SA-2) AI F-100Ds never fired a
Shrike and went home (2026-12-12).
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Optional

import pytest

from game.ato.flight import Flight
from game.data.weapons import Weapon


def _flight(*clsids: Optional[str]) -> Any:
    pylons = {
        i: (Weapon.with_clsid(c) if c is not None else None)
        for i, c in enumerate(clsids)
    }
    member = SimpleNamespace(loadout=SimpleNamespace(pylons=pylons))
    return SimpleNamespace(iter_members=lambda: [member, member])


def _reach_nm(*clsids: Optional[str]) -> Optional[float]:
    reach = Flight.short_arm_reach.fget(_flight(*clsids))  # type: ignore[attr-defined]
    return None if reach is None else reach.nautical_miles


def test_a_shrike_flight_has_the_shrikes_reach() -> None:
    assert _reach_nm("{AGM_45A}", None, "{AGM_45A}") == pytest.approx(10)


def test_the_improved_shrike_is_short_too() -> None:
    assert _reach_nm("{AGM_45B}") == pytest.approx(10)


def test_a_harm_flight_is_not_a_shrike_flight() -> None:
    assert _reach_nm("{B06DD79A-F21E-4EB9-BD9D-AB3844618C93}") is None


def test_a_shrike_and_harm_mix_keeps_the_harm_standoff() -> None:
    assert _reach_nm("{AGM_45A}", "{B06DD79A-F21E-4EB9-BD9D-AB3844618C93}") is None


def test_a_flight_with_no_arm_has_no_shrike_reach() -> None:
    assert _reach_nm("{AGM_62_I}", None) is None
