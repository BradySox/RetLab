import abc
from dataclasses import dataclass

from dcs import Point

from game.utils import Distance


@dataclass(frozen=True)
class UiZone:
    points: list[Point]
    radius: Distance
    #: Draw the exact polygon through ``points`` instead of a ``radius`` buffer.
    polygon: bool = False


class UiZoneDisplay(abc.ABC):
    @abc.abstractmethod
    def ui_zone(self) -> UiZone: ...
