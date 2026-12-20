"""Tests for Upload to DKS (§139): what is sent, and what a refusal costs."""

from __future__ import annotations

from typing import Any

import pytest
from dcs.terrain.caucasus import Caucasus

from game.retlab.dks_client import DksError
from game.retlab.dks_upload import (
    PackageUpload,
    Wing,
    dks_station,
    mission_type,
    planned_pushes,
    planned_times,
    preset_rows,
    runway_end,
    store_key,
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
        self.inherits = ["flightPlan", "homePlate", "tanker"]
        self.package: dict[str, Any] = {}

    def call(self, tool: str, **asked: Any) -> dict[str, Any]:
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
        made = [{"designId": design, "version": 1} for design in flights]
        return {"masterDesignId": "M", "masterVersion": 1, "flights": made}

    def _bump(self, design: str, expected: int) -> dict[str, Any]:
        if expected != self.versions[design]:
            raise DksError("The design changed since you read it (version 1 → 2).")
        self.versions[design] += 1
        return {"version": self.versions[design]}

    def get_design(self, asked: dict[str, Any]) -> dict[str, Any]:
        package = {"inherits": list(self.inherits)}
        return {"version": self.versions[asked["designId"]], "package": package}

    def set_inheritance(self, asked: dict[str, Any]) -> dict[str, Any]:
        self.inherits.remove(asked["section"])
        self._bump(asked["flightId"], asked["expectedVersion"])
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
    return PackageUpload(
        client=site,  # type: ignore[arg-type]
        mission=_mission(*flights),
        terrain=Caucasus(),
        theater="Caucasus",
        name="Test - Turn 1",
        strike={260.0},
        utc_offset=4.0,
    )


WING = Wing("a", "Practice Squadron")


def test_only_squadrons_the_player_edits_are_offered() -> None:
    assert wings(Dks()) == ([WING], ["Watchers"])  # type: ignore[arg-type]


def test_a_player_flight_goes_up_with_its_wingmen() -> None:
    site = Dks()
    report = _upload(site, _flight("Client", "High"), _flight("High")).run(WING)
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
    runways = [{"name": "17-35", "headingTrueDeg": 173.5}]
    assert runway_end(runways, 350) == "35"
    assert runway_end(runways, 80) is None
    assert dks_station("F4E", 11, []) == "8"
    assert dks_station("F16C", 12, [str(i) for i in range(1, 10)]) is None
    assert store_key("AGM-45A Shrike ARM") == store_key("AGM-45 Shrike")
    assert store_key("3x Mk-82 (x)") == store_key("Mk-82×3")
