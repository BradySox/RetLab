"""§136: only a campaign's Common-layer text reaches the F10 map."""

from __future__ import annotations

from types import SimpleNamespace

from dcs.drawing.drawings import StandardLayer
from dcs.mapping import Point
from dcs.mission import Mission
from dcs.terrain import Caucasus

from game.missiongenerator.drawingsgenerator import DrawingsGenerator
from game.theater.maplabels import labels_from_mission


def _campaign_miz() -> Mission:
    mission = Mission(Caucasus())
    common = mission.drawings.get_layer(StandardLayer.Common)
    author = mission.drawings.get_layer(StandardLayer.Author)
    common.add_text_box(Point(1000, 2000, mission.terrain), "Hanoi\n(Krasnodar)")
    common.add_text_box(Point(0, 0, mission.terrain), "   ")
    author.add_text_box(Point(0, 0, mission.terrain), "author's note")
    return mission


def test_only_common_layer_text_is_read() -> None:
    labels = labels_from_mission(_campaign_miz())
    assert [label.text for label in labels] == ["Hanoi\n(Krasnodar)"]
    assert (labels[0].position.x, labels[0].position.y) == (1000, 2000)


def test_labels_are_drawn_on_the_common_layer() -> None:
    labels = labels_from_mission(_campaign_miz())
    out = Mission(Caucasus())
    game = SimpleNamespace(theater=SimpleNamespace(map_labels=labels))
    DrawingsGenerator(out, game).generate_map_labels()  # type: ignore[arg-type]
    drawn = out.drawings.get_layer(StandardLayer.Common).objects
    assert [box.text for box in drawn] == ["Hanoi\n(Krasnodar)"]
    assert drawn[0].name == "Hanoi"
