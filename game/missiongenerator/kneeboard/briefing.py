"""The briefing page: departure, route, arrival and the loadout line."""

import datetime
import re
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING

from PIL import ImageFont
from suntime import Sun, SunTimeException  # type: ignore

from game.coordinates import (
    format_dms_suffix,
)
from game.data.weapons import Weapon, WeaponType
from game.radio.radios import RadioFrequency
from game.runways import RunwayData, ils_label, runway_label
from game.theater.bullseye import Bullseye
from game.utils import inches_hg, meters, mps, pounds
from game.weather.weather import Weather
from ..aircraft.flightdata import FlightData
from ..kneeboard_page import KneeboardPage
from ..kneeboard_recon import airport_imagery as _airport_imagery
from ..kneeboard_recon.atis import (
    THUNDERSTORM_PRESSURE_DROP_INHG,
    altimeter_setting_inhg,
    compute_qfe_inhg,
    has_thunderstorm_cells,
    wind_from_deg,
)

if TYPE_CHECKING:
    from game.theater.conflicttheater import ConflictTheater
from .flightplan import FlightPlanBuilder
from .writer import (
    KneeboardPageWriter,
    LOCAL_CELL_TOKEN,
    format_kneeboard_time,
    format_kneeboard_time_inline,
)

FLIGHT_PLAN_HEADERS = [
    "#",
    "Action",
    "Alt",
    "Dist",
    "Brg",
    "GS",
    "M",
    "Time",
    "Dep",
    "Fuel",
]
FLIGHT_PLAN_FONT_SIZE = 15


def _airfield_elevation_m(
    theater: Optional["ConflictTheater"], airfield_name: str
) -> Optional[float]:
    """DCS-mesh field elevation (m) of a named airfield, or None.

    Looks up the airport via the theater's controlpoints (matched by airfield
    name) and reads ``elevation_m`` from ``resources/airport_imagery/<terrain>.json``.
    None when no theater, no matching control point, or no elevation shipped.
    Walks the same lookup chain as the recon ATIS pipeline.
    """
    if theater is None or not airfield_name:
        return None
    for cp in theater.controlpoints:
        dcs_ap = getattr(cp, "dcs_airport", None)
        if dcs_ap is None:
            continue
        if cp.full_name == airfield_name or dcs_ap.name == airfield_name:
            return _airport_imagery.field_elevation_for_airport(theater.terrain, dcs_ap)
    return None


#: Clear space kept between the title and the TOT callout beside it, in pixels.
TIMING_CALLOUT_GAP = 24


class BriefingPage(KneeboardPage):
    """A kneeboard page containing briefing information."""

    def __init__(
        self,
        flight: FlightData,
        bullseye: Bullseye,
        weather: Weather,
        dark_kneeboard: bool,
        theater: Optional["ConflictTheater"] = None,
        omit_weather: bool = False,
        bluf_lines: Optional[List[str]] = None,
        zulu_tz: Optional[datetime.tzinfo] = None,
        bullseye_moved: bool = False,
        bullseye_anchor: Optional[str] = None,
        route_labels: Optional[List[str]] = None,
    ) -> None:
        self.flight = flight
        self.bullseye = bullseye
        # The cockpit's number for each route row (§102 skipped waypoints).
        self.route_labels = route_labels
        # The bullseye is pinned for the campaign, so the one turn it does move
        # is the one turn the pilots need telling.
        self.bullseye_moved = bullseye_moved
        # The control point it is planted on. A place a pilot can find on the F10
        # map beats a coordinate they have to plot; the BLUF's second BULLSEYE
        # line was struck as a duplicate, so this stays the only one.
        self.bullseye_anchor = bullseye_anchor
        self.weather = weather
        self.zulu_tz = zulu_tz
        self.dark_kneeboard = dark_kneeboard
        self.theater = theater
        # BLUF (bottom line up front): the few items a pilot needs even if this is
        # the only kneeboard page they read -- task, JAM BACKUP,
        # the compact threat picture, loadout and SAR guidance. Composed by the
        # generator (``_bluf_lines``) and passed in so the page stays decoupled
        # from the threat model.
        self.bluf_lines = bluf_lines or []
        # De-duplication (design §4): drop the weather block when the recon Departure
        # page already carries it. The Friendly Packages list moved to its own page.
        self.omit_weather = omit_weather
        self.flight_plan_font = ImageFont.truetype(
            "courbd.ttf",
            FLIGHT_PLAN_FONT_SIZE,
            layout_engine=ImageFont.Layout.BASIC,
        )

    def write(self, path: Path) -> None:
        writer = KneeboardPageWriter(dark_theme=self.dark_kneeboard)
        self._render(writer)
        writer.write(path)

    def _render(self, writer: KneeboardPageWriter) -> None:
        """Draw the Mission Info page."""
        if self.flight.custom_name:
            custom_name_title = ' ("{}")'.format(self.flight.custom_name)
        else:
            custom_name_title = ""
        title = f"{self.flight.callsign} Mission Info{custom_name_title}"
        title_top = writer.y
        writer.title(title)
        self._draw_timing_callout(writer, title, title_top)

        # BLUF block: task/target, JAM BACKUP, the
        # compact threat picture, loadout and SAR guidance -- the priority items on
        # the page players open to first (design §4). Kept tight so the flight-plan
        # table still fits on this same page.
        if self.bluf_lines:
            writer.heading("BLUF")
            writer.rule()
            for line in self.bluf_lines:
                writer.text(line, wrap=True)
            writer.vspace(8)

        writer.heading("Airfield Info")
        writer.rule()
        # A flight with no divert field gets no Divert row, not an empty one.
        fields = [
            ("Departure", self.flight.departure),
            ("Arrival", self.flight.arrival),
        ]
        if self.flight.divert is not None:
            fields.append(("Divert", self.flight.divert))
        writer.table(
            [self.airfield_info_row(title, runway) for title, runway in fields],
            headers=["", "Airbase", "ATC", "TCN", "I(C)LS", "RWY"],
        )

        writer.heading(
            f"Flight Plan ({self.flight.squadron.aircraft.variant_id} - "
            f"{self.flight.task_display_name})"
        )
        writer.rule()

        units = self.flight.aircraft_type.kneeboard_units

        flight_plan_builder = FlightPlanBuilder(
            units,
            patrol_speed=self.flight.patrol_speed,
            zulu_tz=self.zulu_tz,
        )
        labels = self.route_labels or [
            str(num) for num in range(len(self.flight.waypoints))
        ]
        for label, waypoint in zip(labels, self.flight.waypoints):
            flight_plan_builder.add_waypoint(label, waypoint)

        # The fuel ladder rides in the flight plan: a Fuel column (planned remaining
        # at each RTB steerpoint) + a one-line RTB margin call-out, instead of a
        # separate near-empty Fuel Ladder page.
        # Ten columns fit the page at the worst case (a "10-13" target block, a
        # 25-char action, a supersonic leg, a Zulu+local time) only at 15 pt; the
        # Brg column came back at that cost. Pinned by test_flightplan_table_width.
        headers = FLIGHT_PLAN_HEADERS
        uom_row = [
            "",
            "",
            units.distance_short_uom,
            units.distance_long_uom,
            "T",
            units.speed_uom,
            "Mach",
            "",
            "",
            units.mass_uom,
        ]

        # Colour the local figure apart from the Zulu one leading it. Zulu keeps
        # the page's own foreground -- it is what the DED reads, so the darkest
        # ink on the page is the figure being checked against the cockpit.
        # Nothing to colour on a local-only card.
        writer.table(
            flight_plan_builder.build() + [uom_row],
            headers=headers,
            font=self.flight_plan_font,
            highlight=LOCAL_CELL_TOKEN if self.zulu_tz is not None else None,
            highlight_fill=writer.col_nav,
        )

        margin_line = flight_plan_builder.fuel_margin_line()
        if margin_line is not None:
            # Amber when short — caution colour, so a fuel problem reads at a glance.
            surplus = margin_line.startswith("RTB margin +")
            writer.text(
                margin_line,
                wrap=True,
                fill=None if surplus else writer.col_caution,
            )

        tanker_line = flight_plan_builder.tanker_line()
        if tanker_line is not None:
            writer.text(tanker_line, wrap=True, fill=writer.col_caution)

        endurance_line = flight_plan_builder.patrol_endurance_line()
        if endurance_line is not None:
            writer.text(
                endurance_line,
                wrap=True,
                fill=(
                    writer.col_caution
                    if flight_plan_builder.patrol_endurance_is_short
                    else None
                ),
            )

        writer.text(self._bullseye_line())

        fl = self.flight

        # Weather block. Dropped (design §4) when the recon Departure page already
        # carries the field weather + winds + sunrise/sunset, so it isn't printed twice.
        # QNH and the surface wind stay even then: the altimeter is set and the
        # takeoff wind read off this page, not the airfield picture.
        if self.omit_weather:
            for line in self._altimeter_lines():
                writer.text(line)
            writer.text(self._surface_wind_line())
        else:
            temp_c = round(self.weather.atmospheric.temperature_celsius)
            temp_f = round(self.weather.atmospheric.temperature_celsius * 9 / 5 + 32)
            writer.text(f"Temperature: {temp_f} °F ({temp_c} °C) at sea level")
            for line in self._altimeter_lines():
                writer.text(line)
            writer.text(
                f"Turbulence: {round(self.weather.atmospheric.turbulence_per_10cm)} per 10cm at ground level."
            )
            writer.text(
                f"Wind: {wind_from_deg(self.weather.wind.at_0m.direction)}°"
                f" / {round(mps(self.weather.wind.at_0m.speed).knots)}kts (0ft)"
                f" ; {wind_from_deg(self.weather.wind.at_2000m.direction)}°"
                f" / {round(mps(self.weather.wind.at_2000m.speed).knots)}kts (~6500ft)"
                f" ; {wind_from_deg(self.weather.wind.at_8000m.direction)}°"
                f" / {round(mps(self.weather.wind.at_8000m.speed).knots)}kts (~26000ft)"
            )
            c = self.weather.clouds
            writer.text(
                f'Cloud base: {f"{int(round(meters(c.base).feet, -2))}ft" if c else "CAVOK"}'
                f'{f", {c.preset.ui_name[:-2]}" if c and c.preset else ""}'
            )

            start_pos = fl.waypoints[0].position.latlng()
            sun = Sun(start_pos.lat, start_pos.lng)
            date = fl.squadron.coalition.game.date
            dt = datetime.datetime(date.year, date.month, date.day)
            tz = fl.squadron.coalition.game.theater.timezone
            # Get today's sunrise and sunset in UTC
            try:
                rise_utc = sun.get_sunrise_time(dt)
                rise = rise_utc + tz.utcoffset(sun.get_sunrise_time(dt))
            except SunTimeException:
                rise_utc = None
                rise = None
            try:
                set_utc = sun.get_sunset_time(dt)
                sunset = set_utc + tz.utcoffset(sun.get_sunset_time(dt))
            except SunTimeException:
                set_utc = None
                sunset = None
            writer.text(
                f"Sunrise - Sunset: {rise.strftime('%H:%M') if rise else 'N/A'} - {sunset.strftime('%H:%M') if sunset else 'N/A'}"
                f" ({rise_utc.strftime('%H:%M') if rise_utc else 'N/A'} - {set_utc.strftime('%H:%M') if set_utc else 'N/A'} UTC)"
            )

        if fl.bingo_fuel and fl.joker_fuel:
            writer.table(
                [
                    [
                        f"{units.mass(pounds(fl.bingo_fuel)):.0f} {units.mass_uom}",
                        f"{units.mass(pounds(fl.joker_fuel)):.0f} {units.mass_uom}",
                    ]
                ],
                ["Bingo", "Joker"],
            )

        if any(self.flight.laser_codes):
            codes: list[list[str]] = []
            for idx, code in enumerate(self.flight.laser_codes, start=1):
                codes.append([str(idx), "" if code is None else str(code)])
            writer.table(codes, ["#", "Laser Code"])

    def _timing_callout(self) -> List[str]:
        """The TOT, then one smaller line under it. Empty without a TOT.

        Never two smaller lines: the second lands on the BLUF heading's rule.
        """
        tot = self.flight.tot
        if tot is None:
            return []
        # Zulu leads for a jet that flies on it; local leads the small line.
        lead, *local = format_kneeboard_time(tot, self.zulu_tz).splitlines()
        small = list(local)
        if self.flight.push_time is not None:
            push = format_kneeboard_time_inline(self.flight.push_time, self.zulu_tz)
            small.append(f"PUSH {push}")
        return [f"TOT {lead}"] + (["   ".join(small)] if small else [])

    def _draw_timing_callout(
        self, writer: KneeboardPageWriter, title: str, title_top: int
    ) -> None:
        """Draw the TOT highlighted at title size, right-aligned beside the title.

        The left margin is where DCS puts its bookmark tabs, which hid the TOT there
        (flown 2026-12-19). Beside the title it costs no height; a custom name too
        long to share the row sends it under the title instead.
        """
        lines = self._timing_callout()
        if not lines:
            return
        tot_width = writer.title_font.getlength(lines[0])
        right = writer.image_size[0] - writer.page_margin
        title_end = writer.x + writer.title_font.getlength(title)
        beside = title_end + TIMING_CALLOUT_GAP <= right - tot_width
        position = (int(right - tot_width), title_top if beside else writer.y)
        box = writer.draw.textbbox(position, lines[0], font=writer.title_font)
        bottom = int(box[3]) + 5
        writer.draw.rectangle(
            (box[0] - 8, box[1] - 6, box[2] + 8, bottom), fill=writer.highlight_fill
        )
        writer.draw.text(
            position, lines[0], font=writer.title_font, fill=writer.highlight_ink
        )
        for line in lines[1:]:
            font = writer.content_font
            position = (int(right - font.getlength(line)), bottom + 4)
            writer.draw.text(position, line, font=font, fill=writer.foreground_fill)
            bottom = int(writer.draw.textbbox(position, line, font=font)[3])
        writer.text_buffer.extend(lines)
        if not beside:
            writer.y = bottom + writer.line_spacing

    def _altimeter_lines(self) -> List[str]:
        """The QNH line, then the departure QFE line when the field elevation is known."""
        # QNH = the temperature-corrected altimeter setting at the departure field
        # (what ATIS broadcasts), via game.utils for canonical unit conversions.
        qnh = inches_hg(self._effective_qnh_inhg())
        lines = [f"QNH: {qnh.inches_hg:.2f} inHg ({qnh.hecto_pascals:.0f} hPa)"]
        qfe_line = self._format_departure_qfe()
        if qfe_line is not None:
            lines.append(qfe_line)
        return lines

    def _surface_wind_line(self) -> str:
        wind = self.weather.wind.at_0m
        return (
            f"Surface wind: {wind_from_deg(wind.direction)}°"
            f" / {round(mps(wind.speed).knots)}kts"
        )

    def _departure_elevation_m(self) -> Optional[float]:
        """DCS-mesh field elevation (m) of the departure field, or None."""
        return _airfield_elevation_m(self.theater, self.flight.departure.airfield_name)

    def _altimeter_setting_inhg(self, elevation_m: Optional[float]) -> float:
        """Temperature-corrected altimeter-setting QNH (what ATIS reports) for a
        known field elevation; raw sea-level QNH when the elevation is unknown.
        """
        qnh_inhg = self.weather.atmospheric.qnh.inches_hg
        if elevation_m is None:
            return qnh_inhg
        return altimeter_setting_inhg(
            qnh_inhg, elevation_m, self.weather.atmospheric.temperature_celsius
        )

    def _effective_qnh_inhg(self) -> float:
        """QNH as ATIS reports it at the departure field (raw when no elevation)."""
        return self._altimeter_setting_inhg(self._departure_elevation_m())

    def _format_departure_qfe(self) -> Optional[str]:
        """Return "QFE: ..." line for the departure field, or None.

        QFE is derived from the temperature-corrected altimeter-setting QNH, so it
        equals the actual field pressure (matching the in-sim ATIS QFE).
        """
        dep = self.flight.departure
        elevation_m = self._departure_elevation_m()
        if elevation_m is None:
            return None

        # One elevation lookup feeds both the QNH correction and the QFE.
        qnh_inhg = self._altimeter_setting_inhg(elevation_m)
        qfe_inhg = compute_qfe_inhg(qnh_inhg, elevation_m)
        qfe_hpa = inches_hg(qfe_inhg).hecto_pascals
        elev_ft = meters(elevation_m).feet
        line = (
            f"QFE ({dep.airfield_name}, field elev {elev_ft:.0f} ft): "
            f"{qfe_inhg:.2f} inHg / {qfe_hpa:.1f} hPa"
        )
        if has_thunderstorm_cells(self.weather.clouds):
            qfe_low = compute_qfe_inhg(
                qnh_inhg - THUNDERSTORM_PRESSURE_DROP_INHG, elevation_m
            )
            line += (
                f" (~{qfe_low:.2f} in CB cells — local QNH may drop "
                "~3 mb inside storm cores)"
            )
        return line

    def airfield_info_row(
        self, row_title: str, runway: Optional[RunwayData]
    ) -> List[str]:
        """Creates a table row for a given airfield.

        Args:
            row_title: Purpose of the airfield. e.g. "Departure", "Arrival" or
                "Divert".
            runway: The runway described by this row.

        Returns:
            A list of strings to be used as a row of the airfield table.
        """
        if runway is None:
            return [row_title, "", "", "", "", ""]

        atc = ""
        # A VHF-only set is preset to the tower's VHF frequency; show the one it has.
        tower = runway.atc
        if runway.atc_vhf is not None and self.flight.channels_for(runway.atc_vhf):
            tower = runway.atc_vhf
        if tower is not None:
            atc = self.format_frequency(tower)
        if runway.tacan is None:
            tacan = ""
        else:
            tacan = str(runway.tacan)
        return [
            row_title,
            "\n".join(textwrap.wrap(runway.airfield_name, width=17)),
            atc,
            tacan,
            ils_label(runway),
            runway_label(runway.runway_name, self.weather.wind.at_0m.speed),
        ]

    def _bullseye_line(self) -> str:
        """The one bullseye line: the place, its coordinates, and any move.

        The BLUF's second BULLSEYE line was struck as a duplicate, so everything
        the pilot gets about the bullseye is on this row.
        """
        where = f"{self.bullseye_anchor} — " if self.bullseye_anchor else ""
        moved = "   ** MOVED THIS TURN **" if self.bullseye_moved else ""
        coords = format_dms_suffix(self.bullseye.position.latlng())
        return f"Bullseye: {where}{coords}{moved}"

    def format_frequency(self, frequency: RadioFrequency) -> str:
        channels = self.flight.channels_for(frequency)
        if not channels:
            return str(frequency)

        names = " / ".join(
            self.flight.aircraft_type.channel_name(c.radio_id, c.channel)
            for c in channels
        )
        return f"{names}\n{frequency}"


#: A rack-mounted store names its own count ("2xMk 82", "4 x GBU-12").
_RACK_MULTIPLIER_RE = re.compile(r"^(\d+)\s*x\s*(.+)$", re.IGNORECASE)
#: A launcher named for its contents: "M299 - 1 x AGM-114K, 3 x AGM-114L Hellfire",
#: "BRU-41A - 4 x Mk-81", "3x LAU-3 pod - 19 x 2.75" FFAR, UnGd Rkts M156, ...".
_LAUNCHER_RE = re.compile(r"^(.+?) - (\d+\s*x\s*.+)$", re.IGNORECASE)
_LAUNCHER_TERM_RE = re.compile(r"(\d+)\s*x\s*([^,]+)", re.IGNORECASE)
_PREFIX_COUNT_RE = re.compile(r"(?:^|\s)(\d+)\s*x\s", re.IGNORECASE)
#: pydcs group names carry a count suffix that is often wrong ("AGM-114L * 1"
#: for a four-round M299), so the count is read from the launcher name instead.
_GROUP_COUNT_SUFFIX_RE = re.compile(r"\s*[*x]\s*\d+$")
#: "6 x Mk-82 - 500lb GP Bomb LD (MER)", "APU-60-2M with 2 x R-60M": a leading
#: or "with" count only, so "BK-90 MJ2 (24 x MJ2 HEAT Bomblets)" stays one bomb.
_STORE_COUNT_RE = re.compile(r"^(\d+)\s*x\s|\bwith (\d+)\s*x\s", re.IGNORECASE)


def _rocket_name(contents: str) -> str:
    """ "Hydra 70 M151 HE" out of "19 x UnGd Rkts, 70 mm Hydra 70 M151 HE"."""
    segments = [seg.strip() for seg in contents.split(",")]
    for i, seg in enumerate(segments):
        if "rkts" in seg.lower():
            after = re.split(r"rkts", seg, flags=re.IGNORECASE)[1].strip()
            if after:
                return after
            if i + 1 < len(segments):
                return re.sub(r"^\d+(\.\d+)?\s*mm\s+", "", segments[i + 1])
    return "rockets"


def _launcher_stores(weapon_name: str) -> Optional[List[Tuple[str, int]]]:
    """(store, count) pairs from a launcher's own name, or None if it has none."""
    launcher = _LAUNCHER_RE.match(weapon_name)
    if launcher is None:
        return None
    prefix, contents = launcher.group(1), launcher.group(2)
    low = contents.lower()
    if "submunition" in low or "bomblet" in low:
        return None  # a cluster bomb names its bomblets, not its stores
    multiplier = _PREFIX_COUNT_RE.search(prefix)
    per_launcher = int(multiplier.group(1)) if multiplier else 1
    terms = _LAUNCHER_TERM_RE.findall(contents)
    if "rkts" in low:
        return [(_rocket_name(contents), per_launcher * int(terms[0][0]))]
    return [
        (store.split()[0], per_launcher * int(count))
        for count, store in terms
        if store.split()
    ]


def _brief_loadout(units: List[Any]) -> str:
    """One-line **ordnance** summary from the lead aircraft's generated pylons.

    Keeps the munitions a pilot briefs (bombs, missiles, rockets); a targeting pod
    collapses to a single "TGP" and drop tanks to "fuel tank". Skips the noise -- ECM pods,
    empty/clean stations, and clsids that don't resolve to a named weapon. Counts
    stores, not stations: "BRU-41A - 4 x Mk-81" is four Mk-81.
    """
    if not units:
        return ""
    pylons = getattr(units[0], "pylons", None) or {}
    counts: Dict[str, int] = {}
    order: List[str] = []
    has_tgp = False
    has_hts = False
    for station in pylons.values():
        clsid = station.get("CLSID") if isinstance(station, dict) else None
        if not clsid:
            continue
        weapon = Weapon.with_clsid(clsid)
        if weapon is None:
            continue
        if getattr(weapon.weapon_group, "type", None) is WeaponType.TGP:
            has_tgp = True
            continue
        # A weapon whose GROUP is unnamed still has a name of its own, and the
        # group's placeholder is the literal string "Unknown" -- truthy, so it
        # won the `or` and was then dropped by the guard below. That silently
        # ate every 370 gal fuel tank on an F-16 BAI card.
        full_name = weapon.name or ""
        group_name = getattr(weapon.weapon_group, "name", None)
        if not group_name or group_name == "Unknown":
            group_name = full_name
        name = group_name.strip()
        low = name.lower()
        if "harm targeting" in low:  # AN/ASQ-213 HTS pod -- a SEAD sensor, not a weapon
            has_hts = True
            continue
        if (
            not name
            or name == "Unknown"
            or "clean" in low
            or "pylon" in low
            or "ecm" in low
            or "jammer" in low
            or "fire control radar" in low  # the Apache's mast radar, not a store
            or "nav pod" in low  # the Strike Eagle's LANTIRN nav pod, a sensor
        ):
            continue
        if "fuel" in low or "tank" in low:
            stores: List[Tuple[str, int]] = [("fuel tank", 1)]
        else:
            # The launcher's own name carries the count a pilot briefs: a TER with
            # 2 x Mk-82 is two bombs, and an M299 with 4 x AGM-114L is four.
            stores = _launcher_stores(full_name) or []
            named_group = (
                name != full_name
                and not _GROUP_COUNT_SUFFIX_RE.search(name)
                and not _LAUNCHER_RE.match(name)
            )
            if len(stores) == 1 and named_group and "rkts" not in full_name.lower():
                # One store type: the group's name reads better, the count is right.
                rack = _RACK_MULTIPLIER_RE.match(name)
                stores = [(rack.group(2).strip() if rack else name, stores[0][1])]
        if not stores:
            name = _GROUP_COUNT_SUFFIX_RE.sub("", name)
            if name == full_name:
                # "AN-M64 - 500lb GP Bomb LD": the designation is the part to brief.
                name = name.split(" - ", 1)[0].strip()
            per_station = 1
            rack = _RACK_MULTIPLIER_RE.match(name)
            if rack:
                per_station = int(rack.group(1))
                name = rack.group(2).strip()
            elif (inline := _STORE_COUNT_RE.search(full_name)) is not None:
                per_station = int(inline.group(1) or inline.group(2))
            stores = [(name, per_station)]
        for store, count in stores:
            if store not in counts:
                order.append(store)
            counts[store] = counts.get(store, 0) + count
    parts = [(f"{counts[n]}× {n}" if counts[n] > 1 else n) for n in order]
    if has_hts:
        parts.append("HTS")
    if has_tgp:
        parts.append("TGP")
    return " · ".join(parts)
