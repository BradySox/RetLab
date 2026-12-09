"""Build resources/campaigns/exercise_snake_eyes.miz (Nevada - Exercise Snake Eyes).

A Red Flag-style exercise in the style of Exercise Vegas Nerve, run the other way: blue
starts at the small fields south of Las Vegas and pushes up the valley, then north up
US-95 to Tonopah. Design note: docs/dev/design/retlab-snake-eyes-campaign-notes.md.

- Starts from exercise_vegas_nerve.miz; its unit markers and both off-map spawns go.
- Vegas Nerve's own targets stay: its scenery target zones (strike targets and IADS
  nodes) and its motor pools. SAM, EWR and SCUD sites are hand-picked places, never
  another campaign's positions. Per-base markers are placed by job
  (tools/campaign_placement.py) on ground DCS has read; a spot DCS has not read yet
  falls back to the job's first clear candidate and waits for the next check run.
- Supply roads trace the real highways (I-15, US-95, US-93, NV-375).

A one-time bootstrap: once the DM saves the .miz in the Mission Editor it is the record,
and this tool refuses to overwrite it without --force.

    python tools/build_snake_eyes_miz.py [--force]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Optional

from dcs import planes, vehicles
from dcs.unittype import StaticType
from dcs.mapping import LatLng, Point
from dcs.mission import Mission
from dcs.point import PointAction

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from campaign_placement import (  # noqa: E402
    SEPARATION_M,
    Job,
    NeedsCheck,
    Placer,
    default_check_dir,
    write_check_mission,
)
from campaign_routes import draw as draw_path  # noqa: E402

CAMPAIGNS = REPO / "resources" / "campaigns"
SRC = CAMPAIGNS / "exercise_vegas_nerve.miz"
DST = CAMPAIGNS / "exercise_snake_eyes.miz"
NAME = "exercise_snake_eyes"

#: A very small campaign (DM calls, 2026-12-08): fighters at Laughlin, 50 miles out;
#: helicopters at Jean, the field nearest Vegas; the E-3 and KC-135 off the map.
BLUE_FIELDS = ["Laughlin", "Jean"]
#: Off-map spawn for blue's big jets, off the south edge near Lake Havasu.
OFF_MAP = ("Colorado River", (34.500, -114.350))
#: Boulder City and Henderson are red's forward fields, with no squadrons.
RED_FIELDS = [
    "Boulder City", "Henderson Executive", "McCarran International", "North Las Vegas", "Nellis", "Creech", "Groom Lake",
    "Tonopah Test Range", "Tonopah",
]  # fmt: skip

# --- places (lat, lon) -------------------------------------------------------------

#: Red's medium SAM belt; the marker type is only what the ME shows, Iraq 2000's
#: presets (SA-2, SA-3, SA-6, HQ-2) fill each one.
SAMS: list[tuple[str, str, tuple[float, float]]] = [
    # The Las Vegas valley ring.
    ("SA-2", "Sunrise Manor", (36.150, -115.040)),
    ("SA-3", "Lone Mountain", (36.250, -115.300)),
    ("SA-6", "Spring Valley", (36.060, -115.290)),
    ("SA-2", "Apex", (36.330, -114.960)),
    ("SA-6", "Centennial", (36.320, -115.230)),
    # US-95 north.
    ("SA-3", "Indian Springs", (36.540, -115.600)),
    ("SA-2", "Mercury", (36.650, -116.020)),
    # The Groom box.
    ("SA-2", "Groom North", (37.300, -115.870)),
    ("SA-6", "Groom South", (37.170, -115.740)),
    ("SA-3", "Groom Pass", (37.400, -115.700)),
    # Tonopah.
    ("SA-2", "Cactus Flat", (37.740, -116.700)),
    ("SA-3", "TTR North", (37.860, -116.860)),
    ("SA-6", "Tonopah", (38.100, -117.020)),
]
#: Blue's own: a Hawk-class site at Laughlin.
BLUE_SAMS: list[tuple[str, str, tuple[float, float]]] = [
    ("Hawk", "Laughlin", (35.200, -114.620)),
]
#: (side, label, anchor): EWRs on high ground near each sector.
EWRS: list[tuple[str, str, tuple[float, float]]] = [
    ("red", "Las Vegas", (36.290, -115.060)),
    ("red", "Indian Springs", (36.620, -115.640)),
    ("red", "Mercury", (36.700, -116.050)),
    ("red", "Groom", (37.330, -115.700)),
    ("red", "TTR", (37.840, -116.700)),
    ("red", "Tonopah", (38.020, -117.120)),
    ("blue", "Laughlin", (35.300, -114.650)),
]
#: Two SCUD-B sites hidden in the northern ranges (DM call, 2026-12-08).
SCUDS: list[tuple[str, tuple[float, float]]] = [
    ("Yucca Flat", (37.050, -116.050)),
    ("Gold Flat", (37.460, -116.320)),
]
#: (from, to, waypoints in driving order). Every pair is one M-113 route; those that
#: join opposite sides are the fronts.
ROADS: list[tuple[str, str, list[tuple[float, float]]]] = [
    # The fronts: US-95 through Searchlight, and I-15 from Jean to Henderson.
    ("Laughlin", "Boulder City", [
        (35.200, -114.700), (35.225, -114.870), (35.465, -114.920),
        (35.700, -114.900), (35.930, -114.880),
    ]),
    ("Jean", "Henderson Executive", [
        (35.850, -115.310), (35.940, -115.210), (35.990, -115.170),
    ]),
    # Blue rear: Nipton Road from I-15 to Searchlight, then US-95.
    ("Jean", "Laughlin", [
        (35.610, -115.390), (35.470, -115.470), (35.466, -115.272),
        (35.465, -114.920), (35.225, -114.870), (35.200, -114.700),
    ]),
    # Red's forward roads: I-11 and the Boulder Highway.
    ("Boulder City", "Henderson Executive", [
        (36.000, -114.940), (36.020, -115.020), (36.010, -115.090),
    ]),
    ("Henderson Executive", "McCarran International", [
        (36.030, -115.180), (36.060, -115.170),
    ]),
    ("Boulder City", "Nellis", [
        (36.030, -114.980), (36.070, -115.030), (36.120, -115.060),
        (36.180, -115.060),
    ]),
    # Red rear: I-15, Craig Road, US-95 north, US-93 and NV-375 to Groom.
    ("McCarran International", "North Las Vegas", [
        (36.130, -115.170), (36.170, -115.160),
    ]),
    ("North Las Vegas", "Nellis", [(36.240, -115.150), (36.240, -115.070)]),
    ("North Las Vegas", "Creech", [
        (36.270, -115.250), (36.330, -115.330), (36.430, -115.360),
        (36.520, -115.550),
    ]),
    ("Nellis", "Groom Lake", [
        (36.330, -114.930), (36.400, -114.910), (36.830, -114.970),
        (37.270, -115.120), (37.365, -115.164), (37.530, -115.230),
        (37.500, -115.400), (37.360, -115.620),
    ]),
    ("Creech", "Tonopah", [
        (36.630, -115.990), (36.640, -116.400), (36.910, -116.760),
        (37.300, -117.030), (37.710, -117.235), (38.070, -117.230),
    ]),
    ("Tonopah", "Tonopah Test Range", [(38.040, -116.950), (37.930, -116.860)]),
]  # fmt: skip

MERAD_MARKER = {
    "SA-2": vehicles.AirDefence.S_75M_Volhov,
    "SA-3": getattr(vehicles.AirDefence, "x_5p73_s_125_ln", None)
    or getattr(vehicles.AirDefence, "X_5p73_s_125_ln"),
    "SA-6": vehicles.AirDefence.Hawk_ln,
    "Hawk": vehicles.AirDefence.Hawk_ln,
    "Patriot": vehicles.AirDefence.Patriot_ln,
}
EWR_MARKER = getattr(vehicles.AirDefence, "x_1L13_EWR", None) or getattr(
    vehicles.AirDefence, "X_1L13_EWR"
)


def _xy(terrain: Any, lat: float, lon: float) -> tuple[float, float]:
    p = Point.from_latlng(LatLng(lat, lon), terrain)
    return p.x, p.y


#: A depot's layout spreads ~300 m around its marker; New Game flagged hangars from
#: 600 m depots on the runway strip (2026-12-08 build), so depots keep further off.
LAYOUT_CLEAR_M = 650.0


class SnakePlacer(Placer):
    #: Set after a NeedsCheck: place on the ground already read and leave the rest.
    read_only = False

    def _usable(self, request: Any) -> list[Any]:
        out = super()._usable(request)
        if self.read_only:
            out = [c for c in out if self.cache.get(c.x, c.y) is not None]
        if request.job not in (Job.DEPOT, Job.GARRISON):
            return out
        near = [
            ap
            for ap in self.airports
            if math.hypot(ap.position.x - request.x, ap.position.y - request.y) < 6000
        ]

        def clear(c: Any) -> bool:
            for ap in near:
                for runway in ap.runways:
                    h = math.radians(float(runway.heading))
                    vx, vy = c.x - ap.position.x, c.y - ap.position.y
                    along = vx * math.cos(h) + vy * math.sin(h)
                    perp = vx * math.sin(h) - vy * math.cos(h)
                    if abs(perp) < LAYOUT_CLEAR_M and abs(along) < 2600:
                        return False
            return True

        return [c for c in out if clear(c)]


def fallback(placer: Placer, name: str, taken: list[tuple[float, float]]) -> Any:
    """The job's first clear candidate when DCS has not read the ground yet."""
    request = next(r for r in placer.requests if r.name == name)
    separation = SEPARATION_M[request.job]
    for c in placer._usable(request):
        if all(math.hypot(c.x - tx, c.y - ty) >= separation for tx, ty in taken):
            return c.x, c.y
    return None


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--out", type=Path, default=DST)
    args = parser.parse_args(argv)
    if args.out.exists() and not args.force:
        print(f"{args.out} exists; it is the record now. --force to rebuild.")
        return 1

    m = Mission()
    m.load_file(str(SRC))
    terrain = m.terrain
    airports = {ap.name: ap for ap in terrain.airport_list()}
    for ap in airports.values():
        if ap.name in BLUE_FIELDS:
            ap.set_blue()
            ap.unlimited_aircrafts = False
        elif ap.name in RED_FIELDS:
            ap.set_red()
            ap.unlimited_aircrafts = True
        else:
            ap.set_neutral()
            ap.unlimited_aircrafts = False

    blue = m.country("Combined Joint Task Forces Blue")
    red = m.country("Combined Joint Task Forces Red")
    sides = {"blue": blue, "red": red}
    blue.vehicle_group.clear()
    red.vehicle_group.clear()
    blue.plane_group.clear()  # Vegas Nerve's off-map spawns, replaced below
    # An F-15C plane group is the loader's off-map spawn marker.
    label, (lat, lon) = OFF_MAP
    spawn = m.flight_group(
        blue,
        label,
        planes.F_15C,
        airport=None,
        position=Point(*_xy(terrain, lat, lon), terrain),
        altitude=6000,
        group_size=1,
    )
    spawn.add_waypoint(Point(*_xy(terrain, lat + 0.3, lon), terrain), 6000)
    # Vegas Nerve's statics stay: its six motor pools and the TTR helipads. Its scenery
    # targets (trigger zones) are the strike targets and red's IADS nodes (DM call,
    # 2026-12-08: reuse Vegas Nerve's targets).

    # --- placement requests: hand-picked places first, then per-base jobs ---------
    placer = SnakePlacer(terrain, NAME)
    kinds: dict[str, tuple[str, str, Any]] = {}

    def ask(name: str, job: Job, side: str, what: Any, x: float, y: float,airport: Any = None) -> None:  # fmt: skip
        placer.request(name, job, x, y, airport=airport)
        kinds[name] = (side, job.value, what)

    for kind, label, ll in SAMS:
        ask(
            f"SE {kind} {label}",
            Job.SPOT,
            "red",
            MERAD_MARKER[kind],
            *_xy(terrain, *ll),
        )
    for kind, label, ll in BLUE_SAMS:
        ask(
            f"SE {kind} {label}",
            Job.SPOT,
            "blue",
            MERAD_MARKER[kind],
            *_xy(terrain, *ll),
        )
    for label, ll in SCUDS:
        ask(
            f"SE SCUD {label}",
            Job.SPOT,
            "red",
            vehicles.MissilesSS.Scud_B,
            *_xy(terrain, *ll),
        )
    for side, label, ll in EWRS:
        ask(f"SE EWR {label}", Job.SPOT, side, EWR_MARKER, *_xy(terrain, *ll))
    fronts = {a for a, b, _ in ROADS if (a in BLUE_FIELDS) != (b in BLUE_FIELDS)}
    fronts |= {b for a, b, _ in ROADS if (a in BLUE_FIELDS) != (b in BLUE_FIELDS)}
    for field in BLUE_FIELDS + RED_FIELDS:
        ap = airports[field]
        side = "blue" if field in BLUE_FIELDS else "red"
        x, y = ap.position.x, ap.position.y
        gun = (
            vehicles.AirDefence.Vulcan
            if side == "blue"
            else vehicles.AirDefence.ZSU_23_4_Shilka
        )
        ask(f"SE {field} AAA", Job.AIR_DEFENSE, side, gun, x, y, airport=ap)
        if side == "red" or field in fronts:
            shorad = (
                vehicles.AirDefence.Strela_1_9P31
                if side == "red"
                else vehicles.AirDefence.M1097_Avenger
            )
            ask(f"SE {field} SHORAD", Job.AIR_DEFENSE, side, shorad, x, y, airport=ap)
        if field in fronts or field in ("North Las Vegas", "Creech"):
            ask(
                f"SE {field} Garrison",
                Job.GARRISON,
                side,
                vehicles.Armor.M_1_Abrams,
                x,
                y,
            )
        # One convoy spawn per base, in the blue block (the loader reads both; Vegas
        # Nerve kept them blue).
        ask(f"SE {field} Convoy", Job.DEPOT, "convoy",
            vehicles.Armor.M1043_HMMWV_Armament, x, y)  # fmt: skip

    try:
        placements = {n: (p.x, p.y) for n, p in placer.resolve().items()}
        waiting: list[str] = []
    except NeedsCheck as needed:
        print(needed)
        unread = placer.unread()
        placer.read_only = True
        read = placer.resolve()
        placer.read_only = False
        placer.unread = lambda: unread  # type: ignore[method-assign]
        placements, waiting = {}, []
        taken: list[tuple[float, float]] = [
            (p.x, p.y) for p in read.values() if p.x is not None
        ]
        for r in placer.requests:
            got = read[r.name]
            if got.x is not None:
                placements[r.name] = (got.x, got.y)
                continue
            if r.job is Job.SPOT:
                xy: Any = (r.x, r.y)
            else:
                xy = fallback(placer, r.name, taken)
            placements[r.name] = xy
            waiting.append(r.name)
            if xy is not None:
                taken.append(xy)

    unplaced = []
    for name, xy in placements.items():
        if xy is None or xy[0] is None:
            unplaced.append(name)
            continue
        side, job, what = kinds[name]
        pos = Point(xy[0], xy[1], terrain)
        if side == "convoy":
            group = m.vehicle_group(blue, name, what, pos)
            group.add_waypoint(Point(xy[0] + 400, xy[1] + 400, terrain))
        elif isinstance(what, type) and issubclass(what, StaticType):
            m.static_group(sides[side], name, what, pos)
        else:
            m.vehicle_group(sides[side], name, what, pos)

    base_xy = {n: (ap.position.x, ap.position.y) for n, ap in airports.items()}
    for a, b, towns in ROADS:
        points = [base_xy[a]] + [_xy(terrain, *ll) for ll in towns] + [base_xy[b]]
        draw_path(m, blue, "route", f"SE Road {a} - {b}", points)
        # An On Road end the editor cannot path crashes the Mission Editor.
        road = blue.vehicle_group[-1]
        road.points[0].action = PointAction.OffRoad
        road.points[-1].action = PointAction.OffRoad

    if waiting:
        check = default_check_dir() / f"{NAME}_placement.miz"
        write_check_mission(terrain, NAME, placer.unread(), check)
        print(f"{len(waiting)} markers on unread ground; check mission: {check}")
    m.save(str(args.out))
    print(f"saved {args.out}; unplaced: {unplaced}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
