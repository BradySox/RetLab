from collections.abc import Iterator
from typing import Union

from game.commander.tasks.primitive.antiship import PlanAntiShip
from game.commander.tasks.primitive.dead import PlanDead
from game.commander.theaterstate import TheaterState
from game.data.groups import GroupTask
from game.retlab.region_priorities import auto_planning_skips
from game.htn import CompoundTask, Method
from game.theater.theatergroundobject import IadsGroundObject, NavalGroundObject


class DegradeIads(CompoundTask[TheaterState]):
    def each_valid_method(self, state: TheaterState) -> Iterator[Method[TheaterState]]:
        for air_defense in state.threatening_air_defenses:
            yield [self.plan_against(air_defense)]

        # §93: this tier PICKS a region to work on, so an IGNORED one is skipped.
        # The reactive tier above is deliberately not gated -- a SAM shooting at a
        # package flying elsewhere is a threat response, not a choice of target.
        prioritized_air_defenses = sorted(
            [
                tgo
                for tgo in state.enemy_air_defenses
                if tgo.task in [GroupTask.LORAD, GroupTask.MERAD]
                and not auto_planning_skips(tgo, state)
            ],
            key=lambda x: (state.priority_cp.distance_to(x) if state.priority_cp else 0)
            - x.max_threat_range().meters,
        )

        # Detectors go first. A Skynet site stays dark until its target is in the
        # kill zone, and AI only fires HARMs at an emitter; once the EWR covering it
        # is dead the site runs autonomous and live. Test 32, doctrine note row 8.
        for detector in state.detecting_air_defenses:
            yield [self.plan_against(detector)]
        for air_defense in prioritized_air_defenses:
            yield [self.plan_against(air_defense)]

    @staticmethod
    def plan_against(
        target: Union[IadsGroundObject, NavalGroundObject],
    ) -> Union[PlanDead, PlanAntiShip]:
        if isinstance(target, IadsGroundObject):
            return PlanDead(target)
        return PlanAntiShip(target)
