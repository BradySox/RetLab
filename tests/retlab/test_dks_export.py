"""Tests for Export for DKS (§139): what the copy drops, keeps and rewrites."""

from __future__ import annotations

import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import dcs.lua
import pytest

from game.retlab import dks_export
from game.retlab.dks_export import (
    NotThisCampaignError,
    clean_mission,
    export_for_dks,
)
from game.retlab.mission_archive import archived_missions_for_turn
from game.theater import fogofwar

KNOWN = "0001 | BEAR (SAM)"
UNKNOWN = "0002 | WOLF (SAM)"
BLUE_SITE = "0003 | OTTER (SAM)"


def _table(*items: Any) -> dict[int, Any]:
    return dict(enumerate(items, start=1))


def _country(**categories: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "name": "country",
        **{name: {"group": _table(*groups)} for name, groups in categories.items()},
    }


def _named(*names: str) -> list[dict[str, Any]]:
    return [{"name": name} for name in names]


def _point(x: float, eta: float, speed: float = 250.0) -> dict[str, Any]:
    return {"x": x, "y": 0.0, "ETA": eta, "speed": speed}


def _player_flight() -> dict[str, Any]:
    def unit(name: str, skill: str, ship: int) -> dict[str, Any]:
        callsign = {1: 3, 2: 8, 3: ship, "name": f"Uzi8{ship}"}
        return {"name": name, "skill": skill, "callsign": callsign}

    return {
        "name": "BEAR DEAD|22|F-16C_50|",
        "units": _table(unit("Pilot #1", "Client", 1), unit("Pilot #2", "High", 2)),
        "route": {
            "points": _table(
                _point(0, 0), _point(10_000, 900), _point(40_000, 1_000), _point(0, 900)
            )
        },
    }


def _mission() -> dict[str, Any]:
    return {
        "coalition": {
            "blue": {
                "country": _table(
                    _country(plane=[_player_flight()], vehicle=_named(BLUE_SITE))
                )
            },
            "red": {
                "country": _table(
                    _country(
                        vehicle=_named(UNKNOWN, KNOWN, "unit|81|1|T-55A|"),
                        static=_named("0009 | WOLF command"),
                        plane=_named("Herat BARCAP|1|Su-27|"),
                    )
                )
            },
            "neutrals": {
                "country": _table(
                    _country(
                        vehicle=_named("NeutralBorder|Iran|SA-10|1"),
                        plane=_named("NeutralBorder|Iran|F-14A", "Civil 1"),
                    )
                )
            },
        },
        "trigrules": {1: {"comment": "scripts"}},
        "trig": {"actions": {1: "a_do_script_file()"}},
        "triggers": {"zones": {1: {"name": "hidden command post"}}},
    }


def _names(mission: dict[str, Any], side: str, category: str) -> list[str]:
    country = mission["coalition"][side]["country"][1]
    groups = country.get(category, {}).get("group", {})
    assert list(groups) == list(range(1, len(groups) + 1))
    return [group["name"] for group in groups.values()]


ALL = {KNOWN, UNKNOWN, BLUE_SITE}


def test_only_known_enemy_sites_survive() -> None:
    mission = _mission()
    report = clean_mission(mission, ALL, {KNOWN, BLUE_SITE})

    # The static is a name the game does not know at all: dropped, not leaked.
    assert _names(mission, "red", "vehicle") == [KNOWN, "unit|81|1|T-55A|"]
    assert _names(mission, "red", "static") == []
    assert _names(mission, "red", "plane") == []
    assert _names(mission, "blue", "vehicle") == [BLUE_SITE]
    assert (report.sites_kept, report.sites_removed) == (1, 2)


def test_the_depot_of_an_unknown_motor_pool_is_dropped() -> None:
    mission = _mission()
    red = mission["coalition"]["red"]["country"][1]
    red["static"]["group"] = _table(*_named("BEAR Depot", "WOLF Depot", "Windsock"))
    clean_mission(mission, ALL, {KNOWN, "BEAR Depot"})
    assert _names(mission, "red", "static") == ["BEAR Depot", "Windsock"]


def test_border_defenses_go_and_other_neutrals_stay() -> None:
    mission = _mission()
    clean_mission(mission, ALL, ALL)
    assert _names(mission, "neutrals", "vehicle") == []
    assert _names(mission, "neutrals", "plane") == ["Civil 1"]


def test_leg_speeds_agree_with_leg_times() -> None:
    mission = _mission()
    clean_mission(mission, ALL, ALL)
    flight = mission["coalition"]["blue"]["country"][1]["plane"]["group"][1]
    points = flight["route"]["points"]
    assert points[2]["speed"] == 250.0  # starts at engine start; left alone
    assert points[3]["speed"] == pytest.approx(300.0)
    # Timed before the point it follows: the time moves, the speed stays.
    assert points[4]["speed"] == 250.0
    assert points[4]["ETA"] == pytest.approx(1_160.0)


def test_player_jets_are_named_by_callsign() -> None:
    mission = _mission()
    clean_mission(mission, ALL, ALL)
    flight = mission["coalition"]["blue"]["country"][1]["plane"]["group"][1]
    assert [unit["name"] for unit in flight["units"].values()] == [
        "Uzi 8-1",
        "Pilot #2",
    ]


def test_number_callsigns_keep_the_unit_name() -> None:
    assert dks_export.spoken_callsign(101) is None


def test_another_playthrough_is_refused() -> None:
    with pytest.raises(NotThisCampaignError):
        clean_mission(_mission(), {"0001 | FOX (SAM)"}, set())


def _game(known: bool) -> Any:
    def tgo(name: str, is_known: bool) -> Any:
        return SimpleNamespace(
            name=name,
            groups=[SimpleNamespace(group_name=name)],
            units=[],
            # The overview would make every site read as known.
            known_for=lambda viewer: is_known or fogofwar.fog_revealed(),
        )

    sites = [tgo(KNOWN, True), tgo(UNKNOWN, known), tgo(BLUE_SITE, True)]
    return SimpleNamespace(
        campaign_name="Red Tide",
        turn=3,
        theater=SimpleNamespace(ground_objects=sites),
    )


def _write_miz(path: Path) -> None:
    with zipfile.ZipFile(path, "w") as miz:
        miz.writestr("mission", dcs.lua.dumps(_mission(), "mission", 1))
        miz.writestr("theatre", "Afghanistan")
        miz.writestr("l10n/DEFAULT/state.lua", f"sites = '{UNKNOWN}'")


def test_export_leaves_the_source_alone_and_leaks_nothing(tmp_path: Path) -> None:
    source, target = tmp_path / "turn.miz", tmp_path / "copy.miz"
    _write_miz(source)
    before = source.read_bytes()

    fogofwar.set_fog_revealed(True)
    try:
        export_for_dks(_game(known=False), source, target)
    finally:
        fogofwar.set_fog_revealed(False)

    assert source.read_bytes() == before
    with zipfile.ZipFile(target) as miz:
        content = {name: miz.read(name).decode() for name in miz.namelist()}
    assert set(content) == {"mission", "theatre", "l10n/DEFAULT/mapResource"}
    assert UNKNOWN not in "".join(content.values())
    assert "hidden command post" not in content["mission"]
    assert KNOWN in content["mission"]


def test_the_copy_never_replaces_the_mission(tmp_path: Path) -> None:
    source = tmp_path / "turn.miz"
    _write_miz(source)
    with pytest.raises(ValueError):
        export_for_dks(_game(known=True), source, source)


def test_the_newest_mission_of_this_turn_is_picked(tmp_path: Path) -> None:
    for name in (
        "red_tide_turn03_20261219-120000.miz",
        "red_tide_turn03_20261218-120000.miz",
        "red_tide_turn02_20261220-120000.miz",
        "red_tide_2_turn03_20261220-120000.miz",
    ):
        (tmp_path / name).touch()
    found = archived_missions_for_turn(_game(known=True), tmp_path)
    assert found[-1].name == "red_tide_turn03_20261219-120000.miz"
    assert len(found) == 2
