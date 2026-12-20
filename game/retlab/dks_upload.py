"""Builds this turn's package on the Digital Kneeboard Simulator site (RetLab, §139).

Reads the turn's archived mission, cleaned as Export for DKS cleans it, and writes it
to DKS with the planning tools it publishes. One package: the mission, support and
known enemy sites on the package itself, then one flight for each flight with a
player seat, then the nearest AI flights for their routes. The AI flights that do not
fit are a table on the Notes page.

Constraints (see the features doc §139):

* The enemy sites come from the cleaned mission, so nothing blue has not found is sent.
* Never give DKS a fixed time at both ends of a leg and its speed as well: it refuses
  the edit. Times are fixed where something happens, slack becomes a push from the
  point where the flight waits, and speeds are left to DKS.
* A refused edit costs that part of one flight, not the upload. It is reported.
* DKS takes over a second to answer anything. Put edits together, and do not read a
  design back to learn a version that can be counted.
"""

from __future__ import annotations

import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, TYPE_CHECKING

from dcs.helicopters import helicopter_map
from dcs.mapping import Point
from dcs.planes import plane_map
from dcs.ships import ship_map
from dcs.terrain.terrain import Terrain
from dcs.vehicles import vehicle_map
from shapely.geometry import LineString, Point as ShapelyPoint

from game.ato.flighttype import FlightType
from game.persistency import mission_path_for
from game.retlab.dks_client import (
    DksClient,
    DksError,
    NoAnswer,
    SignInCancelled,
    SignInRequired,
)
from game.retlab.dks_export import (
    cleaned_mission,
    export_for_dks,
    spoken_callsign,
    suggested_name,
)

if TYPE_CHECKING:
    from game import Game

#: DKS refuses a 17th, and its map draws only the flights of one package.
MAX_FLIGHTS = 16
MAX_SHIPS = 8
#: DKS takes at most this many changes in one edit.
_OPS_PER_EDIT = 100
#: Flights sent side by side. They are separate designs, so they do not collide.
_WORKERS = 4
#: DKS's default kneeboard design, and the one for five to eight jets.
TEMPLATE_PACK = "warhawks"
TEMPLATE_PACK_8 = "warhawks-8"

_FEET = 3.28084
_KNOTS = 1.943844
_NM = 1852.0

#: A front line goes up as a route, which a kneeboard prints as a list of points.
_FRONT_POINTS = 12

#: Meters a second. No flight can be asked to cover ground faster.
_TOP_SPEED = 340

#: A leg this much slower than planned is a wait at the point before it.
_WAIT_SECONDS = 90

_THEATERS = {
    "Afghanistan": "Afghanistan",
    "Caucasus": "Caucasus",
    "Falklands": "South Atlantic",
    "GermanyCW": "CW Germany",
    "Iraq": "Iraq",
    "Kola": "Kola",
    "MarianaIslands": "Marianas",
    "MarianaIslandsWWII": "Marianas WWII",
    "Nevada": "Nevada",
    "Normandy": "Normandy",
    "PersianGulf": "Persian Gulf",
    "SinaiMap": "Sinai",
    "Syria": "Syria",
    "TheChannel": "The Channel",
}

_AIRFRAMES = {
    "A-10A": "A10A",
    "A-10C": "A10C",
    "A-10C_2": "A10C",
    "A-4E-C": "A4EC",
    "AH-64D_BLK_II": "AH64D",
    "AJS37": "AJS37",
    "AV8BNA": "AV8B",
    "Bf-109K-4": "BF109K4",
    "C-130J-30": "C130J",
    "CH-47Fbl1": "CH47F",
    "F-100D": "F100D",
    "F-104G": "F104G",
    "F-14A-135-GR": "F14A",
    "F-14A-135-GR-Early": "F14A",
    "F-14A-95-GR": "F14A",
    "F-14B": "F14B",
    "F-14BU": "F14BU",
    "F-15C": "F15C",
    "F-15ESE": "F15E",
    "F-16C_50": "F16C",
    "F-4E-45MC": "F4E",
    "F-5E-3": "F5E3",
    "F-5E-3_FC": "F5E3FC",
    "F4U-1D": "F4U1D",
    "FA-18C_hornet": "FA18C",
    "FW-190A8": "FW190A8",
    "FW-190D9": "FW190D9",
    "I-16": "I16",
    "J-11A": "J11A",
    "JF-17": "JF17",
    "M-2000C": "M2000C",
    "MB-339A": "MB339",
    "Mi-24P": "MI24P",
    "MiG-21Bis": "MIG21",
    "MiG-29 Fulcrum": "MIG29",
    "MiG-29A": "MIG29A",
    "MiG-29G": "MIG29G",
    "MiG-29S": "MIG29S",
    "Mirage-F1EE": "F1EE",
    "MosquitoFBMkVI": "MOSQUITOFBVI",
    "OH58D": "OH58D",
    "P-47D-30": "P47D30",
    "P-47D-30bl1": "P47D30EARLY",
    "P-47D-40": "P47D40",
    "P-51D": "P51D",
    "P-51D-30-NA": "P51D30",
    "SpitfireLFMkIX": "SPITFIRELFIX",
    "SpitfireLFMkIXCW": "SPITFIRELFIXCW",
    "Su-25": "SU25",
    "Su-25T": "SU25T",
    "Su-27": "SU27",
    "Su-33": "SU33",
    "T-45": "T45C",
    "TF-51D": "TF51D",
    "UH-1H": "UH1H",
    "UH-60L": "UH60L",
}

#: An AI flight in a jet DKS does not have: the closest one it has, by model, then by
#: what kind of aircraft it is. The flight's name says the real one.
_STAND_INS = {"Mirage-F1BE": "F1EE", "Mirage-F1CE": "F1EE"}

#: DCS pylon number to DKS station, where the names differ and the order does not help.
_F14 = {
    1: "1A",
    2: "1B",
    3: "2",
    4: "3",
    5: "4",
    6: "5",
    7: "6",
    8: "7",
    9: "8B",
    10: "8A",
}
_STATIONS: dict[str, dict[int, str]] = {
    "F4E": {
        1: "1",
        3: "2",
        5: "3",
        6: "4",
        7: "5",
        8: "6",
        9: "7",
        11: "8",
        13: "9",
        14: "CMS",
    },
    "F14A": _F14,
    "F14B": _F14,
    "F14BU": _F14,
    "F15E": {
        1: "2A",
        2: "2",
        3: "2B",
        4: "L-CFT",
        5: "L-CFT",
        6: "L-CFT",
        7: "TGP",
        8: "5",
        9: "NVP",
        10: "R-CFT",
        11: "R-CFT",
        12: "R-CFT",
        13: "8B",
        14: "8",
        15: "8A",
    },
    "F16C": {10: "5L", 11: "5R"},
    "UH1H": {
        1: "L Gun",
        2: "L Rocket",
        3: "L Door",
        4: "R Door",
        5: "R Rocket",
        6: "R Gun",
    },
}

#: The F-4E's Sidewinder rails. DKS sells them as one store with the inboard pylon.
_F4E_RAILS = {2: "2", 4: "2", 10: "8", 12: "8"}

#: (DCS unit type, DKS threat type), first match wins.
_THREATS: tuple[tuple[str, str], ...] = tuple(
    (pattern, threat)
    for threat, pattern in (
        ("SA-2", r"S_75M_Volhov|HQ_2_Guideline_LN"),
        ("SA-3", r"5p73 "),
        ("SA-5", r"S-200_Launcher"),
        ("SA-6", r"Kub 2P25"),
        ("SA-8", r"Osa 9A33"),
        ("SA-9", r"Strela-1 9P31"),
        ("SA-13", r"Strela-10M3|CH_9K35"),
        ("SA-11", r"SA-11 Buk"),
        ("SA-17", r"SA-17 Buk|CH_BukM3"),
        ("SA-15M2", r"CHAP_TorM2"),
        ("SA-15", r"Tor 9A331|CH_TorM2K"),
        ("SA-19", r"2S6 Tunguska"),
        ("SA-22", r"CHAP_PantsirS1|CH_PantsirS2|Pantsir_SM"),
        ("SA-21", r"S-400 "),
        ("SA-10", r"S-300P"),
        ("SA-18", r".*(Igla|Strela-[23])"),
        ("Stinger", r"Soldier stinger|CH_USInfantry_FIM92"),
        ("HQ-7", r"HQ-7_LN|HQ17A"),
        ("Hawk", r"Hawk ln"),
        ("Patriot", r"Patriot ln|CH_MIM104"),
        ("NASAMS", r"NASAMS_LN|CH_NASAMS3_LN"),
        ("IRIS-T SLM", r"CHAP_IRISTSLM_LN"),
        ("Roland", r"Roland ADS"),
        ("Rapier", r"rapier_fsa_launcher"),
        ("Chaparral", r"M48 Chaparral"),
        ("Avenger", r"M1097 Avenger"),
        ("Linebacker", r"M6 Linebacker"),
        ("Gepard", r"Gepard$"),
        ("Vulcan", r"Vulcan$"),
        ("ZSU-23-4", r"ZSU-23-4|CH_ZSU234"),
        ("ZSU-57-2", r"ZSU_57_2"),
        ("KS-19", r"KS-?19$"),
        ("S-60", r"S-60_Type59"),
        ("Bofors", r"bofors40"),
        ("PGZ-09", r"CHAP_PGZ09|CH_PGZ09"),
        ("ZU-23", r".*(ZU-?23|AA20)"),
        ("Flak 18", r"flak18"),
        ("Flak 30", r"flak30"),
        ("Flak 36", r"flak36"),
        ("Flak 37", r"flak37"),
        ("Flak 38", r"flak38"),
        ("Flak 41", r"flak41"),
        ("M1 37mm", r"M1_37mm"),
        ("M45 Quadmount", r"M45_Quadmount"),
        ("QF 3.7", r"QF_37_AA"),
        ("Type 3 80mm", r"Type_3_80mm"),
        ("Type 88 75mm", r"Type_88_75mm"),
        ("Type 94 25mm Truck", r"Type_94_25mm"),
        ("Type 96 25mm", r"Type_96_25mm"),
        ("Admiral Kuznetsov", r"CV_1143_5|KUZNECOW"),
        ("Arleigh Burke", r"USS_Arleigh_Burke|CH_Arleigh_Burke"),
        ("Grisha", r"ALBATROS"),
        ("Jiangkai II", r"Type_054A"),
        ("Kirov", r"PIOTR"),
        ("Krivak II", r"REZKY"),
        ("Luyang I", r"Type_052B"),
        ("Luyang II", r"Type_052C"),
        ("Neustrashimy", r"NEUSTRASH"),
        ("Oliver Hazard Perry", r"PERRY"),
        ("Ropucha", r"BDK-775"),
        ("Slava", r"MOSCOW"),
        ("Tarantul III", r"MOLNIYA"),
        ("Ticonderoga", r"TICONDEROG|CH_Ticonderoga"),
        ("Vasily Bykov", r"CHAP_Project22160"),
        ("Yuzhao", r"Type_071"),
    )
)

#: A word in a site's name, and its symbol on the DKS map.
_GROUND_SYMBOLS = (("Armor", "ARM"), ("EWR", "EWR"), ("Missile", "SSM"))

_MISSION_TYPES = {
    FlightType.STRIKE: "STRIKE",
    FlightType.ANTISHIP: "ASUW",
    FlightType.ESCORT: "ESCORT",
    FlightType.SWEEP: "SWEEP",
    FlightType.INTERCEPTION: "INTERCEPT",
    FlightType.OCA_RUNWAY: "OCA",
    FlightType.OCA_AIRCRAFT: "OCA",
    FlightType.TRANSPORT: "TRANSPORT",
    FlightType.TARPS: "RECON",
    FlightType.RECON: "RECON",
}

_AI_SKILLS = ("Client", "Player")


@dataclass
class UploadReport:
    name: str
    url: str = ""
    flights: int = 0
    ai_flights: int = 0
    #: AI flights in the Notes table, with no route on the map.
    listed: int = 0
    threats: int = 0
    fronts: int = 0
    #: The cleaned mission, for the player to import into ``overlay`` on the site.
    mission_file: Optional[Path] = None
    overlay: str = ""
    #: What DKS did not take, in words for the player.
    skipped: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Wing:
    id: str
    name: str


@dataclass
class _Flight:
    callsign: str
    aircraft: str
    mission_type: str
    group: dict[str, Any]
    ships: list[dict[str, Any]]
    design_id: str = ""
    ai: bool = False
    version: int = 1
    #: The sections it still takes from the package.
    inherits: list[str] = field(default_factory=list)


@dataclass
class _Field:
    """An airfield at one end of a route, as DKS knows it."""

    name: str
    runway: Optional[str]
    frequencies: list[float]


def wings(client: DksClient) -> tuple[list[Wing], list[str]]:
    """The squadrons the player may plan for, and the names of the others."""
    found = client.call("list_designs", limit=1).get("squadrons", [])
    ours = [
        Wing(w["id"], " ".join(w["name"].split())) for w in found if w.get("canEdit")
    ]
    others = [" ".join(w["name"].split()) for w in found if not w.get("canEdit")]
    return ours, others


def prepare_upload(game: Game, source: Path, client: DksClient) -> PackageUpload:
    """Read all that is needed from the game, so the sending can run off the GUI thread."""
    theater = _THEATERS.get(game.theater.terrain.name)
    if theater is None:
        raise DksError("DKS does not have this map.")
    mission, _ = cleaned_mission(game, source, rewrite_flights=False)
    strike = {
        round(package.frequency.mhz, 3)
        for package in game.blue.ato.packages
        if package.frequency is not None
    }
    offset = game.theater.timezone.utcoffset(None)
    campaign = game.campaign_name or "RetLab"
    # The site draws its whole map only from a mission its user imports by hand.
    target = mission_path_for(suggested_name(source))
    mission_file: Optional[Path] = None
    try:
        export_for_dks(game, source, target)
        mission_file = target
    except OSError:
        logging.exception("The mission for DKS could not be saved")
    return PackageUpload(
        client=client,
        mission=mission,
        terrain=game.theater.terrain,
        theater=theater,
        name=f"{campaign} - Turn {game.turn}"[:100],
        strike=strike,
        utc_offset=offset.total_seconds() / 3600 if offset is not None else 0.0,
        overlay=f"{campaign} (RetLab)"[:100],
        mission_file=mission_file,
    )


class PackageUpload:
    def __init__(
        self,
        client: DksClient,
        mission: dict[str, Any],
        terrain: Terrain,
        theater: str,
        name: str,
        strike: set[float],
        utc_offset: float,
        overlay: str = "",
        mission_file: Optional[Path] = None,
    ) -> None:
        self.client = client
        self.mission = mission
        self.terrain = terrain
        self.theater = theater
        self.strike = strike
        self.utc_offset = utc_offset
        self.overlay = overlay
        self.mission_file = mission_file
        self.workers = _WORKERS
        self.progress: Callable[[str], None] = lambda text: None
        self.cancelled: Callable[[], bool] = lambda: False
        self.report = UploadReport(name, mission_file=mission_file)
        self.support_names: dict[float, str] = {}
        self._radios: dict[str, list[dict[str, Any]]] = {}
        self._pylons: dict[str, list[str]] = {}
        self._types: dict[str, set[str]] = {}

    def run(
        self,
        wing: Wing,
        progress: Callable[[str], None] = lambda text: None,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> UploadReport:
        """Make the package in ``wing``. Raises before it exists, reports after."""
        self.progress = progress
        self.cancelled = cancelled
        flights = self._player_flights()
        if not flights:
            raise DksError(
                "This turn's mission has no flight with a player seat that DKS can plan."
            )
        biggest = max(len(flight.ships) for flight in flights)
        ai = self._ai_flights(flights)
        fronts = self._fronts()[: MAX_FLIGHTS - len(flights)]
        room = MAX_FLIGHTS - len(flights) - len(fronts)
        flights += ai[:room]
        self._check_cancelled()
        self.progress("Making the package")
        package = self.client.call(
            "create_package",
            name=self.report.name,
            squadronId=wing.id,
            theater=self.theater,
            templatePackName=TEMPLATE_PACK_8 if biggest > 4 else TEMPLATE_PACK,
            missionDate=self._date(),
            missionTime=self._clock(0, zone=False),
            timeZone="local",
            flights=[
                {
                    "callsign": flight.callsign,
                    "aircraft": flight.aircraft,
                    "missionType": flight.mission_type,
                }
                for flight in flights
            ]
            + [{"callsign": name, "aircraft": "C130J"} for name, _ in fronts],
        )
        master = str(package.get("masterDesignId", ""))
        made = package.get("flights", [])
        if not master or len(made) != len(flights) + len(fronts):
            raise DksError("DKS made the package but did not say where it is.")
        lines = [_Flight(name, "C130J", "", {}, [], ai=True) for name, _ in fronts]
        for flight, answer in zip(flights + lines, made):
            flight.design_id = answer["designId"]
            flight.version = int(answer.get("version", 1))
            flight.inherits = list(answer.get("inherits", []))
        self.report.url = str(package.get("openUrl") or f"{_BOARD}{master}")
        try:
            saves = self._fill_package(master, package, ai[room:], wing)
            # Only a flight's own page draws the routes of the package's flights.
            self.report.url = f"{_BOARD}{flights[0].design_id}"
            for flight in flights + lines:
                # Each change to the package moves its flights on by one.
                flight.version += saves
            traces = {line.callsign: trace for line, (_, trace) in zip(lines, fronts)}
            self._send_flights(flights + lines, traces)
        except Exception as error:
            # The package exists by now: hand over what is there, and say so.
            logging.exception("The DKS upload stopped early")
            reason = str(error) if isinstance(error, DksError) else "an odd answer"
            self.report.skipped.append(f"The upload stopped early: {reason}")
        return self.report

    def _send_flights(
        self, flights: list[_Flight], traces: dict[str, list[dict[str, float]]]
    ) -> None:
        """Fill in the flights, some side by side: each is a design of its own."""

        def fill(flight: _Flight) -> bool:
            self._check_cancelled()
            try:
                if flight.callsign in traces:
                    return self._draw_front(flight, traces[flight.callsign])
                if flight.ai:
                    return self._fill_ai_flight(flight)
                self._fill_flight(flight)
                return True
            except (SignInRequired, SignInCancelled):
                raise
            except DksError as error:
                logging.warning("DKS refused %s: %s", flight.callsign, error)
                self._skip(f"DKS did not take all of {flight.callsign}")
                return False

        self.progress(f"Filling in {len(flights)} flights")
        pool = ThreadPoolExecutor(self.workers, thread_name_prefix="dks")
        try:
            # First, or flights of one type would each ask for the same list.
            list(pool.map(self._read_types, sorted({f.aircraft for f in flights})))
            jobs = {pool.submit(fill, flight): flight for flight in flights}
            for done, job in enumerate(as_completed(jobs), start=1):
                flight = jobs[job]
                if job.result():
                    if flight.callsign in traces:
                        self.report.fronts += 1
                    elif flight.ai:
                        self.report.ai_flights += 1
                    else:
                        self.report.flights += 1
                self.progress(f"Filled in {done} of {len(flights)} flights")
                self._check_cancelled()
        finally:
            pool.shutdown(cancel_futures=True)

    # Drawings ----------------------------------------------------------------

    def _fronts(self) -> list[tuple[str, list[dict[str, float]]]]:
        """Each front line, simple enough to fly: DKS has no drawing tool to call."""
        found = front_lines(self.mission)
        return [
            (
                f"FRONT LINE {number}" if len(found) > 1 else "FRONT LINE",
                [{"x": x, "y": y} for x, y in simple_line(trace)],
            )
            for number, trace in enumerate(found, start=1)
        ]

    def _draw_front(self, flight: _Flight, trace: list[dict[str, float]]) -> bool:
        name = flight.callsign
        self._own_sections(flight, ("flightPlan",))
        start, *rest = (self._latlng(point) for point in trace)
        # No times: it is a line on the map, and nobody flies it.
        waypoints: list[dict[str, Any]] = [
            {"position": place, "name": name} for place in rest
        ]
        # DKS refuses a route flown in under 5 minutes, which a short front is.
        waypoints[0]["push"] = "+10"
        ops: list[dict[str, Any]] = [
            {"op": "set_start_point", "position": start},
            {"op": "set_waypoints", "waypoints": waypoints},
        ]
        edit = _Edits(self, flight.design_id, flight.version)
        return edit.apply(f"the {name.lower()}", ops)

    def _find_overlay(self, master: str, wing: Wing) -> bool:
        """The campaign's overlay, for the player to import the mission into.

        One for the whole campaign: DKS updates it with each turn's mission.
        """
        if self.mission_file is None:
            return False
        try:
            overlays = self.client.call("list_overlays", designId=master)["overlays"]
            if not any(overlay.get("name") == self.overlay for overlay in overlays):
                self.client.call(
                    "create_overlay",
                    squadronId=wing.id,
                    name=self.overlay,
                    theater=self.theater,
                    reason="Uploaded from RetLab",
                )
        except (SignInRequired, SignInCancelled):
            raise
        except DksError as error:
            logging.warning("DKS refused the overlay: %s", error)
            self._skip("DKS did not make an overlay for the map picture")
            return False
        return True

    def _check_cancelled(self) -> None:
        if self.cancelled():
            raise SignInCancelled("The upload was cancelled.")

    # The package -------------------------------------------------------------

    def _fill_package(
        self, master: str, package: dict[str, Any], listed: list[_Flight], wing: Wing
    ) -> int:
        """Everything the flights share. Returns how many times it was saved."""
        self.progress("Adding the weather, support and known enemy sites")
        edits: list[_Edit] = [
            (
                "the mission time",
                [
                    {
                        "op": "set_mission_time",
                        "timeZone": "local",
                        "utcOffsetHours": self.utc_offset,
                        "displayZone": "local",
                    }
                ],
            ),
            ("the weather", [self._weather()]),
        ]
        for asset in self._support():
            edits.append((f"the support asset {asset['callsign']}", [asset]))
        notes, overlay = "the list of other flights", "the campaign's overlay"
        if listed:
            edits.append((notes, [self._notes(listed)]))
        if self._find_overlay(master, wing):
            on = {"op": "set_overlay", "overlay": self.overlay, "enabled": True}
            edits.append((overlay, [on]))
        threats = self._threat_ops()
        sites = {}
        for start in range(0, len(threats), _OPS_PER_EDIT // 2):
            chunk = threats[start : start + _OPS_PER_EDIT // 2]
            what = f"enemy sites {start + 1} to {start + len(chunk)}"
            sites[what] = len(chunk)
            edits.append((what, chunk))
        edit = _Edits(self, master, int(package.get("masterVersion", 1)))
        taken = edit.together(edits)
        if notes in taken:
            self.report.listed = len(listed)
        if overlay in taken:
            self.report.overlay = self.overlay
        self.report.threats = sum(n for what, n in sites.items() if what in taken)
        return edit.saves

    def _date(self) -> str:
        date = self.mission["date"]
        return f"{date['Year']:04}-{date['Month']:02}-{date['Day']:02}"

    def _clock(self, seconds: float, zone: bool = True) -> str:
        """Seconds from mission start as the time on the local clock."""
        total = round(self.mission["start_time"] + seconds) % 86400
        text = f"{total // 3600:02}:{total // 60 % 60:02}:{total % 60:02}"
        return f"{text}L" if zone else text

    def _weather(self) -> dict[str, Any]:
        weather = self.mission["weather"]

        def wind(layer: str) -> dict[str, Any]:
            found = weather["wind"][layer]
            # DCS stores where the wind blows to.
            return {
                "fromDeg": round(found["dir"] + 180) % 360,
                "speedKt": min(round(found["speed"] * _KNOTS, 1), 97),
            }

        miles = weather["visibility"]["distance"] / 1609.344
        return {
            "op": "set_weather",
            "winds": {
                "surface": wind("atGround"),
                "ft6500": wind("at2000"),
                "ft26000": wind("at8000"),
            },
            "temperatureC": min(max(weather["season"]["temperature"], -50), 50),
            "qnhInHg": round(min(max(weather["qnh"] / 25.4, 28.35), 31.1), 2),
            "visibilitySm": min(round(miles, 1), 10),
        }

    def _support(self) -> list[dict[str, Any]]:
        catalog = self.client.call("list_support_variants")
        planes = {
            dcs_type: (kind, variant["id"])
            for kind, key in (("tanker", "tankers"), ("awacs", "awacs"))
            for variant in catalog.get(key, [])
            for dcs_type in variant.get("dcsUnitTypes", [])
        }
        carriers = {
            variant["dcsUnitType"]: variant for variant in catalog.get("carriers", [])
        }
        assets = []
        for group in self._blue_groups("plane"):
            unit = _units(group)[0]
            if group.get("task") not in ("Refueling", "AWACS") or _has_player(group):
                continue
            callsign = spoken_callsign(unit.get("callsign")) or str(
                unit.get("callsign")
            )
            self.support_names[round(group["frequency"], 3)] = callsign
            if unit["type"] not in planes:
                self._skip(f"{callsign}: DKS does not have the {unit['type']}")
                continue
            kind, variant_id = planes[unit["type"]]
            assets.append(self._orbiting(group, kind, variant_id, callsign))
        for group in self._blue_groups("ship"):
            for unit in _units(group):
                if unit["type"] in carriers:
                    assets.append(self._carrier(group, unit, carriers[unit["type"]]))
        return assets

    def _orbiting(
        self, group: dict[str, Any], kind: str, variant: str, callsign: str
    ) -> dict[str, Any]:
        route = _route(group)
        start, orbit = next(
            ((p, t) for p in route for t in _tasks(p) if t["id"] == "Orbit"),
            (route[0], None),
        )
        asset: dict[str, Any] = {
            "op": "add_support_asset",
            "kind": kind,
            "variant": variant,
            "callsign": callsign[:30],
            "position": self._latlng(start),
            "altitudeFt": round(start["alt"] * _FEET),
            "speedKt": round(start["speed"] * _KNOTS),
            "frequencyMhz": group["frequency"],
        }
        if orbit is not None:
            asset["altitudeFt"] = round(orbit["params"]["altitude"] * _FEET)
            asset["speedKt"] = round(orbit["params"]["speed"] * _KNOTS)
            end = next((p for p in route[route.index(start) + 1 :]), None)
            length = _distance(start, end) / _NM if end is not None else 0
            if end is not None and 1 <= length <= 200:
                asset["orbit"] = {
                    # DKS flies the hot leg into the anchor.
                    "hotLegHeadingDeg": round(self._heading(end, start), 1) % 360,
                    "lengthNm": round(length, 1),
                    "widthNm": 10,
                }
        tacan = _tacan(route)
        if tacan is not None:
            asset["tacan"] = tacan
        return asset

    def _carrier(
        self, group: dict[str, Any], unit: dict[str, Any], variant: dict[str, Any]
    ) -> dict[str, Any]:
        route = _route(group)
        callsign = str(variant["defaultCallsign"])
        asset = {
            "op": "add_support_asset",
            "kind": "carrier",
            "variant": variant["id"],
            "callsign": callsign,
            "position": self._latlng(unit),
        }
        mhz = unit.get("frequency", 0) / 1_000_000
        if mhz:
            asset["frequencyMhz"] = mhz
            self.support_names[round(mhz, 3)] = callsign
        tacan = _tacan(route)
        if tacan is not None:
            asset["tacan"] = tacan
        for point in route:
            for task in _tasks(point):
                if _action(task).get("id") == "ActivateICLS":
                    asset["icls"] = _action(task)["params"]["channel"]
        return asset

    def _notes(self, flights: list[_Flight]) -> dict[str, Any]:
        rows = [
            "## Other flights this turn",
            "",
            "| Flight | Task | Aircraft | Target | Time |",
            "| --- | --- | --- | --- | --- |",
        ]
        for flight in sorted(flights, key=lambda f: target_time(_route(f.group))):
            name = flight.callsign.split(" (")[0]
            jets = f"{len(flight.ships)}x {flight.ships[0]['type']}"
            time = self._clock(target_time(_route(flight.group)))
            where = target_name(flight.group["name"])
            rows.append(
                f"| {name} | {flight.mission_type} | {jets} | {where} | {time} |"
            )
        return {"op": "set_notes", "markdown": "\n".join(rows)[:20000]}

    def _threat_ops(self) -> list[dict[str, Any]]:
        ops: list[dict[str, Any]] = []
        ground: list[dict[str, Any]] = []
        fronts: dict[str, list[dict[str, Any]]] = {}
        for category in ("vehicle", "ship"):
            for group in _groups(self.mission, "red", category):
                # Convoys move and the player is not told of them; sites have a number.
                if front := re.match(r"^unit\|(\d+)\|", group["name"]):
                    fronts.setdefault(front[1], []).extend(_units(group))
                if not re.match(r"^\d{4,} \| ", group["name"]):
                    continue
                found = list(self._site_threats(group))
                # A tank's gun has a reach too, and armor is not a SAM site.
                if found and not _ground_symbol(group["name"]):
                    ops += found
                else:
                    ground.append(self._ground_site(group))
        for units in fronts.values():
            middle = {
                axis: sum(unit[axis] for unit in units) / len(units) for axis in "xy"
            }
            ground.append(self._marker(middle, "FLT", "Enemy front line", "In contact"))
        # Last: a jet's cartridge holds few threats, and the SAMs matter most.
        return ops + ground

    def _ground_site(self, group: dict[str, Any]) -> dict[str, Any]:
        """A known site that cannot reach an aircraft: armor, a radar, missiles."""
        name = re.sub(r"^\d+ \| ", "", group["name"])
        units = _units(group)
        kind = _ground_symbol(name) or "GND"
        return self._marker(
            units[0], kind, name, f"{len(units)}x, with {units[0]['type']}"
        )

    def _marker(
        self, where: dict[str, Any], symbol: str, name: str, description: str
    ) -> dict[str, Any]:
        return {
            "op": "add_threat",
            "threatType": "Generic",
            "symbol": symbol,
            "position": self._latlng(where),
            "ringNm": 0,
            "name": name[:60],
            "description": description[:200],
            # On the map only: the kneeboard's list is for what can shoot.
            "showInList": False,
        }

    def _site_threats(self, group: dict[str, Any]) -> Iterator[dict[str, Any]]:
        by_type: dict[str, list[tuple[dict[str, Any], float]]] = {}
        for unit in _units(group):
            dcs_type = vehicle_map.get(unit["type"]) or ship_map.get(unit["type"])
            reach = float(getattr(dcs_type, "threat_range", 0) or 0)
            if reach > 0:
                threat = threat_type(unit["type"])
                by_type.setdefault(threat, []).append((unit, reach))
        if set(by_type) == {"Generic"} and max(
            reach for _, reach in by_type["Generic"]
        ) < (0.75 * _NM):
            return
        for threat, found in by_type.items():
            unit, reach = max(found, key=lambda item: item[1])
            op = {
                "op": "add_threat",
                "threatType": threat,
                "position": self._latlng(unit),
                "ringNm": min(round(reach / _NM, 1), 250),
                "name": re.sub(r"^\d+ \| ", "", group["name"])[:60],
                "description": f"{len(found)}x {unit['type']}"[:200],
            }
            if threat == "Generic":
                op["symbol"] = re.sub(r"[^A-Za-z0-9]", "", unit["type"])[:3] or "UNK"
            yield op

    # One flight --------------------------------------------------------------

    def _ai_flights(self, players: list[_Flight]) -> list[_Flight]:
        """The AI flights that fly a route, nearest the players' first.

        A flight to a player's own target is nearest of all. Tankers and AWACS are on
        the package already, and a parked alert jet has no route.
        """
        used = {flight.callsign for flight in players}
        targets = {target_name(flight.group["name"]) for flight in players}
        tracks = [_track(flight.group) for flight in players]
        found: list[tuple[bool, float, _Flight]] = []
        for category in ("plane", "helicopter"):
            for group in self._blue_groups(category):
                track = _track(group)
                if _has_player(group) or len(track) < 3:
                    continue
                if group.get("task") in ("Refueling", "AWACS"):
                    continue
                ships = _units(group)
                dcs_type = ships[0]["type"]
                callsign = _flight_callsign(ships[0])
                aircraft = _AIRFRAMES.get(dcs_type)
                if aircraft is None:
                    aircraft = stand_in(dcs_type)
                    callsign = f"{callsign} ({dcs_type})"[:45]
                flight = _Flight(
                    _unique(callsign, used),
                    aircraft,
                    mission_type(group["name"]),
                    group,
                    ships[:MAX_SHIPS],
                    ai=True,
                )
                apart = min(_apart(track, other) for other in tracks)
                found.append((target_name(group["name"]) not in targets, apart, flight))
        found.sort(key=lambda item: item[:2])
        return [flight for _, _, flight in found]

    def _fill_ai_flight(self, flight: _Flight) -> bool:
        """Its callsigns and route: it is there to be seen, not flown."""
        self._own_sections(flight, ("flightPlan",))
        edit = _Edits(self, flight.design_id, flight.version)
        rows = [{"callsign": _ship_callsign(unit)} for unit in flight.ships]
        return self._apply_route(edit, flight, [{"op": "set_crew", "rows": rows}])

    def _player_flights(self) -> list[_Flight]:
        flights: list[_Flight] = []
        used: set[str] = set()
        for category in ("plane", "helicopter"):
            for group in self._blue_groups(category):
                if not _has_player(group):
                    continue
                ships = _units(group)
                callsign = _flight_callsign(ships[0])
                aircraft = _AIRFRAMES.get(ships[0]["type"])
                if aircraft is None:
                    self._skip(
                        f"{callsign}: DKS does not plan for the {ships[0]['type']}"
                    )
                    continue
                if len(flights) == MAX_FLIGHTS:
                    self._skip(f"{callsign}: a DKS package holds {MAX_FLIGHTS} flights")
                    continue
                flights.append(
                    _Flight(
                        _unique(callsign, used),
                        aircraft,
                        mission_type(group["name"]),
                        group,
                        ships[:MAX_SHIPS],
                    )
                )
        return flights

    def _fill_flight(self, flight: _Flight) -> None:
        self._own_sections(flight, ("flightPlan", "homePlate", "commPlan"))
        edit = _Edits(self, flight.design_id, flight.version)
        # Before the route: DKS refuses times the fuel on board cannot fly.
        pilots = (f"{flight.callsign}'s pilots", [_crew_op(flight)])
        edit.together([pilots, *self._loadout(flight)])
        self._apply_route(edit, flight)
        fields, edits = self._fields(flight)
        edit.together(edits + self._radio_edits(flight, fields))

    def _own_sections(self, flight: _Flight, sections: tuple[str, ...]) -> None:
        for section in sections:
            if section not in flight.inherits:
                continue
            try:
                self._stop_inheriting(flight, section)
            except DksError as error:
                if _STALE not in str(error):
                    raise
                flight.version, flight.inherits = self._state(flight.design_id)
                if section in flight.inherits:
                    self._stop_inheriting(flight, section)

    def _stop_inheriting(self, flight: _Flight, section: str) -> None:
        self.client.call(
            "set_inheritance",
            flightId=flight.design_id,
            section=section,
            inherit=False,
            expectedVersion=flight.version,
        )
        # The answer still gives the version from before the change.
        flight.version += 1
        flight.inherits.remove(section)

    def _state(self, design_id: str) -> tuple[int, list[str]]:
        """A design's version, and the sections it takes from the package."""
        found = self.client.call(
            "get_design", designId=design_id, sections=["dateTime"]
        )
        package = found.get("package") or {}
        return int(found["version"]), list(package.get("inherits", []))

    def _apply_route(
        self,
        edit: _Edits,
        flight: _Flight,
        first: Optional[list[dict[str, Any]]] = None,
    ) -> bool:
        """The route, with its times if DKS takes them. ``first`` goes in with it."""
        route = _route(flight.group)
        if flight.ai:
            route = route[: _landing(route) + 1]
        start = {"op": "set_start_point", "position": self._latlng(route[0])}
        allowed = self._waypoint_types(flight.aircraft)
        for what, timed in (("timing", True), ("route", False)):
            waypoints = self.waypoints(route, allowed, timed)
            if flight.ai and timed:
                # One time only: it carries no tanks here, so its holds would run it dry.
                for waypoint in waypoints:
                    waypoint.pop("tot", None)
                    waypoint.pop("push", None)
                work = self._clock(target_time(route))
                waypoints[work_index(route) - 1]["tot"] = {"clock": work}
            ops: list[dict[str, Any]] = [
                *(first or []),
                start,
                {"op": "set_waypoints", "waypoints": waypoints},
            ]
            if edit.apply(f"{flight.callsign}'s {what}", ops):
                return True
        return False

    def waypoints(
        self, route: list[dict[str, Any]], allowed: set[str], timed: bool
    ) -> list[dict[str, Any]]:
        times = planned_times(route)
        landing = _landing(route)
        pushes = planned_pushes(route, times, landing) if timed else {}
        result: list[dict[str, Any]] = []
        altitude = 0
        flown = 0.0
        after_ingress = False
        target_timed = False
        for index, point in enumerate(route[1:], start=1):
            name = point.get("name") or f"WP {index}"
            flown += _distance(route[index - 1], point)
            waypoint: dict[str, Any] = {
                "position": self._latlng(point),
                "name": name,
            }
            kind: Optional[str] = None
            if index > landing:
                # No BE type on the bullseye: the edit tool refuses the whole route.
                waypoint["role"] = "none"
            else:
                feet = round(point["alt"] * _FEET)
                fixed = index in pushes
                if index == landing:
                    pass
                elif point["alt_type"] == "RADIO" and feet > 0:
                    waypoint["aglFt"] = min(feet, 20000)
                elif feet > 0:
                    altitude = feet
                    waypoint["altitudeFt"] = feet
                elif altitude:
                    # A target on the ground: the jet stays at its run-in height.
                    waypoint["altitudeFt"] = altitude
                if name.startswith("INGRESS"):
                    kind, after_ingress, fixed = "IP", True, True
                elif name.startswith("SPLIT"):
                    after_ingress = False
                elif name.startswith("HOLD"):
                    kind = "HOLD"
                elif name.startswith("RACETRACK"):
                    kind = "CAP"
                    fixed = fixed or "START" in name
                elif name.startswith("REFUEL"):
                    waypoint["refuel"] = True
                elif after_ingress and feet <= 0:
                    kind = "TGT"
                    fixed, target_timed = fixed or not target_timed, True
                # A flight that starts in the air can be timed at its hold from the start.
                if timed and fixed and times[index] - times[0] > flown / _TOP_SPEED:
                    waypoint["tot"] = {"clock": self._clock(times[index])}
                if index in pushes:
                    waypoint["push"] = self._clock(pushes[index])
            if timed and kind in allowed:
                waypoint["type"] = kind
            result.append(waypoint)
        return result

    def _fields(self, flight: _Flight) -> tuple[list[_Field], list[_Edit]]:
        """The home plate and the divert, for their frequencies, and their edits."""
        route = _route(flight.group)
        landing = next((i for i, p in enumerate(route) if i and p["type"] == "Land"), 0)
        if not landing:
            return [], []
        fields = []
        edits: list[_Edit] = []
        home = self._field_at(route[landing], route[landing - 1])
        if home is not None:
            fields.append(home)
            op = {"op": "set_airfield", "row": 1, "airfield": home.name, "bingo": True}
            if home.runway is not None:
                op["runway"] = home.runway
            edits.append((f"{flight.callsign}'s home plate", [op]))
        divert = next(
            (p for p in route if str(p.get("name")).startswith("DIVERT")), None
        )
        alternate = self._field_at(divert, None) if divert is not None else None
        if alternate is not None:
            fields.append(alternate)
            op = {"op": "set_airfield", "row": 2, "airfield": alternate.name}
            edits.append((f"{flight.callsign}'s divert field", [op]))
        return fields, edits

    def _field_at(
        self, point: dict[str, Any], before: Optional[dict[str, Any]]
    ) -> Optional[_Field]:
        answer = self.client.call(
            "list_airfields",
            theater=self.theater,
            near={**self._latlng(point), "radiusNm": 3},
            limit=1,
        )
        found = answer.get("airfields", {}).get("items", [])
        if not found:
            return None
        runway = None
        if before is not None:
            runway = runway_end(
                found[0].get("runways", []), self._heading(before, point)
            )
        return _Field(
            found[0]["name"],
            runway,
            [float(mhz) for mhz in found[0].get("atcFreqsMhz", [])],
        )

    def _loadout(self, flight: _Flight) -> list[_Edit]:
        if not flight.ships[0].get("payload", {}).get("pylons"):
            return []
        stores = self._stores(flight)
        if not stores:
            return []
        checked = self.client.call(
            "check_loadout", aircraft=flight.aircraft, stores=stores
        )
        answers = {found["station"]: found for found in checked.get("stations", [])}
        good = [s for s in stores if answers.get(s["station"], {}).get("ok")]
        for store in stores:
            if store not in good:
                self._skip(
                    f"{flight.callsign}: DKS does not have {store['store']} on "
                    f"station {store['station']}"
                )
        if not good:
            return []
        return [
            (f"{flight.callsign}'s loadout", [{"op": "set_loadout", "stations": good}])
        ]

    def _stores(self, flight: _Flight) -> list[dict[str, str]]:
        order = self._station_order(flight.aircraft)
        stores: dict[str, str] = {}
        rails: dict[str, list[str]] = {}
        for number, pylon in sorted(flight.ships[0]["payload"]["pylons"].items()):
            clsid = pylon["CLSID"]
            if clsid == "<CLEAN>":
                continue
            if flight.aircraft == "F4E" and number in _F4E_RAILS:
                rails.setdefault(_F4E_RAILS[number], []).append(clsid)
                continue
            station = dks_station(flight.aircraft, int(number), order)
            if station is None or station in stores:
                self._skip(f"{flight.callsign}: no DKS station for pylon {number}")
                continue
            stores[station] = clsid
        for station, missiles in rails.items():
            self._hang_sidewinders(flight, stores, station, missiles)
        return [{"station": s, "store": store} for s, store in stores.items()]

    def _hang_sidewinders(
        self,
        flight: _Flight,
        stores: dict[str, str],
        station: str,
        missiles: list[str],
    ) -> None:
        """DKS has one F-4E store for the inboard pylon and the two rails beside it."""
        base = stores.get(station)
        if base is not None:
            base = base.replace("_SWA}", "}") if "AGM-65" in base else base
            stores[station] = base
        found = re.search(r"AIM-?9(JULI|[A-Z]\d?)", missiles[0].replace("_", "-"))
        if found is not None:
            wanted = f"AIM-9{found[1]}×{len(missiles)}"
            offered = self._offered(station, wanted)
            if base is None and wanted in offered:
                stores[station] = offered[wanted]
                return
            carried = self._store_name(station, base) if base is not None else ""
            for name, clsid in offered.items():
                if name.endswith(f" + {wanted}") and store_key(
                    name.removesuffix(f" + {wanted}")
                ) == store_key(carried):
                    stores[station] = clsid
                    return
        self._skip(
            f"{flight.callsign}: the Sidewinders beside station {station} are not shown"
        )

    def _offered(self, station: str, query: str) -> dict[str, str]:
        answer = self.client.call(
            "list_stores", aircraft="F4E", pylon=station, query=query, limit=200
        )
        items = answer.get("stores", {}).get("items", [])
        return {item["name"]: item["clsid"] for item in items}

    def _store_name(self, station: str, clsid: str) -> str:
        answer = self.client.call(
            "check_loadout",
            aircraft="F4E",
            stores=[{"station": station, "store": clsid}],
        )
        return str(answer["stations"][0].get("name", ""))

    def _radio_edits(self, flight: _Flight, fields: list[_Field]) -> list[_Edit]:
        radios = flight.ships[0].get("Radio") or {}
        own = round(float(flight.group["frequency"]), 3)
        names = {mhz: "Strike" for mhz in self.strike}
        for found in reversed(fields):
            names |= {round(mhz, 3): f"{found.name} ATC" for mhz in found.frequencies}
        names |= self.support_names
        names[own] = flight.callsign
        rows = preset_rows(radios, self._columns(flight.aircraft), names)
        edits: list[_Edit] = []
        if rows:
            presets = {"op": "set_comm_presets", "rows": rows}
            edits.append((f"{flight.callsign}'s radio presets", [presets]))
        source = {"kind": "custom", "freqMhz": own}
        interflight = {"op": "set_interflight", "source": source}
        edits.append((f"{flight.callsign}'s flight frequency", [interflight]))
        return edits

    # Catalogs, read once each ------------------------------------------------

    def _columns(self, aircraft: str) -> list[dict[str, Any]]:
        if aircraft not in self._radios:
            answer = self.client.call("get_airframe_radios", aircraft=aircraft)
            self._radios[aircraft] = answer.get("columns", [])
        return self._radios[aircraft]

    def _station_order(self, aircraft: str) -> list[str]:
        if aircraft not in self._pylons:
            answer = self.client.call("list_stores", aircraft=aircraft)
            self._pylons[aircraft] = answer.get("pylonOrder", [])
        return self._pylons[aircraft]

    def _read_types(self, aircraft: str) -> None:
        try:
            self._waypoint_types(aircraft)
        except (SignInRequired, SignInCancelled):
            raise
        except DksError:
            # Its flights ask again, and one that cannot do without is reported.
            logging.warning("DKS did not list the waypoint types of %s", aircraft)

    def _waypoint_types(self, aircraft: str) -> set[str]:
        if aircraft not in self._types:
            answer = self.client.call("list_airframes", aircraft=aircraft)
            frames = answer.get("airframes", [{}])
            types = (frames[0] if frames else {}).get("waypoints", {}).get("types", [])
            self._types[aircraft] = {found["code"] for found in types}
        return self._types[aircraft]

    # Helpers -----------------------------------------------------------------

    def _blue_groups(self, category: str) -> list[dict[str, Any]]:
        return list(_groups(self.mission, "blue", category))

    def _skip(self, text: str) -> None:
        if text not in self.report.skipped:
            self.report.skipped.append(text)

    def _latlng(self, point: dict[str, Any]) -> dict[str, float]:
        found = Point(point["x"], point["y"], self.terrain).latlng()
        return {"lat": round(found.lat, 6), "lng": round(found.lng, 6)}

    def _heading(self, start: dict[str, Any], end: dict[str, Any]) -> float:
        """True heading, which the map grid's is not."""
        a, b = self._latlng(start), self._latlng(end)
        east = (b["lng"] - a["lng"]) * math.cos(math.radians((a["lat"] + b["lat"]) / 2))
        return math.degrees(math.atan2(east, b["lat"] - a["lat"])) % 360


#: What DKS says when a design's version has moved on.
_STALE = "changed since you read it"

_BOARD = "https://www.digitalkneeboardsimulator.com/?board="


#: What a change is called in the report, and its operations.
_Edit = tuple[str, list[dict[str, Any]]]


class _Edits:
    """A run of edits to one design, each on the version the last one made."""

    def __init__(self, upload: PackageUpload, design_id: str, version: int) -> None:
        self.upload = upload
        self.design_id = design_id
        self.version = version
        self.saves = 0
        #: The last edit got no clear answer, so it may have been saved.
        self.unsure = False

    def apply(self, what: str, ops: list[dict[str, Any]]) -> bool:
        """Make the edit. A refusal is noted under ``what`` and is not fatal."""
        refusal = self._try(ops)
        if refusal is None:
            return True
        self._refused(what, refusal)
        return False

    def _refused(self, what: str, refusal: str) -> None:
        logging.warning("DKS refused %s: %s", what, refusal)
        self.upload._skip(f"DKS did not take {what}")

    def together(self, edits: list[_Edit]) -> set[str]:
        """Make the edits in as few calls as fit. Returns the names of those taken.

        DKS takes all of a call or none, so a refused one is made again in its parts.
        """
        taken: set[str] = set()
        batch: list[_Edit] = []
        for edit in [*edits, None]:
            size = sum(len(ops) for _, ops in batch)
            if batch and (edit is None or size + len(edit[1]) > _OPS_PER_EDIT):
                refusal = self._try([op for _, ops in batch for op in ops])
                if refusal is None:
                    taken |= {what for what, _ in batch}
                elif len(batch) == 1 or self.unsure:
                    # Made again, an edit that did go in would add everything twice.
                    for what, _ in batch:
                        self._refused(what, refusal)
                else:
                    taken |= {what for what, ops in batch if self.apply(what, ops)}
                batch = []
            if edit is not None:
                batch.append(edit)
        return taken

    def _try(self, ops: list[dict[str, Any]]) -> Optional[str]:
        """Make the edit. Returns why DKS refused it, or None."""
        self.unsure = False
        try:
            try:
                answer = self._send(ops)
            except DksError as error:
                # Nothing was saved, so the same edit is safe on the new version.
                if _STALE not in str(error):
                    raise
                self.version = self.upload._state(self.design_id)[0]
                answer = self._send(ops)
        except (SignInRequired, SignInCancelled):
            raise
        except DksError as error:
            self.unsure = isinstance(error, NoAnswer)
            return str(error)
        if answer.get("ok") is False or answer.get("saved") is False:
            return str(answer)
        self.version = int(answer.get("version", self.version + 1))
        self.saves += 1
        return None

    def _send(self, ops: list[dict[str, Any]]) -> dict[str, Any]:
        return self.upload.client.call(
            "edit_design",
            designId=self.design_id,
            expectedVersion=self.version,
            reason="Uploaded from RetLab",
            ops=ops,
        )


# Reading the mission ---------------------------------------------------------


def _groups(
    mission: dict[str, Any], side: str, category: str
) -> Iterator[dict[str, Any]]:
    countries = (mission["coalition"].get(side) or {}).get("country") or {}
    for country in countries.values():
        yield from ((country.get(category) or {}).get("group") or {}).values()


def _units(group: dict[str, Any]) -> list[dict[str, Any]]:
    return [group["units"][index] for index in sorted(group["units"])]


def _route(group: dict[str, Any]) -> list[dict[str, Any]]:
    points = group["route"]["points"]
    return [points[index] for index in sorted(points)]


def _landing(route: list[dict[str, Any]]) -> int:
    """Where the flown route ends. The divert and the bullseye come after it."""
    return next(
        (i for i, p in enumerate(route) if i and p["type"] == "Land"), len(route) - 1
    )


def _track(group: dict[str, Any]) -> list[dict[str, Any]]:
    route = _route(group)
    return route[: _landing(route) + 1]


def _unique(callsign: str, used: set[str]) -> str:
    name, number = callsign, 2
    while name in used:
        name, number = f"{callsign} ({number})", number + 1
    used.add(name)
    return name


def _has_player(group: dict[str, Any]) -> bool:
    return any(unit.get("skill") in _AI_SKILLS for unit in _units(group))


def _tasks(point: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """A waypoint's tasks, with a timed one unwrapped."""
    tasks = point.get("task", {}).get("params", {}).get("tasks") or {}
    for task in tasks.values():
        yield task["params"]["task"] if task["id"] == "ControlledTask" else task


def _action(task: dict[str, Any]) -> dict[str, Any]:
    if task["id"] != "WrappedAction":
        return {}
    action = task["params"].get("action")
    return action if isinstance(action, dict) else {}


def _tacan(route: list[dict[str, Any]]) -> Optional[str]:
    for point in route:
        for task in _tasks(point):
            action = _action(task)
            if action.get("id") == "ActivateBeacon":
                params = action["params"]
                if params.get("channel") and params.get("modeChannel"):
                    return f"{params['channel']}{params['modeChannel']}"
    return None


def _distance(start: dict[str, Any], end: dict[str, Any]) -> float:
    return math.hypot(end["x"] - start["x"], end["y"] - start["y"])


# Pure rules ------------------------------------------------------------------


def _apart(track: list[dict[str, Any]], other: list[dict[str, Any]]) -> float:
    """How far ``track`` runs from ``other`` on average, its two fields left out."""
    line = LineString([(p["x"], p["y"]) for p in other])
    inner = track[1:-1]
    return sum(line.distance(ShapelyPoint(p["x"], p["y"])) for p in inner) / len(inner)


def front_lines(mission: dict[str, Any]) -> list[list[tuple[float, float]]]:
    """The fronts DrawingsGenerator drew for blue, by the name FrontLine gives them."""
    layers = (mission.get("drawings") or {}).get("layers") or {}
    return [
        [
            (line["mapX"] + point["x"], line["mapY"] + point["y"])
            for point in line["points"].values()
        ]
        for layer in layers.values()
        if layer.get("name") == "Blue"
        for line in (layer.get("objects") or {}).values()
        if line.get("primitiveType") == "Line"
        and str(line.get("name", "")).startswith("Front line ")
    ]


def simple_line(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The same line in at most ``_FRONT_POINTS`` points."""
    line = LineString(points)
    meters = 500.0
    while len(line.coords) > _FRONT_POINTS:
        line = LineString(points).simplify(meters)
        meters *= 1.5
    return [(x, y) for x, y in line.coords]


def stand_in(dcs_type: str) -> str:
    """The DKS aircraft nearest one it does not have."""
    if dcs_type in _STAND_INS:
        return _STAND_INS[dcs_type]
    if dcs_type in helicopter_map:
        return "UH60L"
    plane = plane_map.get(dcs_type)
    if plane is None:
        return "F16C"
    # pydcs: km/h and meters.
    slow, big = plane.max_speed < 800, plane.width > 22
    if slow:
        return "C130J" if big else "A10C"
    return "F15E" if big else "F16C"


def _ground_symbol(name: str) -> Optional[str]:
    return next((symbol for word, symbol in _GROUND_SYMBOLS if word in name), None)


def target_time(route: list[dict[str, Any]]) -> float:
    return planned_times(route)[work_index(route)]


def work_index(route: list[dict[str, Any]]) -> int:
    """Where the flight starts its work: its first target, its patrol or its escort."""
    for index, point in enumerate(route):
        name = str(point.get("name", ""))
        if name.startswith(("RACETRACK START", "ESCORT HOLD")):
            return index
        if name.startswith("INGRESS"):
            after = index + 1
            # An AI flight can attack from the ingress, with no target point after it.
            split = after == len(route) or str(route[after].get("name", "")).startswith(
                "SPLIT"
            )
            return index if split else after
    return max(_landing(route) // 2, 1)


def target_name(group_name: str) -> str:
    """ "BEAR" in "BEAR DEAD|22|F-16C_50|"."""
    title = group_name.split("|")[0]
    task = _task(group_name)
    return title.removesuffix(task.value).strip() if task is not None else title


def planned_times(route: list[dict[str, Any]]) -> list[float]:
    """Each point's arrival time. A point timed before the one ahead of it moves back."""
    times = [float(point["ETA"]) for point in route]
    for index in range(2, len(route)):
        if times[index] <= times[index - 1]:
            speed = route[index]["speed"]
            needed = _distance(route[index - 1], route[index]) / speed if speed else 0
            times[index] = times[index - 1] + max(needed, 1)
    return times


def planned_pushes(
    route: list[dict[str, Any]], times: list[float], landing: int
) -> dict[int, float]:
    """When the flight leaves each point it waits at."""
    pushes = {}
    for index in range(1, landing):
        here, there = route[index], route[index + 1]
        if not there["speed"]:
            continue
        leave = times[index + 1] - _distance(here, there) / there["speed"]
        if leave - times[index] < _WAIT_SECONDS:
            continue
        # The AI's own hold ends at a set time: a player should leave with them.
        told = _orbit_ends(here)
        if told is not None and times[index] < told < leave:
            leave = told
        pushes[index] = leave
    return pushes


def _orbit_ends(point: dict[str, Any]) -> Optional[float]:
    tasks = point.get("task", {}).get("params", {}).get("tasks") or {}
    for task in tasks.values():
        if task["id"] == "ControlledTask":
            time = task["params"].get("stopCondition", {}).get("time")
            if time is not None and task["params"]["task"]["id"] == "Orbit":
                return float(time)
    return None


def threat_type(dcs_type: str) -> str:
    for pattern, threat in _THREATS:
        if re.match(pattern, dcs_type):
            return threat
    return "Generic"


def mission_type(group_name: str) -> str:
    """The task at the end of "HAGFISH SEAD Escort|10|FA-18C_hornet|"."""
    task = _task(group_name)
    return _MISSION_TYPES.get(task, task.value) if task is not None else ""


def _task(group_name: str) -> Optional[FlightType]:
    title = group_name.split("|")[0]
    for task in sorted(FlightType, key=lambda t: len(t.value), reverse=True):
        if title.endswith(task.value):
            return task
    return None


def runway_end(runways: list[dict[str, Any]], heading: float) -> Optional[str]:
    """The end of the runway a flight lands on when it arrives on ``heading``."""
    best: Optional[tuple[float, str]] = None
    for runway in runways:
        true = float(runway["headingTrueDeg"])
        for offset, end in zip((0, 180), str(runway["name"]).split("-")):
            apart = abs((true + offset - heading + 180) % 360 - 180)
            if best is None or apart < best[0]:
                best = (apart, end)
    return best[1] if best is not None and best[0] < 30 else None


def dks_station(aircraft: str, number: int, order: list[str]) -> Optional[str]:
    named = _STATIONS.get(aircraft, {})
    if number in named:
        return named[number]
    if str(number) in order:
        return str(number)
    if aircraft in ("F4E", "F16C") or not 1 <= number <= len(order):
        return None
    return order[number - 1]


def store_key(name: str) -> str:
    """One spelling for "(Special Weapons Adapter) 2x Mk-82 Snakeye" and the like."""
    name = re.sub(r"\([^)]*\)", "", name).strip()
    count = ""
    if found := re.match(r"(\d+)x ", name):
        count, name = found[1], name[found.end() :]
    elif found := re.search(r"×(\d+)$", name):
        count, name = found[1], name[: found.start()]
    name = name.replace("AGM-45A", "AGM-45").replace(" ARM", "").replace("Rockeye", "")
    return re.sub(r"[^a-z0-9]", "", name.lower()) + (f"x{count}" if count else "")


def preset_rows(
    radios: dict[int, dict[str, Any]],
    columns: list[dict[str, Any]],
    names: dict[float, str],
) -> list[dict[str, Any]]:
    """The radio presets, without the filler RetLab puts on every unused channel."""
    rows: dict[int, list[dict[str, Any]]] = {}
    for column in columns:
        radio = radios.get(column.get("dcsRadio") or 0)
        if radio is None:
            continue
        channels = radio.get("channels") or {}
        for channel, value in sorted(channels.items()):
            mhz = round(float(value), 3)
            filler = channel > 1 and mhz == round(float(channels.get(1, 0)), 3)
            if filler or not 1 <= channel <= 30 or not _tunes(column, mhz):
                continue
            cell = {"column": column["column"], "freqMhz": mhz}
            if mhz in names:
                cell["name"] = names[mhz][:60]
            rows.setdefault(channel, []).append(cell)
    return [{"row": row, "cells": cells} for row, cells in sorted(rows.items())]


def _tunes(column: dict[str, Any], mhz: float) -> bool:
    return any(
        span["minMhz"] <= mhz <= span["maxMhz"]
        for band in column.get("bands", [])
        for span in band.get("ranges", [])
    )


def _ship_callsign(unit: dict[str, Any]) -> str:
    return spoken_callsign(unit.get("callsign")) or str(unit.get("callsign"))


def _flight_callsign(unit: dict[str, Any]) -> str:
    """ "Devil 2-1" flies in "Devil 2"; eastern jets only have a number, "101"."""
    spoken = spoken_callsign(unit.get("callsign"))
    if spoken is not None:
        return spoken.rsplit("-", 1)[0][:40]
    return f"Flight {unit.get('callsign')}"[:40]


def _crew_op(flight: _Flight) -> dict[str, Any]:
    return {
        "op": "set_crew",
        "rows": [_crew_row(flight.aircraft, unit) for unit in flight.ships],
    }


def _crew_row(aircraft: str, unit: dict[str, Any]) -> dict[str, Any]:
    row = {
        "callsign": _ship_callsign(unit),
        "aircraftNumber": str(unit.get("onboard_num", "")) or None,
    }
    props = unit.get("AddPropAircraft") or {}
    if aircraft != "A10C" and props.get("STN_L16"):
        row["stn"] = str(props["STN_L16"])
    code = _laser_code(props)
    if code is not None:
        row["laserCode"] = code
    return row


def _laser_code(props: dict[str, Any]) -> Optional[str]:
    if "LaserCode100" in props:
        digits = [1] + [props.get(f"LaserCode{p}", 8) for p in (100, 10, 1)]
    elif "LaserCodeDigit1" in props:
        digits = [props.get(f"LaserCodeDigit{n}", 8) for n in (1, 2, 3, 4)]
    else:
        return None
    code = "".join(str(int(digit)) for digit in digits)
    return code if re.fullmatch(r"1[1-7][1-8][1-8]", code) else None
