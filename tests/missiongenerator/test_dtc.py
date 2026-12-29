"""Native DTC cartridge pre-population (§74).

Locks the cartridge JSON shapes against the format mined from the DCS ME's own
DTC editor (``CoreMods/aircraft/<type>/DTC``) + a working MP mission: the
``DTC/<name>.dtc`` files, the per-unit ``DTC.Cartridges``/``AutoLoad`` block,
ETA/TOS as seconds since midnight, SA/HSD elements, and the recon-fog
discipline on threat rings.
"""

from __future__ import annotations

from dataclasses import replace

import dataclasses
import json
import math
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

import pytest
from dcs.mission import Mission
from dcs.planes import FA_18C_hornet
from dcs.terrain import Caucasus

from game.ato.dtcoptions import DtcOptions
from game.ato.flighttype import FlightType
from game.ato.savedpoints import PointKind, SavedPoint
from game.ato.flightwaypoint import GROUND_MARKED_WAYPOINTS
from game.ato.flightwaypointtype import FlightWaypointType
from game.missiongenerator.dtc import DtcGenerator
from game.missiongenerator.dtc.cartridge import DtcCartridge
from game.missiongenerator.dtc.common import (
    SupportTrack,
    flot_segments,
    land_border_runs,
    red_land_boundary,
    support_boxes,
    support_tracks,
    SUPPORT_BOX_POINTS,
    SUPPORT_ORBIT_DIAMETER_M,
    steerpoint_altitude,
    dedupe_stations,
    known_enemy_threat_sites,
    sanitize_short_name,
    seconds_of_day,
)
from game.missiongenerator.dtc.generator import CARTRIDGE_BUILDERS
from game.missiongenerator.dtc.hornet import build_hornet_cartridge
from game.missiongenerator.dtc.savedpoints import kneeboard_numbers
from game.missiongenerator.dtc import tomcat
from game.missiongenerator.dtc.tomcat import (
    jdam_stations,
    MAX_ADDITIONAL_POINTS,
    TOMCAT_UNIT_TYPE,
    build_tomcat_cartridge,
    lookup_jdam_lar,
)
from game.missiongenerator.dtc.apache import build_apache_cartridge
from game.missiongenerator.dtc.roedata import (
    ATDT_FAMILIES,
    SOVEREIGNTY_FRIENDLY,
    SOVEREIGNTY_HOSTILE,
    SOVEREIGNTY_UNKNOWN,
    build_atdt,
)
from game.missiongenerator.dtc.viper import build_viper_cartridge

#: Metres per degree, near enough for a fake projection the tests only need to
#: be reversible.
DEG_M = 111120.0


class Pt:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

    def distance_to_point(self, other: "Pt") -> float:
        return math.hypot(self.x - other.x, self.y - other.y)

    def new_in_same_map(self, x: float, y: float) -> "Pt":
        return Pt(x, y)

    def latlng(self) -> Any:
        # DCS x is north, y is east.
        return SimpleNamespace(lat=self.x / DEG_M, lng=self.y / DEG_M)


class _FakeUnit:
    """A client unit: records the pydcs DTC binding calls."""

    def __init__(self) -> None:
        self.dtc_cartridges: list[dict[str, Any]] = []
        self.dtc_autoload = False

    def add_dtc_cartridge(
        self, name: str, default: bool = True, autoload: bool = True
    ) -> None:
        self.dtc_cartridges.append({"name": name, "default": default})
        self.dtc_autoload = autoload


class _FakeMission:
    """The mission seam the generator writes cartridges into."""

    def __init__(self) -> None:
        self.dtc_cartridges: dict[str, str] = {}

    def add_dtc_cartridge(self, name: str, content: str) -> None:
        self.dtc_cartridges[name] = content


def _aircraft(dcs_id: str) -> Any:
    """An AircraftType stand-in that can take gas from any tanker."""
    return SimpleNamespace(
        dcs_unit_type=SimpleNamespace(id=dcs_id),
        can_refuel_from=lambda tanker: True,
    )


def _waypoint(
    name: str,
    waypoint_type: FlightWaypointType,
    x: float,
    y: float,
    alt_m: float,
    tot: Optional[datetime],
    *,
    alt_type: str = "BARO",
    targets: Optional[list[Any]] = None,
) -> Any:
    return SimpleNamespace(
        name=name,
        display_name=name,
        waypoint_type=waypoint_type,
        position=Pt(x, y),
        alt=SimpleNamespace(meters=alt_m),
        alt_type=alt_type,
        tot=tot,
        departure_time=None,
        targets=targets or [],
        # Mirror the real FlightWaypoint property (none of these fakes fly over).
        marks_ground_for_player=waypoint_type in GROUND_MARKED_WAYPOINTS,
    )


class _Freq:
    """Hashable RadioFrequency stand-in (SimpleNamespace defines __eq__ and
    loses hashability, but frequencies key the channel map)."""

    def __init__(self, mhz: float) -> None:
        self.mhz = mhz


def _freq(mhz: float) -> Any:
    return _Freq(mhz)


def _runway(name: str, atc_mhz: Optional[float] = None) -> Any:
    return SimpleNamespace(
        airfield_name=name,
        atc=_freq(atc_mhz) if atc_mhz is not None else None,
        tacan=None,
        tacan_callsign=None,
        icls=None,
    )


def _flight(
    *,
    dcs_id: str = "FA-18C_hornet",
    callsign: str = "Wizard 1",
    blue: bool = True,
    clients: int = 1,
    flight_type: FlightType = FlightType.STRIKE,
    waypoints: Optional[list[Any]] = None,
    channel_map: Optional[dict[Any, list[Any]]] = None,
    arrival: Optional[Any] = None,
    dtc_options: Optional[DtcOptions] = None,
    work_zone: Optional[Any] = None,
) -> Any:
    intra = _freq(258.5)
    return SimpleNamespace(
        group_name=f"{callsign} group",
        callsign=callsign,
        friendly=SimpleNamespace(is_blue=blue),
        client_units=[_FakeUnit() for _ in range(clients)],
        aircraft_type=_aircraft(dcs_id),
        flight_type=flight_type,
        waypoints=waypoints or [],
        intra_flight_channel=intra,
        frequency_to_channel_map=channel_map or {},
        package=SimpleNamespace(frequency=None),
        departure=_runway("Kutaisi", 259.0),
        arrival=arrival if arrival is not None else _runway("Kutaisi", 259.0),
        divert=None,
        dtc_options=dtc_options if dtc_options is not None else DtcOptions(),
        saved_points=[],
        saved_drawings=[],
        mission_start=None,
        work_zone=work_zone,
    )


def _support_flight(flight_type: FlightType, callsign: str, start: Pt, end: Pt) -> Any:
    waypoints = [
        _waypoint(
            "RACETRACK START",
            FlightWaypointType.PATROL_TRACK,
            start.x,
            start.y,
            6000,
            None,
        ),
        _waypoint("RACETRACK END", FlightWaypointType.PATROL, end.x, end.y, 6000, None),
    ]
    return _flight(
        callsign=callsign,
        flight_type=flight_type,
        clients=0,
        waypoints=waypoints,
    )


def _mission_data(flights: list[Any], carriers: Optional[list[Any]] = None) -> Any:
    return SimpleNamespace(
        flights=flights,
        awacs=[],
        tankers=[],
        jtacs=[],
        carriers=carriers or [],
        package_frequency=lambda package: package.frequency,
    )


def _coalition(squadron_ids: Optional[list[str]] = None) -> Any:
    squadrons = [SimpleNamespace(aircraft=_aircraft(i)) for i in (squadron_ids or [])]
    return SimpleNamespace(
        air_wing=SimpleNamespace(iter_squadrons=lambda: iter(squadrons))
    )


@pytest.fixture(autouse=True)
def _no_terrain_height_grid(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin the nearest-field fallback; the grid lookup has its own tests."""
    from game.theater import terrainheights

    monkeypatch.setattr(terrainheights, "terrain_height", lambda name, x, y: None)


def _game(
    *,
    dtc_on: bool = True,
    controlpoints: Optional[list[Any]] = None,
    blue_ids: Optional[list[str]] = None,
    red_ids: Optional[list[str]] = None,
) -> Any:
    return SimpleNamespace(
        settings=SimpleNamespace(dtc_data_cartridges=dtc_on),
        conditions=SimpleNamespace(start_time=datetime(1988, 7, 15, 7, 0)),
        blue=_coalition(blue_ids),
        red=_coalition(red_ids),
        theater=SimpleNamespace(
            terrain=SimpleNamespace(name="Caucasus", airports={}),
            timezone=timezone(timedelta(hours=4)),
            conflicts=lambda: [],
            controlpoints=controlpoints or [],
        ),
    )


def _sam_cp(*, known: bool = True) -> Any:
    tgo = SimpleNamespace(
        name="SAM SA-2 Site",
        category="aa",
        known_for=lambda viewer: known,
        max_threat_range=lambda: SimpleNamespace(meters=43000.0),
        position=Pt(120000, -30000),
        groups=[SimpleNamespace(units=[SimpleNamespace(type="SA-2 launcher")])],
    )
    return SimpleNamespace(
        name="SAM SA-2 Site",
        position=Pt(120000, -30000),
        is_fleet=False,
        captured=SimpleNamespace(is_red=True),
        ground_objects=[tgo],
        runway_is_operational=lambda: True,
    )


def _airbase_cp(
    name: str,
    x: float,
    y: float,
    *,
    elevation_m: float = 0.0,
    red: bool = False,
    operational: bool = True,
) -> Any:
    return SimpleNamespace(
        name=name,
        position=Pt(x, y),
        field_elevation=SimpleNamespace(meters=elevation_m),
        captured=SimpleNamespace(is_red=red),
        is_fleet=False,
        runway_is_operational=lambda: operational,
        ground_objects=[],
    )


def test_channel_names_pass_the_dtc_filter() -> None:
    assert sanitize_short_name("CVN-71") == "CVN71"
    assert sanitize_short_name("Overlord 1-1") == "OVERL"
    assert sanitize_short_name("Arco") == "ARCO"


def test_eta_is_seconds_since_zulu_midnight() -> None:
    """Cartridge times are Zulu, not the local mission clock: the ME's own DTC
    manager subtracts the terrain's SummerTimeDelta, and both jets read TOT/TOS
    against a Zulu system clock. Caucasus is UTC+4, so 07:19:13 local is
    03:19:13Z."""
    game = _game()
    assert (
        seconds_of_day(game, datetime(1988, 7, 15, 7, 19, 13))
        == 3 * 3600 + 19 * 60 + 13
    )
    assert seconds_of_day(game, None) == 0


def test_eta_keeps_climbing_across_zulu_midnight() -> None:
    """The base is the mission day's Zulu midnight, not the wall clock's, so a
    sortie that crosses 00:00Z still hands the jet increasing times."""
    game = _game()
    game.conditions.start_time = datetime(1988, 7, 15, 22, 0)  # 18:00Z
    before = seconds_of_day(game, datetime(1988, 7, 15, 23, 30))  # 19:30Z
    after = seconds_of_day(game, datetime(1988, 7, 16, 5, 30))  # 01:30Z next day
    assert before == 19 * 3600 + 30 * 60
    assert after == 25 * 3600 + 30 * 60
    assert after > before


def test_eta_counts_from_the_mission_day_when_the_start_moves_back_past_midnight() -> (
    None
):
    """§104 can start the mission up to 30 min before the turn clock. A 04:10 local
    turn (00:10Z) that starts at 03:50 local begins on the previous Zulu day."""
    game = _game()
    game.conditions.start_time = datetime(1988, 7, 16, 4, 10)
    mission_start = datetime(1988, 7, 16, 3, 50)
    eta = seconds_of_day(game, datetime(1988, 7, 16, 4, 30), mission_start)
    assert eta == 24 * 3600 + 30 * 60


def test_threat_sites_respect_recon_fog() -> None:
    viewer = SimpleNamespace(is_blue=True)
    known = _game(controlpoints=[_sam_cp(known=True)])
    fogged = _game(controlpoints=[_sam_cp(known=False)])
    assert len(known_enemy_threat_sites(known, viewer)) == 1  # type: ignore[arg-type]
    assert known_enemy_threat_sites(fogged, viewer) == []  # type: ignore[arg-type]
    site = known_enemy_threat_sites(known, viewer)[0]  # type: ignore[arg-type]
    assert site.label == "2"
    assert site.range_m == 43000.0


def _hornet_fixture() -> tuple[Any, Any, Any]:
    takeoff = _waypoint(
        "TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, datetime(1988, 7, 15, 7, 5)
    )
    target = _waypoint(
        "TARGET",
        FlightWaypointType.TARGET_POINT,
        60000,
        80000,
        7620,
        datetime(1988, 7, 15, 7, 30),
        targets=[object()],
    )
    landing = _waypoint(
        "LANDING",
        FlightWaypointType.LANDING_POINT,
        0,
        0,
        0,
        datetime(1988, 7, 15, 8, 10),
    )
    awacs_freq = _freq(251.0)
    carrier = SimpleNamespace(
        unit_name="CVN-71 Theodore Roosevelt",
        callsign="Mother",
        tacan=SimpleNamespace(number=71, band=SimpleNamespace(value="X")),
        icls_channel=11,
        link4_freq=_freq(336.4),
        blue=SimpleNamespace(is_blue=True),
        ship_group=SimpleNamespace(
            units=[SimpleNamespace(name="CVN-71 Theodore Roosevelt", id=17)],
            points=[SimpleNamespace(position=Pt(-90000, 40000))],
        ),
    )
    flight = _flight(
        waypoints=[takeoff, target, landing],
        arrival=SimpleNamespace(
            airfield_name="CVN-71 Theodore Roosevelt",
            atc=_freq(304.25),
            tacan=None,
            tacan_callsign=None,
            icls=None,
        ),
    )
    flight.frequency_to_channel_map = {
        flight.intra_flight_channel: [SimpleNamespace(radio_id=2, channel=1)],
        awacs_freq: [SimpleNamespace(radio_id=1, channel=2)],
    }
    mission_data = _mission_data(
        [
            flight,
            _support_flight(
                FlightType.REFUELING, "Arco 1", Pt(10000, 10000), Pt(30000, 10000)
            ),
            _support_flight(
                FlightType.BARCAP, "Colt 1", Pt(-20000, 5000), Pt(-20000, 25000)
            ),
        ],
        carriers=[carrier],
    )
    mission_data.awacs = [
        SimpleNamespace(callsign="Overlord 1-1", freq=awacs_freq, group_name="ovl")
    ]
    game = _game(controlpoints=[_sam_cp()])
    return flight, mission_data, game


def test_hornet_cartridge_shape() -> None:
    flight, mission_data, game = _hornet_fixture()
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Test FA-18C")

    payload = json.loads(cartridge.to_json())
    assert set(payload) == {"data", "name", "type"}
    assert payload["type"] == "FA-18C_hornet"
    data = payload["data"]
    assert data["terrain"] == "Caucasus"

    # Waypoints: numbered to MATCH THE KNEEBOARD -- its row 0 (takeoff) is not
    # emitted, so STPT n is kneeboard waypoint n.
    nav_pts = data["WYPT"]["NAV_PTS"]
    assert [w["wypt_num"] for w in nav_pts] == [1, 2]
    assert [w["text_note"] for w in nav_pts] == ["TARGET", "LANDING"]
    assert all(w["R1"] for w in nav_pts)
    assert [w["R1_order"] for w in nav_pts] == [1, 2]

    # Route sequence: ETA absolute seconds, target flagged, routes 2/3 empty.
    route = data["WYPT"]["NAV_ROUTE"]
    assert route[1] == [] and route[2] == []
    assert route[0]["STPT1"]["ETA"] == 3 * 3600 + 30 * 60  # 07:30 local, UTC+4
    assert route[0]["STPT1"]["TGT"] is True
    assert route[0]["STPT2"]["TGT"] is False

    # NAV settings: the boat card pre-tuned.
    nav_settings = data["WYPT"]["NAV_SETTINGS"]
    assert nav_settings["TACAN"] == {
        "Mode": 1,
        "Channel": 71,
        "ChannelMode": 1,
        "OnOff": True,
    }
    assert nav_settings["ICLS"] == {"Channel": 11, "OnOff": True}
    assert nav_settings["ACLS"] == {"Frequency": 336.4, "OnOff": True}
    assert nav_settings["Home_Waypoint"] == {"FPAS_HOME_WP": 2}

    # COMM: allocator channels mirrored with names; defaults elsewhere.
    comm1 = data["COMM"]["COMM1"]
    comm2 = data["COMM"]["COMM2"]
    assert comm2["Channel_1"] == {
        "frequency": 258.5,
        "modulation": 0,
        "name": "WIZAR",
    }
    assert comm1["Channel_2"] == {
        "frequency": 251.0,
        "modulation": 0,
        "name": "OVERL",
    }
    assert comm1["Channel_3"]["name"] == "CH 3"  # untouched default
    assert data["COMM"]["mirror_COMM1"] is False

    # SA: the tanker racetrack, the SAM ring, styles visible. The COLT CAP
    # station is another flight's and stays off the page; this strike plan
    # has no hold point, so there is no own-orbit entry either.
    caps = data["SA"]["CAP_PTS"]
    assert [c["note"] for c in caps] == ["ARCO"]
    assert caps[0]["id"] == "CAP_PTS_1"
    assert caps[0]["course"] == pytest.approx(0.0)  # along +x = north
    assert caps[0]["length"] == pytest.approx(20000.0)
    mez = data["SA"]["MEZ_THRTS"]
    assert len(mez) == 1
    assert mez[0]["threat_type"] == "Custom"
    assert mez[0]["text"] == "2"
    assert mez[0]["threat_ring_radius"] == pytest.approx(23.2)
    assert data["SA"]["Default_FLOT_Line"] == 1


def test_hornet_designates_the_bullseye_as_the_aa_waypoint() -> None:
    """The A/A waypoint has to BE a waypoint in the database (EA guide p158),
    and the jet's stock slot 59 is past anything our routes emit."""
    flight, mission_data, game = _hornet_fixture()
    flight.waypoints = list(flight.waypoints) + [
        _waypoint("BULLSEYE", FlightWaypointType.BULLSEYE, 5000, 5000, 0, None)
    ]
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    nav_pts = data["WYPT"]["NAV_PTS"]
    assert nav_pts[-1]["text_note"] == "BULLSEYE"
    bulls = nav_pts[-1]["wypt_num"]
    assert data["WYPT"]["NAV_SETTINGS"]["AA_Waypoint"] == {
        "AA_WP_Number": bulls,
        "AA_WP_Enabled": True,
    }
    # A reference point, never a flown leg.
    assert nav_pts[-1]["R1"] is False
    assert f"STPT{bulls}" not in data["WYPT"]["NAV_ROUTE"][0]


def test_hornet_land_start_tunes_the_departure_fields_tacan() -> None:
    """A Hornet leaving an airbase gets that field's TACAN; the arrival's only
    when the departure has none. A boat recovery keeps the boat's card."""
    flight, mission_data, game = _hornet_fixture()
    mission_data.carriers = []
    flight.departure = _runway("Kutaisi", 259.0)
    flight.departure.tacan = SimpleNamespace(number=44, band=SimpleNamespace(value="X"))
    flight.arrival = _runway("Senaki", 259.0)
    flight.arrival.tacan = SimpleNamespace(number=31, band=SimpleNamespace(value="X"))
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "Land").to_json()
    )["data"]
    assert data["WYPT"]["NAV_SETTINGS"]["TACAN"]["Channel"] == 44
    assert data["WYPT"]["NAV_SETTINGS"]["TACAN"]["OnOff"] is True

    flight.departure.tacan = None
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "Land").to_json()
    )["data"]
    assert data["WYPT"]["NAV_SETTINGS"]["TACAN"]["Channel"] == 31


def test_hornet_aa_waypoint_stays_off_without_a_bullseye() -> None:
    """No bullseye in the plan means nothing to designate; leave the jet's own
    slot 59 selected and switched off rather than pointing at empty space."""
    flight, mission_data, game = _hornet_fixture()
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    assert data["WYPT"]["NAV_SETTINGS"]["AA_Waypoint"] == {
        "AA_WP_Number": 59,
        "AA_WP_Enabled": False,
    }


def test_viper_cartridge_shape() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    cartridge = build_viper_cartridge(flight, mission_data, game, "Test F-16C")
    data = json.loads(cartridge.to_json())["data"]

    nav_pts = data["MPD"]["NAV_PTS"]
    # Route first (kneeboard row 0 / takeoff not emitted, so STPT n matches
    # the kneeboard), then the tanker + CAP anchors as extra steerpoints.
    assert [p["note"] for p in nav_pts] == [
        "TARGET",
        "LANDING",
        "TKR ARCO",
    ]
    assert nav_pts[0]["TOS"] == 3 * 3600 + 30 * 60  # 07:30 local, UTC+4
    assert nav_pts[0]["isTOSEnabled"] is True
    assert nav_pts[2]["R1"] is False
    assert [p["type"] for p in nav_pts] == ["TGT", "STPT", "STPT"]

    threat = data["MPD"]["THREAT_PTS"]
    assert len(threat) == 1
    assert threat[0]["threatName"] == "Custom"
    assert threat[0]["radius"] == pytest.approx(43000.0)
    assert threat[0]["id"] == "THREAT_PTS56"

    # No COMM section: the Viper's schema has no channel names, so it could
    # only mirror the Radio table the miz already carries.
    assert "COMM" not in data


def test_viper_marks_the_target_and_the_run_in() -> None:
    """The HSD draws STPT as a circle, IP as a square and TGT as a triangle
    (EA guide p202), so the ingress and the target read at a glance."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint("IP", FlightWaypointType.INGRESS_STRIKE, 100, 100, 3000, None),
        _waypoint(
            "TARGET",
            FlightWaypointType.TARGET_POINT,
            200,
            200,
            0,
            None,
            targets=[object()],
        ),
        _waypoint("EGRESS", FlightWaypointType.NAV, 300, 300, 3000, None),
        _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None),
    ]
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    route = data["MPD"]["NAV_PTS"][:4]
    assert [p["type"] for p in route] == ["IP", "TGT", "STPT", "STPT"]
    # The id prefix stays STPT whatever the sub-type is (the editor's own rule).
    assert [p["id"] for p in route] == ["STPT1", "STPT2", "STPT3", "STPT4"]


def _saved(name: str) -> SavedPoint:
    return SavedPoint(
        kind=PointKind.WAYPOINT, name=name, x=1.0, y=2.0, altitude_ft=1000
    )


def test_hornet_saved_points_follow_the_route_on_sequence_two() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.saved_points = [_saved("SMOKE"), _saved("BRIDGE")]
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    nav_pts = data["WYPT"]["NAV_PTS"]
    assert [p["text_note"] for p in nav_pts] == ["TARGET", "LANDING", "SMOKE", "BRIDGE"]
    assert [p["wypt_num"] for p in nav_pts[2:]] == [3, 4]
    assert [(p["R1"], p["R2"], p["R2_order"]) for p in nav_pts[2:]] == [
        (False, True, 1),
        (False, True, 2),
    ]
    assert nav_pts[2]["alt"] == pytest.approx(304.8)
    # The kneeboard prints the number the jet gives the point.
    assert kneeboard_numbers(flight, game.settings) == [3, 4]


def test_saved_points_stay_out_when_the_route_section_is_off() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.saved_points = [_saved("SMOKE")]
    flight.dtc_options = DtcOptions(route=False)
    assert kneeboard_numbers(flight, game.settings) == [3]
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    assert "SMOKE" not in [p["text_note"] for p in data["WYPT"]["NAV_PTS"]]


def test_viper_saved_points_come_before_the_anchors_and_stop_at_24() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.saved_points = [_saved(f"P{n}") for n in range(30)]
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    nav_pts = data["MPD"]["NAV_PTS"]
    assert [p["note"] for p in nav_pts[:3]] == ["TARGET", "LANDING", "P0"]
    assert nav_pts[2]["R2"] is True and nav_pts[2]["R1"] is False
    assert nav_pts[-1]["number"] == 24
    assert "TKR ARCO" not in [p["note"] for p in nav_pts]
    numbers = kneeboard_numbers(flight, game.settings)
    assert numbers[:2] == [3, 4]
    assert numbers[21] == 24 and numbers[22] is None


def test_viper_route_stops_at_the_auto_sequencing_limit() -> None:
    """The jet auto-sequences only from STPT 1-20 (EA guide p223); a longer
    route would silently stop advancing itself past 20, and the support anchors
    must still land in the 21-25 tail rather than being dropped."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None)
    ] + [
        _waypoint(f"NAV{i}", FlightWaypointType.NAV, i * 100, i * 100, 3000, None)
        for i in range(1, 25)
    ]
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    nav_pts = data["MPD"]["NAV_PTS"]
    assert [p["note"] for p in nav_pts[:20]] == [f"NAV{i}" for i in range(1, 21)]
    assert [p["note"] for p in nav_pts[20:]] == ["TKR ARCO"]
    assert nav_pts[-1]["number"] == 21


def test_viper_never_writes_the_bullseye_steerpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """STPT 25 is the jet's bullseye, configured from the miz on load (EA guide
    p325). Test 36 wrote the AWACS anchor there and every bullseye readout
    pointed at the orbit instead of Aleppo, so the anchors stop at 24."""
    from dcs.mapping import Point

    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None)
    ] + [
        _waypoint(f"NAV{i}", FlightWaypointType.NAV, i * 100, i * 100, 3000, None)
        for i in range(1, 25)
    ]
    theater = game.theater
    monkeypatch.setattr(
        "game.missiongenerator.dtc.viper.support_tracks",
        lambda _md: [
            SupportTrack(
                callsign=f"TKR{n}",
                kind="TKR",
                start=Point(float(n * 1000), 0.0, theater.terrain),
                end=Point(float(n * 1000), 5000.0, theater.terrain),
                altitude_m=6000.0,
            )
            for n in range(10)
        ],
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    numbers = [p["number"] for p in data["MPD"]["NAV_PTS"]]
    assert numbers == list(range(1, 25))
    assert 25 not in numbers


def test_viper_geo_lines_stay_inside_their_partition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GEO_LINES owns steerpoints 31-55 and the editor refuses a 26th point, so
    more front than the partition holds is thinned rather than run on into the
    pre-planned-threat partition at 56."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    segments = [
        (f"Front {n}", [(float(n * 1000 + i), float(i)) for i in range(8)])
        for n in range(4)
    ]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    geo = data["MPD"]["GEO_LINES"]
    assert len(geo) == 25
    assert geo[-1]["id"] == "GEO_LINES55"
    # One continuous boundary on L1; the support boxes take the later sets, and
    # the boundary is what gives up points for them.
    boundary = [point for point in geo if point["L1"]]
    assert len(boundary) == 25 - sum(
        1 for point in geo if not point["L1"]
    )  # every point belongs to exactly one set
    assert all(not point["L2"] for point in boundary)


def _viper_with_fields(fields: list[Any], divert: Optional[str] = None) -> Any:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    game.theater.controlpoints = fields
    if divert is not None:
        flight.divert = _runway(divert)
    return flight, mission_data, game


def test_viper_destinations_lead_with_the_divert() -> None:
    """DEST owns steerpoints 81-99 (EA guide p203). The briefed divert leads;
    the rest sort by distance from the target so the nearest alternates are the
    ones that fit."""
    flight, mission_data, game = _viper_with_fields(
        [
            _airbase_cp("Vaziani", 200000, 200000),
            _airbase_cp("Kobuleti", 61000, 81000, elevation_m=17.0),
            _airbase_cp("Krasnodar", 400000, 400000, red=True),
            _airbase_cp("Senaki", 65000, 85000, operational=False),
            _airbase_cp("Batumi", 70000, 90000),
        ],
        divert="Vaziani",
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    dest = data["MPD"]["DEST"]
    # Red-held and unusable fields drop out; the divert leads, then by range
    # from the target at (60000, 80000). The tanker box's tag follows the fields.
    assert [d["note"] for d in dest] == ["Vaziani", "Kobuleti", "Batumi", "Tanker ARCO"]
    assert [d["id"] for d in dest] == ["DEST81", "DEST82", "DEST83", "DEST84"]
    assert [d["text"] for d in dest] == ["VAZ", "KOB", "BAT", "ARC"]
    assert dest[1]["alt"] == pytest.approx(17.0)
    assert dest[0]["number"] == 1


def test_viper_destination_labels_stay_three_characters() -> None:
    """The HSD shows three alphanumerics, so a collision has to fit in three."""
    flight, mission_data, game = _viper_with_fields(
        [
            _airbase_cp("Kutaisi", 61000, 81000),
            _airbase_cp("Kut-Al Field", 62000, 82000),
            _airbase_cp("CVN-71 Theodore Roosevelt", 63000, 83000),
        ]
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    labels = [d["text"] for d in data["MPD"]["DEST"]]
    assert labels == ["KUT", "KU2", "CVN", "ARC"]
    assert all(len(label) <= 3 for label in labels)


def test_viper_destinations_stop_at_the_partition_end() -> None:
    """Steerpoints 81-99 is 19 slots, and the editor refuses a 20th."""
    flight, mission_data, game = _viper_with_fields(
        [_airbase_cp(f"Field{n:02d}", 60000 + n * 1000, 80000) for n in range(25)]
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    dest = data["MPD"]["DEST"]
    assert len(dest) == 19
    assert dest[-1]["id"] == "DEST99"


def test_a_steerpoints_alt_is_the_altitude_the_miz_gives_the_jet() -> None:
    """The point's ``alt`` is what the cockpit shows (a Viper flown 2026-09-13
    with ``alt`` 131 ft / ``routeAltitude`` 22,000 ft read ELEV 131), and without
    a cartridge the jet takes it from the mission-editor waypoint altitude. So an
    en-route point carries its planned altitude and a ground-marked one the
    ground, the same in both fields. Writing the ground estimate into ``alt``
    (2026-08-20 to 2026-09-13) put every transit steerpoint at field elevation.
    """
    takeoff = _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None)
    nav = _waypoint("NAV", FlightWaypointType.NAV, 10000, 0, 6705, None)
    target = _waypoint(
        "TARGET", FlightWaypointType.TARGET_GROUP_LOC, 60000, 80000, 6705, None
    )
    land = _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 58, None)
    # Kneeboard row 0 (takeoff) is not emitted; the rest land on STPT 1/2/3.
    flight = _flight(waypoints=[takeoff, nav, target, land])
    mission_data = _mission_data([flight])
    game = _game()

    hornet = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "Test FA-18C").to_json()
    )["data"]
    nav_pts = hornet["WYPT"]["NAV_PTS"]
    route = hornet["WYPT"]["NAV_ROUTE"][0]
    # Nav point: the 6705 m it is flown at, in both fields.
    assert nav_pts[0]["alt"] == 6705
    assert route["STPT1"]["alt"] == 6705 and route["STPT1"]["altitudeType"] == 1
    # Target: ground-marked, and this game has no field with an elevation: 0.
    assert nav_pts[1]["alt"] == 0
    assert route["STPT2"]["alt"] == 0 and route["STPT2"]["altitudeType"] == 1
    # Landing: the field's own elevation (B79).
    assert nav_pts[2]["alt"] == 58

    flight.aircraft_type = _aircraft("F-16C_50")
    viper = json.loads(
        build_viper_cartridge(flight, mission_data, game, "Test F-16C").to_json()
    )["data"]
    steerpoints = viper["MPD"]["NAV_PTS"]
    assert steerpoints[0]["alt"] == 6705 and steerpoints[0]["routeAltitude"] == 6705
    assert steerpoints[1]["alt"] == 0 and steerpoints[1]["routeAltitude"] == 0
    assert steerpoints[1]["altitudeType"] == 1
    assert steerpoints[2]["alt"] == 58


def test_the_hornets_waypoint_elevation_stays_inside_the_editors_range() -> None:
    """WYPT_NAV.lua clamps a waypoint elevation to -2000..25000 ft; the route
    entry (ROUTE_SEQ.lua) allows 80,000 ft, so a high leg keeps its number
    there."""
    takeoff = _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None)
    high = _waypoint("NAV", FlightWaypointType.NAV, 10000, 0, 9144, None)
    land = _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None)
    flight = _flight(waypoints=[takeoff, high, land])
    hornet = json.loads(
        build_hornet_cartridge(
            flight, _mission_data([flight]), _game(), "Cap"
        ).to_json()
    )["data"]["WYPT"]
    assert hornet["NAV_PTS"][0]["alt"] == pytest.approx(25000 * 0.3048)
    assert hornet["NAV_ROUTE"][0]["STPT1"]["alt"] == 9144


def test_unit_dict_and_miz_round_trip(tmp_path: Path) -> None:
    mission = Mission(Caucasus())
    usa = mission.country("USA")
    group = mission.flight_group_inflight(
        usa,
        "DTC Test",
        FA_18C_hornet,
        mission.terrain.airports["Kutaisi"].position,
        altitude=6000,
        group_size=2,
    )
    cartridge = DtcCartridge(
        name="Test FA-18C",
        unit_type="FA-18C_hornet",
        terrain="Caucasus",
        data={"COMM": {}, "type": "FA-18C_hornet"},
    )
    mission.add_dtc_cartridge(cartridge.name, cartridge.to_json())
    group.units[0].add_dtc_cartridge(cartridge.name)

    lead = group.units[0].dict()
    wing = group.units[1].dict()
    assert lead["DTC"] == {
        "Cartridges": {1: {"default": True, "name": "Test FA-18C"}},
        "AutoLoad": True,
    }
    assert "DTC" not in wing

    miz = tmp_path / "dtc_test.miz"
    mission.save(str(miz))
    with zipfile.ZipFile(miz) as zf:
        payload = json.loads(zf.read("DTC/Test FA-18C.dtc"))
        assert payload["name"] == "Test FA-18C"
        mission_lua = zf.read("mission").decode("utf-8")
        assert '"AutoLoad"' in mission_lua
        assert "Test FA-18C" in mission_lua

    # The binding and the file both survive a load.
    reloaded = Mission(Caucasus())
    reloaded.load_file(str(miz))
    assert "Test FA-18C" in reloaded.dtc_cartridges
    unit = reloaded.country("USA").plane_group[0].units[0]
    assert unit.dtc_cartridges == [{"name": "Test FA-18C", "default": True}]
    assert unit.dtc_autoload


def _generator(game: Any, flights: list[Any]) -> DtcGenerator:
    return DtcGenerator(
        _FakeMission(),  # type: ignore[arg-type]
        game,
        _mission_data(flights),
    )


def test_generator_builds_only_blue_client_supported_flights(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built = []

    def fake_builder(flight: Any, md: Any, game: Any, name: str) -> DtcCartridge:
        built.append(name)
        return DtcCartridge(name, "FA-18C_hornet", "Caucasus", {})

    monkeypatch.setitem(CARTRIDGE_BUILDERS, "FA-18C_hornet", fake_builder)

    flights = [
        _flight(callsign="Wizard 1"),
        _flight(callsign="Wizard 1"),  # same callsign: name must dedupe
        _flight(callsign="Dodge 1", blue=False),
        _flight(callsign="Uzi 1", clients=0),
        _flight(callsign="Chevy 1", dcs_id="F-14B"),
    ]
    generator = _generator(_game(), flights)
    generator.generate()
    assert built == [
        "Retribution Wizard 1 FA-18C_hornet",
        "Retribution Wizard 1 FA-18C_hornet 2",
    ]
    assert len(generator.cartridges) == 2


def test_generator_respects_the_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(
        CARTRIDGE_BUILDERS,
        "FA-18C_hornet",
        lambda *args: pytest.fail("builder must not run when the setting is off"),
    )
    generator = _generator(_game(dtc_on=False), [_flight()])
    generator.generate()
    assert generator.cartridges == []


def test_generator_survives_a_builder_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(*args: Any) -> DtcCartridge:
        raise RuntimeError("boom")

    monkeypatch.setitem(CARTRIDGE_BUILDERS, "FA-18C_hornet", broken)
    generator = _generator(_game(), [_flight()])
    generator.generate()
    assert generator.cartridges == []


def test_per_flight_override_beats_the_campaign_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_builder(f: Any, md: Any, g: Any, name: str) -> DtcCartridge:
        return DtcCartridge(name, "FA-18C_hornet", "Caucasus", {})

    monkeypatch.setitem(CARTRIDGE_BUILDERS, "FA-18C_hornet", fake_builder)
    # Campaign OFF, flight forced ON -> builds.
    generator = _generator(
        _game(dtc_on=False),
        [_flight(callsign="Force On", dtc_options=DtcOptions(enabled=True))],
    )
    generator.generate()
    assert len(generator.cartridges) == 1
    # Campaign ON, flight forced OFF -> skipped.
    generator = _generator(
        _game(),
        [_flight(callsign="Force Off", dtc_options=DtcOptions(enabled=False))],
    )
    generator.generate()
    assert generator.cartridges == []


def test_all_sections_off_builds_no_cartridge(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        CARTRIDGE_BUILDERS,
        "FA-18C_hornet",
        lambda *args: pytest.fail("an empty cartridge must not be built"),
    )
    # Programmatic all-off: a section flag added later must not quietly
    # revive this cartridge (roe_table did exactly that on its first run).
    bare = DtcOptions(
        **{f.name: False for f in dataclasses.fields(DtcOptions) if f.type == "bool"}  # type: ignore[arg-type]
    )
    generator = _generator(_game(), [_flight(dtc_options=bare)])
    generator.generate()
    assert generator.cartridges == []


def test_hornet_sections_are_omitted_when_off() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.dtc_options = DtcOptions(
        comms=False, route=False, friendly_orbits=False, threat_rings=False
    )
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Trimmed")
    data = json.loads(cartridge.to_json())["data"]
    assert "COMM" not in data
    # nav_aids stays on: WYPT present with the boat tuned but no steerpoints.
    assert data["WYPT"]["NAV_PTS"] == []
    assert data["WYPT"]["NAV_SETTINGS"]["TACAN"]["OnOff"] is True
    # flot_and_zones stays on: SA present, but no CAP orbits and no MEZ rings.
    assert data["SA"]["CAP_PTS"] == []
    assert data["SA"]["MEZ_THRTS"] == []
    assert len(data["SA"]["FAOR_FLOT"]["FLOT"]) == 0  # fake game has no fronts

    flight.dtc_options = DtcOptions(
        nav_aids=False, flot_and_zones=False, friendly_orbits=False, threat_rings=False
    )
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Route Only")
    data = json.loads(cartridge.to_json())["data"]
    assert "SA" not in data
    assert len(data["WYPT"]["NAV_PTS"]) == 2  # kneeboard rows 1..N
    assert data["WYPT"]["NAV_SETTINGS"]["TACAN"]["OnOff"] is False


def test_viper_sections_are_omitted_when_off() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.dtc_options = DtcOptions(comms=False, route=False, destinations=False)
    cartridge = build_viper_cartridge(flight, mission_data, game, "Anchors Only")
    data = json.loads(cartridge.to_json())["data"]
    assert "COMM" not in data
    # Route off, friendly orbits on: only the support anchors load.
    assert [p["note"] for p in data["MPD"]["NAV_PTS"]] == ["TKR ARCO"]

    flight.dtc_options = DtcOptions(
        comms=False,
        route=False,
        nav_aids=False,
        flot_and_zones=False,
        friendly_orbits=False,
        threat_rings=True,
        destinations=False,
    )
    cartridge = build_viper_cartridge(flight, mission_data, game, "Threats Only")
    data = json.loads(cartridge.to_json())["data"]
    assert data["MPD"]["NAV_PTS"] == []
    assert data["MPD"]["GEO_LINES"] == []
    assert len(data["MPD"]["THREAT_PTS"]) == 1


def test_flot_populates_when_a_front_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    """The FLOT half of option 4 -- every other test runs a game with no fronts
    (conflicts() == []), so the front-line geometry reaching FAOR_FLOT (Hornet)
    and GEO_LINES (Viper) was never exercised. flot_segments itself mirrors the
    trusted F10 frontline drawing; this locks the builders consuming it."""
    flight, mission_data, game = _hornet_fixture()
    flight.flight_type = FlightType.CAS  # the Hornet's front line is CAS-only
    segments = [
        ("Front A", [(1000.0, 2000.0), (3000.0, 4000.0)]),
        ("Front B", [(5000.0, 6000.0), (7000.0, 8000.0)]),
    ]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )

    hornet = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    flot = hornet["SA"]["FAOR_FLOT"]["FLOT"]
    # Two fronts, chained into one continuous boundary on one line.
    assert [line["note"] for line in flot] == ["FLOT"]
    assert flot[0]["id"] == "FLOT_1"
    assert flot[0]["num"] == 1
    assert [(p["x"], p["y"]) for p in flot[0]["points"]] == [
        (1000.0, 2000.0),
        (3000.0, 4000.0),
        (5000.0, 6000.0),
        (7000.0, 8000.0),
    ]

    flight.aircraft_type = _aircraft("F-16C_50")
    viper = json.loads(
        build_viper_cartridge(flight, mission_data, game, "V").to_json()
    )["data"]
    geo = viper["MPD"]["GEO_LINES"]
    # Two 2-point fronts chained = 4 points, all on the one line set.
    boundary = [point for point in geo if point["L1"]]
    assert len(boundary) == 4
    assert [point["note"] for point in boundary] == ["FLOT"] * 4
    assert all(point["L2"] is False for point in boundary)
    assert [(point["x"], point["y"]) for point in boundary] == [
        (1000.0, 2000.0),
        (3000.0, 4000.0),
        (5000.0, 6000.0),
        (7000.0, 8000.0),
    ]


def _track(callsign: str, cx: float, cy: float, course: float, length: float) -> Any:
    half = length / 2.0
    dx = math.cos(math.radians(course)) * half
    dy = math.sin(math.radians(course)) * half
    return SupportTrack(
        callsign=callsign,
        kind="CAP",
        start=Pt(cx - dx, cy - dy),  # type: ignore[arg-type]
        end=Pt(cx + dx, cy + dy),  # type: ignore[arg-type]
    )


def test_wave_relief_duplicates_collapse_to_stations() -> None:
    # The nine CAP entries a flown 2026-07-19 miz actually carried (center
    # x/y, course, length): three stations flown as three jittered waves
    # each, which filled all nine Hornet SA slots and squeezed out every
    # tanker/AWACS orbit -- the reported "missing quite a few race tracks".
    waves = [
        _track("FORD", -24468, -404462, 56, 43244),
        _track("FORD", -4741, -383779, 62, 60018),
        _track("JEDI", 40, -406873, 74, 60759),
        _track("UZI", -25732, -406336, 56, 59938),
        _track("UZI", -2637, -379822, 62, 35138),
        _track("DODGE", 5270, -388631, 74, 44069),
        _track("PONTI", -20464, -398527, 56, 59184),
        _track("UZI", -1618, -377906, 62, 34482),
        _track("COLT", 1501, -401777, 74, 62656),
    ]
    stations = dedupe_stations(waves)
    assert [s.callsign for s in stations] == ["FORD", "FORD", "JEDI"]


def test_distinct_stations_survive_dedupe() -> None:
    far_apart = [
        _track("ALPHA", 0, 0, 90, 20000),
        _track("BRAVO", 60000, 0, 90, 20000),  # 60 km away: its own station
        _track("CHARL", 0, 100, 0, 20000),  # co-located but perpendicular
    ]
    assert len(dedupe_stations(far_apart)) == 3


def test_other_flights_cap_stations_never_appear() -> None:
    """However many CAP stations the ATO flies, none of them is this jet's
    business: the page carries its own orbit and the support orbits only."""
    flight, mission_data, game = _hornet_fixture()
    for callsign, x in (("Colt 2", -17000), ("Ford 1", 30000), ("Uzi 1", 50000)):
        mission_data.flights.append(
            _support_flight(FlightType.BARCAP, callsign, Pt(x, 6500), Pt(x, 26500))
        )
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Crowded")
    caps = json.loads(cartridge.to_json())["data"]["SA"]["CAP_PTS"]
    assert [c["note"] for c in caps] == ["ARCO"]


def test_own_racetrack_leads_and_is_preselected() -> None:
    """A flight that flies a racetrack gets it as CAP point 1, selected at
    spawn; the tanker follows; the other flight's COLT station never appears."""
    flight, mission_data, game = _hornet_fixture()
    flight.flight_type = FlightType.BARCAP
    flight.waypoints = list(flight.waypoints) + [
        _waypoint(
            "RACETRACK START", FlightWaypointType.PATROL_TRACK, -40000, 5000, 6000, None
        ),
        _waypoint(
            "RACETRACK END", FlightWaypointType.PATROL, -40000, 25000, 6000, None
        ),
    ]
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Own CAP")
    data = json.loads(cartridge.to_json())["data"]["SA"]
    assert [c["note"] for c in data["CAP_PTS"]] == ["WIZAR", "ARCO"]
    assert data["CAP_PTS"][0]["course"] == pytest.approx(90.0)
    assert data["Default_CAP_Point"] == 1


def _with_hold(flight: Any) -> None:
    flight.waypoints = (
        [flight.waypoints[0]]
        + [_waypoint("HOLD", FlightWaypointType.LOITER, 15000, 15000, 6000, None)]
        + list(flight.waypoints[1:])
    )


def test_a_flight_without_an_orbit_gets_a_track_at_its_hold() -> None:
    """Not a true orbiting plan, so instead of no track at all the page gets
    one at the hold point -- the minimum-length racetrack, selected at spawn."""
    flight, mission_data, game = _hornet_fixture()
    _with_hold(flight)
    cartridge = build_hornet_cartridge(flight, mission_data, game, "Hold")
    data = json.loads(cartridge.to_json())["data"]["SA"]
    caps = data["CAP_PTS"]
    assert [c["note"] for c in caps] == ["WIZAR", "ARCO"]
    assert (caps[0]["x"], caps[0]["y"]) == (15000, 15000)
    assert caps[0]["length"] == pytest.approx(3704.0)
    assert data["Default_CAP_Point"] == 1


def test_the_hold_stand_in_reaches_the_viper_and_tomcat_too() -> None:
    flight, mission_data, game = _hornet_fixture()
    _with_hold(flight)
    flight.aircraft_type = _aircraft("F-16C_50")
    nav_pts = json.loads(
        build_viper_cartridge(flight, mission_data, game, "Hold").to_json()
    )["data"]["MPD"]["NAV_PTS"]
    # The route takes 1-3 (hold, target, landing); the anchors follow.
    assert [p["note"] for p in nav_pts[3:]] == ["HOLD WIZAR", "TKR ARCO"]

    flight.aircraft_type = _aircraft(TOMCAT_UNIT_TYPE)
    points = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Hold").to_json()
    )["data"]["NAV"][0]["additional_points"]
    assert [p["name"] for p in points] == ["WIZAR", "ARCO", "SA2XHA"]


def test_viper_dest_paints_the_enemy_field_being_worked_over() -> None:
    """An OCA Viper wants the target field on the HSD, and only the DEST
    partition draws an airfield: it lands right after the briefed divert."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.divert = _runway("Batumi")
    # The target is at (60000, 80000); the red field sits 5 km from it.
    game.theater.controlpoints = [
        _airbase_cp("Batumi", -9000, 3000),
        _airbase_cp("Kutaisi", 0, 0),
        _airbase_cp("Senaki", 62000, 84000, red=True),
        _airbase_cp("Sukhumi", 200000, 200000, red=True),
    ]
    dest = json.loads(
        build_viper_cartridge(flight, mission_data, game, "OCA").to_json()
    )["data"]["MPD"]["DEST"]
    assert [d["note"] for d in dest] == ["Batumi", "Senaki", "Kutaisi", "Tanker ARCO"]
    assert dest[1]["id"] == "DEST82"


def test_old_saves_default_the_flight_options() -> None:
    from game.ato.flight import Flight
    from game.settings import Settings

    flight = object.__new__(Flight)
    state = {"squadron": SimpleNamespace(settings=Settings()), "roster": None}
    flight.__setstate__(state)
    assert isinstance(flight.dtc_options, DtcOptions)
    assert flight.dtc_options.enabled is None
    assert flight.dtc_options.any_content


def test_generator_skips_a_builder_that_returns_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(CARTRIDGE_BUILDERS, "FAKE-JET", lambda *args: None)
    flight = _flight(dcs_id="FAKE-JET", callsign="Rhino 1")
    generator = _generator(_game(), [flight])
    generator.generate()
    assert generator.cartridges == []
    assert flight.client_units[0].dtc_cartridges == []


def test_super_hornets_take_no_cartridge() -> None:
    """Removed 2026-08-22: the mod's descriptor has no SA table, and the comm
    presets and route already reach the jet through the miz."""
    for dcs_id in ("FA-18E", "FA-18F", "EA-18G", "FA-18ET", "FA-18FT"):
        assert dcs_id not in CARTRIDGE_BUILDERS


def _tomcat_fixture() -> tuple[Any, Any, Any]:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft(TOMCAT_UNIT_TYPE)
    flight.callsign = "Dodge 1"
    flight.waypoints = [
        _waypoint(
            "TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, datetime(1988, 7, 15, 7, 5)
        ),
        _waypoint(
            "INGRESS",
            FlightWaypointType.INGRESS_STRIKE,
            40000,
            40000,
            6096,
            datetime(1988, 7, 15, 7, 25),
            targets=[object()],
        ),
        _waypoint(
            "POWER PLANT",
            FlightWaypointType.TARGET_POINT,
            80000,
            40000,
            6096,
            datetime(1988, 7, 15, 7, 30),
            targets=[object()],
        ),
        _waypoint(
            "LANDING",
            FlightWaypointType.LANDING_POINT,
            0,
            0,
            0,
            datetime(1988, 7, 15, 8, 10),
        ),
        _waypoint("BULLSEYE", FlightWaypointType.BULLSEYE, 5000, 5000, 0, None),
        _waypoint("BATUMI", FlightWaypointType.DIVERT, -9000, 3000, 0, None),
    ]
    mission_data.flights[0] = flight
    return flight, mission_data, game


def test_tomcat_is_registered_but_the_plain_f14b_is_not() -> None:
    """F14/Entry/F-14B.lua sets DTC only for the F-14BU rewrite, so a cartridge
    bound to any other Tomcat would have nothing to read it."""
    assert CARTRIDGE_BUILDERS[TOMCAT_UNIT_TYPE] is build_tomcat_cartridge
    assert "F-14B" not in CARTRIDGE_BUILDERS
    assert "F-14A-135-GR" not in CARTRIDGE_BUILDERS


def test_tomcat_leaves_plan_one_waypoints_to_the_me_route() -> None:
    """Plan 1 IS the miz route -- the editor greys its waypoint fields out for
    that reason, so the cartridge adds only what a route cannot carry."""
    flight, mission_data, game = _tomcat_fixture()
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Test F-14BU")
    payload = json.loads(cartridge.to_json())
    assert payload["type"] == TOMCAT_UNIT_TYPE
    data = payload["data"]
    assert data["type"] == TOMCAT_UNIT_TYPE
    assert data["cartridge_name"] == "DODGE1"

    plans = data["NAV"]
    assert len(plans) == 12
    assert plans[0]["waypoints"] == []
    # An empty name keeps the editor's own "1: ME Route" label.
    assert plans[0]["name"] == ""
    assert plans[0]["route_as_line"] is False
    # Plan 2 is ours; 3-12 stay untouched.
    assert all(plan == _EMPTY_PLAN for plan in plans[2:])


#: What an untouched plan looks like -- createFlightPlan() in the descriptor.
_EMPTY_PLAN = {
    "name": "",
    "waypoints": [],
    "lines": [],
    "additional_points": [],
    "route_as_line": False,
}


def test_tomcat_route_lands_on_plan_two_with_the_jets_name_codes() -> None:
    """The ED-authored cartridge in hand puts the flown route on plan 2 with
    route_as_line set, TOTs rather than speeds, and names carrying the codes
    (IPORCXIP). Plan 1 is left to the mission editor."""
    flight, mission_data, game = _tomcat_fixture()
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Test F-14BU")
    route = json.loads(cartridge.to_json())["data"]["NAV"][1]
    assert route["name"] == "ROUTE 1"
    assert route["route_as_line"] is True
    # Waypoint 0 is the spawn, so plan 2's n matches the kneeboard's n.
    # Bare uppercase alphanumerics, like every name in the authored cartridge.
    # The first target carries XST, the surface target the HUD highlights.
    assert [w["name"] for w in route["waypoints"]] == [
        "INGREXIP",
        "POWERXST",
        "CVN71XHB",
    ]
    # 07:25 local on a UTC+4 map is 03:25Z.
    assert route["waypoints"][0]["tot"] == "03:25:00"
    # A speed and a TOT are mutually exclusive in the editor.
    assert route["waypoints"][0]["spd"] == 0
    # The reference layer rides both plans, so selecting plan 2 loses nothing.
    assert route["additional_points"] == (
        json.loads(cartridge.to_json())["data"]["NAV"][0]["additional_points"]
    )


def test_tomcat_references_carry_the_jets_name_codes() -> None:
    """The NAV tab documents the trailing codes: XB types a point as a bullseye
    reference, XD as a destination, and every name caps at 8 characters."""
    flight, mission_data, game = _tomcat_fixture()
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Test F-14BU")
    points = json.loads(cartridge.to_json())["data"]["NAV"][0]["additional_points"]
    names = [point["name"] for point in points]
    # The base name gives way to the code, never the other way round.
    assert names[:2] == ["BULLSEXB", "BATUMIXD"]
    # Then the tanker; COLT is another flight's station and stays out.
    assert names[2:] == ["ARCO", "SA2XHA"]
    assert all(len(name) <= 8 for name in names)
    bullseye = points[0]
    assert (bullseye["x"], bullseye["y"]) == (5000, 5000)
    assert bullseye["lat"] == pytest.approx(5000 / DEG_M)
    assert bullseye["lon"] == pytest.approx(5000 / DEG_M)


def test_tomcat_front_line_rides_the_plot_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Same shape as the ED-authored cartridge's plot line, open rather than
    closed because a front is a segment, not an area."""
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda game: [("Front", [(1000.0, 2000.0), (5000.0, 6000.0)])],
    )
    flight, mission_data, game = _tomcat_fixture()
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Lines").to_json()
    )["data"]
    line = data["NAV"][0]["lines"][0]
    assert line["closed"] is False
    assert sorted(line["points"][0]) == ["elev", "lat", "lon", "x", "y"]
    # The route plan repeats it, so switching plans does not lose the front.
    assert data["NAV"][1]["lines"] == data["NAV"][0]["lines"]


def test_tomcat_threat_points_ride_the_recon_fog() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.dtc_options = DtcOptions(route=False, friendly_orbits=False)
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Threats")
    points = json.loads(cartridge.to_json())["data"]["NAV"][0]["additional_points"]
    assert [point["name"] for point in points] == ["SA2XHA"]

    fogged = _game(controlpoints=[_sam_cp(known=False)])
    cartridge = build_tomcat_cartridge(flight, mission_data, fogged, "Fogged")
    assert json.loads(cartridge.to_json())["data"]["NAV"][0]["additional_points"] == []


def test_tomcat_reference_points_stop_at_the_descriptors_budget() -> None:
    flight, mission_data, game = _tomcat_fixture()
    game.theater.controlpoints = [_sam_cp() for _ in range(40)]
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Crowded")
    points = json.loads(cartridge.to_json())["data"]["NAV"][0]["additional_points"]
    assert len(points) == MAX_ADDITIONAL_POINTS


def test_tomcat_jdam_points_load_every_station() -> None:
    """Four stations of eight, the same ordered list on each: the crew picks
    the index rather than the generator guessing which bomb goes where."""
    flight, mission_data, game = _tomcat_fixture()
    cartridge = build_tomcat_cartridge(flight, mission_data, game, "Test F-14BU")
    stations = json.loads(cartridge.to_json())["data"]["JDAM"]["stations"]
    assert len(stations) == 4
    assert all(len(station["targets"]) == 8 for station in stations)
    assert all(
        station["targets"][0] == stations[0]["targets"][0] for station in stations
    )

    target = stations[0]["targets"][0]
    assert target["active"] is True
    assert target["name"] == "POWERPLA"
    # Run-in heading from the ingress point: due north on this fixture.
    assert target["attack_heading"] == pytest.approx(0.0)
    assert target["drop_alt"] == pytest.approx(20000.0)
    assert target["lar_rmax_nmi"] > target["lar_rmin_nmi"] > 0

    # The ingress waypoint carries the same target list for the task setup, and
    # it is not an aimpoint -- only the target point is planned.
    assert stations[0]["targets"][1]["active"] is False

    empty = stations[0]["targets"][1]
    assert empty["active"] is False
    assert empty["name"] == ""
    # An unplaced slot carries no coordinates at all, like createJDAMTarget.
    assert "lat" not in empty and "x" not in empty


def test_tomcat_elevations_use_each_sections_own_unit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """NAV writes metersToFeet(getAltitude(...)); JDAM stores the raw metres and
    converts only for display. Mixing them is a 3.28x error."""
    monkeypatch.setattr(tomcat, "leg_altitude", lambda waypoint, game: (100.0, 1))
    flight, mission_data, game = _tomcat_fixture()
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Units").to_json()
    )["data"]
    assert data["JDAM"]["stations"][0]["targets"][0]["elev"] == 100
    assert data["NAV"][1]["waypoints"][0]["elev"] == 328


def test_tomcat_waypoints_carry_the_altitude_their_one_field_expects() -> None:
    """The Tomcat waypoint has a single altitude field, filled the way the
    authored cartridge fills it: the field elevation at the route's ends, the
    planned altitude in between, the ground on a ground-marked point."""
    flight, mission_data, game = _tomcat_fixture()
    route = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Alt").to_json()
    )["data"]["NAV"][1]["waypoints"]
    # 6096 m planned on the ingress leg.
    assert route[0]["elev"] == 20000
    # The target is ground-marked for players, so the miz puts it on the deck
    # and the cartridge has to agree.
    assert route[1]["elev"] == 0
    # Landing takes the field's own elevation, which this fixture puts at 0.
    assert route[2]["elev"] == 0


def test_tomcat_lar_table_matches_the_descriptor() -> None:
    """Ported table: the corners clamp to the published cells, and the jet
    reads these cached scalars straight out of the cartridge."""
    slow_low = lookup_jdam_lar(100.0, 1.0)
    assert slow_low == pytest.approx((0.87, 1.50, 20.00))
    fast_high = lookup_jdam_lar(2000.0, 60.0)
    assert fast_high == pytest.approx((3.87, 15.27, 45.00))
    # A mid-table lookup lands between its neighbours, not on a corner.
    middle = lookup_jdam_lar(450.0, 20.0)
    assert 1.0 < middle[0] < 2.5
    assert 3.0 < middle[1] < 9.0


def test_tomcat_tis_sends_to_the_package() -> None:
    """Package mates only, six characters, blank-padded -- sanitizeTISCallsign."""
    flight, mission_data, game = _tomcat_fixture()
    package = SimpleNamespace(frequency=None)
    flight.package = package
    mate = _flight(callsign="Uzi 1-1", dcs_id=TOMCAT_UNIT_TYPE)
    mate.package = package
    red = _flight(callsign="Ivan 1", blue=False)
    red.package = package
    mission_data.flights = [flight, mate, red]

    tis = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "TIS").to_json()
    )["data"]["TIS"]
    assert tis["send_to_callsigns"] == ["UZI11 "]
    assert tis["use_mission_callsign"] is True
    assert tis["add_wingmen_to_list"] is True
    assert tis["own_callsign"] == "      "


def test_tomcat_sections_off_carry_the_editors_reset_state() -> None:
    """This descriptor cannot take a partial cartridge -- setData's tail calls
    init_CMDS(), which indexes data.CMDS.CMDSProgramSettings outright (the ME
    import of 2026-08-22 died there). So every section is always present, and
    an off section looks exactly like an untouched cartridge's."""
    flight, mission_data, game = _tomcat_fixture()
    flight.dtc_options = DtcOptions(
        comms=False,
        route=False,
        flot_and_zones=False,
        friendly_orbits=False,
        threat_rings=False,
        jdam_targets=False,
    )
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Bare").to_json()
    )["data"]
    assert sorted(data) == [
        "CMDS",
        "JDAM",
        "NAV",
        "TIS",
        "cartridge_name",
        "name",
        "type",
    ]
    assert len(data["NAV"]) == 12
    assert all(plan == _EMPTY_PLAN for plan in data["NAV"])
    stations = data["JDAM"]["stations"]
    assert len(stations) == 4
    assert all(
        len(s["targets"]) == 8 and not any(t["active"] for t in s["targets"])
        for s in stations
    )
    assert data["TIS"] == {
        "use_mission_callsign": True,
        "own_callsign": "      ",
        "add_wingmen_to_list": True,
        "send_to_callsigns": [],
    }


def test_tomcat_cmds_is_eds_stock_table() -> None:
    """Always written, never campaign-tuned: the values the editor itself saves
    for an untouched cartridge, checked against an authored one."""
    flight, mission_data, game = _tomcat_fixture()
    cmds = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "CMDS").to_json()
    )["data"]["CMDS"]
    assert cmds["CMDSBingoSettings"] == {
        "ChaffNum": 10,
        "FlaresNum": 10,
        "Other1Num": 0,
        "Other2Num": 0,
    }
    assert cmds["CMDSAutoPrograms"]["SAM"] == {"Program": 5, "Threshold": 3}
    assert cmds["CMDSAutoOverrides"] == []
    programs = cmds["CMDSProgramSettings"]
    assert [programs[f"PROG_{i}"]["Priority"] for i in range(1, 9)] == [
        2,
        0,
        0,
        0,
        1,
        1,
        0,
        0,
    ]
    assert programs["PROG_1"]["Chaff"] == {
        "BurstQuantity": 2,
        "BurstInterval": 0.2,
        "SalvoQuantity": 8,
        "SalvoInterval": 1,
    }
    assert programs["PROG_5"]["Other2"] == {
        "BurstQuantity": 0,
        "BurstInterval": 0,
        "SalvoQuantity": 0,
        "SalvoInterval": 0,
    }


def test_tomcat_flight_gets_a_cartridge_bound_to_its_clients() -> None:
    flight, mission_data, game = _tomcat_fixture()
    generator = DtcGenerator(Mission(Caucasus()), game, mission_data)
    generator.generate()
    assert len(generator.cartridges) == 1
    cartridge = generator.cartridges[0]
    assert cartridge.unit_type == TOMCAT_UNIT_TYPE
    assert flight.client_units[0].dtc_autoload is False  # Pilot loads it, the default
    assert flight.client_units[0].dtc_cartridges[0]["name"] == cartridge.name


def _field_cp(name: str, x: float, y: float, airport_id: str) -> Any:
    cp = _airbase_cp(name, x, y)
    cp.airport = SimpleNamespace(id=airport_id)
    return cp


def test_a_ground_marked_point_reads_the_nearest_fields_elevation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The campaign's only height data is per airfield, so a ground-marked
    point reads the nearest one's: an estimate, but closer than 0 everywhere.
    An en-route point keeps the altitude it is planned at."""
    from game.missiongenerator.kneeboard_recon import airport_imagery

    known = {"kutaisi": 45.0, "senaki": 12.0, "sukhumi": None}
    monkeypatch.setattr(
        airport_imagery,
        "field_elevation_for_airport",
        lambda terrain, airport: known[airport.id],
    )
    game = _game(
        controlpoints=[
            _field_cp("Kutaisi", 0, 0, "kutaisi"),
            _field_cp("Senaki", 60000, 80000, "senaki"),
            # Nearest to the hold, but with no record: it must not answer 0.
            _field_cp("Sukhumi", 1500, 1500, "sukhumi"),
            _sam_cp(),
        ]
    )
    hold = _waypoint("HOLD", FlightWaypointType.LOITER, 1000, 1000, 6000, None)
    low = _waypoint(
        "LOW", FlightWaypointType.NAV, 1000, 1000, 150, None, alt_type="RADIO"
    )
    target = _waypoint(
        "TGT", FlightWaypointType.TARGET_POINT, 62000, 84000, 0, None, targets=[1]
    )
    landing = _waypoint("LAND", FlightWaypointType.LANDING_POINT, 0, 0, 33.5, None)
    assert steerpoint_altitude(hold, game) == 6000.0
    assert steerpoint_altitude(low, game) == 195.0
    assert steerpoint_altitude(target, game) == 12.0
    # The fields themselves keep their own exact number.
    assert steerpoint_altitude(landing, game) == 33.5
    # No field with a record anywhere: the honest 0.
    assert steerpoint_altitude(target, _game(controlpoints=[_sam_cp()])) == 0.0


def test_a_terrain_height_grid_beats_the_nearest_field(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Where DCS's own heights ship, a ground-marked point reads the ground
    under it, and an AGL leg is converted with that same ground."""
    from game.theater import terrainheights

    monkeypatch.setattr(
        terrainheights, "terrain_height", lambda name, x, y: 1234.0 + x / 1000.0
    )
    game = _game(controlpoints=[_sam_cp()])
    target = _waypoint(
        "TGT", FlightWaypointType.TARGET_POINT, 2000, 84000, 0, None, targets=[1]
    )
    low = _waypoint(
        "LOW", FlightWaypointType.NAV, 1000, 1000, 150, None, alt_type="RADIO"
    )
    assert steerpoint_altitude(target, game) == 1236.0
    assert steerpoint_altitude(low, game) == 1385.0


def test_an_ingress_carrying_the_target_list_is_still_an_ip() -> None:
    """Retribution attaches the target list to the ingress point so the task
    can be built. That must not make it the target on the HSD or the route."""
    flight, mission_data, game = _hornet_fixture()
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint(
            "IP", FlightWaypointType.INGRESS_STRIKE, 100, 100, 3000, None, targets=[1]
        ),
        _waypoint(
            "TARGET", FlightWaypointType.TARGET_POINT, 200, 200, 0, None, targets=[1]
        ),
        _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None),
    ]
    route = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "IP").to_json()
    )["data"]["WYPT"]["NAV_ROUTE"][0]
    assert route["STPT1"]["TGT"] is False
    assert route["STPT2"]["TGT"] is True

    flight.aircraft_type = _aircraft("F-16C_50")
    nav_pts = json.loads(
        build_viper_cartridge(flight, mission_data, game, "IP").to_json()
    )["data"]["MPD"]["NAV_PTS"]
    assert [p["type"] for p in nav_pts[:3]] == ["IP", "TGT", "STPT"]


def test_a_ground_marked_target_carries_the_ground_as_its_altitude(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nothing honours the AGL tag (the editor's transformAltitude is a no-op),
    so a ground-marked target carries the ground estimate in MSL in both
    fields, and an AGL-planned leg is converted the same way."""
    from game.missiongenerator.kneeboard_recon import airport_imagery

    monkeypatch.setattr(
        airport_imagery, "field_elevation_for_airport", lambda terrain, airport: 700.0
    )
    flight, mission_data, game = _hornet_fixture()
    game.theater.controlpoints = [_field_cp("Kirkuk", 0, 0, "kirkuk")]
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint(
            "LOW",
            FlightWaypointType.INGRESS_STRIKE,
            100,
            100,
            150,
            None,
            alt_type="RADIO",
        ),
        _waypoint(
            "DEAD", FlightWaypointType.TARGET_GROUP_LOC, 200, 200, 0, None, targets=[1]
        ),
        _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None),
    ]
    nav_pts = json.loads(
        build_viper_cartridge(flight, mission_data, game, "DED").to_json()
    )["data"]["MPD"]["NAV_PTS"]
    low, dead = nav_pts[0], nav_pts[1]
    assert dead["routeAltitude"] == pytest.approx(700.0)
    assert dead["altitudeType"] == 1
    assert dead["alt"] == pytest.approx(700.0)
    # 150 m AGL over 700 m ground is written as 850 m MSL.
    assert low["routeAltitude"] == pytest.approx(850.0)
    assert low["altitudeType"] == 1


def test_every_target_in_a_cluster_runs_in_from_the_ip() -> None:
    """A strike plan gives each building its own target waypoint. The second
    bomb must not measure its run-in, release altitude and speed from the
    first target; all of them come from the IP."""
    flight, mission_data, game = _tomcat_fixture()
    flight.waypoints = [
        _waypoint(
            "TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, datetime(1988, 7, 15, 7, 5)
        ),
        _waypoint(
            "INGRESS",
            FlightWaypointType.INGRESS_STRIKE,
            40000,
            40000,
            6096,
            datetime(1988, 7, 15, 7, 25),
            targets=[object()],
        ),
        _waypoint(
            "BLDG 1",
            FlightWaypointType.TARGET_POINT,
            80000,
            40000,
            0,
            datetime(1988, 7, 15, 7, 30),
            targets=[object()],
        ),
        _waypoint(
            "BLDG 2",
            FlightWaypointType.TARGET_POINT,
            80000,
            40300,
            0,
            datetime(1988, 7, 15, 7, 30, 2),
            targets=[object()],
        ),
        _waypoint(
            "LANDING",
            FlightWaypointType.LANDING_POINT,
            0,
            0,
            0,
            datetime(1988, 7, 15, 8, 10),
        ),
    ]
    targets = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Cluster").to_json()
    )["data"]["JDAM"]["stations"][0]["targets"]
    first, second = targets[0], targets[1]
    assert first["active"] and second["active"]
    # Both run in from the IP: due north, at the IP's 20,000 ft, at the IP-to-
    # target leg speed -- not the 300 m hop between the two buildings.
    assert first["attack_heading"] == pytest.approx(0.0)
    assert second["attack_heading"] == pytest.approx(0.4, abs=0.1)
    assert first["drop_alt"] == second["drop_alt"] == 20000
    # The IP-to-target leg is measured per target, so the second building, 300 m
    # further and two seconds later, reads a knot or two different.
    assert abs(first["drop_spd"] - second["drop_spd"]) <= 5
    assert first["lar_rmax_nmi"] == pytest.approx(second["lar_rmax_nmi"], rel=0.05)


def _cluster_flight() -> tuple[Any, Any, Any]:
    flight, mission_data, game = _tomcat_fixture()
    flight.waypoints = [
        _waypoint(
            "TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, datetime(1988, 7, 15, 7, 5)
        ),
        _waypoint(
            "INGRESS",
            FlightWaypointType.INGRESS_STRIKE,
            40000,
            40000,
            6096,
            datetime(1988, 7, 15, 7, 25),
            targets=[object()],
        ),
    ] + [
        _waypoint(
            f"BLDG {n}",
            FlightWaypointType.TARGET_POINT,
            80000,
            40000 + 300 * n,
            0,
            datetime(1988, 7, 15, 7, 30, 2 * n),
            targets=[object()],
        )
        for n in range(1, 4)
    ]
    return flight, mission_data, game


def test_each_loaded_jdam_station_gets_its_own_target_first() -> None:
    """The mission generator has already written the pylons, so the page reads
    them: pydcs pylons 4-7 are the tunnel stations the jet calls STA 3-6. With
    two JDAMs and three buildings, STA 3 leads with building 1 and STA 5 with
    building 2; the stations carrying something else get the plain list, and
    every target stays on every station for a re-pick."""
    from dcs.weapons_data import Weapons

    flight, mission_data, game = _cluster_flight()
    flight.client_units[0].pylons = {
        4: {"CLSID": Weapons.GBU_38_V_1_B___JDAM__500lb_GPS_Guided_Bomb_["clsid"]},
        5: {"CLSID": "<CLEAN>"},
        6: {"CLSID": Weapons.GBU_31_V_2_B___JDAM__2000lb_GPS_Guided_Bomb_["clsid"]},
    }
    assert jdam_stations(flight) == [1, 3]
    stations = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Cluster").to_json()
    )["data"]["JDAM"]["stations"]
    names = [[t["name"] for t in s["targets"] if t["active"]] for s in stations]
    assert names[0] == ["BLDG1", "BLDG2", "BLDG3"]  # STA 3: first JDAM
    assert names[1] == ["BLDG1", "BLDG2", "BLDG3"]  # STA 4: no JDAM, plain
    assert names[2] == ["BLDG2", "BLDG3", "BLDG1"]  # STA 5: second JDAM
    assert names[3] == ["BLDG1", "BLDG2", "BLDG3"]  # STA 6: no JDAM, plain


def test_more_jdams_than_targets_wrap_round() -> None:
    from dcs.weapons_data import Weapons

    flight, mission_data, game = _cluster_flight()
    flight.waypoints = flight.waypoints[:4]  # two buildings
    gbu = Weapons.GBU_38_V_1_B___JDAM__500lb_GPS_Guided_Bomb_["clsid"]
    flight.client_units[0].pylons = {p: {"CLSID": gbu} for p in (4, 5, 6, 7)}
    assert jdam_stations(flight) == [1, 2, 3, 4]
    stations = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Wrap").to_json()
    )["data"]["JDAM"]["stations"]
    firsts = [s["targets"][0]["name"] for s in stations]
    assert firsts == ["BLDG1", "BLDG2", "BLDG1", "BLDG2"]


def test_no_jdam_loaded_means_the_plain_list_everywhere() -> None:
    flight, mission_data, game = _cluster_flight()
    assert jdam_stations(flight) == []
    stations = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Plain").to_json()
    )["data"]["JDAM"]["stations"]
    assert all(s["targets"][0]["name"] == "BLDG1" for s in stations)


def test_jdam_release_speed_never_exceeds_the_module_default() -> None:
    """A plan timed at 600 kt draws a LAR the crew only gets by flying 600 kt.
    The release speed is the slower of the plan and 450 kt, so the envelope
    on the page is the conservative one; a slower plan keeps its own number."""
    flight, mission_data, game = _cluster_flight()
    ingress, target = flight.waypoints[1], flight.waypoints[2]
    # 40 km in 130 s is about 600 kt.
    ingress.tot = datetime(1988, 7, 15, 7, 25, 0)
    target.tot = datetime(1988, 7, 15, 7, 27, 10)
    fast = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Fast").to_json()
    )["data"]["JDAM"]["stations"][0]["targets"][0]
    assert fast["drop_spd"] == 450
    assert fast["lar_rmax_nmi"] == pytest.approx(lookup_jdam_lar(450.0, 20.0)[1])

    # 40 km in 300 s is about 259 kt: below the cap, the plan's own number.
    target.tot = datetime(1988, 7, 15, 7, 30, 0)
    slow = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Slow").to_json()
    )["data"]["JDAM"]["stations"][0]["targets"][0]
    assert 250 <= slow["drop_spd"] <= 265


def test_only_the_first_target_in_a_cluster_is_the_surface_target() -> None:
    flight, mission_data, game = _cluster_flight()
    route = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "XST").to_json()
    )["data"]["NAV"][1]["waypoints"]
    # Only the surface target reaches the route; the rest are JDAM points.
    assert [w["name"] for w in route] == ["INGREXIP", "BLDG1XST"]


def test_only_the_top_ranked_sam_is_the_hostile_area() -> None:
    """The jet holds one hostile area and sets its threat axis from the
    bullseye to it, so only the first site -- longest range -- carries XHA."""
    flight, mission_data, game = _tomcat_fixture()
    flight.dtc_options = DtcOptions(route=False, friendly_orbits=False)
    game.theater.controlpoints = [_sam_cp(), _sam_cp()]
    points = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "HA").to_json()
    )["data"]["NAV"][0]["additional_points"]
    assert [p["name"] for p in points] == ["SA2XHA", "SA2"]


def test_a_cap_flight_gets_its_defended_asset_as_the_dp() -> None:
    """'Waypoint used to show area to protect' -- for a CAP, the asset it
    covers. A strike flight has no defended point."""
    flight, mission_data, game = _tomcat_fixture()
    flight.flight_type = FlightType.BARCAP
    flight.package = SimpleNamespace(
        frequency=None, target=SimpleNamespace(name="Kutaisi", position=Pt(0, 0))
    )
    points = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "DP").to_json()
    )["data"]["NAV"][0]["additional_points"]
    names = [p["name"] for p in points]
    assert "KUTAIXDP" in names
    assert names.index("KUTAIXDP") == 2  # right after the bullseye and divert

    flight.flight_type = FlightType.STRIKE
    points = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "DP").to_json()
    )["data"]["NAV"][0]["additional_points"]
    assert not any(p["name"].endswith("XDP") for p in points)


def test_duplicate_names_are_numbered() -> None:
    """A real strike gave eight buildings the same label. Collisions get a
    digit, the base gives way, the code stays on the end -- on the route, the
    JDAM page and the reference points alike."""
    flight, mission_data, game = _cluster_flight()
    for waypoint in flight.waypoints[2:]:
        waypoint.name = waypoint.display_name = "STRIKE JOINT OPS"
    mission_data.flights = [
        flight,
        _support_flight(
            FlightType.REFUELING, "Arco 1", Pt(10000, 10000), Pt(30000, 10000)
        ),
        _support_flight(
            FlightType.REFUELING, "Arco 2", Pt(40000, 10000), Pt(60000, 10000)
        ),
    ]
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Dupes").to_json()
    )["data"]
    # Numbered by position in the cluster, so the digit is the same building
    # on the route and on the JDAM page even though the codes eat a different
    # number of characters.
    # Names cap at 8, so the base gives way to the code.
    assert [w["name"] for w in data["NAV"][1]["waypoints"]] == [
        "INGREXIP",
        "STRIKXST",
    ]
    assert [t["name"] for t in data["JDAM"]["stations"][0]["targets"][:3]] == [
        "STRIKEJ1",
        "STRIKEJ2",
        "STRIKEJ3",
    ]
    refs = [p["name"] for p in data["NAV"][0]["additional_points"]]
    assert refs.count("ARCO1") == 1 and refs.count("ARCO2") == 1
    assert "ARCO" not in refs


def test_recovery_and_divert_points_are_named_after_the_field() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.divert = _runway("Batumi", 131.0)
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Fields").to_json()
    )["data"]
    assert data["NAV"][1]["waypoints"][-1]["name"] == "CVN71XHB"
    assert "BATUMIXD" in [p["name"] for p in data["NAV"][0]["additional_points"]]


def test_a_lone_target_keeps_its_plain_name() -> None:
    """One target is not a cluster: no digit, on either page."""
    flight, mission_data, game = _tomcat_fixture()
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "One").to_json()
    )["data"]
    assert [w["name"] for w in data["NAV"][1]["waypoints"]] == [
        "INGREXIP",
        "POWERXST",
        "CVN71XHB",
    ]
    assert data["JDAM"]["stations"][0]["targets"][0]["name"] == "POWERPLA"


def test_distinct_target_names_are_left_alone() -> None:
    """A cluster whose buildings already have different names gains no digits:
    the names themselves correlate the two pages."""
    flight, mission_data, game = _cluster_flight()
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Named").to_json()
    )["data"]
    assert [w["name"] for w in data["NAV"][1]["waypoints"]] == [
        "INGREXIP",
        "BLDG1XST",
    ]
    assert [t["name"] for t in data["JDAM"]["stations"][0]["targets"][:3]] == [
        "BLDG1",
        "BLDG2",
        "BLDG3",
    ]


def test_plain_route_points_take_the_priority_slots() -> None:
    """The PTID ranks coded points above plain ones, so every point without a
    code of its own takes the next priority slot in route order. Points that
    already carry a code keep it, and the budget stops at seven."""
    flight, mission_data, game = _tomcat_fixture()
    hold = _waypoint("HOLD", FlightWaypointType.LOITER, 1000, 1000, 6096, None)
    join = _waypoint("JOIN", FlightWaypointType.JOIN, 2000, 2000, 6096, None)
    split = _waypoint("SPLIT", FlightWaypointType.SPLIT, 3000, 3000, 6096, None)
    flight.waypoints = (
        flight.waypoints[:1] + [hold, join] + flight.waypoints[1:3] + [split]
    )
    route = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Priority").to_json()
    )["data"]["NAV"][1]["waypoints"]
    assert [w["name"] for w in route] == [
        "HOLDX1",
        "JOINX2",
        "INGREXIP",
        "POWERXST",
        "SPLITX3",
    ]


def test_the_priority_budget_stops_at_seven() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.waypoints = flight.waypoints[:1] + [
        _waypoint(f"NAV {n}", FlightWaypointType.NAV, 1000 * n, 1000 * n, 6096, None)
        for n in range(1, 10)
    ]
    route = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Budget").to_json()
    )["data"]["NAV"][1]["waypoints"]
    coded = [w["name"] for w in route if w["name"][-2:-1] == "X"]
    assert len(coded) == 7
    assert coded[0].endswith("X1") and coded[-1].endswith("X7")
    # The eighth and ninth stay plain rather than borrowing a slot.
    assert route[7]["name"].endswith("7") is False


# --- the ROE Air Target Data Table (viper) ---


def test_atdt_ids_all_exist_in_pydcs() -> None:
    """The membership mirror is load-bearing on DCS unit ids; pin every one.

    A rename in pydcs (= a rename in DCS) must fail here, not silently drop a
    family from the sovereignty derivation.
    """
    from dcs.helicopters import helicopter_map
    from dcs.planes import plane_map

    known = set(plane_map) | set(helicopter_map)
    missing = {
        unit_id
        for ids in ATDT_FAMILIES.values()
        for unit_id in ids
        if unit_id not in known
    }
    assert not missing, f"ATDT ids unknown to pydcs: {sorted(missing)}"


def test_atdt_row_set_matches_the_roe_grid() -> None:
    # ROE_defs.lua carries 48 groups; the grid compiles only rows it knows.
    assert len(ATDT_FAMILIES) == 48
    assert len(set(ATDT_FAMILIES)) == 48


def test_atdt_sovereignty_follows_the_order_of_battle() -> None:
    game = _game(
        blue_ids=["F-16C_50", "MiG-29S"],
        red_ids=["MiG-23MLD", "MiG-29A"],
    )
    rows = {row["group_name"]: row["sovereignty"] for row in build_atdt(game)}
    assert len(rows) == 48
    assert rows["F-16"] == SOVEREIGNTY_FRIENDLY
    assert rows["MiG-23"] == SOVEREIGNTY_HOSTILE
    # The family-level collision rule: variants on both sides collapse to
    # UNKNOWN even though the variants themselves never meet.
    assert rows["MiG-29"] == SOVEREIGNTY_UNKNOWN
    # A family nobody flies stays at the jet's default.
    assert rows["Tu-95"] == SOVEREIGNTY_UNKNOWN


def test_viper_roe_section_shape() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type.dcs_unit_type.id = "F-16C_50"
    game.blue = _coalition(["F-16C_50"])
    game.red = _coalition(["MiG-23MLD"])
    cartridge = json.loads(
        build_viper_cartridge(flight, mission_data, game, "ROE").to_json()
    )
    roe = cartridge["data"]["MPD"]["ROE"]
    assert roe["Settings"] == {"TypeSovereignty": True, "Mode4Status": True}
    assert len(roe["List"]) == 48
    # Only the two keys the jet's own loader reads.
    assert all(set(row) == {"group_name", "sovereignty"} for row in roe["List"])


def test_viper_roe_section_omitted_when_off() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.dtc_options = DtcOptions(roe_table=False)
    cartridge = json.loads(
        build_viper_cartridge(flight, mission_data, game, "NoROE").to_json()
    )
    assert "ROE" not in cartridge["data"]["MPD"]


def test_dtc_options_from_an_old_save_defaults_new_fields() -> None:
    stale = DtcOptions.__new__(DtcOptions)
    stale.__setstate__({"enabled": None, "comms": False, "route": True})
    assert stale.comms is False
    assert stale.roe_table is True
    assert stale.jdam_targets is True


# --- the Apache cartridge ---


def _apache_fixture() -> tuple[Any, Any, Any]:
    waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint(
            "INGRESS",
            FlightWaypointType.INGRESS_BAI,
            30000,
            10000,
            300,
            datetime(1988, 7, 15, 7, 30),
        ),
        _waypoint("TARGET", FlightWaypointType.TARGET_GROUP_LOC, 60000, 20000, 0, None),
        _waypoint("EGRESS", FlightWaypointType.EGRESS, 90000, 0, 300, None),
    ]
    flight = _flight(dcs_id="AH-64D_BLK_II", callsign="Chalk 1", waypoints=waypoints)
    game = _game(controlpoints=[_sam_cp()])
    return flight, _mission_data([flight]), game


def test_apache_cartridge_shape() -> None:
    flight, mission_data, game = _apache_fixture()
    cartridge = json.loads(
        build_apache_cartridge(flight, mission_data, game, "Chalk").to_json()
    )
    data = cartridge["data"]
    assert data["type"] == "AH-64D_BLK_II"
    assert data["terrain"] == "Caucasus"
    nav = data["NAV"]
    assert nav["MissionFile"] == 1
    mission = nav["Mission_1"]

    points = mission["Points"]["WPTHZ"]["POINTS"]
    assert [p["text"] for p in points] == ["W01", "W02", "W03"]
    assert points[0]["note"] == "INGRESS"
    assert points[0]["x"] == 30000

    route = mission["Routes"][0]
    assert route["Name"] == "ALPHA" and route["isEnabled"] is True
    legs = route["POINTS"]
    assert [leg["num"] for leg in legs] == [1, 2, 3]
    assert legs[0]["dist"] == 0.0
    assert legs[1]["dist"] > 0
    # Per leg, not a running total (NAV/Routes.lua): distance over speed.
    for leg in legs[1:]:
        assert leg["eta"] == pytest.approx(
            leg["dist"] / (leg["speed"] * 0.514), rel=0.01
        )
    assert all(
        set(leg) == {"num", "alt", "speed", "dist", "eta", "fix"} for leg in legs
    )

    targets = mission["Points"]["TGT"]["POINTS"]
    assert [t["text"] for t in targets] == ["T01"]
    assert "SA-2" in targets[0]["note"]

    # The untouched twin ships as the editor's empty skeleton.
    assert nav["Mission_2"]["Points"]["WPTHZ"]["POINTS"] == []
    assert [r["Name"] for r in nav["Mission_2"]["Routes"]][:4] == [
        "ALPHA",
        "BRAVO",
        "DELTA",
        "ECHO ",
    ]


def test_apache_target_points_sit_on_the_ground_not_at_sea_level(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The TADS slaves to a point in 3D; a T-point at 0 m cues under a hilltop SAM."""
    import game.missiongenerator.dtc.apache as apache

    monkeypatch.setattr(apache, "ground_elevation", lambda g, x, y: 512.0)
    flight, mission_data, game = _apache_fixture()
    targets = json.loads(
        build_apache_cartridge(flight, mission_data, game, "Chalk").to_json()
    )["data"]["NAV"]["Mission_1"]["Points"]["TGT"]["POINTS"]
    assert targets[0]["alt"] == 512


def test_apache_sections_omitted_when_off() -> None:
    flight, mission_data, game = _apache_fixture()
    flight.dtc_options = DtcOptions(
        route=False, threat_rings=False, flot_and_zones=False
    )
    cartridge = json.loads(
        build_apache_cartridge(flight, mission_data, game, "Bare").to_json()
    )
    mission = cartridge["data"]["NAV"]["Mission_1"]
    assert mission["Points"]["WPTHZ"]["POINTS"] == []
    assert mission["Points"]["TGT"]["POINTS"] == []
    assert mission["Lines"] == []
    assert all(r["isEnabled"] is False for r in mission["Routes"])


def test_generator_builds_for_the_apache() -> None:
    flight, mission_data, game = _apache_fixture()
    generator = DtcGenerator(Mission(Caucasus()), game, mission_data)
    generator.generate()
    assert len(generator.cartridges) == 1
    assert generator.cartridges[0].unit_type == "AH-64D_BLK_II"


def _front(name: str, left: tuple[float, float], right: tuple[float, float]) -> Any:
    """A stand-in for a theater whose conflicts() yields one bowed front."""
    from game.missiongenerator.frontlineconflictdescription import FrontLineBounds
    from dcs.mapping import Point
    from dcs.terrain import Caucasus

    terrain = Caucasus()
    bounds = FrontLineBounds(
        Point(left[0], left[1], terrain),
        Point(right[0], right[1], terrain),
        (0.0, 1000.0, 0.0),
    )
    return SimpleNamespace(name=name, bounds=bounds)


def test_flot_segments_follow_the_bowed_front(monkeypatch: pytest.MonkeyPatch) -> None:
    """A salient the player planned against is the salient in the cockpit. The
    chord this replaced stayed straight however far rung E bowed the front."""
    fronts = [_front("Front", (0.0, 0.0), (10000.0, 0.0))]
    game = SimpleNamespace(
        theater=SimpleNamespace(conflicts=lambda: fronts, terrain=None)
    )
    monkeypatch.setattr(
        "game.missiongenerator.frontlineconflictdescription."
        "FrontLineConflictDescription.frontline_bounds",
        staticmethod(lambda front_line, theater: front_line.bounds),
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.battles_for", lambda theater, front: None
    )
    name, points = flot_segments(game)[0]  # type: ignore[arg-type]
    assert name == "Front"
    assert len(points) == 3
    # The middle sample sits off the chord by its own depth.
    assert points[1][1] != 0.0


def test_flot_segments_follow_the_border_where_the_battles_are(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The F10 map draws the border when a front fights along it (§111)."""
    game = SimpleNamespace(
        theater=SimpleNamespace(conflicts=lambda: [SimpleNamespace(name="Front")])
    )
    border = ((0.0, 0.0), (5000.0, 100.0), (10000.0, 0.0), (10000.0, 9000.0))
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.battles_for",
        lambda theater, front: SimpleNamespace(line=border, sites=()),
    )
    # The 100 m corner is dropped; the real one stays.
    assert flot_segments(game) == [  # type: ignore[arg-type]
        ("Front", [(0.0, 0.0), (10000.0, 0.0), (10000.0, 9000.0)])
    ]


def test_red_land_boundary_chains_the_fronts(monkeypatch: pytest.MonkeyPatch) -> None:
    """One continuous trace, ordered across the theater and oriented so each bar
    starts at the end nearest the last -- a pilot reads which side is hostile
    from a line, never from disconnected stubs."""
    segments = [
        # Deliberately out of order, and the middle bar runs the wrong way.
        ("B", [(2000.0, 0.0), (3000.0, 0.0)]),
        ("C", [(4000.0, 0.0), (5000.0, 0.0)]),
        ("A", [(0.0, 0.0), (1000.0, 0.0)]),
    ]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    runs = red_land_boundary(None, 1, 25)  # type: ignore[arg-type]
    assert len(runs) == 1
    name, points = runs[0]
    assert name == "FLOT"
    # A boundary has no canonical direction; what matters is that it runs
    # monotonically across the theater with every bar in place.
    xs = [x for x, _ in points]
    assert sorted(xs) == [0.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
    assert xs == sorted(xs) or xs == sorted(xs, reverse=True)


def test_red_land_boundary_splits_across_the_lines_sharing_a_vertex(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A display with several short lines draws one boundary only if consecutive
    lines meet on a shared vertex."""
    segments = [("F", [(float(i * 100), 0.0) for i in range(9)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    runs = red_land_boundary(None, 3, 5)  # type: ignore[arg-type]
    assert [name for name, _ in runs] == ["FLOT 1", "FLOT 2"]
    assert runs[0][1][-1] == runs[1][1][0]


def test_red_land_boundary_thins_to_the_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    segments = [("F", [(float(i), 0.0) for i in range(40)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    _, points = red_land_boundary(None, 1, 25)[0]  # type: ignore[arg-type]
    assert len(points) == 25
    # Both ends survive the thinning.
    assert points[0] == (0.0, 0.0)
    assert points[-1] == (39.0, 0.0)


def test_viper_cmds_gives_each_dispenser_its_own_manual_program() -> None:
    """MAN 1 answers an IR shot and MAN 5 a radar one; the AUTO programs and
    BYP keep the module's own values."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.dtc_options = DtcOptions(countermeasures=True)
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    cmds = data["MPD"]["CMDS"]
    programs = cmds["CMDSProgramSettings"]
    assert programs["MAN1"]["Flare"]["BurstQuantity"] == 5
    assert programs["MAN1"]["Chaff"]["BurstQuantity"] == 0
    assert programs["MAN5"]["Chaff"]["SalvoQuantity"] == 5
    assert programs["MAN5"]["Flare"]["BurstQuantity"] == 0
    assert programs["AUTO2"]["Chaff"]["SalvoQuantity"] == 6
    assert programs["BYP"]["Flare"]["BurstQuantity"] == 1
    assert cmds["CMDSBingoSettings"]["ChaffNum"] == 10
    assert cmds["CMDSPrograms"]["delayBetweenPrograms"] == 2


def test_viper_cmds_carries_the_jets_own_auto_programs() -> None:
    """An empty threat table leaves AUTO and SEMI nothing to answer, so the
    cartridge writes the module's table in full: AUTO 2 against shooters,
    NONE against search radars and AWACS."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.dtc_options = DtcOptions(countermeasures=True)
    programs = json.loads(
        build_viper_cartridge(flight, mission_data, game, "V").to_json()
    )["data"]["MPD"]["CMDS"]["CMDSPrograms"]
    table = {e["group_name"]: e for e in programs["CMDS_Avionics_Threat_Table"]}
    assert len(table) > 90
    assert table["SAM SA-6 'Gainful'"]["program"] == 3  # AUTO 2
    assert table["SAM SA-6 'Gainful'"]["threats"][0]["wstype"]
    assert table["EWR 1L13"]["program"] == 1  # NONE
    assert table["E-3"]["program"] == 1
    # The editor's grid reads the same settings per category.
    assert programs["Ground"]["SAM SA-6 'Gainful'"]["program"] == 3
    assert programs["Air"]["E-3"]["program"] == 1


def test_viper_cmds_is_off_by_default() -> None:
    """The CMDS page is not written unless a planner asks: the guide's STBY
    warning against an unattended MPD upload is unanswered (checklist B28)."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    assert "CMDS" not in data["MPD"]


def _orbit_track(callsign: str, kind: str, length_m: float) -> Any:
    """A due-north racetrack of `length_m`, centred on the origin."""
    from dcs.mapping import Point
    from dcs.terrain import Caucasus

    terrain = Caucasus()
    return SupportTrack(
        callsign=callsign,
        kind=kind,
        start=Point(-length_m / 2, 0.0, terrain),
        end=Point(length_m / 2, 0.0, terrain),
    )


def test_support_box_is_the_racetrack_footprint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The box encloses the straight legs AND the room the turns need, so a
    tanker at the edge of the drawn box is still inside its own orbit."""
    track = _orbit_track("ARCO", "TKR", 20000.0)
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks", lambda data: [track]
    )
    ((callsign, points),) = support_boxes(None, 3)  # type: ignore[arg-type]
    assert callsign == "ARCO"
    assert len(points) == SUPPORT_BOX_POINTS
    # Closed: nothing auto-closes a line set, so the first corner repeats.
    assert points[0] == points[-1]
    half_width = SUPPORT_ORBIT_DIAMETER_M / 2
    xs = sorted({round(x, 3) for x, _ in points})
    ys = sorted({round(y, 3) for _, y in points})
    assert xs == [-(10000.0 + half_width), 10000.0 + half_width]
    assert ys == [-half_width, half_width]


def test_support_box_follows_the_orbit_course(monkeypatch: pytest.MonkeyPatch) -> None:
    """An east-west orbit boxes east-west; the box is not axis-aligned by
    accident."""
    from dcs.mapping import Point
    from dcs.terrain import Caucasus

    terrain = Caucasus()
    track = SupportTrack(
        callsign="MAGIC",
        kind="AWACS",
        start=Point(0.0, -10000.0, terrain),
        end=Point(0.0, 10000.0, terrain),
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks", lambda data: [track]
    )
    ((_, points),) = support_boxes(None, 3)  # type: ignore[arg-type]
    half_width = SUPPORT_ORBIT_DIAMETER_M / 2
    xs = sorted({round(x, 3) for x, _ in points})
    ys = sorted({round(y, 3) for _, y in points})
    assert xs == [-half_width, half_width]
    assert ys == [-(10000.0 + half_width), 10000.0 + half_width]


def test_support_box_width_matches_the_f10_marker() -> None:
    """With the orbit speed known, the cockpit box is the F10 marker's size.
    Test 36 flew KC-135s 17.7-19.0 km off a racetrack's centreline, far
    outside the old 2.5 NM half-width."""
    from game.missiongenerator.drawingsgenerator import DrawingsGenerator
    from game.utils import knots

    flight = _support_flight(
        FlightType.REFUELING, "Arco 1", Pt(0.0, 0.0), Pt(0.0, 40 * 1852.0)
    )
    flight.patrol_speed = knots(400)
    ((_, points),) = support_boxes(_mission_data([flight]), 3)
    radius = DrawingsGenerator._support_orbit_radius(flight)
    assert radius > 3 * SUPPORT_ORBIT_DIAMETER_M / 2
    xs = sorted({round(x, 3) for x, _ in points})
    assert xs == [round(-radius, 3), round(radius, 3)]


def test_viper_draws_the_support_boxes_on_the_later_line_sets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """L1 is the boundary; a usable tanker's box takes L2-L4. The AWACS gets
    no box on any airframe."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda g: [("Front", [(0.0, 0.0), (10000.0, 0.0)])],
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [
            _orbit_track("ARCO", "TKR", 20000.0),
            _orbit_track("MAGIC", "AWACS", 30000.0),
        ],
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    geo = data["MPD"]["GEO_LINES"]
    assert [point["note"] for point in geo if point["L1"]] == ["FLOT", "FLOT"]
    arco = [point for point in geo if point["L2"]]
    assert [point["note"] for point in arco] == ["ARCO"] * SUPPORT_BOX_POINTS
    assert not [point for point in geo if point["L3"]]
    assert (arco[0]["x"], arco[0]["y"]) == (arco[-1]["x"], arco[-1]["y"])
    # Ids stay inside the partition and keep counting across the sets.
    assert [point["id"] for point in geo][:3] == [
        "GEO_LINES31",
        "GEO_LINES32",
        "GEO_LINES33",
    ]


def test_viper_boxes_take_their_points_from_the_boundary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Three boxes cost 15 of the 25, so the boundary is thinned to 10 rather
    than a box losing a corner."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda g: [("Front", [(float(i * 1000), 0.0) for i in range(30)])],
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [
            _orbit_track(name, "TKR", 20000.0) for name in ("A", "B", "C", "D")
        ],
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    geo = data["MPD"]["GEO_LINES"]
    assert len(geo) == 25
    # Boxes on L2, L3, L4 -- and the fourth orbit does not fit.
    assert len([point for point in geo if point["L1"]]) == 10
    for line in ("L2", "L3", "L4"):
        assert len([point for point in geo if point[line]]) == SUPPORT_BOX_POINTS


def test_hornet_support_boxes_ride_the_faor_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FAOR was always empty. The SA page draws only the selected CAP point own
    racetrack, so the gas had no always-visible shape."""
    flight, mission_data, game = _hornet_fixture()
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [_orbit_track("ARCO", "TKR", 20000.0)],
    )
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    (faor,) = data["SA"]["FAOR_FLOT"]["FAOR"]
    assert faor["id"] == "FAOR_1"
    assert faor["num"] == 1
    assert faor["note"] == "ARCO"
    assert [point["id"] for point in faor["points"]] == [
        f"FAOR_1_PT_{i}" for i in range(1, SUPPORT_BOX_POINTS + 1)
    ]
    assert faor["points"][0]["x"] == faor["points"][-1]["x"]


def test_faor_carries_only_the_tankers_this_jet_can_use() -> None:
    """Flown 2026-09-13: the SA page draws one FAOR line and it was the AWACS.
    So the boxes are the tankers the jet can refuel from, nearest to the target
    first, and the AWACS never gets one."""
    flight, mission_data, game = _hornet_fixture()
    # The target sits at (60000, 80000).
    far_probe = _support_flight(
        FlightType.REFUELING, "Arco 1", Pt(-100000, 0), Pt(-80000, 0)
    )
    near_probe = _support_flight(
        FlightType.REFUELING, "Shell 1", Pt(40000, 60000), Pt(60000, 60000)
    )
    boom = _support_flight(
        FlightType.REFUELING, "Texaco 1", Pt(50000, 70000), Pt(70000, 70000)
    )
    awacs = _support_flight(
        FlightType.AEWC, "Magic 1", Pt(55000, 75000), Pt(75000, 75000)
    )
    for tanker in (far_probe, near_probe):
        tanker.aircraft_type.probe = True
    boom.aircraft_type.probe = False
    flight.aircraft_type.can_refuel_from = lambda tanker: getattr(
        tanker, "probe", False
    )
    mission_data.flights = [flight, far_probe, boom, awacs, near_probe]

    faor = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "Gas").to_json()
    )["data"]["SA"]["FAOR_FLOT"]["FAOR"]
    assert [line["note"] for line in faor] == ["SHELL", "ARCO"]


def test_tomcat_support_box_is_a_closed_plot_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The plot line closes itself, so the repeated corner comes back off."""
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda game: []
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [_orbit_track("ARCO", "TKR", 20000.0)],
    )
    flight, mission_data, game = _tomcat_fixture()
    data = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Boxes").to_json()
    )["data"]
    (line,) = data["NAV"][0]["lines"]
    assert line["closed"] is True
    assert len(line["points"]) == SUPPORT_BOX_POINTS - 1


def test_support_boxes_are_omitted_when_orbits_are_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.dtc_options = DtcOptions(friendly_orbits=False)
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [_orbit_track("ARCO", "TKR", 20000.0)],
    )
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]
    assert all(point["L1"] for point in data["MPD"]["GEO_LINES"])


def test_a_long_boundary_cannot_starve_the_support_boxes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The Tomcat and Apache share their line slots between the two. Sizing the
    boundary first left a theater with four fronts no room for a tanker."""
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda game: [
            (f"Front {n}", [(float(n * 100000 + i * 2000), 0.0) for i in range(7)])
            for n in range(4)
        ],
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [
            _orbit_track(name, "TKR", 20000.0) for name in ("ARCO", "SHELL", "TEXACO")
        ],
    )

    flight, mission_data, game = _tomcat_fixture()
    tomcat_lines = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Both").to_json()
    )["data"]["NAV"][0]["lines"]
    assert len(tomcat_lines) == 4
    assert [line["closed"] for line in tomcat_lines] == [False, False, True, True]

    flight, mission_data, game = _apache_fixture()
    mission = json.loads(
        build_apache_cartridge(flight, mission_data, game, "Both").to_json()
    )["data"]["NAV"]["Mission_1"]
    # The editor deletes a TSD line outside 2-4 vertices (NAV/Lines.lua), so the
    # tankers are 4-corner areas and the boundary is split into short lines.
    assert [area["note"] for area in mission["Areas"]] == ["ARCO", "SHELL", "TEXACO"]
    assert all(len(area["vertices"]) == 4 for area in mission["Areas"])
    assert mission["Lines"]
    assert all(2 <= len(line["vertices"]) <= 4 for line in mission["Lines"])


# ------------------------------------------------ §102 saved points, skips, rings


def test_tomcat_saved_points_take_plan_three_with_their_codes() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.saved_points = [
        _saved("BRIDGE"),
        SavedPoint(kind=PointKind.IP, name="GAS STN", x=5.0, y=6.0, altitude_ft=300),
    ]
    nav = json.loads(build_tomcat_cartridge(flight, mission_data, game, "T").to_json())[
        "data"
    ]["NAV"]
    plan = nav[2]
    assert plan["name"] == "SAVED"
    assert [w["name"] for w in plan["waypoints"]] == ["BRIDGE", "GASSTXIP"]
    assert plan["waypoints"][0]["elev"] == 1000  # feet, as the NAV page takes
    assert kneeboard_numbers(flight, game.settings) == [1, 2]


def test_tomcat_saved_points_do_not_need_the_route_section() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.saved_points = [_saved("BRIDGE")]
    flight.dtc_options = DtcOptions(route=False)
    nav = json.loads(build_tomcat_cartridge(flight, mission_data, game, "T").to_json())[
        "data"
    ]["NAV"]
    assert [w["name"] for w in nav[2]["waypoints"]] == ["BRIDGE"]


def test_apache_saved_points_follow_the_route_on_bravo() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("AH-64D_BLK_II")
    flight.saved_points = [_saved("SMOKE"), _saved("RIDGE")]
    mission = json.loads(
        build_apache_cartridge(flight, mission_data, game, "A").to_json()
    )["data"]["NAV"]["Mission_1"]
    points = mission["Points"]["WPTHZ"]["POINTS"]
    assert [p["note"] for p in points] == ["TARGET", "LANDING", "SMOKE", "RIDGE"]
    assert [p["num"] for p in points[2:]] == [3, 4]
    bravo = mission["Routes"][1]
    assert bravo["isEnabled"] is True
    assert [leg["num"] for leg in bravo["POINTS"]] == [3, 4]
    assert kneeboard_numbers(flight, game.settings) == [3, 4]


def test_a_skipped_waypoint_kind_closes_up_the_jet_and_the_kneeboard() -> None:
    from game.missiongenerator.dtc.savedpoints import route_numbers

    flight, mission_data, game = _hornet_fixture()
    flight.dtc_options = DtcOptions(skipped_waypoints=["TARGET_POINT"])
    flight.saved_points = [_saved("SMOKE")]
    nav_pts = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]["WYPT"]["NAV_PTS"]
    assert [(p["wypt_num"], p["text_note"]) for p in nav_pts] == [
        (1, "LANDING"),
        (2, "SMOKE"),
    ]
    assert route_numbers(flight, game.settings) == ["0", "-", "1"]
    assert kneeboard_numbers(flight, game.settings) == [2]


def test_viper_rows_past_steerpoint_20_read_dash_on_the_kneeboard() -> None:
    """The cartridge writes 20 route steerpoints (EA guide: auto-sequencing is
    1-20); a longer route must not print numbers the jet gives to other points."""
    from game.missiongenerator.dtc.savedpoints import route_numbers

    waypoints = [_waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None)] + [
        _waypoint(f"T{i}", FlightWaypointType.TARGET_POINT, 1000 * i, 0, 0, None)
        for i in range(1, 23)
    ]
    flight = _flight(dcs_id="F-16C_50", waypoints=waypoints)
    game = _game()
    numbers = route_numbers(flight, game.settings)
    assert numbers[:3] == ["0", "1", "2"]
    assert numbers[20] == "20"
    assert numbers[21:] == ["-", "-"]


def test_skips_leave_the_kneeboard_alone_without_a_cartridge_route() -> None:
    from game.missiongenerator.dtc.savedpoints import route_numbers

    flight, _mission_data, game = _hornet_fixture()
    flight.dtc_options = DtcOptions(skipped_waypoints=["TARGET_POINT"], route=False)
    assert route_numbers(flight, game.settings) == ["0", "1", "2"]


def test_the_sam_filter_keeps_only_rings_near_the_route() -> None:
    from game.missiongenerator.dtc.common import threat_sites_for

    flight, _mission_data, game = _hornet_fixture()
    # The fixture's SA-2 sits ~99 km from the target leg with a 43 km ring.
    assert len(threat_sites_for(game, flight)) == 1
    flight.dtc_options = DtcOptions(threat_ring_radius_nm=10)
    assert threat_sites_for(game, flight) == []
    flight.dtc_options = DtcOptions(threat_ring_radius_nm=40)
    assert len(threat_sites_for(game, flight)) == 1


def test_long_range_filter_keeps_rings_15_nm_or_wider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import game.missiongenerator.dtc.common as common

    flight, _mission_data, game = _hornet_fixture()
    # The fixture's SA-2 ring is 43 km, about 23 NM.
    flight.dtc_options = DtcOptions(long_range_rings_only=True)
    sites = common.threat_sites_for(game, flight)
    assert len(sites) == 1
    short = [replace(sites[0], range_m=20_000.0)]
    monkeypatch.setattr(common, "known_enemy_threat_sites", lambda g, v: short)
    assert common.threat_sites_for(game, flight) == []


def _orbit(name: str = "CAP") -> SavedPoint:
    return SavedPoint(
        kind=PointKind.ORBIT, name=name, x=0.0, y=0.0, heading_deg=0, length_nm=10.0
    )


def _drawing(corners: int, closed: bool, name: str = "BOX") -> Any:
    from game.ato.savedpoints import SavedDrawing

    points = [(float(i * 1000), float((i % 2) * 1000)) for i in range(corners)]
    return SavedDrawing(name=name, points=points, closed=closed)


def test_hand_load_binds_the_cartridge_without_autoload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(
        CARTRIDGE_BUILDERS,
        "FA-18C_hornet",
        lambda f, md, g, name: DtcCartridge(name, "FA-18C_hornet", "Caucasus", {}),
    )
    flight = _flight(dtc_options=DtcOptions(auto_load=False))
    _generator(_game(), [flight]).generate()
    unit = flight.client_units[0]
    assert [c["name"] for c in unit.dtc_cartridges] == [
        "Retribution Wizard 1 FA-18C_hornet"
    ]
    assert unit.dtc_autoload is False


def test_hornet_player_orbit_is_a_cap_point_and_a_drawing_a_flot_line() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.saved_points = [_orbit("MYCAP")]
    flight.saved_drawings = [_drawing(4, closed=True)]
    sa = json.loads(build_hornet_cartridge(flight, mission_data, game, "H").to_json())[
        "data"
    ]["SA"]
    cap = sa["CAP_PTS"][-1]
    assert cap["note"] == "MYCAP"
    assert cap["course"] == 0
    assert cap["length"] == pytest.approx(18520.0)
    assert cap["x"] == pytest.approx(9260.0)  # the centre of the 10 nm leg
    flot = sa["FAOR_FLOT"]["FLOT"]
    assert flot[-1]["note"] == "BOX"
    assert len(flot[-1]["points"]) == 5  # an area closes by repeating its corner


def test_viper_player_shapes_take_hsd_line_sets_before_support_boxes() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.saved_points = [_orbit("MYCAP")]
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    mine = [p for p in geo if p["note"] == "MYCAP"]
    assert len(mine) == 5
    assert len(geo) <= 25


def test_tomcat_drawings_ride_plan_three() -> None:
    flight, mission_data, game = _tomcat_fixture()
    flight.saved_drawings = [_drawing(3, closed=False, name="RIVER")]
    nav = json.loads(build_tomcat_cartridge(flight, mission_data, game, "T").to_json())[
        "data"
    ]["NAV"]
    assert nav[2]["name"] == "SAVED"
    assert len(nav[2]["lines"]) == 1
    assert nav[2]["lines"][0]["closed"] is False
    assert len(nav[2]["lines"][0]["points"]) == 3


def test_apache_areas_are_four_corners_and_long_lines_are_split() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("AH-64D_BLK_II")
    flight.saved_points = [_orbit("HOLDBOX")]
    flight.saved_drawings = [_drawing(7, closed=False, name="MSR")]
    mission = json.loads(
        build_apache_cartridge(flight, mission_data, game, "A").to_json()
    )["data"]["NAV"]["Mission_1"]
    mine = [a for a in mission["Areas"] if a["note"] == "HOLDBOX"]
    assert len(mine) == 1 and len(mine[0]["vertices"]) == 4
    msr = [line for line in mission["Lines"] if line["note"] == "MSR"]
    assert [len(line["vertices"]) for line in msr] == [4, 4]
    assert all(2 <= len(line["vertices"]) <= 4 for line in msr)


def test_drawings_off_leaves_them_out() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("AH-64D_BLK_II")
    flight.saved_drawings = [_drawing(4, closed=True)]
    flight.dtc_options = DtcOptions(drawings=False)
    mission = json.loads(
        build_apache_cartridge(flight, mission_data, game, "A").to_json()
    )["data"]["NAV"]["Mission_1"]
    assert "BOX" not in [a["note"] for a in mission["Areas"]]


# ------------------------------------------- §74 schema fixes (2026-09-22, DM call)


def test_hornet_flags_one_target_per_sequence() -> None:
    """ROUTE_SEQ.lua refuses a second TGT in a sequence."""
    flight, mission_data, game = _hornet_fixture()
    second = _waypoint(
        "TARGET 2",
        FlightWaypointType.TARGET_POINT,
        61000,
        81000,
        7620,
        datetime(1988, 7, 15, 7, 31),
        targets=[object()],
    )
    flight.waypoints = flight.waypoints[:2] + [second] + flight.waypoints[2:]
    route = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]["WYPT"]["NAV_ROUTE"][0]
    assert "STPT2" in route  # the second target is on the sequence
    flagged = [name for name, leg in route.items() if leg["TGT"]]
    assert flagged == ["STPT1"]


def test_tomcat_plans_stay_inside_the_jets_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Three lines when the route draws as one, and 50 points a plan in all."""
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments",
        lambda game: [
            (f"Front {n}", [(float(n * 100000 + i * 2000), 0.0) for i in range(9)])
            for n in range(4)
        ],
    )
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.support_tracks",
        lambda data: [
            _orbit_track(name, "TKR", 20000.0) for name in ("ARCO", "SHELL", "TEXACO")
        ],
    )
    flight, mission_data, game = _tomcat_fixture()
    nav = json.loads(
        build_tomcat_cartridge(flight, mission_data, game, "Full").to_json()
    )["data"]["NAV"]

    def points(plan: dict[str, Any]) -> int:
        lines = sum(len(l["points"]) + (1 if l["closed"] else 0) for l in plan["lines"])
        return len(plan["waypoints"]) + lines + len(plan["additional_points"])

    assert nav[1]["route_as_line"] is True
    assert len(nav[1]["lines"]) <= 3
    assert len(nav[0]["lines"]) <= 4
    for plan in nav:
        assert points(plan) <= 50
    # The route is never what gives way.
    assert len(nav[1]["waypoints"]) == 3


#: Two countries sharing one edge, (100 km, 50 km) to (200 km, 50 km). The rest of
#: each square is coast: only one country has it.
_NORTH = [(100000.0, 0.0), (100000.0, 50000.0), (200000.0, 50000.0), (200000.0, 0.0)]
_SOUTH = [
    (100000.0, 50000.0),
    (100000.0, 100000.0),
    (200000.0, 100000.0),
    (200000.0, 50000.0),
]


def _border_zones() -> list[Any]:
    return [
        SimpleNamespace(country="Alpha", border=_NORTH),
        SimpleNamespace(country="Bravo", border=_SOUTH),
    ]


def test_land_border_runs_draw_only_the_shared_frontier_near_the_route() -> None:
    """An edge only one country has is coast or the map's clip, not a border;
    the shared one is drawn once, though both countries carry it."""
    game = SimpleNamespace(
        theater=SimpleNamespace(neutral_border_zones=_border_zones())
    )
    route = [(0.0, 0.0), (60000.0, 80000.0)]  # ends 27 NM from the frontier
    runs = land_border_runs(game, route, 40 * 1852.0)  # type: ignore[arg-type]
    assert runs == [("Alpha-Bravo", [(100000.0, 50000.0), (200000.0, 50000.0)])]
    assert land_border_runs(game, route, 20 * 1852.0) == []  # type: ignore[arg-type]


def test_land_border_runs_join_a_border_that_leaves_the_strip_and_returns() -> None:
    """A border that bulges away from the route is one line through the bulge,
    not two pieces: two pieces of one border read as two borders."""
    frontier = [
        (100000.0, 50000.0),
        (150000.0, 300000.0),
        (200000.0, 300000.0),
        (250000.0, 50000.0),
        (300000.0, 50000.0),
    ]
    north = [*frontier, (300000.0, 400000.0), (100000.0, 400000.0)]
    south = [*frontier, (300000.0, -100000.0), (100000.0, -100000.0)]
    game = SimpleNamespace(
        theater=SimpleNamespace(
            neutral_border_zones=[
                SimpleNamespace(country="Alpha", border=north),
                SimpleNamespace(country="Bravo", border=south),
            ]
        )
    )
    route = [(0.0, 0.0), (400000.0, 0.0)]
    runs = land_border_runs(game, route, 40 * 1852.0)  # type: ignore[arg-type]
    assert runs == [("Alpha-Bravo", frontier)]


def test_viper_draws_borders_ahead_of_the_front_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Borders take L1; the front line follows on the next free set."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    game.theater.neutral_border_zones = _border_zones()
    segments = [("Front", [(1000.0, 2000.0), (3000.0, 4000.0)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    assert [p["note"] for p in geo if p["L1"]] == ["Alpha-Bravo"] * 2
    assert "FLOT" in {p["note"] for p in geo if not p["L1"]}

    flight.dtc_options = DtcOptions(borders=False)
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    assert "Alpha-Bravo" not in {p["note"] for p in geo}
    assert [p["note"] for p in geo if p["L1"]] == ["FLOT"] * 2


def test_viper_caps_borders_at_twelve_and_keeps_four_for_the_front(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DM split: a border wanting 30 points gets 12, the front line keeps 4."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    frontier = [(20000.0 + 2000.0 * i, 50000.0) for i in range(30)]
    north = [(frontier[0][0], 0.0), *frontier, (frontier[-1][0], 0.0)]
    south = [(frontier[0][0], 100000.0), *frontier, (frontier[-1][0], 100000.0)]
    game.theater.neutral_border_zones = [
        SimpleNamespace(country="Alpha", border=north),
        SimpleNamespace(country="Bravo", border=south),
    ]
    segments = [("Front", [(1000.0 * i, 2000.0) for i in range(20)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    notes = [p["note"] for p in geo]
    assert notes.count("Alpha-Bravo") == 12
    assert notes.count("FLOT") == 4


def _two_borders(game: Any) -> None:
    frontier = [(20000.0 + 2000.0 * i, 50000.0) for i in range(30)]
    north = [(frontier[0][0], 0.0), *frontier, (frontier[-1][0], 0.0)]
    south = [(frontier[0][0], 100000.0), *frontier, (frontier[-1][0], 100000.0)]
    game.theater.neutral_border_zones = [
        SimpleNamespace(country="Alpha", border=north),
        SimpleNamespace(country="Bravo", border=south),
    ]


def _zone(points: list[tuple[float, float]], radius_nm: float) -> Any:
    return SimpleNamespace(
        points=[Pt(x, y) for x, y in points],
        radius=SimpleNamespace(meters=radius_nm * 1852.0),
    )


def _straight_front(monkeypatch: pytest.MonkeyPatch) -> None:
    segments = [("Front", [(1000.0 * i, 2000.0) for i in range(20)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )


def test_viper_gives_an_unticked_front_lines_points_to_the_borders(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DM call 2026-10-08: off a CAS flight the front line is noise (unticked by
    default), and its points go to the borders instead of their 12-point cap."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.dtc_options = DtcOptions(flot_and_zones=False)
    _two_borders(game)
    _straight_front(monkeypatch)
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    notes = [p["note"] for p in geo]
    assert "FLOT" not in notes
    assert notes.count("Alpha-Bravo") > 12


def test_viper_boxes_a_cas_working_area_and_trims_the_front_to_three(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A CAS flight gets a closed box on its working area, tagged CAS; beside
    borders and the box the front line keeps 3 points (DM pick 2026-10-08)."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.flight_type = FlightType.CAS
    flight.work_zone = _zone([(60000.0, 70000.0), (60000.0, 90000.0)], 10)
    _two_borders(game)
    _straight_front(monkeypatch)
    data = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]
    geo = data["GEO_LINES"]
    box = [p for p in geo if p["note"] == "CAS"]
    assert len(box) == 5
    assert (box[0]["x"], box[0]["y"]) == (box[-1]["x"], box[-1]["y"])
    # The engagement range either side of the track, and past each end.
    assert {round(p["x"]) for p in box} == {60000 - 18520, 60000 + 18520}
    assert {round(p["y"]) for p in box} == {70000 - 18520, 90000 + 18520}
    notes = [p["note"] for p in geo]
    assert notes.count("FLOT") == 3
    assert notes.count("Alpha-Bravo") == 12
    assert len(geo) <= 25
    assert "CAS" in [d["text"] for d in data["DEST"]]


def test_viper_front_line_keeps_its_set_beside_two_borders_a_box_and_a_tanker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two borders, the CAS box and a tanker box would fill all four line sets;
    the tanker box gives way, because a CAS flight is working the front."""
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.flight_type = FlightType.CAS
    flight.waypoints = [
        _waypoint("A", FlightWaypointType.NAV, 150000, -30000, 7000, None),
        _waypoint("B", FlightWaypointType.NAV, 150000, 120000, 7000, None),
    ]
    flight.work_zone = _zone([(150000.0, 70000.0), (150000.0, 90000.0)], 10)
    game.theater.neutral_border_zones = [
        SimpleNamespace(country="Alpha", border=_NORTH),
        SimpleNamespace(country="Bravo", border=_SOUTH),
        SimpleNamespace(country="Charlie", border=_EAST),
    ]
    _straight_front(monkeypatch)

    def notes() -> list[str]:
        cartridge = build_viper_cartridge(flight, mission_data, game, "V")
        geo = json.loads(cartridge.to_json())["data"]["MPD"]["GEO_LINES"]
        assert len(geo) <= 25
        return [p["note"] for p in geo]

    drawn = notes()
    assert {"Alpha-Bravo", "Alpha-Charlie", "CAS"} <= set(drawn)
    assert drawn.count("FLOT") == 3
    assert "ARCO" not in drawn

    # With one border there is a set for the tanker as well.
    game.theater.neutral_border_zones.pop()
    drawn = notes()
    assert drawn.count("FLOT") == 3
    assert drawn.count("ARCO") == SUPPORT_BOX_POINTS


def test_viper_boxes_a_sead_working_area_without_a_front_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.flight_type = FlightType.SEAD
    flight.dtc_options = DtcOptions(flot_and_zones=False)
    flight.work_zone = _zone([(60000.0, 80000.0)], 20)
    _straight_front(monkeypatch)
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    notes = [p["note"] for p in geo]
    assert notes.count("SD") == 5
    assert "FLOT" not in notes


def test_viper_draws_no_working_box_on_a_strike() -> None:
    flight, mission_data, game = _hornet_fixture()
    flight.aircraft_type = _aircraft("F-16C_50")
    flight.work_zone = _zone([(60000.0, 80000.0)], 20)
    geo = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["GEO_LINES"]
    assert all(p["note"] != "SD" for p in geo)


def test_viper_tags_each_hsd_line_on_the_dest_page(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The HSD writes no text on a line, so each gets a Destination tag: a
    country code each side of a border, FLT on the front line, and the tanker's
    callsign in its box. The fields give up the slots."""
    flight, mission_data, game = _viper_with_fields(
        [_airbase_cp(f"Field{n:02d}", 60000 + n * 1000, 80000) for n in range(25)]
    )
    game.theater.neutral_border_zones = [
        SimpleNamespace(country="Syria", border=_NORTH),
        SimpleNamespace(country="Iraq", border=_SOUTH),
    ]
    segments = [("Front", [(1000.0 * i, 2000.0) for i in range(20)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    dest = json.loads(build_viper_cartridge(flight, mission_data, game, "V").to_json())[
        "data"
    ]["MPD"]["DEST"]
    assert len(dest) == 19
    tags = {d["note"]: d for d in dest[-4:]}
    assert set(tags) == {"Syria", "Iraq", "Front line", "Tanker ARCO"}
    assert tags["Syria"]["text"] == "SYR"
    assert tags["Iraq"]["text"] == "IRQ"
    assert tags["Front line"]["text"] == "FLT"
    # Each country's tag sits on its own side of the y = 50 km frontier.
    assert tags["Syria"]["y"] < 50000.0 < tags["Iraq"]["y"]


#: Shares the frontier x=200 km, y 0-50 km with _NORTH.
_EAST = [(200000.0, 0.0), (200000.0, 50000.0), (300000.0, 50000.0), (300000.0, 0.0)]


def _hornet_sa(flight: Any, mission_data: Any, game: Any) -> Any:
    return json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]["SA"]


def test_hornet_draws_the_nearest_border_dashed_and_the_next_one_solid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The SA page draws one FAOR and one FLOT line, the selected ones (the
    cockpit's SA.lua): DM 2026-10-08 gave both to borders, nearest first."""
    flight, mission_data, game = _hornet_fixture()
    # A strike flight starts with the front line unticked; CAS ticks it.
    flight.dtc_options = DtcOptions.for_task(FlightType.STRIKE)
    flight.waypoints = [
        _waypoint("A", FlightWaypointType.NAV, 150000, -30000, 7000, None),
        _waypoint("B", FlightWaypointType.NAV, 150000, 120000, 7000, None),
    ]
    game.theater.neutral_border_zones = [
        SimpleNamespace(country="Alpha", border=_NORTH),
        SimpleNamespace(country="Bravo", border=_SOUTH),
        SimpleNamespace(country="Charlie", border=_EAST),
    ]
    segments = [("Front", [(1000.0, 2000.0), (3000.0, 4000.0)])]
    monkeypatch.setattr(
        "game.missiongenerator.dtc.common.flot_segments", lambda g: segments
    )
    sa = _hornet_sa(flight, mission_data, game)
    faor = sa["FAOR_FLOT"]["FAOR"]
    assert [line["note"] for line in faor] == ["Alpha-Bravo", "ARCO"]
    flot = sa["FAOR_FLOT"]["FLOT"]
    assert [line["note"] for line in flot] == ["Alpha-Charlie"]

    # CAS keeps the front line first; the second border follows it.
    flight.flight_type = FlightType.CAS
    flight.dtc_options = DtcOptions.for_task(FlightType.CAS)
    flot = _hornet_sa(flight, mission_data, game)["FAOR_FLOT"]["FLOT"]
    assert [line["note"] for line in flot] == ["FLOT", "Alpha-Charlie"]

    # Borders off: the tanker box is the dashed line again.
    flight.flight_type = FlightType.STRIKE
    flight.dtc_options = DtcOptions(borders=False, flot_and_zones=False)
    sa = _hornet_sa(flight, mission_data, game)
    assert [line["note"] for line in sa["FAOR_FLOT"]["FAOR"]] == ["ARCO"]
    assert sa["FAOR_FLOT"]["FLOT"] == []


def test_hornet_lane_runs_from_the_ip_over_the_target_to_the_split() -> None:
    flight, mission_data, game = _hornet_fixture()
    assert _hornet_sa(flight, mission_data, game)["CORRIDORS"] == []  # no IP

    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint("JOIN", FlightWaypointType.JOIN, 10000, 10000, 7000, None),
        _waypoint("IP", FlightWaypointType.INGRESS_STRIKE, 40000, 50000, 7000, None),
        _waypoint("TGT", FlightWaypointType.TARGET_POINT, 60000, 80000, 0, None),
        _waypoint("SPLIT", FlightWaypointType.SPLIT, 40000, 90000, 7000, None),
        _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None),
    ]
    (lane,) = _hornet_sa(flight, mission_data, game)["CORRIDORS"]
    assert lane["id"] == "CORR_1"
    assert [(p["x"], p["y"]) for p in lane["points"]] == [
        (40000, 50000),
        (60000, 80000),
        (40000, 90000),
    ]
    assert [p["id"] for p in lane["points"]] == [
        "CORR_1_PT_1",
        "CORR_1_PT_2",
        "CORR_1_PT_3",
    ]


@pytest.mark.parametrize(
    "ingress", [FlightWaypointType.INGRESS_CAS, FlightWaypointType.INGRESS_SWEEP]
)
def test_hornet_draws_no_lane_when_no_split_follows_the_ip(
    ingress: FlightWaypointType,
) -> None:
    """CAS and Sweep have no split, so the lane ran on to landing and divert."""
    flight, mission_data, game = _hornet_fixture()
    flight.waypoints = [
        _waypoint("TAKEOFF", FlightWaypointType.TAKEOFF, 0, 0, 0, None),
        _waypoint("IP", ingress, 40000, 50000, 7000, None),
        _waypoint("TGT", FlightWaypointType.TARGET_POINT, 60000, 80000, 0, None),
        _waypoint("EGRESS", FlightWaypointType.EGRESS, 40000, 90000, 7000, None),
        _waypoint("LANDING", FlightWaypointType.LANDING_POINT, 0, 0, 0, None),
        _waypoint("DIVERT", FlightWaypointType.DIVERT, 5000, 5000, 0, None),
    ]
    assert _hornet_sa(flight, mission_data, game)["CORRIDORS"] == []


def test_hornet_tacan_list_carries_the_boat_then_the_fields() -> None:
    """Ships are keyed by unit id and route point, as the editor keys an
    ActivateBeacon task; fields come from the terrain's beacon data, the
    flight's own first, then the rest of the map's."""
    flight, mission_data, game = _hornet_fixture()
    game.theater.terrain.airports = {
        25: SimpleNamespace(
            name="Kutaisi",
            beacons=[SimpleNamespace(id="airfield25_3")],
        )
    }
    tcn = json.loads(build_hornet_cartridge(flight, mission_data, game, "H").to_json())[
        "data"
    ]["TCN"]
    assert tcn[0] == {
        "callsign": "Mother",
        "channel": 71,
        "modeChannel": "X",
        "display_name": "CVN-71 Theodore Roosevelt_P1",
        "elevation": 0,
        "unitId": 17,
        "unitPointNum": 1,
        "x": -90000,
        "y": 40000,
    }
    assert (tcn[1]["display_name"], tcn[1]["callsign"], tcn[1]["channel"]) == (
        "Kutaisi",
        "KTS",
        44,
    )
    assert tcn[1]["x"] != 0 and tcn[1]["y"] != 0
    # Then every other TACAN on the map (Caucasus has six), nearest the route
    # first, with no repeats.
    names = [t["display_name"] for t in tcn]
    assert len(names) == len(set(names)) == 7
    route = [(w.position.x, w.position.y) for w in flight.waypoints]
    distances = [
        min(math.hypot(t["x"] - x, t["y"] - y) for x, y in route) for t in tcn[2:]
    ]
    assert distances == sorted(distances)

    flight.dtc_options = DtcOptions(nav_aids=False)
    data = json.loads(
        build_hornet_cartridge(flight, mission_data, game, "H").to_json()
    )["data"]
    assert data["TCN"] == []
