"""KS-19 flak sites stay out of the IADS (DM call 2026-11-28).

The SON-9 Fire Can is a gun-laying radar: it tracks one target for its own guns and
fed no SAM regiment. A flak group laid by one is never a network node or connection.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from game.data.units import UnitClass
from game.theater.iadsnetwork.iadsnetwork import is_gun_radar_group
from game.theater.iadsnetwork.iadsrole import IadsRole


def _group(role: IadsRole, *classes: UnitClass) -> Any:
    units = [SimpleNamespace(unit_type=SimpleNamespace(unit_class=c)) for c in classes]
    return SimpleNamespace(iads_role=role, units=units)


def test_a_ks19_site_is_a_gun_radar_group() -> None:
    assert is_gun_radar_group(
        _group(IadsRole.EWR, UnitClass.AAA_RADAR, UnitClass.AAA, UnitClass.AAA)
    )


def test_an_early_warning_radar_is_not() -> None:
    assert not is_gun_radar_group(_group(IadsRole.EWR, UnitClass.EARLY_WARNING_RADAR))


def test_a_sam_is_never_one() -> None:
    assert not is_gun_radar_group(_group(IadsRole.SAM, UnitClass.AAA_RADAR))


def test_a_unit_with_no_type_is_skipped() -> None:
    group: Any = SimpleNamespace(iads_role=IadsRole.EWR, units=[SimpleNamespace()])
    assert not is_gun_radar_group(group)


def test_a_shilka_site_is_a_gun_radar_group() -> None:
    # 2026-12-12: a Shilka parented an SA-2 in Skynet and held it dark all mission.
    assert is_gun_radar_group(_group(IadsRole.EWR, UnitClass.AAA))


def test_a_group_without_guns_is_not() -> None:
    assert not is_gun_radar_group(_group(IadsRole.EWR, UnitClass.LOGISTICS))
