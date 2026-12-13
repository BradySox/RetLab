from datetime import timedelta

from dcs.point import MovingPoint
from dcs.task import OrbitAction

from game.utils import meters
from .pydcswaypointbuilder import PydcsWaypointBuilder

#: How long past the package TOT a Shrike flight waits at its SEAD Search point.
SHRIKE_WAIT_AFTER_TOT = timedelta(minutes=5)


class ShrikeSeadSearchBuilder(PydcsWaypointBuilder):
    """The SEAD Search point of a Shrike flight: orbit until the radar lights.

    A Shrike can only be fired at a radar that is on. A flight that passed the
    point while the site was dark went home with every missile (2026-12-12), so it
    waits here until a few minutes after the package TOT. The RTB-on-winchester
    option still sends it home once the Shrikes are gone.
    """

    def add_tasks(self, waypoint: MovingPoint) -> None:
        speed = self.flight.squadron.aircraft.preferred_patrol_speed(
            meters(waypoint.alt)
        )
        release = self.package.time_over_target + SHRIKE_WAIT_AFTER_TOT
        self.add_stopping_orbit(
            waypoint,
            speed_kph=speed.kph,
            pattern=OrbitAction.OrbitPattern.Circle,
            stop_time=max(0, int((release - self.now).total_seconds())),
        )
