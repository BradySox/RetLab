"""Front-line tasks stop at the host's range setting; Vietnam BAI skips SAM rings.

Rolling Thunder 1967, turn 1 (2026-12-12): the F-100D's 500 NM data range lifted the
150 NM setting, so a lone F-100D pair flew BAI 230 NM deep into three SA-2 rings.
Under the Vietnam rules a BAI never gets an escort and there is no SEAD.
"""

from __future__ import annotations

import pickle
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from shapely.geometry import Point as ShapelyPoint

from game.ato.flighttype import FlightType
from game.commander.tasks.packageplanningtask import PackagePlanningTask
from game.commander.tasks.primitive.bai import PlanBai
from game.data.doctrine import COLDWAR_DOCTRINE, VIETNAM_DOCTRINE
from game.squadrons.squadron import Squadron
from game.utils import nautical_miles


def _squadron(airframe_nm: int, helicopter: bool = False) -> Any:
    settings = SimpleNamespace(
        max_mission_range_planes=150, max_mission_range_helicopters=100
    )
    return SimpleNamespace(
        aircraft=SimpleNamespace(
            max_mission_range=nautical_miles(airframe_nm), helicopter=helicopter
        ),
        coalition=SimpleNamespace(game=SimpleNamespace(settings=settings)),
    )


@pytest.mark.parametrize(
    "task", [FlightType.BAI, FlightType.CAS, FlightType.ARMED_RECON]
)
def test_front_line_tasks_stop_at_the_setting(task: FlightType) -> None:
    limit = Squadron.mission_range_limit(_squadron(500), task)
    assert limit == nautical_miles(150)


@pytest.mark.parametrize("task", [FlightType.STRIKE, FlightType.OCA_RUNWAY])
def test_deep_tasks_keep_the_airframe_range(task: FlightType) -> None:
    limit = Squadron.mission_range_limit(_squadron(500), task)
    assert limit == nautical_miles(500)


def test_the_setting_is_still_the_floor_for_a_short_airframe() -> None:
    limit = Squadron.mission_range_limit(_squadron(100), FlightType.STRIKE)
    assert limit == nautical_miles(150)


def test_helicopters_use_their_own_setting() -> None:
    heli = _squadron(300, helicopter=True)
    assert Squadron.mission_range_limit(heli, FlightType.CAS) == nautical_miles(100)


def test_only_the_vietnam_doctrine_skips_bai_in_sam_rings() -> None:
    assert VIETNAM_DOCTRINE.bai_avoids_sam_rings
    assert not COLDWAR_DOCTRINE.bai_avoids_sam_rings


def test_an_old_vietnam_save_gets_the_rule() -> None:
    state = dict(VIETNAM_DOCTRINE.__dict__)
    del state["bai_avoids_sam_rings"]
    old = object.__new__(type(VIETNAM_DOCTRINE))
    old.__setstate__(state)
    assert old.bai_avoids_sam_rings
    assert pickle.loads(pickle.dumps(old)).bai_avoids_sam_rings


def _bai_allowed(doctrine: Any, in_sam_ring: bool) -> bool:
    zones = SimpleNamespace(
        threatened_by_radar_sam=lambda point: in_sam_ring
        and isinstance(point, ShapelyPoint)
    )
    state = SimpleNamespace(
        has_battle_position=lambda target: True,
        threat_zones=zones,
        context=SimpleNamespace(coalition=SimpleNamespace(doctrine=doctrine)),
    )
    target = SimpleNamespace(position=SimpleNamespace(x=0.0, y=0.0))
    task = PlanBai(target)  # type: ignore[arg-type]
    with patch.object(
        PlanBai, "target_area_preconditions_met", return_value=True
    ), patch.object(PackagePlanningTask, "preconditions_met", return_value=True):
        return task.preconditions_met(state)  # type: ignore[arg-type]


def test_vietnam_bai_skips_a_target_inside_a_sam_ring() -> None:
    assert not _bai_allowed(VIETNAM_DOCTRINE, in_sam_ring=True)
    assert _bai_allowed(VIETNAM_DOCTRINE, in_sam_ring=False)


def test_other_doctrines_still_plan_bai_inside_a_sam_ring() -> None:
    assert _bai_allowed(COLDWAR_DOCTRINE, in_sam_ring=True)
