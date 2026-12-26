"""The navaid reference pages (§140): what is listed, merged, dropped and named."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

import pytest
from dcs.mapping import Point
from dcs.terrain.caucasus import Caucasus

from game.dcs.beacons import Beacon, Beacons, BeaconType
from game.missiongenerator.kneeboard import (
    KneeboardGenerator,
    KneeboardPageWriter,
    generator,
)
from game.missiongenerator.kneeboard.navaids import (
    AdfPage,
    AdfRow,
    build_navaid_pages,
    navaid_pages_wanted,
)
from game.settings import NavaidKneeboard, Settings
from game.theater.bullseye import Bullseye

TERRAIN = Caucasus()
KOBULETI = next(a for a in TERRAIN.airports.values() if a.name == "Kobuleti")
NM = 1852


def _beacon(
    kind: BeaconType,
    ident: str,
    hertz: Optional[int] = None,
    channel: Optional[int] = None,
    name: str = "",
    north_nm: float = 0,
) -> Beacon:
    return Beacon(
        name,
        ident,
        kind,
        hertz,
        channel,
        x=KOBULETI.position.x + north_nm * NM,
        y=KOBULETI.position.y,
    )


def _pages(
    monkeypatch: pytest.MonkeyPatch,
    beacons: Optional[dict[str, Beacon]] = None,
    policy: NavaidKneeboard = NavaidKneeboard.ALWAYS,
    year: int = 2005,
) -> list[Any]:
    if beacons is not None:
        monkeypatch.setitem(Beacons._by_terrain, TERRAIN.name, beacons)
    game: Any = SimpleNamespace(
        settings=SimpleNamespace(
            navaid_kneeboard=policy, generate_portable_tacans=False
        ),
        conditions=SimpleNamespace(start_time=datetime(year, 6, 1)),
        theater=SimpleNamespace(
            terrain=TERRAIN,
            controlpoints=[SimpleNamespace(position=KOBULETI.position)],
        ),
    )
    bullseye = Bullseye(
        Point(KOBULETI.position.x - 10 * NM, KOBULETI.position.y, TERRAIN)
    )
    return build_navaid_pages(game, bullseye, dark=False)


def test_auto_is_the_default_and_stops_at_1995() -> None:
    assert Settings().navaid_kneeboard is NavaidKneeboard.AUTO
    assert navaid_pages_wanted(NavaidKneeboard.AUTO, 1994)
    assert not navaid_pages_wanted(NavaidKneeboard.AUTO, 1995)
    assert navaid_pages_wanted(NavaidKneeboard.ALWAYS, 2020)
    assert not navaid_pages_wanted(NavaidKneeboard.NEVER, 1975)


def test_never_adds_no_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _pages(monkeypatch, policy=NavaidKneeboard.NEVER, year=1975) == []


def test_map_without_beacons_adds_no_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _pages(monkeypatch, {}) == []


def test_vor_and_tacan_with_one_ident_are_one_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (page,) = _pages(
        monkeypatch,
        {
            "world_1": _beacon(BeaconType.BEACON_TYPE_VOR, "HAH", 113_000_000),
            # Exported outside the VOR band, as Hahn's is: never print it as a VOR.
            "world_2": _beacon(BeaconType.BEACON_TYPE_TACAN, "HAH", 482_000_000, 24),
        },
    )
    (row,) = page.rows
    assert row[:5] == ["near Kobuleti", "HAH", "24X", "113.00", "VORTAC"]
    bearing, distance = row[5].split("/")
    assert distance == "10"


def test_far_stations_ils_dme_and_bad_frequencies_are_left_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pages = _pages(
        monkeypatch,
        {
            "world_1": _beacon(
                BeaconType.BEACON_TYPE_HOMER, "OK", 300_000, name="IN", north_nm=99
            ),
            "world_2": _beacon(
                BeaconType.BEACON_TYPE_HOMER, "FAR", 300_000, name="OUT", north_nm=101
            ),
            "world_3": _beacon(
                BeaconType.BEACON_TYPE_HOMER, "BAD", 751_000_000, name="BAD"
            ),
            "world_4": _beacon(BeaconType.BEACON_TYPE_DME, "KLK", 110_900_000),
            "world_5": _beacon(
                BeaconType.BEACON_TYPE_ILS_LOCALIZER, "ILS", 110_900_000
            ),
        },
    )
    (page,) = pages
    assert [(row.name, row.beacons) for row in page.rows] == [("In", ["300 OK"])]


def test_airfield_beacons_share_a_row_and_rsbn_is_left_off(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    field = f"airfield{KOBULETI.id}"
    far, near = (
        BeaconType.BEACON_TYPE_ILS_FAR_HOMER,
        BeaconType.BEACON_TYPE_ILS_NEAR_HOMER,
    )
    (page,) = _pages(
        monkeypatch,
        {
            f"{field}_0": _beacon(far, "LG", 313_000),
            f"{field}_1": _beacon(far, "BM", 313_000),
            f"{field}_2": _beacon(near, "L", 645_000),
            f"{field}_3": _beacon(BeaconType.BEACON_TYPE_RSBN, "AR", None, 24),
        },
    )
    assert [(r.name, r.beacons) for r in page.rows] == [
        ("Kobuleti", ["313 BM/LG", "645 L"])
    ]


def test_a_long_adf_list_stays_on_one_page_with_every_beacon(tmp_path: Path) -> None:
    rows = [
        AdfRow(f"Strasbourg {i}", [f"{300 + i} AB/CD", "740 B/L"], "210/136")
        for i in range(85)
    ]
    page = AdfPage(rows, dark_kneeboard=False)
    assert page.paginate() == [page]
    writer = KneeboardPageWriter()
    columns, font = page._layout(writer)
    assert len(columns) == 2 and font.size >= 12
    column_px = (writer.image_size[0] - 2 * writer.page_margin - 32) / 2
    assert all(font.getlength(line) <= column_px for c in columns for line in c)
    page.write(tmp_path / "adf.png")
    text = (tmp_path / "adf.txt").read_text("utf8")
    assert all(f"{300 + i} AB/CD" in text for i in range(85))


def test_real_caucasus_pages_render(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pages = _pages(monkeypatch)
    assert len(pages) == 2 and isinstance(pages[1], AdfPage)
    kobuleti = next(row for row in pages[0].rows if row[0] == "Kobuleti")
    assert kobuleti[1:3] == ["KBL", "67X"]
    for index, page in enumerate(pages):
        out = tmp_path / f"{index}.png"
        page.write(out)
        assert out.stat().st_size > 0


def test_pages_go_once_at_the_back_of_each_airframe_deck(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    written: list[str] = []

    class _Page:
        image_suffix = ".png"

        def __init__(self, name: str) -> None:
            self.name = name

        def paginate(self) -> list[Any]:
            return [self]

        def write(self, path: Path) -> None:
            written.append(self.name)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(generator, "kneeboards_dir", lambda: tmp_path / "none")
    (tmp_path / "none").mkdir()
    monkeypatch.setattr(
        generator,
        "build_navaid_pages",
        lambda *_: [_Page("navaid 1"), _Page("navaid 2")],
    )
    aircraft = SimpleNamespace(dcs_unit_type=SimpleNamespace(id="F-4E"))
    flights = [SimpleNamespace(callsign=c, package=c, friendly=True) for c in "AB"]
    gen: Any = KneeboardGenerator.__new__(KneeboardGenerator)
    gen.flights = flights
    gen.dark_kneeboard = False
    gen.mission = SimpleNamespace(add_aircraft_kneeboard=lambda *_: None)
    gen.game = SimpleNamespace(coalition_for=lambda _: SimpleNamespace(bullseye=None))
    monkeypatch.setattr(
        gen,
        "client_flights_by_airframe",
        lambda: SimpleNamespace(items=lambda: [(aircraft, flights)]),
    )
    monkeypatch.setattr(
        gen, "generate_flight_kneeboard", lambda f, _: [_Page(f.callsign)]
    )
    monkeypatch.setattr(gen, "_build_index_page", lambda *_: _Page("index"))

    gen.generate()

    assert written == ["index", "A", "B", "navaid 1", "navaid 2"]
