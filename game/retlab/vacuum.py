"""Vacuum ELINT (§118): an ELINT orbit in the AWACS package on turns with SEAD.

A KC-135 (any era), or a C-130J-30 when none is free, holds the AWACS station one
slot back. It flies the orbit and nothing else: its radar calls went with the
voice bots (2026-12-06). docs/dev/retlab-features.md §118.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Iterable, Optional

from game.ato.flight import Flight
from game.ato.flighttype import FlightType

if TYPE_CHECKING:
    from game.ato.airtaaskingorder import AirTaskingOrder
    from game.ato.package import Package
    from game.coalition import Coalition

#: Turns with this many SEAD, SEAD Escort or DEAD flights get a Vacuum (user call,
#: 2026-10-20; lowered from 2, 2026-10-22).
SEAD_FLIGHTS_FOR_VACUUM = 1
SEAD_TYPES = frozenset(
    {
        FlightType.SEAD,
        FlightType.SEAD_ESCORT,
        FlightType.SEAD_SWEEP,
        FlightType.DEAD,
    }
)

CALLSIGN = "Vacuum"


def plan_vacuum(coalition: Coalition) -> Optional[Flight]:
    """Add a Vacuum to the AWACS package on a turn with SEAD or DEAD, when the setting is on."""
    game = coalition.game
    if not coalition.player.is_blue or not game.settings.vacuum_elint:
        return None
    ato = coalition.ato
    if _flights(ato, {FlightType.ELINT}):
        return None
    if len(_flights(ato, SEAD_TYPES)) < SEAD_FLIGHTS_FOR_VACUUM:
        return None
    package = _awacs_package(ato)
    if package is None or package.primary_flight is None:
        return None
    squadron = coalition.air_wing.best_squadron_for(
        package.primary_flight.departure,
        FlightType.ELINT,
        1,
        False,
        this_turn=True,
    )
    if squadron is None:
        logging.info("Vacuum: no C-130J-30 or KC-135 free this turn")
        return None
    start_type = squadron.location.required_aircraft_start_type
    if start_type is None:
        start_type = game.settings.start_type_for(FlightType.ELINT, has_players=False)
        if game.settings.support_air_start:
            from game.ato.starttype import StartType

            start_type = StartType.IN_FLIGHT
    flight = Flight(package, squadron, 1, FlightType.ELINT, start_type, divert=None)
    package.add_flight(flight)
    flight.recreate_flight_plan()
    logging.info("Vacuum: %s joins %s", squadron.aircraft.display_name, package)
    return flight


def has_vacuum(ato: AirTaskingOrder) -> bool:
    """Whether the ATO fields a Vacuum flight."""
    return bool(_flights(ato, {FlightType.ELINT}))


def _flights(ato: AirTaskingOrder, types: Iterable[FlightType]) -> list[Flight]:
    wanted = set(types)
    return [f for p in ato.packages for f in p.flights if f.flight_type in wanted]


def _awacs_package(ato: AirTaskingOrder) -> Optional[Package]:
    """The land AWACS package: Vacuum orbits like the AWACS, never over a boat."""
    for package in ato.packages:
        if package.primary_task is not FlightType.AEWC:
            continue
        target = package.target
        if getattr(target, "is_carrier", False) or getattr(target, "is_fleet", False):
            continue
        return package
    return None
