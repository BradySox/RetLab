from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import ClassVar

from game.ato.flighttype import FlightType
from game.commander.tasks.compound.attackairinfrastructure import (
    AttackAirInfrastructure,
)
from game.commander.tasks.compound.attackbattlepositions import AttackBattlePositions
from game.commander.tasks.compound.attackbuildings import AttackBuildings
from game.commander.tasks.compound.attackships import AttackShips
from game.commander.tasks.compound.capturebases import CaptureBases
from game.commander.tasks.compound.defendbases import (
    DefendBases,
    DelayedFrontLineCas,
)
from game.commander.tasks.compound.degradeiads import DegradeIads
from game.commander.tasks.compound.interdictreinforcements import (
    InterdictReinforcements,
)
from game.commander.tasks.compound.protectairspace import ProtectAirSpace
from game.commander.tasks.compound.recoverysupport import RecoverySupport
from game.commander.tasks.compound.rescuedownedpilots import RescueDownedPilots
from game.commander.tasks.compound.theatersupport import TheaterSupport
from game.commander.theaterstate import TheaterState
from game.htn import CompoundTask, Method, Task


@dataclass(frozen=True)
class PlanNextAction(CompoundTask[TheaterState]):
    aircraft_cold_start: bool

    def each_valid_method(self, state: TheaterState) -> Iterator[Method[TheaterState]]:
        # Reactive/support methods keep their fixed lead order regardless of any
        # campaign phase (the §17 boundary: reactive defense stays deterministic).
        yield [TheaterSupport()]
        yield [ProtectAirSpace()]
        # A downed pilot expires on a timer, so plan rescues early.
        yield [RescueDownedPilots()]
        # §67: in a thunderstorm front-line CAS is planned after the offensive middle.
        hold_cas = self._storm_holds_cas(state)
        yield [DefendBases(plan_cas=not hold_cas)]
        # The offensive middle is emitted in stock priority order (§67 weather may
        # demote low-level visual-attack methods to the tail; see _offensive_order).
        # §52 A2: a decapitated command network THROTTLES the offensive middle --
        # once this side's offensive package count reaches its C2-health cap, the
        # offensive methods stop being offered (trimming, not reordering). Reactive
        # prefix and recovery tail are never throttled.
        if not self._defensive_only(state) and not self._offensive_tempo_exhausted(
            state
        ):
            for name in self._offensive_order(state):
                if name == "CaptureBases":
                    yield [CaptureBases(plan_cas=not hold_cas)]
                else:
                    yield [self._OFFENSIVE_FACTORIES[name](self)]
        if hold_cas:
            # Outside the §52 throttle, as CAS always was.
            yield [DelayedFrontLineCas()]
        yield [RecoverySupport()]  # for recovery tankers

    # PlanNextAction's offensive methods by class name, in stock priority order.
    # The name-keyed indirection lets §67 weather planning reorder these methods by
    # name (game/retlab/weather_planning.py) without importing the commander.
    _OFFENSIVE_FACTORIES: ClassVar[
        dict[str, Callable[["PlanNextAction"], Task[TheaterState]]]
    ] = {
        "InterdictReinforcements": lambda self: InterdictReinforcements(),
        "AttackBattlePositions": lambda self: AttackBattlePositions(),
        "CaptureBases": lambda self: CaptureBases(),
        "AttackAirInfrastructure": lambda self: AttackAirInfrastructure(
            self.aircraft_cold_start
        ),
        "AttackBuildings": lambda self: AttackBuildings(),
        "AttackShips": lambda self: AttackShips(),
        "DegradeIads": lambda self: DegradeIads(),
    }

    # The package types the §52 A2 throttle counts against the C2-health cap.
    # Deliberately only the unambiguous offensive taskings: CAS is excluded (it is
    # planned off the ground war, not the offensive tempo), and SEAD/DEAD are
    # excluded so a threat-reactive IADS response is never starved by the throttle
    # (the §17 boundary errs conservative in both directions).
    _OFFENSIVE_PACKAGE_TYPES: ClassVar[frozenset[FlightType]] = frozenset(
        {
            FlightType.STRIKE,
            FlightType.BAI,
            FlightType.OCA_RUNWAY,
            FlightType.OCA_AIRCRAFT,
            FlightType.ANTISHIP,
            FlightType.AIR_ASSAULT,
            FlightType.ARMED_RECON,
        }
    )

    @staticmethod
    def _defensive_only(state: TheaterState) -> bool:
        """§134: red plans no offensive middle; front-line CAS stays in DefendBases."""
        return bool(
            state.context.coalition.player.is_red
            and getattr(state.context.settings, "red_air_defensive_only", False)
        )

    def _offensive_tempo_exhausted(self, state: TheaterState) -> bool:
        """True when the §52 A2 throttle says this side may plan no more offense.

        The cap comes from the side's own command-network health (None = no
        throttle: feature off, network intact, or no command centers -- the
        byte-identical default). Counted against the packages already added to
        this coalition's ATO this planning run, so the throttle closes the
        offensive middle mid-run once the cap is reached.
        """
        from game.retlab.c2_decapitation import offensive_package_cap

        coalition = state.context.coalition
        cap = offensive_package_cap(
            coalition, state.context.theater, state.context.settings
        )
        if cap is None:
            return False
        planned = sum(
            1
            for package in coalition.ato.packages
            if package.primary_task in self._OFFENSIVE_PACKAGE_TYPES
        )
        return planned >= cap

    @staticmethod
    def _storm_holds_cas(state: TheaterState) -> bool:
        from game.retlab.weather_planning import storm_holds_cas

        return storm_holds_cas(state.context.coalition.game)

    def _offensive_order(self, state: TheaterState) -> list[str]:
        """The offensive method order for this planning run.

        The stock order, with §67 weather having the last word: a thunderstorm
        demotes the low-level visual-attack methods to the tail (soft; any other
        sky is a no-op).
        """
        from game.retlab.weather_planning import demote_weather_hostile_methods

        stock = list(self._OFFENSIVE_FACTORIES)
        return demote_weather_hostile_methods(state.context.coalition.game, stock)
