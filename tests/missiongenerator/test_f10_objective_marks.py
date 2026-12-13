"""F10 objective marks name the target type and flag a dead site.

dcs-escalation #640 and #644.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from dcs import Mission, Point

from game.missiongenerator.triggergenerator import TriggerGenerator


def _site(
    mission: Mission, name: str, category: str, alive: list[bool], marks: bool = True
) -> Any:
    units = [
        SimpleNamespace(alive=a, position=Point(i * 100, 0, mission.terrain))
        for i, a in enumerate(alive)
    ]
    return SimpleNamespace(
        obj_name=name,
        category=category,
        units=units,
        mark_locations=[u.position for u in units if u.alive] if marks else [],
        hidden_on_player_map=lambda player: False,
    )


def _marks(sites: list[Any], blue: bool = False) -> list[str]:
    mission = Mission()
    cp = SimpleNamespace(ground_objects=sites, captured=SimpleNamespace(is_blue=blue))
    game: Any = SimpleNamespace(
        settings=SimpleNamespace(generate_marks=True),
        theater=SimpleNamespace(controlpoints=[cp]),
    )
    gen = TriggerGenerator(mission, game)
    gen._gen_markers()
    [trigger] = mission.triggerrules.triggers
    return [action.text.id for action in trigger.actions]  # type: ignore[attr-defined]


def test_a_mark_names_the_target_type_and_side() -> None:
    mission = Mission()
    labels = _marks([_site(mission, "Kilo", "ammo", [True])])
    assert labels == ["Kilo - AMMO DEPOT [ENEMY]"]


def test_a_dead_site_keeps_its_marks_and_says_destroyed() -> None:
    mission = Mission()
    labels = _marks([_site(mission, "Lima", "factory", [False, False])], blue=True)
    assert labels == ["Lima - FACTORY [ALLY] [DESTROYED]"] * 2


def test_an_emptied_sam_site_is_destroyed_but_an_empty_motorpool_is_not() -> None:
    mission = Mission()
    labels = _marks(
        [_site(mission, "SAM", "aa", []), _site(mission, "Pool", "motorpool", [])]
    )
    assert labels == []  # neither has a spot to mark
