"""The in-app fuel-plan readout, for the Edit-flight Payload tab.

Nothing here decides anything. §46's fuel-first planner -- which fitted tanks and
tasked tankers from route fuel -- was REVERTED 2026-08-09; tanker tasking is
upstream's again and nothing fits tanks. Its external-fuel accounting helpers
survive, and this module uses them to *report* the sortie's fuel picture: what
the jet carries, what the plan burns, and whether it gets home.

One fuel model everywhere: the walk uses the flight plan's own
``fuel_consumption_between_points`` (real per-leg climb/combat/cruise rates, the
same call the kneeboard ladder makes) over the planned waypoints, topping back up
to a full load at each REFUEL waypoint, and stops at the landing point (the
trailing divert/bullseye reference waypoints are not flown legs). External fuel
counts the tanks on the loadout being shown, matching the tanker decision.

The walk charges the planned time on the ground, the hold and time on target, and
low legs at the low rate, where the airframe's ``fuel:`` block has those numbers
(``FlightPlan.ground_fuel_lbs``, ``fuel_consumption_between_points``).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from game.ato.flightwaypointtype import FlightWaypointType
from game.retlab.range_fuel import external_fuel_lbs, is_fuel_tank
from game.missiongenerator.refuelrendezvous import (
    planned_tankers,
    refuel_rendezvous,
    too_far_off_route,
)
from game.utils import KG_TO_LBS

if TYPE_CHECKING:
    from game.ato.flight import Flight
    from game.ato.flightwaypoint import FlightWaypoint
    from game.ato.loadouts import Loadout


@dataclass(frozen=True)
class FuelBrief:
    """A flight's sortie fuel picture, in pounds."""

    #: Internal fuel at start (the flight's fuel slider value).
    internal_lbs: float
    #: Fuel in the external tanks on the loadout shown.
    external_lbs: float
    #: Number of external tanks on the loadout shown.
    tank_count: int
    #: Total planned burn, taxi through landing, with no tanker top-offs.
    burn_lbs: float
    #: Landing reserve to preserve (the airframe's min-safe figure).
    reserve_lbs: float
    #: REFUEL waypoints on the planned route (tanker passes).
    refuel_passes: int
    #: Fuel over (or short of) the reserve at landing, tanker top-offs applied.
    margin_lbs: float
    #: The same figure with NO tanker top-off -- what the jet gets home on if it
    #: never plugs in. This is the honest headline: a refuel waypoint means a
    #: tanker is planned, not that the gas was taken.
    dry_margin_lbs: float
    #: True when the numbers come from the synthesised fuel model rather than
    #: hand-measured data (the same fallback the kneeboard ladder uses).
    estimated: bool

    @property
    def carried_lbs(self) -> float:
        return self.internal_lbs + self.external_lbs

    @property
    def is_short(self) -> bool:
        return self.dry_margin_lbs < 0 and self.margin_lbs < 0

    @property
    def needs_the_tanker(self) -> bool:
        """True when the sortie only closes because of a planned top-off."""
        return self.dry_margin_lbs < 0 <= self.margin_lbs


def _loadout_for_brief(flight: Flight) -> Optional[Loadout]:
    """Default to the driest member's loadout -- what the tanker decision used."""
    loadouts = [m.loadout for m in flight.iter_members()]
    if not loadouts:
        return None
    return min(loadouts, key=external_fuel_lbs)


def fuel_brief_for(
    flight: Flight, loadout: Optional[Loadout] = None
) -> Optional[FuelBrief]:
    """The sortie fuel picture for ``flight``, or None without a usable model.

    ``loadout`` selects whose tanks to count (the payload tab passes the member
    being edited); it defaults to the driest member's, matching the tanker
    decision. Returns None when the airframe has no fuel data at all or the
    flight has no routed plan.
    """
    unit_type = flight.unit_type
    measured = unit_type.fuel_consumption
    consumption = measured or unit_type.estimated_fuel_consumption
    if consumption is None:
        return None
    flight_plan = getattr(flight, "flight_plan", None)
    if flight_plan is None:
        return None
    waypoints = _as_generated(flight, list(flight_plan.waypoints))
    if len(waypoints) < 2:
        return None

    if loadout is None:
        loadout = _loadout_for_brief(flight)
    external = external_fuel_lbs(loadout) if loadout is not None else 0.0
    tanks = 0
    if loadout is not None:
        tanks = sum(
            1
            for weapon in loadout.pylons.values()
            if weapon is not None and is_fuel_tank(weapon.clsid)
        )

    internal_kg = getattr(flight, "fuel", None)
    if internal_kg is None:
        internal_kg = unit_type.max_fuel
    internal = internal_kg * KG_TO_LBS

    full = internal + external
    ground = flight_plan.ground_fuel_lbs(consumption)
    remaining = full - ground
    # The same walk with no top-offs applied. Tracked alongside rather than
    # derived afterwards, because the burn up to each REFUEL waypoint is exactly
    # what a top-off hides.
    dry = remaining
    burn = ground
    passes = 0
    previous = None
    for waypoint in waypoints:
        if previous is not None:
            leg = flight_plan.fuel_consumption_between_points(
                previous, waypoint, consumption
            )
            if leg is not None:
                remaining -= leg
                dry -= leg
                burn += leg
        if waypoint.waypoint_type is FlightWaypointType.REFUEL:
            passes += 1
            remaining = full
        previous = waypoint
        if waypoint.waypoint_type is FlightWaypointType.LANDING_POINT:
            break

    return FuelBrief(
        internal_lbs=internal,
        external_lbs=external,
        tank_count=tanks,
        burn_lbs=burn,
        reserve_lbs=consumption.min_safe,
        refuel_passes=passes,
        margin_lbs=remaining - consumption.min_safe,
        dry_margin_lbs=dry - consumption.min_safe,
        estimated=measured is None,
    )


def _as_generated(
    flight: Flight, waypoints: list[FlightWaypoint]
) -> list[FlightWaypoint]:
    """The route as the mission generator will write it.

    The planner emits a REFUEL waypoint whenever the coalition owns a tanker
    squadron and places it by geometry alone; generation resolves it onto a
    tanker that can serve the jet and drops it when none can. The brief walks
    that route, or it counts a pass the kneeboard will not show and burns the
    legs to a point no tanker orbits.
    """
    tankers = planned_tankers(flight)
    if tankers is None:
        return waypoints
    layout = getattr(getattr(flight, "flight_plan", None), "layout", None)
    pre_push = getattr(layout, "pre_push_refuel", None)
    resolved = []
    for index, waypoint in enumerate(waypoints):
        if waypoint.waypoint_type is FlightWaypointType.REFUEL:
            is_pre_push = waypoint is pre_push
            rendezvous = refuel_rendezvous(
                flight.unit_type,
                flight.blue.is_blue,
                waypoint.position,
                tankers,
                theater_only=is_pre_push,
                probe_adapter=getattr(flight, "probe_adapter", False) is True,
            )
            if rendezvous is None:
                continue
            if not is_pre_push and too_far_off_route(waypoints, index, rendezvous):
                continue
            if rendezvous is not waypoint.position:
                waypoint = copy.copy(waypoint)
                waypoint.position = rendezvous
        resolved.append(waypoint)
    return resolved


def _about(lbs: float) -> str:
    """Pounds to the nearest hundred: the model is not better than that."""
    return f"{round(abs(lbs), -2):,.0f}"


def fuel_brief_text(brief: Optional[FuelBrief]) -> str:
    """The plain-words line under the fuel slider.

    Leads with what the jet lands with when it never plugs in. The tanker is named
    only when the sortie needs it, or when a pass on the route is not needed (the
    planner adds one whenever a tanker is up, whatever the fuel).
    """
    if brief is None:
        return "Fuel plan: no fuel model for this airframe."
    reserve = f"{brief.reserve_lbs:,.0f}"
    carried = (
        f"Burns about {_about(brief.burn_lbs)} of {_about(brief.carried_lbs)} lb "
        f"carried."
    )
    if brief.needs_the_tanker:
        text = (
            f"Fuel plan: needs the tanker. Without it you land about "
            f"{_about(brief.dry_margin_lbs)} lb under the {reserve} lb reserve; "
            f"with it, about {_about(brief.margin_lbs)} lb over. {carried}"
        )
    elif brief.is_short:
        text = (
            f"Fuel plan: short. You land about {_about(brief.dry_margin_lbs)} lb "
            f"under the {reserve} lb reserve. {carried} Add tanks, shorten the "
            f"route, or plan a tanker."
        )
    else:
        landed = brief.dry_margin_lbs + brief.reserve_lbs
        text = (
            f"Fuel plan: lands with about {_about(landed)} lb (reserve {reserve} lb). "
            f"{carried}"
        )
        if brief.refuel_passes:
            text += " Tanker: not needed."
    if brief.estimated:
        text += " Rough estimate: no measured fuel data for this jet."
    return text
