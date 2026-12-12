"""§136 campaign map labels: text a campaign draws for players, carried to the F10 map.

Only text boxes on the campaign .miz's Common layer are carried; the Author layer
stays the campaign author's notebook (1968 Yankee Station keeps its notes there).
"""

from __future__ import annotations

from dataclasses import dataclass

from dcs.drawing import Rgba
from dcs.drawing.drawings import StandardLayer
from dcs.drawing.text_box import TextBox
from dcs.mapping import Point
from dcs.mission import Mission


@dataclass(frozen=True)
class MapLabel:
    text: str
    position: Point
    font_size: int
    color: Rgba
    fill: Rgba


def labels_from_mission(mission: Mission) -> list[MapLabel]:
    """The Common-layer text boxes of a campaign .miz, in drawing order."""
    layer = mission.drawings.get_layer(StandardLayer.Common)
    return [
        MapLabel(o.text, o.position, o.font_size, o.color, o.fill)
        for o in layer.objects
        if isinstance(o, TextBox) and o.text.strip()
    ]
