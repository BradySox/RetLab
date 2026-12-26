"""The navaid reference pages (§140): TACAN/VOR stations and ADF beacons.

One set per airframe deck, not per flight. Data is the terrain's beacons.lua export
(game/dcs/beacons.py). ILS and moving beacons have their own places
on the deck; RSBN is left out (DM call).
"""

from __future__ import annotations

import textwrap
from collections import defaultdict
from dataclasses import dataclass
from itertools import zip_longest
from pathlib import Path
from typing import Iterable, List, Optional, TYPE_CHECKING

from PIL import ImageFont
from dcs.mapping import Point
from dcs.terrain.terrain import Airport

from game.dcs.beacons import Beacon, BeaconType, Beacons
from game.settings import NavaidKneeboard
from game.theater.controlpoint import Airfield, OffMapSpawn
from game.utils import nautical_miles

from ..kneeboard_page import KneeboardPage
from .threatintel import _bullseye_brg_range
from .writer import KneeboardPageWriter, TableKneeboardPage

if TYPE_CHECKING:
    from game import Game
    from game.theater import ConflictTheater
    from game.theater.bullseye import Bullseye

#: A station farther than this from every campaign base is left off (DM call).
CAMPAIGN_REACH = nautical_miles(100)
#: Auto adds the pages before this year; GPS is common in later cockpits.
AUTO_BEFORE_YEAR = 1995
#: A VOR and a TACAN with one ident this close together are one station.
_SAME_SITE = nautical_miles(5)
_FONT_SIZE = 20

_VOR_TYPES = frozenset(
    {
        BeaconType.BEACON_TYPE_VOR,
        BeaconType.BEACON_TYPE_VOR_DME,
        BeaconType.BEACON_TYPE_VORTAC,
    }
)
_STATION_TYPES = _VOR_TYPES | {
    BeaconType.BEACON_TYPE_TACAN,
    BeaconType.BEACON_TYPE_DME,
}
_ADF_TYPES = frozenset(
    {
        BeaconType.BEACON_TYPE_HOMER,
        BeaconType.BEACON_TYPE_AIRPORT_HOMER,
        BeaconType.BEACON_TYPE_AIRPORT_HOMER_WITH_MARKER,
        BeaconType.BEACON_TYPE_ILS_FAR_HOMER,
        BeaconType.BEACON_TYPE_ILS_NEAR_HOMER,
        BeaconType.BEACON_TYPE_NAUTICAL_HOMER,
    }
)


@dataclass
class _Station:
    name: str
    ident: str
    position: Point
    channel: str = ""
    vor: str = ""
    kind: str = ""


def navaid_pages_wanted(policy: NavaidKneeboard, year: int) -> bool:
    if policy is NavaidKneeboard.AUTO:
        return year < AUTO_BEFORE_YEAR
    return policy is NavaidKneeboard.ALWAYS


def build_navaid_pages(
    game: Game, bullseye: Bullseye, dark: bool
) -> List[KneeboardPage]:
    """The pages for this campaign, already split to fit; empty without beacons."""
    if not navaid_pages_wanted(
        game.settings.navaid_kneeboard, game.conditions.start_time.year
    ):
        return []
    theater = game.theater
    bases = [
        cp.position for cp in theater.controlpoints if not isinstance(cp, OffMapSpawn)
    ]
    airports = {a.id: a for a in theater.terrain.airports.values()}
    nearby: list[tuple[str, Beacon, Point]] = []
    for beacon_id, beacon in Beacons.items_for_theater(theater):
        if beacon.x is None or beacon.y is None:
            continue
        position = Point(beacon.x, beacon.y, theater.terrain)
        airport = _airport_of(beacon_id, airports)
        # Measured from the field, so its outer and inner beacons stay together.
        site = airport.position if airport is not None else position
        if any(site.distance_to_point(base) <= CAMPAIGN_REACH.meters for base in bases):
            name = (
                airport.name if airport else _en_route_name(beacon, position, theater)
            )
            nearby.append((name, beacon, position))

    stations = _tacan_and_vor(nearby)
    if game.settings.generate_portable_tacans:
        stations += _portable_tacans(theater, stations)

    pages: List[KneeboardPage] = []
    if stations:
        rows = [
            [s.name, s.ident, s.channel, s.vor, s.kind]
            + [_bullseye_brg_range(bullseye, s.position)]
            for s in sorted(stations, key=lambda s: (s.name.lower(), s.ident))
        ]
        pages += TableKneeboardPage(
            "Navaids",
            "TACAN and VOR",
            ["Station", "ID", "TCN", "VOR", "Type", "From BE"],
            rows,
            _FONT_SIZE,
            dark,
        ).paginate()
    if adf_rows := _adf_rows(nearby, bullseye):
        pages.append(AdfPage(adf_rows, dark))
    return pages


def _airport_of(beacon_id: str, airports: dict[int, Airport]) -> Optional[Airport]:
    """The airfield a beacon belongs to, from its "airfield12_3" id."""
    if not beacon_id.startswith("airfield"):
        return None
    return airports.get(int(beacon_id.removeprefix("airfield").split("_")[0]))


def _en_route_name(beacon: Beacon, position: Point, theater: ConflictTheater) -> str:
    """The station's name, or "near <airfield>": many have none in the export."""
    if name := beacon.name.replace("_", " ").strip():
        return name.title() if name.isupper() else name
    # Germany has over 100 numbered helipads; only a field with a runway is a landmark.
    fields = [a for a in theater.terrain.airports.values() if a.runways]
    if not fields:
        return "-"
    nearest = min(fields, key=lambda a: a.position.distance_to_point(position))
    return f"near {nearest.name}"


def _vor_mhz(beacon: Beacon) -> Optional[float]:
    """The VOR frequency; None outside the band (Hahn's TACAN is exported at 482 MHz)."""
    if beacon.hertz is None or not 108e6 <= beacon.hertz < 118e6:
        return None
    return beacon.hertz / 1e6


def _is_ils_dme(beacon: Beacon) -> bool:
    """A DME paired with a localizer: below 112 MHz on an odd tenth."""
    if beacon.beacon_type is not BeaconType.BEACON_TYPE_DME or beacon.hertz is None:
        return False
    return 108e6 <= beacon.hertz < 112e6 and beacon.hertz // 100_000 % 2 == 1


def _tacan_and_vor(nearby: Iterable[tuple[str, Beacon, Point]]) -> list[_Station]:
    stations: list[_Station] = []
    for name, beacon, position in nearby:
        if beacon.beacon_type not in _STATION_TYPES or _is_ils_dme(beacon):
            continue
        channel = ""
        if beacon.occupies_tacan_channel and beacon.tacan_channel is not None:
            channel = str(beacon.tacan_channel)
        mhz = _vor_mhz(beacon) if beacon.beacon_type in _VOR_TYPES else None
        station = _Station(
            name,
            beacon.callsign,
            position,
            channel,
            f"{mhz:.2f}" if mhz is not None else "",
            beacon.beacon_type.name.removeprefix("BEACON_TYPE_").replace("_", "/"),
        )
        if not (station.channel or station.vor):
            continue
        for other in stations:
            if _same_station(other, station):
                other.channel = other.channel or station.channel
                other.vor = other.vor or station.vor
                if other.kind != station.kind:
                    other.kind = "VORTAC" if other.vor else other.kind
                break
        else:
            stations.append(station)
    return stations


def _same_station(a: _Station, b: _Station) -> bool:
    return (
        a.ident == b.ident
        and a.position.distance_to_point(b.position) <= _SAME_SITE.meters
        and (not a.channel or not b.channel or a.channel == b.channel)
        and (not a.vor or not b.vor or a.vor == b.vor)
    )


def _portable_tacans(theater: ConflictTheater, known: list[_Station]) -> list[_Station]:
    """The portable beacons the generator placed at blue fields.

    A field with its own beacon stores that one on ``tacan`` too, so skip any listed.
    """
    listed = {s.ident for s in known if s.channel}
    return [
        _Station(
            cp.name,
            cp.tcn_name or "",
            cp.position,
            str(cp.tacan),
            kind="Portable",
        )
        for cp in theater.controlpoints
        if isinstance(cp, Airfield)
        and cp.captured.is_blue
        and cp.tacan is not None
        and cp.tcn_name not in listed
    ]


def _adf_rows(
    nearby: Iterable[tuple[str, Beacon, Point]], bullseye: Bullseye
) -> List[AdfRow]:
    """One row per station: its "313 BM/LG" entries and its position."""
    adf: dict[str, dict[float, set[str]]] = defaultdict(lambda: defaultdict(set))
    positions: dict[str, Point] = {}
    for name, beacon, position in nearby:
        if beacon.beacon_type not in _ADF_TYPES:
            continue
        # A few exports carry an impossible frequency (751 MHz); do not guess.
        if beacon.hertz is None or not 150e3 <= beacon.hertz <= 1.8e6:
            continue
        adf[name][beacon.hertz / 1e3].add(beacon.callsign)
        positions.setdefault(name, position)
    return [
        AdfRow(
            name,
            [
                f"{khz:g} {'/'.join(sorted(idents))}"
                for khz, idents in sorted(adf[name].items())
            ],
            _bullseye_brg_range(bullseye, positions[name]),
        )
        for name in sorted(adf, key=str.lower)
    ]


@dataclass(frozen=True)
class AdfRow:
    name: str
    beacons: List[str]
    from_bullseye: str


class AdfPage(KneeboardPage):
    """Every ADF beacon on one page (DM call): one column, or two when it is long.

    The font is the largest that fits, so a short list stays easy to read.
    """

    _COLUMN_GAP = 32
    _NAME_WIDTH = 18
    _POSITION_WIDTH = 7

    def __init__(self, rows: List[AdfRow], dark_kneeboard: bool) -> None:
        self.rows = rows
        self.dark_kneeboard = dark_kneeboard

    def write(self, path: Path) -> None:
        writer = KneeboardPageWriter(dark_theme=self.dark_kneeboard)
        writer.title("Navaids")
        writer.heading("ADF beacons (kHz and ID)")
        writer.rule()
        columns, font = self._layout(writer)
        left, top = writer.position
        width = (writer.image_size[0] - 2 * writer.page_margin + self._COLUMN_GAP) // 2
        for index, lines in enumerate(columns):
            writer.x, writer.y = left + index * width, top
            writer.text("\n".join(lines), font=font)
        writer.write(path)

    def _layout(
        self, writer: KneeboardPageWriter
    ) -> tuple[List[List[str]], ImageFont.FreeTypeFont]:
        full = writer.image_size[0] - 2 * writer.page_margin
        height = writer.image_size[1] - writer.page_margin - writer.y
        columns: List[List[str]] = []
        for size in range(_FONT_SIZE, 9, -1):
            font = ImageFont.truetype(
                "courbd.ttf", size, layout_engine=ImageFont.Layout.BASIC
            )
            capacity = height // writer._line_height(font)
            for count in (1, 2):
                width = (full - self._COLUMN_GAP * (count - 1)) // count
                chars = int(width // font.getlength("0"))
                columns = self._columns(chars, count)
                if max(len(line) for c in columns for line in c) > chars:
                    continue
                if max(len(c) for c in columns) <= capacity:
                    return columns, font
        return columns, font

    def _columns(self, chars: int, count: int) -> List[List[str]]:
        """The lines of each column, split between stations."""
        name_width = min(self._NAME_WIDTH, max(len(r.name) for r in self.rows))
        name_width = max(name_width, len("Station"))
        beacon_width = chars - name_width - self._POSITION_WIDTH - 4
        blocks = [self._block(r, name_width, beacon_width) for r in self.rows]
        # Only as wide as the entries need, so one column does not sprawl.
        widest = max(len(b) for block in blocks for _, b, _ in block)
        beacon_width = max(widest, len("kHz ID"))

        def line(name: str, beacons: str, position: str) -> str:
            return f"{name:<{name_width}}  {beacons:<{beacon_width}}  {position}"

        header = [
            line("Station", "kHz ID", "From BE"),
            line("-" * name_width, "-" * beacon_width, "-" * self._POSITION_WIDTH),
        ]
        total = sum(len(block) for block in blocks)
        columns = [list(header)]
        for block in blocks:
            if len(columns) < count and len(columns[-1]) - 2 >= total / count:
                columns.append(list(header))
            columns[-1] += [line(*cells) for cells in block]
        return columns

    @staticmethod
    def _block(
        row: AdfRow, name_width: int, beacon_width: int
    ) -> List[tuple[str, str, str]]:
        """A station's lines. Long names and beacon lists run onto a second line."""
        names = textwrap.wrap(row.name, name_width)
        beacons = [""]
        for entry in row.beacons:
            joined = f"{beacons[-1]}  {entry}" if beacons[-1] else entry
            if beacons[-1] and len(joined) > beacon_width:
                beacons.append(entry)
            else:
                beacons[-1] = joined
        return [
            (name, beacon, row.from_bullseye if index == 0 else "")
            for index, (name, beacon) in enumerate(
                zip_longest(names, beacons, fillvalue="")
            )
        ]
