from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from dcs.terrain import Caucasus

from game.runways import RunwayAssigner

CAUCASUS = Caucasus()
# Senaki-Kolkhi: 27 is listed first and has no ILS; 09 has one.
SENAKI = next(a for a in CAUCASUS.airports.values() if a.name == "Senaki-Kolkhi")


def _pick(speed_mps: float, toward: float) -> str:
    wind = SimpleNamespace(speed=speed_mps, direction=toward)
    conditions: Any = SimpleNamespace(
        weather=SimpleNamespace(wind=SimpleNamespace(at_0m=wind))
    )
    theater: Any = SimpleNamespace(terrain=CAUCASUS)
    return RunwayAssigner(conditions).get_preferred_runway(theater, SENAKI).runway_name


@pytest.mark.parametrize("speed", [0.0, 0.5])
def test_calm_air_uses_the_ils_end_whatever_the_leftover_direction(
    speed: float,
) -> None:
    # Blowing toward 090 would favor 27; below 2 kt it must not decide.
    assert _pick(speed, 90) == "09"


def test_a_real_headwind_picks_the_end_into_it() -> None:
    assert _pick(3.0, 90) == "27"
    assert _pick(3.0, 270) == "09"


def test_a_crosswind_with_little_headwind_falls_back_to_the_ils_end() -> None:
    # 5 m/s blowing toward 000 is straight across 09/27.
    assert _pick(5.0, 0) == "09"
