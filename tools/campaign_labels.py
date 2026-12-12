"""Reference labels for a campaign .miz: the real place each stand-in field plays.

Text boxes on the Common layer, which RetLab carries to every mission's F10 map (§136).
Used by the Vietnam build tools (Rolling Thunder 1967, Air Cav 1968).
"""

from __future__ import annotations

from dataclasses import dataclass

from dcs.drawing import Rgba
from dcs.drawing.drawings import StandardLayer
from dcs.mapping import LatLng, Point
from dcs.mission import Mission

#: Metres north of the field's reference point, so the label clears the field icon.
FIELD_LABEL_OFFSET_M = 3000

_TEXT = Rgba(255, 255, 255, 255)
_FILL = Rgba(0, 0, 0, 110)
_REGION_TEXT = Rgba(255, 220, 120, 255)
_REGION_FILL = Rgba(0, 0, 0, 0)


@dataclass(frozen=True)
class Region:
    text: str
    lat: float
    lon: float


def draw_labels(mission: Mission, fields: dict[str, str], regions: list[Region]) -> int:
    """Draw one label per field (DCS name -> real name) and one per region."""
    layer = mission.drawings.get_layer(StandardLayer.Common)
    airports = mission.terrain.airports
    drawn = 0
    for field_name, real_name in fields.items():
        if field_name not in airports:
            raise RuntimeError(f"label for unknown field {field_name}")
        position = airports[field_name].position.point_from_heading(
            0, FIELD_LABEL_OFFSET_M
        )
        layer.add_text_box(
            position,
            f"{real_name}\n({field_name})",
            color=_TEXT,
            fill=_FILL,
            font_size=12,
            border_thickness=0,
        )
        drawn += 1
    for region in regions:
        layer.add_text_box(
            Point.from_latlng(LatLng(region.lat, region.lon), mission.terrain),
            region.text,
            color=_REGION_TEXT,
            fill=_REGION_FILL,
            font_size=22,
            border_thickness=0,
        )
        drawn += 1
    return drawn
