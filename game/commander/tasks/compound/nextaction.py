from collections.abc import Iterator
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
from game.commander.tasks.compound.defendbases import DefendBases
from game.commander.tasks.compound.degradeiads import DegradeIads
from game.commander.tasks.compound.interdictreinforcements import (
    InterdictReinforcements,
)
from game.commander.tasks.compound.protectairspace import ProtectAirSpace
from game.commander.tasks.compound.recoverysupport import RecoverySupport
from game.commander.tasks.compound.rescuedownedpilots import RescueDownedPilots
from game.commander.tasks.compound.theatersupport import TheaterSupport
from game.commander.theaterstate import TheaterState
from game.htn import CompoundTask, Method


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
        yield [DefendBases()]
        # The offensive middle is emitted in stock priority order.
        # §52 A2: a decapitated command network THROTTLES the offensive middle --
        # once this side's offensive package count reaches its C2-health cap, the
        # offensive methods stop being offered (trimming, not reordering). Reactive
        # prefix and recovery tail are never throttled.
        if not self._defensive_only(state) and not self._offensive_tempo_exhausted(
            state
        ):
            yield [InterdictReinforcements()]
            yield [AttackBattlePositions()]
            yield [CaptureBases()]
            yield [AttackAirInfrastructure(self.aircraft_cold_start)]
            yield [AttackBuildings()]
            yield [AttackShips()]
            yield [DegradeIads()]
        yield [RecoverySupport()]  # for recovery tankers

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
