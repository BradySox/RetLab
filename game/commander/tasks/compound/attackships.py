from collections.abc import Iterator

from game.commander.tasks.primitive.antiship import PlanAntiShip
from game.commander.theaterstate import TheaterState
from game.retlab.region_priorities import auto_planning_skips
from game.htn import CompoundTask, Method


class AttackShips(CompoundTask[TheaterState]):
    def each_valid_method(self, state: TheaterState) -> Iterator[Method[TheaterState]]:
        # state.enemy_ships is threat data as well as a target list, so the §93
        # gate belongs here rather than on the list itself.
        ships = [s for s in state.enemy_ships if not auto_planning_skips(s, state)]
        for ship in ships:
            yield [PlanAntiShip(ship)]
