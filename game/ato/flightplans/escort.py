from __future__ import annotations

import math
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Type

from .airassault import AirAssaultLayout
from .airlift import AirliftLayout
from .csar import CsarLayout
from .formationattack import (
    FormationAttackBuilder,
    FormationAttackFlightPlan,
    FormationAttackLayout,
)
from .tacticaloverlay import TacticalOverlay, TacticalOverlayDisplay, escort_overlay
from .waypointbuilder import WaypointBuilder
from .. import FlightType
from ..flightwaypoint import FlightWaypoint
from ..packagewaypoints import PackageWaypoints
from ...utils import feet


@dataclass
class EscortLayout(FormationAttackLayout):
    """An escort's run ends at its Escort Hold.

    The TARGET point stays in the layout as the package-TOT reference but is not
    flown: it sat on the defended site, so a player escort's route ran through
    the SAM rings the shooters launch from outside of.
    """

    def is_hidden_target(self, waypoint: FlightWaypoint) -> bool:
        return self.initial is not None and any(waypoint is t for t in self.targets)

    def iter_waypoints(self) -> Iterator[FlightWaypoint]:
        for waypoint in super().iter_waypoints():
            if not self.is_hidden_target(waypoint):
                yield waypoint


class EscortFlightPlan(FormationAttackFlightPlan, TacticalOverlayDisplay):
    @staticmethod
    def builder_type() -> Type[Builder]:
        return Builder

    def tactical_overlay(self) -> TacticalOverlay:
        doctrine = self.flight.coalition.doctrine
        rng = (
            doctrine.sead_escort_engagement_range
            if self.flight.flight_type is FlightType.SEAD_ESCORT
            else doctrine.escort_engagement_range
        )
        # AI escorts fly the Escort task off the join, so they go where the package
        # goes: through its SAM detours, then home at the escort-hold anchor (the IP,
        # or a stand-off package's launch range). Not out to the target and back.
        hold = self.layout.initial
        far = hold.position if hold is not None else self.package.target.position
        route = [
            self.layout.join.position,
            *(wp.position for wp in self.layout.ingress_nav),
            far,
        ]
        return escort_overlay(route=route, engagement_range=rng)

    def _travel_time_to_waypoint(self, destination: FlightWaypoint) -> timedelta:
        # The unflown TARGET still times the escort, as if reached via the hold.
        layout = self.layout
        if not (
            isinstance(layout, EscortLayout) and layout.is_hidden_target(destination)
        ):
            return super()._travel_time_to_waypoint(destination)
        assert layout.initial is not None
        total = sum(
            (
                self.total_time_between_waypoints(a, b)
                for a, b in self.edges(until=layout.initial)
            ),
            timedelta(),
        ) + self.total_time_between_waypoints(layout.initial, destination)
        return timedelta(seconds=math.floor(total.total_seconds()))

    @property
    def split_time(self) -> datetime:
        # Avoid infinite recursion when this escort flight is itself the primary flight
        # This can happen when only escort flights remain in a package
        if (
            self.package.primary_flight
            and self.package.primary_flight != self.flight
            and self.package.primary_flight.flight_plan
        ):
            return self.package.primary_flight.flight_plan.mission_departure_time
        else:
            return super().split_time


class Builder(FormationAttackBuilder[EscortFlightPlan, FormationAttackLayout]):
    def layout(self) -> FormationAttackLayout:  # noqa: C901
        non_formation_escort = False
        if self.package.waypoints is None:
            self.package.waypoints = PackageWaypoints.create(
                self.package, self.coalition, dump_debug_info=False
            )
            if self.package.primary_flight:
                departure = self.package.primary_flight.flight_plan.layout.departure
                self.package.waypoints.join = departure.position.lerp(
                    self.package.target.position, 0.2
                )
                non_formation_escort = True

        builder = WaypointBuilder(self.flight)
        ingress, target = builder.escort(
            self.package.waypoints.ingress, self.package.target
        )
        if non_formation_escort:
            target.position = self.package.waypoints.join
        ingress.only_for_player = True
        target.only_for_player = True
        hold = None
        if not (self.flight.is_helo or non_formation_escort):
            hold = builder.hold(self._hold_point())

        join_pos = (
            WaypointBuilder.perturb(self.package.waypoints.ingress, feet(500))
            if self.flight.is_helo
            else self.package.waypoints.join
        )
        join = builder.join(join_pos)

        split = builder.split(self._get_split())

        is_helo = builder.flight.is_helo
        initial = builder.escort_hold(
            (
                target.position
                if is_helo
                else PackageWaypoints.escort_hold_point(self.package)
            ),
        )

        pf = self.package.primary_flight
        if pf and pf.flight_type is FlightType.CSAR:
            # Same shape as a transport: meet the helicopters on their run-in, cover
            # the pickup, and go home when they do.
            csar_layout = pf.flight_plan.layout
            assert isinstance(csar_layout, CsarLayout)
            join = builder.join(csar_layout.ingress.position)
            split = builder.split(csar_layout.arrival.position)
            initial = builder.escort_hold(csar_layout.pickup.position)
        elif pf and pf.flight_type in [
            FlightType.AIR_ASSAULT,
            FlightType.TRANSPORT,
        ]:
            layout = pf.flight_plan.layout
            assert isinstance(layout, AirAssaultLayout) or isinstance(
                layout, AirliftLayout
            )
            if isinstance(layout, AirliftLayout):
                ascent = layout.pickup_ascent or layout.drop_off_ascent
                assert ascent is not None
                join = builder.join(ascent.position)
                if layout.pickup and layout.drop_off_ascent:
                    join = builder.join(layout.drop_off_ascent.position)
            split = builder.split(layout.arrival.position)
            if layout.drop_off:
                initial = builder.escort_hold(
                    layout.drop_off.position,
                )

        refuel = self._build_refuel(builder)
        pre_push_refuel = self._build_pre_push_refuel(builder, hold)

        ingress_nav: list[FlightWaypoint] = []
        egress_nav: list[FlightWaypoint] = []
        # An air assault or airlift escort holds at the drop-off, and a
        # non-formation escort's TARGET is its join: both keep the whole route.
        package_escort = not non_formation_escort and not (
            pf and pf.flight_type in [FlightType.AIR_ASSAULT, FlightType.TRANSPORT]
        )
        if package_escort:
            ingress_nav, egress_nav = self._sam_detours(
                builder, builder.get_cruise_altitude, False
            )
            # AI escorts fly the Escort task off the join, as with ingress.
            for waypoint in ingress_nav + egress_nav:
                waypoint.only_for_player = True

        departure = builder.takeoff(self.flight.departure)
        nav_to_start = departure.position
        if pre_push_refuel is not None:
            nav_to_start = pre_push_refuel.position
        elif hold is not None:
            nav_to_start = hold.position
        nav_to = builder.nav_path(
            nav_to_start,
            join.position,
            builder.get_cruise_altitude,
        )

        nav_from = builder.nav_path(
            refuel.position if refuel else split.position,
            self.flight.arrival.position,
            builder.get_cruise_altitude,
        )

        layout_type = EscortLayout if package_escort else FormationAttackLayout
        return layout_type(
            departure=departure,
            hold=hold,
            pre_push_refuel=pre_push_refuel,
            nav_to=nav_to,
            join=join,
            ingress=ingress,
            initial=initial,
            targets=[target],
            split=split,
            refuel=refuel,
            nav_from=nav_from,
            arrival=builder.land(self.flight.arrival),
            divert=builder.divert(self.flight.divert),
            bullseye=builder.bullseye(),
            custom_waypoints=list(),
            ingress_nav=ingress_nav,
            egress_nav=egress_nav,
        )

    def build(self, dump_debug_info: bool = False) -> EscortFlightPlan:
        return EscortFlightPlan(self.flight, self.layout())
