"""Writing redrawn roads into a campaign .miz touches the roads and nothing else."""

from pathlib import Path
from typing import Any

import dcs
from dcs.mapping import Point
from dcs.vehicles import Armor

from tools.campaign_routes import redraw_in_miz
from tools.redraw_supply_roads import mission_roads


def _mission(path: Path) -> None:
    mission = dcs.Mission()
    blue = mission.coalition["blue"]
    cjtf = blue.add_country(dcs.countries.CombinedJointTaskForcesBlue())
    usa = mission.country("USA")

    def group(country: Any, name: str, y: float) -> None:
        at = Point(0, y, mission.terrain)
        new = mission.vehicle_group(country, name, Armor.M_113, at)
        for x in (5000, 10000):
            new.add_waypoint(Point(x, y, mission.terrain))

    group(cjtf, "Kept Route", 0)
    group(cjtf, "Cut Route", 1000)
    group(cjtf, "Twice Route", 2000)
    group(cjtf, "Twice Route", 3000)
    group(usa, "Armor-1", 4000)
    mission.save(str(path))


def _groups(path: Path) -> list[tuple[str, str, list[tuple[float, float]]]]:
    mission = dcs.Mission()
    mission.load_file(str(path))
    return [
        (country.name, str(g.name), [(p.position.x, p.position.y) for p in g.points])
        for country in mission.coalition["blue"].countries.values()
        for g in country.vehicle_group
    ]


def test_only_the_roads_change(tmp_path: Path) -> None:
    path = tmp_path / "test.miz"
    _mission(path)
    mission = dcs.Mission()
    mission.load_file(str(path))
    assert set(mission_roads(mission)) == {"Kept Route", "Cut Route", "Twice Route"}

    kept = [(0.0, 0.0), (3000.0, 500.0), (6000.0, 500.0), (10000.0, 0.0)]
    twice = [(0.0, 3000.0), (10000.0, 3000.0)]
    redraw_in_miz(path, {"Kept Route": kept, "Twice Route": twice}, {"Cut Route"})
    cjtf = dcs.countries.CombinedJointTaskForcesBlue.name
    armor = [(0.0, 4000.0), (5000.0, 4000.0), (10000.0, 4000.0)]
    assert sorted(_groups(path)) == sorted(
        [
            (cjtf, "Kept Route", kept),
            (cjtf, "Twice Route", twice),
            ("USA", "Armor-1", armor),
        ]
    )
