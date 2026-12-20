"""The mission's F10 drawings as a Google Earth file for DKS (RetLab, §139).

DKS takes drawings only from a file its user imports into a theater overlay by hand.
Only layers blue sees are written: red's and the mission editor's own stay out, as
does anything hidden. See the features doc §139.
"""

from __future__ import annotations

import math
import zipfile
from pathlib import Path
from typing import Any, Callable, Iterator, Optional
from xml.etree import ElementTree

_LAYERS = ("Blue", "Neutral", "Common")
_CIRCLE_POINTS = 48

#: (x, y) on the DCS map to (latitude, longitude).
ToLatLng = Callable[[float, float], tuple[float, float]]


def blue_drawings(mission: dict[str, Any]) -> Iterator[dict[str, Any]]:
    layers = (mission.get("drawings") or {}).get("layers") or {}
    for layer in layers.values():
        if layer.get("name") not in _LAYERS or not layer.get("visible", True):
            continue
        for drawing in (layer.get("objects") or {}).values():
            if drawing.get("visible", True):
                yield drawing


def outline(drawing: dict[str, Any]) -> list[tuple[float, float]]:
    """The drawing's points on the DCS map. Empty for a shape RetLab never draws."""
    x, y = drawing["mapX"], drawing["mapY"]
    if drawing.get("polygonMode") == "circle":
        turns = [2 * math.pi * i / _CIRCLE_POINTS for i in range(_CIRCLE_POINTS)]
        radius = drawing["radius"]
        return [(x + radius * math.cos(a), y + radius * math.sin(a)) for a in turns]
    points = [(x + p["x"], y + p["y"]) for p in (drawing.get("points") or {}).values()]
    if drawing.get("closed") and points and points[0] != points[-1]:
        points.append(points[0])
    return points


def front_lines(mission: dict[str, Any]) -> list[dict[str, Any]]:
    """The fronts DrawingsGenerator drew, by the name FrontLine gives them."""
    return [
        drawing
        for drawing in blue_drawings(mission)
        if drawing.get("primitiveType") == "Line"
        and str(drawing.get("name", "")).startswith("Front line ")
    ]


def write_kmz(mission: dict[str, Any], to_latlng: ToLatLng, target: Path) -> int:
    """Write every drawing blue sees to ``target``, and say how many there were."""
    root = ElementTree.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    document = ElementTree.SubElement(root, "Document")
    _text(document, "name", target.stem)
    count = 0
    for drawing in blue_drawings(mission):
        mark = _placemark(drawing, to_latlng)
        if mark is not None:
            document.append(mark)
            count += 1
    if count:
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as kmz:
            kml = ElementTree.tostring(root, encoding="utf-8", xml_declaration=True)
            kmz.writestr("doc.kml", kml)
    return count


def _placemark(
    drawing: dict[str, Any], to_latlng: ToLatLng
) -> Optional[ElementTree.Element]:
    def places(points: list[tuple[float, float]]) -> str:
        found = [to_latlng(x, y) for x, y in points]
        return " ".join(f"{lng:.6f},{lat:.6f},0" for lat, lng in found)

    kind = drawing.get("primitiveType")
    mark = ElementTree.Element("Placemark")
    name = drawing.get("text") if kind == "TextBox" else drawing.get("name")
    _text(mark, "name", str(name or "").replace("\n", " "))
    style = ElementTree.SubElement(mark, "Style")
    color = kml_color(drawing.get("colorString", "0xffffffff"))
    if kind == "TextBox":
        _text(ElementTree.SubElement(style, "LabelStyle"), "color", color)
        point = ElementTree.SubElement(mark, "Point")
        _text(point, "coordinates", places([(drawing["mapX"], drawing["mapY"])]))
        return mark

    points = outline(drawing)
    if len(points) < 2:
        return None
    line = ElementTree.SubElement(style, "LineStyle")
    _text(line, "color", color)
    # DCS counts thickness in its own units; a front line's 16 would bury the map.
    _text(line, "width", str(min(int(drawing.get("thickness", 2)), 5)))
    if kind == "Line":
        path = ElementTree.SubElement(mark, "LineString")
        _text(path, "tessellate", "1")
        _text(path, "coordinates", places(points))
        return mark
    if points[0] != points[-1]:
        points.append(points[0])
    fill = drawing.get("fillColorString", "0x00000000")
    area = ElementTree.SubElement(style, "PolyStyle")
    _text(area, "color", kml_color(fill))
    _text(area, "fill", "0" if fill.endswith("00") else "1")
    _text(area, "outline", "0" if color.startswith("00") else "1")
    shape = ElementTree.SubElement(mark, "Polygon")
    edge = ElementTree.SubElement(shape, "outerBoundaryIs")
    ring = ElementTree.SubElement(edge, "LinearRing")
    _text(ring, "coordinates", places(points))
    return mark


def kml_color(dcs_color: str) -> str:
    """0xRRGGBBAA, as DCS has it, to KML's AABBGGRR."""
    red, green, blue, alpha = (dcs_color[i : i + 2] for i in (2, 4, 6, 8))
    return f"{alpha}{blue}{green}{red}"


def _text(parent: ElementTree.Element, tag: str, text: str) -> None:
    ElementTree.SubElement(parent, tag).text = text
