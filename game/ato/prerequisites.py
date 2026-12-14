"""Flight prerequisites: a package waits for another package's flight (§137).

Adapted from juanjux/dcs-escalation game/ato/prerequisites.py (#767-#777, #802;
LGPL-3.0). A package names SEAD, DEAD or Fighter Sweep flights of OTHER packages;
in the mission it circles at its wait point until every one succeeds, and goes
home if any fails. Hand-picked only: the auto-planner never sets one. Design
note: docs/dev/design/retlab-flight-prerequisites-notes.md.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from graphlib import CycleError, TopologicalSorter
from typing import TYPE_CHECKING
from uuid import UUID

from .flighttype import FlightType

if TYPE_CHECKING:
    from game.theater.theatergroup import TheaterUnit
    from .flight import Flight
    from .package import Package


OBJECTIVE_FLIGHTS = {FlightType.DEAD, FlightType.SEAD}
ELIGIBLE = OBJECTIVE_FLIGHTS | {FlightType.SWEEP}

WAIT_NAME = "WAIT"
WAIT_PRETTY_NAME = "Wait for prerequisite"


def objective_units(target: object) -> list[TheaterUnit]:
    """The tracking radars a SEAD or DEAD flight must kill to succeed."""
    from game.data.units import TRACKING_RADAR_CLASSES
    from game.theater import TheaterGroundObject

    if not isinstance(target, TheaterGroundObject):
        return []
    tagged = []
    for unit in target.units:
        try:
            kind = unit.unit_type
        except (KeyError, StopIteration):
            continue
        if kind is not None and kind.unit_class in TRACKING_RADAR_CLASSES:
            tagged.append(unit)
    return tagged


def outcome_flag(key: UUID) -> str:
    return f"prerequisite-outcome-{key}"


def package_name(package: Package) -> str:
    return package.custom_name or package.target.name


def task_name(flight: Flight) -> str:
    return (
        "Fighter Sweep"
        if flight.flight_type is FlightType.SWEEP
        else str(flight.flight_type)
    )


def flight_name(flight: Flight) -> str:
    package = flight.package
    number = package.flights.index(flight) + 1
    return f"{package_name(package)} #{number} {task_name(flight)}"


def required_by(flight: Flight) -> list[UUID]:
    package = getattr(flight, "package", None)
    keys = getattr(package, "prerequisite_flights", None)
    if package is None or not isinstance(keys, list) or not keys:
        return []
    return package.external_prerequisites()


def dependency_label(flight: Flight) -> str:
    package = flight.package
    number = package.flights.index(flight) + 1
    tot = package.time_over_target
    time = "-" if tot == datetime.min else f"{tot:%H:%M}"
    return f"{task_name(flight)} #{number} {package.target.name} TOT {time}"


def describe(package: Package, key: UUID) -> str:
    flight = package.prerequisite_flight(key)
    return dependency_label(flight) if flight is not None else ""


def package_dependencies(package: Package, keys: list[UUID] | None = None) -> str:
    if keys is None:
        keys = package.prerequisite_flights
    labels = (describe(package, key) for key in keys)
    text = ", ".join(label for label in labels if label)
    return f"Depends on: {text}" if text else ""


def depends_on_text(flight: Flight) -> str:
    keys = required_by(flight)
    if not keys:
        return ""
    return package_dependencies(flight.package, keys)


class TimingConflict(ValueError):
    """The links are sound but a TOT must move; ``adjustments`` is the fix."""

    def __init__(self, message: str, adjustments: dict[Package, datetime]):
        super().__init__(message)
        self.adjustments = adjustments


def _earliest_tot(package: Package) -> datetime:
    return min(
        [package.time_over_target, *(f.flight_plan.tot for f in package.flights)]
    )


def _prerequisite_tot(flight: Flight) -> datetime:
    # A negative flight offset must not bring the dependent ahead of the
    # package TOT; a positive one must still be respected.
    return max(flight.package.time_over_target, flight.flight_plan.tot)


def conflicting_links(
    packages: list[Package], changed: Package, proposed: datetime
) -> list[tuple[Package, Flight]]:
    """Links that a TOT edit on either end would break."""
    if proposed == changed.time_over_target:
        return []
    delta = proposed - changed.time_over_target
    conflicts = []
    for dependent in packages:
        for key in dependent.prerequisite_flights:
            flight = dependent.prerequisite_flight(key)
            if flight is None or flight.package is dependent:
                continue
            if dependent is changed:
                if _earliest_tot(dependent) + delta <= _prerequisite_tot(flight):
                    conflicts.append((dependent, flight))
            elif flight.package is changed:
                if _earliest_tot(dependent) <= _prerequisite_tot(flight) + delta:
                    conflicts.append((dependent, flight))
    return conflicts


def validate(
    packages: list[Package], *, adding: tuple[Package, Flight] | None = None
) -> None:
    """Raise ValueError for a broken link, TimingConflict for a TOT to move."""
    if adding is None and not any(package.prerequisite_flights for package in packages):
        return
    by_id = {flight.id: flight for package in packages for flight in package.flights}
    graph: TopologicalSorter[Package] = TopologicalSorter()
    sources: dict[Package, list[Flight]] = {}
    for package in packages:
        keys = list(package.prerequisite_flights)
        if adding is not None and package is adding[0]:
            keys.append(adding[1].id)
        for key in keys:
            flight = by_id.get(key)
            if flight is None:
                raise ValueError(
                    f"{package_name(package)} depends on a flight missing from "
                    "this ATO."
                )
            if flight.flight_type not in ELIGIBLE:
                raise ValueError(
                    f"{flight_name(flight)} is no longer a SEAD, DEAD or Fighter "
                    "Sweep flight."
                )
            if flight.package is package:
                raise ValueError("A package cannot depend on one of its own flights.")
            if flight.flight_type in OBJECTIVE_FLIGHTS and not objective_units(
                flight.package.target
            ):
                raise ValueError(
                    f"{flight_name(flight)} has no tracking radar at its target, so "
                    "the mission cannot tell when it has succeeded."
                )
            graph.add(package, flight.package)
            sources.setdefault(package, []).append(flight)
    try:
        ordered = list(graph.static_order())
    except CycleError as ex:
        chain = " -> ".join(package_name(package) for package in ex.args[1])
        raise ValueError(f"These packages wait for each other: {chain}") from ex
    adjustments: dict[Package, datetime] = {}
    message = ""
    for package in ordered:
        required = sources.get(package)
        if not required:
            continue
        if package.time_over_target == datetime.min or any(
            f.package.time_over_target == datetime.min for f in required
        ):
            raise ValueError(
                f"Set a TOT for {package_name(package)} and the packages it waits for."
            )
        deadline = max(
            _prerequisite_tot(f)
            + (
                adjustments.get(f.package, f.package.time_over_target)
                - f.package.time_over_target
            )
            for f in required
        )
        earliest = _earliest_tot(package)
        if earliest <= deadline:
            threshold = package.time_over_target + (deadline - earliest)
            conflict = (
                f"{package_name(package)} needs a TOT later than "
                f"{threshold:%H:%M:%S} to fly after the flights it waits for."
            )
            if (
                adding is not None
                and package is not adding[0]
                and not any(f.package in adjustments for f in required)
            ):
                raise ValueError(conflict)
            if not message:
                message = conflict
            adjustments[package] = threshold.replace(
                second=0, microsecond=0
            ) + timedelta(minutes=1)
    if adjustments:
        raise TimingConflict(message, adjustments)


def add(
    package: Package,
    flight: Flight,
    packages: list[Package],
    *,
    approved_times: dict[Package, datetime] | None = None,
) -> None:
    """Link ``flight`` as a prerequisite of ``package``.

    A timing conflict raises TimingConflict; passing its ``adjustments`` back as
    ``approved_times`` applies the TOT moves and links.
    """
    if flight.id in package.prerequisite_flights:
        raise ValueError("This flight is already a prerequisite.")
    if package not in packages:
        raise ValueError("The waiting package is missing from the ATO.")
    try:
        validate(packages, adding=(package, flight))
    except TimingConflict as conflict:
        if conflict.adjustments != approved_times:
            raise
        if not all(p.all_flights_waiting_for_start() for p in conflict.adjustments):
            raise ValueError("A package has already started and its TOT is locked.")
        for changed, when in conflict.adjustments.items():
            changed.time_over_target = when
            changed.auto_asap = False
    package.prerequisite_flights.append(flight.id)


def candidates(package: Package, packages: list[Package]) -> list[Flight]:
    """Flights of other packages that could be picked, valid or not."""
    return [
        flight
        for other in packages
        if other is not package
        for flight in other.flights
        if flight.flight_type in ELIGIBLE
        and flight.id not in package.prerequisite_flights
    ]
