from __future__ import annotations

import math
import random
from typing import Any, Iterator, TYPE_CHECKING

from dcs.mapping import Point
from dcs.mission import Mission
from dcs.unit import Static
from dcs.unittype import StaticType

from game.theater.frontbattles import battles_for

if TYPE_CHECKING:
    from game import Game
    from game.theater import FrontLine

from .frontlineconflictdescription import FrontLineConflictDescription


class MarkerSmoke(StaticType):
    id = "big_smoke"
    category = "Effects"
    name = "big_smoke"
    shape_name = 5  # type: ignore
    rate = 0.1  # type: ignore


class Smoke(StaticType):
    id = "big_smoke"
    category = "Effects"
    name = "big_smoke"
    shape_name = 2  # type: ignore
    rate = 1


class BigSmoke(StaticType):
    id = "big_smoke"
    category = "Effects"
    name = "big_smoke"
    shape_name = 3  # type: ignore
    rate = 1


class MassiveSmoke(StaticType):
    id = "big_smoke"
    category = "Effects"
    name = "big_smoke"
    shape_name = 4  # type: ignore
    rate = 1


def __monkey_static_dict(self: Static) -> dict[str, Any]:
    global __original_static_dict

    d = __original_static_dict(self)
    if self.type == "big_smoke":
        d["effectPreset"] = self.shape_name
        d["effectTransparency"] = self.rate
    return d


__original_static_dict = Static.dict
Static.dict = __monkey_static_dict  # type: ignore

FRONT_SMOKE_RANDOM_SPREAD = 4000
FRONT_SMOKE_TYPE_CHANCES = {
    2: MassiveSmoke,
    15: BigSmoke,
    30: Smoke,
    100: Smoke,
}


class VisualsGenerator:
    def __init__(self, mission: Mission, game: Game) -> None:
        self.mission = mission
        self.game = game

    def _smoke_positions(self, front_line: FrontLine) -> Iterator[Point]:
        """Evenly spaced along the ground being fought over."""
        settings = self.game.settings
        spacing = settings.perf_smoke_spacing
        battles = battles_for(self.game.theater, front_line)
        if battles is None:
            bounds = FrontLineConflictDescription.frontline_bounds(
                front_line, self.game.theater
            )
            for offset in range(0, bounds.length, spacing):
                yield bounds.left_position.point_from_heading(
                    bounds.heading_from_left_to_right.degrees, offset
                )
            return
        # Battles can cover twice the frontline width; the frame rate cannot take
        # twice the smoke, so it is spread thinner instead.
        most = settings.max_frontline_width * 1000
        total = sum(site.width for site in battles.sites)
        spacing = math.ceil(spacing * max(1.0, total / most))
        for site in battles.sites:
            for offset in range(0, max(1, int(site.width)), spacing):
                x, y = site.point_along(offset - site.width / 2)
                yield Point(x, y, self.game.theater.terrain)

    def _generate_frontline_smokes(self) -> None:
        country = list(self.mission.coalition["neutrals"].countries.values())[0]
        for front_line in self.game.theater.conflicts():
            from_cp = front_line.blue_cp
            to_cp = front_line.red_cp
            if from_cp.is_global or to_cp.is_global:
                continue

            for position in self._smoke_positions(front_line):
                for k, v in FRONT_SMOKE_TYPE_CHANCES.items():
                    if random.randint(0, 100) <= k:
                        pos = position.random_point_within(
                            FRONT_SMOKE_RANDOM_SPREAD, FRONT_SMOKE_RANDOM_SPREAD
                        )
                        if not self.game.theater.is_on_land(pos):
                            break

                        self.mission.static_group(
                            country,
                            "",
                            _type=v,
                            position=pos,
                        )
                        break

    def generate(self) -> None:
        if self.game.settings.perf_smoke_gen:
            self._generate_frontline_smokes()
