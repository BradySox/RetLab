"""Tests for Upload to DKS (§139): what is sent, and what a refusal costs."""

from __future__ import annotations

import threading
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from dcs.terrain.caucasus import Caucasus

from game.retlab.dks_client import DksError, NoAnswer
from game.retlab.dks_upload import (
    PackageUpload,
    Wing,
    dks_station,
    mission_type,
    planned_pushes,
    planned_times,
    preset_rows,
    runway_end,
    stand_in,
    store_key,
    target_name,
    target_time,
    threat_type,
    wings,
)


def _table(*items: Any) -> dict[int, Any]:
    return dict(enumerate(items, start=1))


def _point(
    name: str, x: float, eta: float, alt: float = 5000, kind: str = "Turning Point"
) -> dict[str, Any]:
    return {
        "name": name,
        "x": x,
        "y": 600_000.0,
        "ETA": eta,
        "speed": 200.0,
        "alt": alt,
        "alt_type": "BARO",
        "type": kind,
    }


def _jet(ship: int, skill: str, dcs_type: str = "F-16C_50") -> dict[str, Any]:
    return {
        "type": dcs_type,
        "skill": skill,
        "onboard_num": f"10{ship}",
        "callsign": {1: 8, 2: 2, 3: ship, "name": f"Devil2{ship}"},
        "AddPropAircraft": {
            "STN_L16": f"0020{ship}",
            "LaserCode100": 6,
            "LaserCode10": 8,
            "LaserCode1": 8,
        },
        "payload": {"pylons": {1: {"CLSID": "{GOOD}"}, 11: {"CLSID": "{BAD}"}}},
        "Radio": {1: {"channels": {1: 250.0, 2: 260.0, 3: 250.0}}},
    }


def _flight(*skills: str, dcs_type: str = "F-16C_50") -> dict[str, Any]:
    return {
        "name": f"BEAR DEAD|22|{dcs_type}|",
        "frequency": 250.0,
        "units": _table(*(_jet(i, s, dcs_type) for i, s in enumerate(skills, start=1))),
        "route": {
            "points": _table(
                _point("", -280_000, 0, kind="TakeOff"),
                _point("HOLD", -260_000, 600),
                _point("INGRESS", -220_000, 1400),
                _point("BEAR", -200_000, 1500, alt=0),
                _point("LANDING", -280_000, 1900, alt=0, kind="Land"),
                _point("BULLSEYE", -100_000, 1900, alt=0),
            )
        },
    }


def _sam(name: str, *types: str) -> dict[str, Any]:
    units = _table(*({"type": t, "x": -200_000.0, "y": 600_000.0} for t in types))
    return {"name": name, "units": units}


def _mission(*flights: dict[str, Any]) -> dict[str, Any]:
    wind = {"dir": 100, "speed": 5}
    return {
        "date": {"Year": 2005, "Month": 6, "Day": 1},
        "start_time": 43_200,
        "weather": {
            "wind": {"atGround": wind, "at2000": wind, "at8000": wind},
            "season": {"temperature": 20},
            "qnh": 760,
            "visibility": {"distance": 80_000},
        },
        "coalition": {
            "blue": {"country": _table({"plane": {"group": _table(*flights)}})},
            "red": {
                "country": _table(
                    {
                        "vehicle": {
                            "group": _table(
                                _sam("0001 | BEAR (SAM)", "Kub 2P25 ln", "Kub 2P25 ln"),
                                _sam("Front line armor", "ZSU-23-4 Shilka"),
                            )
                        }
                    }
                )
            },
        },
    }


class Dks:
    """A stand-in for the site. ``refuse`` names an op it turns down."""

    def __init__(self, refuse: str = "") -> None:
        self.refuse = refuse
        self.tried: list[dict[str, Any]] = []
        self.versions: dict[str, int] = {}
        self.inherits: dict[str, list[str]] = {}
        self.calls: Counter[str] = Counter()
        self.package: dict[str, Any] = {}
        self.overlays: list[dict[str, Any]] = []

    def call(self, tool: str, **asked: Any) -> dict[str, Any]:
        self.calls[tool] += 1
        return getattr(self, tool)(asked)

    def list_designs(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {
            "squadrons": [
                {"id": "a", "name": "Practice  Squadron", "canEdit": True},
                {"id": "b", "name": "Watchers", "canEdit": False},
            ]
        }

    def create_package(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.package = asked
        flights = [f"F{i}" for i in range(len(asked["flights"]))]
        self.versions = {design: 1 for design in ("M", *flights)}
        self.inherits = {d: ["flightPlan", "homePlate", "tanker"] for d in flights}
        made = [
            {"designId": design, "version": 1, "inherits": list(self.inherits[design])}
            for design in flights
        ]
        return {"masterDesignId": "M", "masterVersion": 1, "flights": made}

    def _bump(self, design: str, expected: int) -> dict[str, Any]:
        if expected != self.versions[design]:
            raise DksError("The design changed since you read it (version 1 → 2).")
        self.versions[design] += 1
        if design == "M":
            for flight in self.inherits:
                self.versions[flight] += 1
        return {"version": self.versions[design]}

    def get_design(self, asked: dict[str, Any]) -> dict[str, Any]:
        package = {"inherits": list(self.inherits.get(asked["designId"], []))}
        return {"version": self.versions[asked["designId"]], "package": package}

    def set_inheritance(self, asked: dict[str, Any]) -> dict[str, Any]:
        self._bump(asked["flightId"], asked["expectedVersion"])
        self.inherits[asked["flightId"]].remove(asked["section"])
        # The real site answers with the version from before the change.
        return {"version": asked["expectedVersion"]}

    def edit_design(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.tried += asked["ops"]
        for op in asked["ops"]:
            if any(point.get("type") == "BE" for point in op.get("waypoints", [])):
                raise DksError("type BE pins the point to the bullseye")
        if self.refuse in [op["op"] for op in asked["ops"]]:
            raise DksError("no")
        return self._bump(asked["designId"], asked["expectedVersion"])

    def list_overlays(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {"overlays": self.overlays}

    def create_overlay(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.overlays.append(asked)
        return {"created": True}

    def list_support_variants(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {}

    def list_airframes(self, asked: dict[str, Any]) -> dict[str, Any]:
        types = [{"code": code} for code in ("HOLD", "IP", "TGT", "BE")]
        return {"airframes": [{"waypoints": {"types": types}}]}

    def list_airfields(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {"airfields": {"items": []}}

    def list_stores(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {"pylonOrder": [str(i) for i in range(1, 10)] + ["5L", "5R"]}

    def check_loadout(self, asked: dict[str, Any]) -> dict[str, Any]:
        return {
            "stations": [
                {"station": s["station"], "ok": s["store"] == "{GOOD}"}
                for s in asked["stores"]
            ]
        }

    def get_airframe_radios(self, asked: dict[str, Any]) -> dict[str, Any]:
        ranges = [{"minMhz": 225, "maxMhz": 399.975}]
        return {
            "columns": [{"column": 1, "dcsRadio": 1, "bands": [{"ranges": ranges}]}]
        }

    def ops(self, name: str) -> list[dict[str, Any]]:
        return [op for op in self.tried if op["op"] == name]


def _upload(site: Dks, *flights: dict[str, Any]) -> PackageUpload:
    upload = PackageUpload(
        client=site,  # type: ignore[arg-type]
        mission=_mission(*flights),
        terrain=Caucasus(),
        theater="Caucasus",
        name="Test - Turn 1",
        strike={260.0},
        utc_offset=4.0,
    )
    # One at a time, so the tests can read the edits in order.
    upload.workers = 1
    return upload


WING = Wing("a", "Practice Squadron")


def test_only_squadrons_the_player_edits_are_offered() -> None:
    assert wings(Dks()) == ([WING], ["Watchers"])  # type: ignore[arg-type]


def test_a_player_flight_goes_up_with_its_wingmen() -> None:
    site = Dks()
    report = _upload(site, _flight("Client", "High")).run(WING)
    assert site.package["squadronId"] == "a"
    assert site.package["flights"] == [
        {"callsign": "Devil 2", "aircraft": "F16C", "missionType": "DEAD"}
    ]
    crew = site.ops("set_crew")[0]["rows"]
    assert [row["callsign"] for row in crew] == ["Devil 2-1", "Devil 2-2"]
    assert crew[1]["stn"] == "00202"
    assert crew[1]["laserCode"] == "1688"
    assert report.flights == 1
    assert report.threats == 1


def _drawing(name: str, kind: str, points: int = 0, **more: Any) -> dict[str, Any]:
    return {
        "name": name,
        "primitiveType": kind,
        "mapX": -200_000.0,
        "mapY": 600_000.0,
        "colorString": "0xff0000ff",
        "visible": True,
        "thickness": 16,
        "points": _table(*({"x": i * 2000, "y": i * i * 100} for i in range(points))),
        **more,
    }


def _with_drawings(upload: PackageUpload, *drawings: dict[str, Any]) -> None:
    layers = [
        {"name": "Blue", "visible": True, "objects": _table(*drawings)},
        {
            "name": "Red",
            "visible": True,
            "objects": _table(_drawing("Front line secret", "Line", 5)),
        },
    ]
    upload.mission["drawings"] = {"layers": _table(*layers)}


def test_the_front_line_goes_up_as_a_route_and_takes_an_ai_flights_place() -> None:
    site = Dks()
    others = [_ai("WOLF BAI", 1000 * n) for n in range(20)]
    upload = _upload(site, _flight("Client"), *others)
    _with_drawings(upload, _drawing("Front line Batumi/Kutaisi", "Line", 40))
    report = upload.run(WING)
    assert len(site.package["flights"]) == 16
    assert site.package["flights"][-1]["callsign"] == "FRONT LINE"
    assert (report.fronts, report.ai_flights, report.listed) == (1, 14, 6)
    line = site.ops("set_waypoints")[-1]["waypoints"]
    assert 2 <= len(line) <= 11
    assert line[0].pop("push") == "+10"
    assert all(set(point) == {"position", "name"} for point in line)


def test_two_fronts_are_numbered() -> None:
    site = Dks()
    upload = _upload(site, _flight("Client"))
    fronts = [_drawing(f"Front line {n}", "Line", 3) for n in "AB"]
    _with_drawings(upload, *fronts)
    upload.run(WING)
    names = [flight["callsign"] for flight in site.package["flights"]]
    assert names == ["Devil 2", "FRONT LINE 1", "FRONT LINE 2"]


def test_one_overlay_serves_every_turn_of_the_campaign(tmp_path: Path) -> None:
    site = Dks()
    for turn in (1, 2):
        upload = _upload(site, _flight("Client"))
        upload.overlay = "Test (RetLab)"
        upload.mission_file = tmp_path / f"turn {turn}.miz"
        report = upload.run(WING)
        assert report.overlay == "Test (RetLab)"
    assert len(site.overlays) == 1
    assert [op["enabled"] for op in site.ops("set_overlay")] == [True, True]


def test_a_refused_overlay_is_not_named_to_the_player(tmp_path: Path) -> None:
    site = Dks(refuse="set_overlay")
    upload = _upload(site, _flight("Client"))
    upload.mission_file = tmp_path / "turn.miz"
    assert upload.run(WING).overlay == ""


def _ai(name: str, off_to_the_side: float, dcs_type: str = "F-16C_50") -> Any:
    flight = _flight("High", "High", dcs_type=dcs_type)
    flight["name"] = f"{name}|5|{dcs_type}|"
    for point in flight["route"]["points"].values():
        point["y"] += off_to_the_side
    return flight


def test_ai_flights_follow_for_their_routes_only() -> None:
    site = Dks()
    report = _upload(site, _ai("WOLF BAI", 9000), _flight("Client")).run(WING)
    player, ai = site.package["flights"]
    assert (player["missionType"], ai["missionType"]) == ("DEAD", "BAI")
    assert len(site.ops("set_loadout")) == 1
    assert len(site.ops("set_comm_presets")) == 1
    assert site.ops("set_crew")[1]["rows"] == [
        {"callsign": "Devil 2-1"},
        {"callsign": "Devil 2-2"},
    ]
    points = site.ops("set_waypoints")[1]["waypoints"]
    assert [p["name"] for p in points] == ["HOLD", "INGRESS", "BEAR", "LANDING"]
    # One time, at the target. Holds would run a jet with no tanks out of fuel.
    assert [p.get("tot") for p in points] == [None, None, {"clock": "12:25:00L"}, None]
    assert not any("push" in point for point in points)
    assert (report.flights, report.ai_flights, report.listed) == (1, 1, 0)
    assert report.url.endswith("?board=F0")


def test_the_nearest_ai_flights_fill_the_package_and_the_rest_are_listed() -> None:
    site = Dks()
    others = [_ai("WOLF BAI", 1000 * n) for n in range(20, 3, -1)]
    own = _ai("BEAR Escort", 900_000)
    report = _upload(site, *others, own, _flight("Client")).run(WING)
    assert len(site.package["flights"]) == 16
    assert site.package["flights"][1]["missionType"] == "ESCORT"
    assert (report.ai_flights, report.listed) == (15, 3)
    (notes,) = site.ops("set_notes")
    assert notes["markdown"].count("| BAI | 2x F-16C_50 | WOLF | 12:25:00L |") == 3


def test_tankers_and_parked_jets_are_not_ai_flights() -> None:
    site = Dks()
    tanker, parked = _ai("Incirlik Refueling", 0), _ai("Incirlik BARCAP", 0)
    tanker["task"] = "Refueling"
    parked["route"]["points"] = _table(_point("", 0, 0))
    _upload(site, _flight("Client"), tanker, parked).run(WING)
    assert len(site.package["flights"]) == 1


def test_an_aircraft_dks_lacks_flies_as_a_stand_in() -> None:
    site = Dks()
    _upload(site, _flight("Client"), _ai("WOLF Strike", 0, "B-52H")).run(WING)
    assert site.package["flights"][1] == {
        "callsign": "Devil 2 (B-52H)",
        "aircraft": "F15E",
        "missionType": "STRIKE",
    }
    assert stand_in("Mirage-F1CE") == "F1EE"
    assert stand_in("KC-135") == "F15E"
    assert stand_in("C-130") == "C130J"
    assert stand_in("CH-53E") == "UH60L"
    assert stand_in("F-22A") == "F16C"


def test_a_refused_ai_route_does_not_stop_the_upload() -> None:
    site = Dks(refuse="set_waypoints")
    report = _upload(site, _flight("Client"), _ai("WOLF BAI", 0)).run(WING)
    assert report.ai_flights == 0
    assert not any("stopped early" in text for text in report.skipped)


def test_known_armor_and_the_front_go_on_the_map_after_the_sams() -> None:
    site = Dks()
    upload = _upload(site, _flight("Client"))
    red = upload.mission["coalition"]["red"]["country"][1]["vehicle"]["group"]
    red[3] = _sam("0002 | OTTER (Armor Group)", "T-72B", "T-72B")
    red[4] = _sam("unit|0|1|T-72B|", "T-72B")
    red[5] = _sam("Convoy 001", "BRDM-2")
    upload.run(WING)
    sam, armor, front = site.ops("add_threat")
    assert sam["threatType"] == "SA-6"
    assert (armor["symbol"], armor["ringNm"]) == ("ARM", 0)
    assert armor["showInList"] is False
    assert front["name"] == "Enemy front line"


def test_the_route_says_when_to_push_and_hit() -> None:
    site = Dks()
    _upload(site, _flight("Client")).run(WING)
    _, route = (op for op in site.tried if op["op"].endswith(("point", "waypoints")))
    hold, ingress, target, landing, bullseye = route["waypoints"]
    # 40 km at 200 m/s is 200 seconds, so the push is 600 seconds after the arrival.
    assert hold["tot"] == {"clock": "12:10:00L"}
    assert hold["push"] == "12:20:00L"
    assert ingress["type"] == "IP"
    assert target["type"] == "TGT"
    assert target["altitudeFt"] == hold["altitudeFt"]
    assert "altitudeFt" not in landing and "tot" not in landing
    assert bullseye["role"] == "none"
    assert "type" not in bullseye
    assert not any("speedKt" in waypoint for waypoint in route["waypoints"])


def test_an_air_start_is_not_timed_at_a_hold_it_cannot_reach() -> None:
    site = Dks()
    flight = _flight("Client")
    flight["route"]["points"][2]["ETA"] = 0
    _upload(site, flight).run(WING)
    hold = site.ops("set_waypoints")[0]["waypoints"][0]
    assert "tot" not in hold
    assert hold["push"] == "12:20:00L"


def test_tanks_go_on_before_the_route_is_timed() -> None:
    site = Dks()
    _upload(site, _flight("Client")).run(WING)
    order = [op["op"] for op in site.tried]
    assert order.index("set_loadout") < order.index("set_waypoints")


def test_refused_times_cost_the_times_and_not_the_route() -> None:
    site = Dks(refuse="set_waypoints")
    report = _upload(site, _flight("Client")).run(WING)
    first, second = site.ops("set_waypoints")
    assert any("tot" in waypoint for waypoint in first["waypoints"])
    assert not any("tot" in waypoint for waypoint in second["waypoints"])
    assert not any("type" in waypoint for waypoint in second["waypoints"])
    assert "DKS did not take Devil 2's timing" in report.skipped
    assert report.flights == 1


def test_a_store_dks_lacks_is_left_out_and_named() -> None:
    site = Dks()
    report = _upload(site, _flight("Client")).run(WING)
    assert site.ops("set_loadout")[0]["stations"] == [
        {"station": "1", "store": "{GOOD}"}
    ]
    assert "Devil 2: DKS does not have {BAD} on station 5R" in report.skipped


def test_only_numbered_sites_are_threats() -> None:
    site = Dks()
    _upload(site, _flight("Client")).run(WING)
    (threat,) = site.ops("add_threat")
    assert threat["threatType"] == "SA-6"
    assert threat["name"] == "BEAR (SAM)"


def test_same_callsign_twice_stays_two_flights() -> None:
    site = Dks()
    _upload(site, _flight("Client"), _flight("Client")).run(WING)
    names = [flight["callsign"] for flight in site.package["flights"]]
    assert names == ["Devil 2", "Devil 2 (2)"]


def test_nothing_is_made_without_a_flight_dks_can_plan() -> None:
    site = Dks()
    with pytest.raises(DksError):
        _upload(site, _flight("High"), _flight("Client", dcs_type="F-22A")).run(WING)
    assert not site.package


def test_an_edit_on_an_old_version_is_made_again() -> None:
    site = Dks()
    upload = _upload(site, _flight("Client"))
    make = site.create_package

    def moved_on(asked: dict[str, Any]) -> dict[str, Any]:
        answer = make(asked)
        site.versions["M"] = 5
        return answer

    site.create_package = moved_on  # type: ignore[method-assign]
    report = upload.run(WING)
    assert report.threats == 1
    assert not any("mission time" in text for text in report.skipped)


def test_each_flight_takes_few_calls() -> None:
    site = Dks()
    others = [_ai("WOLF BAI", 1000 * n) for n in range(15)]
    _upload(site, _flight("Client"), *others).run(WING)
    assert site.calls["get_design"] == 0
    # One for the package, three for the player, one for each AI flight.
    assert site.calls["edit_design"] == 1 + 3 + 15


def test_a_flight_whose_version_moved_on_is_read_again() -> None:
    site = Dks()
    upload = _upload(site, _flight("Client"))
    make = site.create_package

    def moved_on(asked: dict[str, Any]) -> dict[str, Any]:
        answer = make(asked)
        site.versions["F0"] = 7
        return answer

    site.create_package = moved_on  # type: ignore[method-assign]
    report = upload.run(WING)
    assert site.calls["get_design"] == 1
    assert "flightPlan" not in site.inherits["F0"]
    assert report.skipped == ["Devil 2: DKS does not have {BAD} on station 5R"]


def test_one_refused_part_does_not_cost_the_others() -> None:
    site = Dks(refuse="set_weather")
    report = _upload(site, _flight("Client")).run(WING)
    assert "DKS did not take the weather" in report.skipped
    assert not any("mission time" in text for text in report.skipped)
    assert report.threats == 1


def test_an_edit_without_a_clear_answer_is_not_made_twice() -> None:
    site = Dks()
    edit = site.edit_design

    def lost(asked: dict[str, Any]) -> dict[str, Any]:
        answer = edit(asked)
        if asked["designId"] == "M":
            raise NoAnswer("DKS answered with error 504.")
        return answer

    site.edit_design = lost  # type: ignore[method-assign]
    report = _upload(site, _flight("Client")).run(WING)
    assert len(site.ops("add_threat")) == 1
    assert "DKS did not take the weather" in report.skipped
    assert report.flights == 1


def test_flights_are_sent_side_by_side() -> None:
    site = Dks()
    edit, together = site.edit_design, threading.Barrier(3, timeout=10)

    def wait_for_the_others(asked: dict[str, Any]) -> dict[str, Any]:
        if any(op["op"] == "set_waypoints" for op in asked["ops"]):
            together.wait()
        return edit(asked)

    site.edit_design = wait_for_the_others  # type: ignore[method-assign]
    others = [_ai("WOLF BAI", 1000 * n) for n in range(5)]
    upload = _upload(site, _flight("Client"), *others)
    upload.workers = 3
    report = upload.run(WING)
    assert (report.flights, report.ai_flights) == (1, 5)


def test_a_stop_partway_still_hands_over_the_package() -> None:
    site = Dks()
    upload = _upload(site, _flight("Client"))
    report = upload.run(WING, cancelled=lambda: bool(site.package))
    assert report.url.endswith("?board=F0")
    assert report.flights == 0
    assert "stopped early" in report.skipped[-1]


def test_a_point_timed_before_the_last_one_moves_back() -> None:
    route = [_point("A", 0, 0), _point("B", 1000, 500), _point("C", 3000, 100)]
    assert planned_times(route) == [0, 500, 510]


def test_a_push_follows_the_ai_hold() -> None:
    hold = _point("HOLD", 0, 600)
    hold["task"] = {
        "params": {
            "tasks": {
                1: {
                    "id": "ControlledTask",
                    "params": {"task": {"id": "Orbit"}, "stopCondition": {"time": 900}},
                }
            }
        }
    }
    route = [_point("A", 0, 0), hold, _point("JOIN", 20_000, 1500)]
    assert planned_pushes(route, planned_times(route), landing=2) == {1: 900.0}


def test_presets_drop_filler_and_frequencies_out_of_range() -> None:
    radios = {1: {"channels": {1: 250.0, 2: 260.0, 3: 250.0, 4: 30.0}}}
    ranges = [{"minMhz": 225, "maxMhz": 399.975}]
    columns = [{"column": 1, "dcsRadio": 1, "bands": [{"ranges": ranges}]}]
    assert preset_rows(radios, columns, {260.0: "Strike"}) == [
        {"row": 1, "cells": [{"column": 1, "freqMhz": 250.0}]},
        {"row": 2, "cells": [{"column": 1, "freqMhz": 260.0, "name": "Strike"}]},
    ]


def test_small_rules() -> None:
    assert threat_type("S_75M_Volhov") == "SA-2"
    assert threat_type("Something new") == "Generic"
    assert mission_type("HAGFISH SEAD Escort|10|FA-18C_hornet|") == "SEAD Escort"
    assert mission_type("HAGFISH Escort|10|FA-18C_hornet|") == "ESCORT"
    assert target_name("HAGFISH SEAD Escort|10|FA-18C_hornet|") == "HAGFISH"
    patrol = [_point("", 0, 0), _point("RACETRACK START", 1000, 300)]
    assert target_time(patrol) == 300
    bombers = [_point("", 0, 0), _point("INGRESS", 1000, 400), _point("SPLIT", 0, 900)]
    assert target_time(bombers) == 400
    runways = [{"name": "17-35", "headingTrueDeg": 173.5}]
    assert runway_end(runways, 350) == "35"
    assert runway_end(runways, 80) is None
    assert dks_station("F4E", 11, []) == "8"
    assert dks_station("F16C", 12, [str(i) for i in range(1, 10)]) is None
    assert store_key("AGM-45A Shrike ARM") == store_key("AGM-45 Shrike")
    assert store_key("3x Mk-82 (x)") == store_key("Mk-82×3")
