"""Build resources/campaigns/central_front_1989.miz (Germany - Central Front 1989).

The whole Cold War Germany map in summer 1989, Day 1 of the Pact attack. Design note:
docs/dev/design/retlab-central-front-1989-campaign-notes.md.

- Every West German, West Berlin and Danish military or main civil field is NATO's; every
  East German and western Polish one is the Pact's. Neutral fields have dynamic spawn off.
- Air defense, in this order, each skipped within 1,500 m of an earlier site:
  1. the DM-edited FIXED sites of Fulda Gap 1985 and Northern Shield 1988,
  2. S3ntry's Germany CW Template, only sites not flagged "(missing in DCS)",
  3. Carsten's Cold War Germany Framework.
- SA-5s (DM call, 2026-11-29): only Badingen stays. Sanitz and Magdeburg become SA-10s on
  the S-200 pads, Eckolstadt an SA-2. Retschow's SA-2 becomes the real 1989 SA-10.
- Fulda's and Northern Shield's markers and IADS statics come across as drawn; markers
  for the rest of the map are placed by job (tools/campaign_placement.py).
- Supply roads trace real towns; eight cross the border and make the fronts.

A one-time bootstrap: once the DM saves the .miz in the Mission Editor it is the record,
and this tool refuses to overwrite it without --force.

    python tools/build_central_front_1989_miz.py [--force] [--s3ntry PATH] [--carsten PATH]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable, Optional

import dcs
from dcs import statics, vehicles
from dcs.lua.parse import loads
from dcs.mapping import LatLng, Point
from dcs.mission import Mission
from dcs.point import PointAction
from dcs.terrain.germanycoldwar import GermanyColdWar

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from campaign_placement import Job, NeedsCheck, Placer  # noqa: E402
from campaign_routes import draw as draw_path  # noqa: E402

CAMPAIGNS = REPO / "resources" / "campaigns"
BASE_MIZ = CAMPAIGNS / "red_tide.miz"
FULDA_MIZ = CAMPAIGNS / "fulda_gap_1985.miz"
SHIELD_MIZ = CAMPAIGNS / "northern_shield_1988.miz"
DST = CAMPAIGNS / "central_front_1989.miz"
IADS_STATICS = {".Command Center", "Comms tower M", "GeneratorF"}
OTHER_GERMANY_MIZ = [
    CAMPAIGNS / "red_tide.miz",
    CAMPAIGNS / "operation_baltic_fury.miz",
    CAMPAIGNS / "crossing_the_rubicon.miz",
    CAMPAIGNS / "Northern Guardian.miz",
]
DOWNLOADS = Path.home() / "Downloads"
S3NTRY_MIZ = DOWNLOADS / "S3ntry_GER_MIZ_Template_v1.3.1(1).miz"
CARSTEN_MIZ = (
    Path.home()
    / ".claude/uploads/c7ec9764-367c-41c2-8e93-a30bad10844d"
    / "d43f8b29-CG_Cold_War_Germany_Framework_1_1.miz"
)

#: A site this close to an earlier one is the same site.
SAME_SITE_M = 1500.0

# --- ownership ------------------------------------------------------------------

BLUE_FIELDS = [
    # USAFE, Luftwaffe, US Army and civil, Rhineland-Palatinate and Saarland
    "Spangdahlem", "Bitburg", "Ramstein", "Hahn", "Zweibrucken", "Sembach",
    "Pferdsfeld", "Buchel", "Mendig",
    # Hesse, Baden-Wurttemberg, Franconia
    "Wiesbaden", "Frankfurt", "Mainz Finthen", "Heidelberg", "Stuttgart",
    "Baden-Soellingen", "Lahr", "Giebelstadt", "Schweinfurt", "Fulda", "Fritzlar",
    "Langenselbold", "Gelnhausen",
    # North Rhine-Westphalia
    "Cologne", "Dusseldorf", "Norvenich", "Gutersloh",
    # Lower Saxony, Bremen, Hamburg, Schleswig-Holstein
    "Buckeburg", "Wunstorf", "Hannover", "Celle", "Fassberg", "Hildesheim",
    "Braunschweig", "Uelzen", "Luneburg", "Ahlhorn", "Oldenburg", "Bremen",
    "Nordholz", "Hamburg", "Uetersen", "Kiel", "Lubeck",
    # West Berlin
    "Tegel", "Gatow", "Tempelhof",
    # Denmark
    "Kastrup", "Vaerlose", "Avno", "Lolland-Falster", "Bornholm",
]  # fmt: skip

RED_FIELDS = [
    # Mecklenburg and Pomerania
    "Damgarten", "Barth", "Laage", "Peenemunde", "Garz", "Tutow", "Neubrandenburg",
    "Wismar", "Pinnow", "Parchim", "Larz", "Templin", "Dedelow", "Kammermark",
    "Wittstock",
    # Brandenburg and Berlin
    "Neuruppin", "Oranienburg", "Finow", "Werneuchen", "Marxwalde", "Schonefeld",
    "Sperenberg", "Altes Lager", "Brand", "Briest", "Holzdorf", "Falkenberg",
    "Finsterwalde",
    # Saxony-Anhalt
    "Stendal", "Gardelegen", "Mahlwinkel", "Zerbst", "Cochstedt", "Hasselfelde",
    "Dessau", "Kothen", "Merseburg", "Allstedt",
    # Saxony and Thuringia
    "Brandis", "Leipzig Mockau", "Obermehler Schlotheim", "Haina", "Bindersleben",
    # Western Poland
    "Szczecin-Goleniow", "Kluczewo", "Chojna", "Makowice", "Sniatowo",
    "Kolobrzeg-Bagicz",
]  # fmt: skip

#: Cut to stock Retribution's largest campaign, about 1,100 aircraft (DM call,
#: 2026-11-29): the rear units go with their bases. Hildesheim, Fritzlar and Tempelhof
#: hold fronts, and Oranienburg holds Berlin's northern SAM sites (without it they bind to
#: Tegel), so those stay as bases and only their squadrons go.
CUT = {
    # NATO army aviation, Lahr, Denmark
    "Wiesbaden", "Mainz Finthen", "Stuttgart", "Lahr", "Giebelstadt", "Gelnhausen",
    "Celle", "Fassberg", "Vaerlose",
    # Pact: the Baltic coast, east Brandenburg, rear helicopter regiments, Poland.
    # Holzdorf stays: the one East German squadron left (DM call, same day).
    "Damgarten", "Laage", "Peenemunde", "Neubrandenburg", "Parchim",
    "Finow", "Werneuchen", "Marxwalde", "Sperenberg", "Briest",
    "Szczecin-Goleniow", "Kluczewo", "Chojna", "Makowice", "Sniatowo",
    "Kolobrzeg-Bagicz",
}  # fmt: skip
BLUE_FIELDS = [f for f in BLUE_FIELDS if f not in CUT]
RED_FIELDS = [f for f in RED_FIELDS if f not in CUT]

#: Helipad fields whose FARP pads Red Tide and Crossing the Rubicon drew (DM ask,
#: 2026-11-29: Retribution has a system for FARPs).
FARP_FIELDS = {"H FRG 20": "blue", "H FRG 09": "blue", "H FRG 12": "blue",
               "Bienenfarm": "red"}  # fmt: skip
#: Northern Guardian's FOBs and road base, with their FARP pads, by 1989 side.
NG_FOBS = {"FOB Schwerin": "red", "FOB Schwaan": "red", "Roadbase Usadel": "red",
           "FOB Fehmarn": "blue"}  # fmt: skip
FARP_SOURCES = [CAMPAIGNS / "red_tide.miz", CAMPAIGNS / "Northern Guardian.miz"]

# --- places ---------------------------------------------------------------------

#: Real towns, (lat, lon), for road corridors, garrisons and IADS nodes.
TOWNS: dict[str, tuple[float, float]] = {
    # West Germany
    "Trier": (49.756, 6.641), "Wittlich": (49.987, 6.889),
    "Kaiserslautern": (49.444, 7.769), "Landstuhl": (49.413, 7.571),
    "Homburg": (49.327, 7.338), "Bad Kreuznach": (49.845, 7.867),
    "Alzey": (49.746, 8.115), "Worms": (49.632, 8.359), "Mainz": (49.993, 8.247),
    "Wiesbaden": (50.082, 8.240), "Frankfurt": (50.110, 8.680),
    "Darmstadt": (49.872, 8.651), "Mannheim": (49.487, 8.466),
    "Heidelberg": (49.398, 8.672), "Karlsruhe": (49.007, 8.404),
    "Rastatt": (48.858, 8.204), "Bruchsal": (49.124, 8.598),
    "Pforzheim": (48.892, 8.694), "Stuttgart": (48.776, 9.183),
    "Offenburg": (48.473, 7.944), "Koblenz": (50.356, 7.594),
    "Mayen": (50.328, 7.222), "Cochem": (50.147, 7.167), "Simmern": (49.982, 7.523),
    "Kirchberg": (49.944, 7.408), "Bonn": (50.737, 7.098), "Cologne": (50.938, 6.960),
    "Duren": (50.804, 6.493), "Dusseldorf": (51.227, 6.774), "Essen": (51.456, 7.012),
    "Dortmund": (51.514, 7.468), "Unna": (51.535, 7.689), "Hamm": (51.680, 7.820),
    "Soest": (51.571, 8.105), "Paderborn": (51.718, 8.757),
    "Bielefeld": (52.030, 8.530), "Herford": (52.115, 8.673),
    "Minden": (52.289, 8.917), "Hameln": (52.103, 9.356), "Hannover": (52.375, 9.732),
    "Hildesheim": (52.150, 9.951), "Salzgitter": (52.150, 10.330),
    "Braunschweig": (52.269, 10.521), "Wolfsburg": (52.423, 10.787),
    "Helmstedt": (52.228, 11.010), "Goslar": (51.906, 10.428),
    "Bad Harzburg": (51.883, 10.562), "Gottingen": (51.541, 9.916),
    "Kassel": (51.312, 9.479), "Witzenhausen": (51.341, 9.857),
    "Eschwege": (51.188, 10.053), "Bad Hersfeld": (50.869, 9.708),
    "Hunfeld": (50.672, 9.767),
    "Fulda": (50.554, 9.678), "Gelnhausen": (50.202, 9.188),
    "Heiligenhafen": (54.370, 10.980), "Oldenburg in Holstein": (54.290, 10.880),
    "Nauen": (52.605, 12.880), "Schluchtern": (50.348, 9.525),
    "Hanau": (50.132, 8.917), "Aschaffenburg": (49.977, 9.153),
    "Wurzburg": (49.792, 9.953), "Veitshochheim": (49.833, 9.882),
    "Kitzingen": (49.736, 10.165), "Bad Kissingen": (50.200, 10.078),
    "Bad Neustadt": (50.322, 10.217), "Mellrichstadt": (50.428, 10.304),
    "Giessen": (50.584, 8.678), "Marburg": (50.810, 8.770), "Alsfeld": (50.751, 9.271),
    "Homberg": (51.030, 9.400), "Diez": (50.371, 8.016), "Celle": (52.625, 10.081),
    "Uelzen": (52.966, 10.559), "Luneburg": (53.249, 10.414),
    "Soltau": (52.986, 9.843), "Walsrode": (52.862, 9.592), "Verden": (52.922, 9.231),
    "Bremen": (53.079, 8.802), "Delmenhorst": (53.051, 8.632),
    "Oldenburg": (53.143, 8.214), "Wildeshausen": (52.894, 8.433),
    "Bremerhaven": (53.540, 8.580), "Bremervorde": (53.484, 9.142),
    "Buxtehude": (53.477, 9.701), "Seedorf": (53.330, 9.240),
    "Hamburg": (53.551, 9.993), "Pinneberg": (53.660, 9.800),
    "Bad Oldesloe": (53.811, 10.374), "Lubeck": (53.866, 10.687),
    "Neumunster": (54.074, 9.984), "Kiel": (54.323, 10.123),
    "Bad Segeberg": (53.940, 10.310), "Lauenburg": (53.373, 10.559),
    "Gifhorn": (52.479, 10.546), "Wittingen": (52.727, 10.737),
    "Bad Kreuznach-Baumholder": (49.616, 7.333), "Pirmasens": (49.201, 7.605),
    "Neheim": (51.450, 7.960), "Siegen": (50.875, 8.024),
    # Denmark
    "Copenhagen": (55.676, 12.568), "Koge": (55.458, 12.182),
    "Naestved": (55.229, 11.760), "Vordingborg": (55.008, 11.911),
    "Nykobing": (54.769, 11.874), "Rodby": (54.695, 11.389),
    "Roskilde": (55.641, 12.080),
    # Berlin
    "West Berlin": (52.500, 13.310), "Spandau": (52.535, 13.200),
    "Karlshorst": (52.482, 13.525), "Berlin TV Tower": (52.521, 13.409),
    # East Germany
    "Schwerin": (53.629, 11.414), "Wismar": (53.893, 11.465),
    "Grevesmuhlen": (53.863, 11.190), "Schonberg": (53.850, 10.930),
    "Gadebusch": (53.703, 11.116), "Boizenburg": (53.381, 10.723),
    "Hagenow": (53.431, 11.188), "Ludwigslust": (53.329, 11.497),
    "Parchim": (53.426, 11.849), "Perleberg": (53.075, 11.860),
    "Salzwedel": (52.854, 11.150), "Gardelegen": (52.525, 11.394),
    "Stendal": (52.600, 11.858), "Tangerhutte": (52.430, 11.810),
    "Wolmirstedt": (52.249, 11.630), "Magdeburg": (52.120, 11.627),
    "Hillersleben": (52.290, 11.480), "Oschersleben": (52.030, 11.230),
    "Halberstadt": (51.896, 11.047), "Wernigerode": (51.835, 10.785),
    "Quedlinburg": (51.790, 11.147), "Aschersleben": (51.756, 11.461),
    "Stassfurt": (51.850, 11.580), "Bernburg": (51.795, 11.738),
    "Kothen": (51.751, 11.970), "Dessau": (51.835, 12.245),
    "Wittenberg": (51.866, 12.649), "Bitterfeld": (51.623, 12.326),
    "Halle": (51.483, 11.970), "Merseburg": (51.355, 11.993),
    "Leipzig": (51.340, 12.375), "Weissenfels": (51.200, 11.970),
    "Naumburg": (51.153, 11.810), "Weimar": (50.980, 11.330),
    "Erfurt": (50.978, 11.030), "Gotha": (50.948, 10.701),
    "Eisenach": (50.975, 10.320), "Bad Salzungen": (50.811, 10.233),
    "Vacha": (50.828, 10.021), "Meiningen": (50.565, 10.418),
    "Suhl": (50.609, 10.693), "Arnstadt": (50.836, 10.947),
    "Ohrdruf": (50.827, 10.733), "Muhlhausen": (51.209, 10.459),
    "Heiligenstadt": (51.377, 10.135), "Nordhausen": (51.502, 10.794),
    "Sangerhausen": (51.473, 11.297), "Eisleben": (51.527, 11.546),
    "Jena": (50.927, 11.589), "Torgau": (51.560, 13.000), "Riesa": (51.310, 13.290),
    "Grimma": (51.240, 12.720), "Wurzen": (51.370, 12.740),
    "Eilenburg": (51.460, 12.630), "Herzberg": (51.690, 13.230),
    "Juterbog": (51.997, 13.073), "Luckenwalde": (52.090, 13.170),
    "Zossen": (52.220, 13.450), "Wunsdorf": (52.170, 13.470),
    "Potsdam": (52.390, 13.065), "Krampnitz": (52.450, 13.060),
    "Brandenburg": (52.412, 12.532), "Rathenow": (52.605, 12.337),
    "Genthin": (52.405, 12.160), "Burg": (52.270, 11.855),
    "Altengrabow": (52.180, 12.170), "Zerbst": (51.967, 12.085),
    "Belzig": (52.140, 12.590), "Lubben": (51.940, 13.890),
    "Luckau": (51.850, 13.710), "Finsterwalde": (51.630, 13.710),
    "Lubbenau": (51.860, 13.970), "Konigs Wusterhausen": (52.300, 13.630),
    "Furstenwalde": (52.360, 14.060), "Strausberg": (52.580, 13.880),
    "Bad Freienwalde": (52.790, 14.030), "Eberswalde": (52.830, 13.820),
    "Bernau": (52.680, 13.590), "Oranienburg": (52.755, 13.237),
    "Kremmen": (52.760, 13.030), "Neuruppin": (52.925, 12.805),
    "Kyritz": (52.940, 12.390), "Wittstock": (53.160, 12.485),
    "Pritzwalk": (53.150, 12.180), "Mirow": (53.270, 12.810),
    "Neustrelitz": (53.360, 13.070), "Furstenberg": (53.180, 13.140),
    "Vogelsang": (52.990, 13.330), "Templin": (53.120, 13.500),
    "Prenzlau": (53.316, 13.860), "Pasewalk": (53.505, 13.990),
    "Eggesin": (53.680, 14.080), "Anklam": (53.857, 13.689),
    "Wolgast": (54.050, 13.770), "Greifswald": (54.093, 13.387),
    "Stralsund": (54.309, 13.080), "Ribnitz": (54.240, 12.440),
    "Rostock": (54.088, 12.140), "Bad Doberan": (54.100, 11.900),
    "Gustrow": (53.792, 12.170), "Teterow": (53.775, 12.570),
    "Demmin": (53.905, 13.040), "Malchin": (53.740, 12.760),
    "Waren": (53.520, 12.680), "Neubrandenburg": (53.557, 13.261),
    "Altentreptow": (53.690, 13.250), "Schwedt": (53.060, 14.280),
    "Angermunde": (53.010, 14.000), "Gartz": (53.210, 14.390),
    "Penkun": (53.300, 14.240), "Dresden": (51.050, 13.740),
    # Western Poland
    "Szczecin": (53.430, 14.550), "Goleniow": (53.560, 14.830),
    "Stargard": (53.336, 15.050), "Ploty": (53.800, 15.270),
    "Gryfice": (53.917, 15.200), "Kolobrzeg": (54.176, 15.580),
    "Kamien Pomorski": (53.970, 14.770), "Wolin": (53.840, 14.610),
    "Chojna": (52.960, 14.430), "Cedynia": (52.880, 14.200),
    "Pyrzyce": (53.140, 14.890),
}  # fmt: skip

#: (from, to, towns in driving order). Every pair is one M-113 route.
ROADS: list[tuple[str, str, list[str]]] = [
    # NATO: the Eifel and the Palatinate
    ("Bitburg", "Spangdahlem", []),
    ("Spangdahlem", "Hahn", ["Wittlich", "Kirchberg"]),
    ("Spangdahlem", "Ramstein", ["Trier", "Homburg", "Landstuhl"]),
    ("Ramstein", "Zweibrucken", ["Landstuhl", "Homburg"]),
    ("Ramstein", "Sembach", ["Kaiserslautern"]),
    ("Hahn", "Buchel", ["Kirchberg", "Cochem"]),
    ("Buchel", "Mendig", ["Mayen"]),
    ("Mendig", "Cologne", ["Koblenz", "Bonn"]),
    ("Cologne", "Norvenich", ["Duren"]),
    ("Cologne", "Dusseldorf", []),
    ("Hahn", "Pferdsfeld", ["Simmern"]),
    ("Pferdsfeld", "Mainz Finthen", ["Bad Kreuznach"]),
    ("Sembach", "Mainz Finthen", ["Alzey"]),
    ("Mainz Finthen", "Wiesbaden", ["Mainz"]),
    ("Wiesbaden", "Frankfurt", []),
    ("Sembach", "Heidelberg", ["Worms", "Mannheim"]),
    ("Heidelberg", "Frankfurt", ["Darmstadt"]),
    ("Heidelberg", "Stuttgart", ["Bruchsal", "Pforzheim"]),
    ("Stuttgart", "Baden-Soellingen", ["Pforzheim", "Karlsruhe", "Rastatt"]),
    ("Baden-Soellingen", "Lahr", ["Offenburg"]),
    ("Frankfurt", "Langenselbold", ["Hanau"]),
    ("Langenselbold", "Gelnhausen", []),
    ("Gelnhausen", "Fulda", ["Schluchtern"]),
    ("Frankfurt", "Giebelstadt", ["Aschaffenburg", "Wurzburg"]),
    ("Giebelstadt", "Schweinfurt", ["Kitzingen"]),
    ("Frankfurt", "Fritzlar", ["Giessen", "Marburg"]),
    ("Fulda", "Fritzlar", ["Bad Hersfeld", "Homberg"]),
    # NATO: the north
    ("Dusseldorf", "Gutersloh", ["Essen", "Dortmund", "Hamm"]),
    ("Fritzlar", "Gutersloh", ["Kassel", "Paderborn"]),
    ("Fritzlar", "Hildesheim", ["Kassel", "Gottingen"]),
    ("Gutersloh", "Buckeburg", ["Bielefeld", "Herford", "Minden"]),
    ("Buckeburg", "Wunstorf", []),
    ("Wunstorf", "Hannover", []),
    ("Hannover", "Hildesheim", []),
    ("Hildesheim", "Braunschweig", ["Salzgitter"]),
    ("Hannover", "Celle", []),
    ("Celle", "Fassberg", []),
    ("Fassberg", "Uelzen", []),
    ("Uelzen", "Luneburg", []),
    ("Luneburg", "Hamburg", []),
    ("Hamburg", "Uetersen", ["Pinneberg"]),
    ("Hamburg", "Lubeck", ["Bad Oldesloe"]),
    ("Lubeck", "Kiel", ["Bad Segeberg", "Neumunster"]),
    ("Hannover", "Bremen", ["Walsrode", "Verden"]),
    ("Bremen", "Hamburg", ["Bremervorde", "Buxtehude"]),
    ("Bremen", "Nordholz", ["Bremerhaven"]),
    ("Bremen", "Oldenburg", ["Delmenhorst"]),
    ("Oldenburg", "Ahlhorn", []),
    # Denmark and West Berlin
    ("Kastrup", "Vaerlose", ["Copenhagen"]),
    ("Kastrup", "Avno", ["Koge", "Naestved"]),
    ("Avno", "Lolland-Falster", ["Vordingborg", "Nykobing"]),
    ("Tegel", "Tempelhof", []),
    ("Tempelhof", "Gatow", []),
    # FARP fields and Northern Guardian's FOBs
    ("H FRG 12", "Lubeck", []),
    ("Braunschweig", "H FRG 09", ["Wolfsburg"]),
    ("Hildesheim", "H FRG 20", ["Goslar", "Bad Harzburg"]),
    ("Lubeck", "FOB Fehmarn", ["Oldenburg in Holstein", "Heiligenhafen"]),
    ("Bienenfarm", "Oranienburg", ["Nauen", "Kremmen"]),
    ("FOB Schwerin", "Pinnow", []),
    ("FOB Schwaan", "Laage", []),
    ("Roadbase Usadel", "Neubrandenburg", []),
    # Pact: Mecklenburg and Pomerania
    ("Wismar", "Pinnow", []),
    ("Pinnow", "Parchim", []),
    ("Wismar", "Laage", ["Bad Doberan", "Rostock"]),
    ("Laage", "Damgarten", ["Rostock", "Ribnitz"]),
    ("Damgarten", "Barth", []),
    ("Damgarten", "Tutow", ["Stralsund", "Greifswald"]),
    ("Laage", "Tutow", ["Teterow", "Demmin"]),
    ("Tutow", "Peenemunde", ["Anklam", "Wolgast"]),
    ("Peenemunde", "Garz", []),
    ("Tutow", "Neubrandenburg", ["Altentreptow"]),
    ("Neubrandenburg", "Dedelow", ["Prenzlau"]),
    ("Neubrandenburg", "Larz", ["Neustrelitz", "Mirow"]),
    ("Larz", "Wittstock", []),
    ("Parchim", "Larz", ["Waren"]),
    ("Parchim", "Kammermark", ["Pritzwalk"]),
    ("Kammermark", "Wittstock", []),
    ("Wittstock", "Neuruppin", []),
    ("Neubrandenburg", "Templin", ["Neustrelitz", "Furstenberg"]),
    ("Templin", "Dedelow", ["Prenzlau"]),
    ("Templin", "Finow", ["Eberswalde"]),
    # Pact: Brandenburg
    ("Neuruppin", "Oranienburg", ["Kremmen"]),
    ("Oranienburg", "Finow", ["Bernau", "Eberswalde"]),
    ("Finow", "Werneuchen", []),
    ("Werneuchen", "Marxwalde", ["Strausberg"]),
    ("Werneuchen", "Schonefeld", ["Bernau", "Karlshorst"]),
    ("Schonefeld", "Sperenberg", ["Zossen"]),
    ("Sperenberg", "Altes Lager", ["Luckenwalde", "Juterbog"]),
    ("Sperenberg", "Brand", ["Wunsdorf", "Lubben"]),
    ("Brand", "Finsterwalde", ["Luckau"]),
    ("Finsterwalde", "Falkenberg", []),
    ("Falkenberg", "Holzdorf", ["Herzberg"]),
    ("Holzdorf", "Altes Lager", ["Juterbog"]),
    ("Schonefeld", "Briest", ["Potsdam", "Brandenburg"]),
    ("Briest", "Zerbst", ["Belzig"]),
    ("Briest", "Mahlwinkel", ["Genthin", "Burg"]),
    # Pact: Saxony-Anhalt, Saxony, Thuringia
    ("Kammermark", "Stendal", ["Perleberg"]),
    ("Stendal", "Gardelegen", []),
    ("Stendal", "Mahlwinkel", ["Tangerhutte"]),
    ("Mahlwinkel", "Cochstedt", ["Wolmirstedt", "Magdeburg"]),
    ("Cochstedt", "Hasselfelde", ["Quedlinburg"]),
    ("Cochstedt", "Kothen", ["Stassfurt", "Bernburg"]),
    ("Zerbst", "Dessau", []),
    ("Dessau", "Kothen", []),
    ("Kothen", "Merseburg", ["Halle"]),
    ("Merseburg", "Leipzig Mockau", ["Leipzig"]),
    ("Leipzig Mockau", "Brandis", []),
    ("Brandis", "Falkenberg", ["Wurzen", "Torgau"]),
    ("Dessau", "Holzdorf", ["Wittenberg"]),
    ("Merseburg", "Allstedt", ["Sangerhausen"]),
    ("Allstedt", "Bindersleben", ["Weimar"]),
    ("Obermehler Schlotheim", "Bindersleben", []),
    ("Haina", "Bindersleben", ["Gotha"]),
    # Pact: western Poland
    ("Garz", "Szczecin-Goleniow", ["Wolin"]),
    ("Dedelow", "Szczecin-Goleniow", ["Penkun", "Szczecin"]),
    ("Marxwalde", "Chojna", ["Bad Freienwalde", "Cedynia"]),
    ("Chojna", "Kluczewo", ["Pyrzyce", "Stargard"]),
    ("Szczecin-Goleniow", "Kluczewo", ["Stargard"]),
    ("Szczecin-Goleniow", "Sniatowo", ["Kamien Pomorski"]),
    ("Kluczewo", "Makowice", ["Ploty"]),
    ("Makowice", "Kolobrzeg-Bagicz", ["Gryfice"]),
    # The eight fronts: each corps sector's main road across the border
    ("Lubeck", "Wismar", ["Schonberg", "Grevesmuhlen"]),  # LANDJUT
    ("Luneburg", "Pinnow", ["Lauenburg", "Boizenburg", "Hagenow", "Schwerin"]),
    ("Uelzen", "Gardelegen", ["Wittingen", "Salzwedel"]),  # I (NL) Corps
    ("Braunschweig", "Mahlwinkel", ["Helmstedt", "Magdeburg"]),  # I (GE) Corps
    ("Hildesheim", "Cochstedt", ["Goslar", "Halberstadt"]),  # I (BR) Corps
    ("Fritzlar", "Obermehler Schlotheim", ["Kassel", "Eschwege", "Muhlhausen"]),
    ("Fulda", "Haina", ["Hunfeld", "Vacha", "Bad Salzungen", "Eisenach"]),  # V Corps
    (
        "Schweinfurt",
        "Bindersleben",
        ["Bad Neustadt", "Mellrichstadt", "Meiningen", "Suhl", "Arnstadt"],
    ),  # VII Corps
    ("Tempelhof", "Schonefeld", []),  # Berlin
]

#: The roads that replace the cut bases' links.
REROUTES: list[tuple[str, str, list[str]]] = [
    ("Pferdsfeld", "Frankfurt", ["Bad Kreuznach", "Mainz", "Wiesbaden"]),
    ("Heidelberg", "Baden-Soellingen", ["Bruchsal", "Karlsruhe", "Rastatt"]),
    # Fulda's Frankfurt-Fulda rail line needs a road between the same two bases, or
    # the map's supply-route layer raises (front_is_active) and the game never loads.
    ("Frankfurt", "Fulda", ["Hanau", "Gelnhausen", "Schluchtern"]),
    ("Frankfurt", "Schweinfurt", ["Aschaffenburg", "Wurzburg", "Kitzingen"]),
    ("Hannover", "Uelzen", ["Celle"]),
    ("FOB Schwaan", "Barth", ["Rostock", "Ribnitz"]),
    ("Barth", "Tutow", ["Stralsund", "Greifswald"]),
    ("FOB Schwaan", "Tutow", ["Gustrow", "Teterow", "Demmin"]),
    ("Wismar", "FOB Schwaan", ["Bad Doberan"]),
    ("Tutow", "Garz", ["Anklam", "Wolgast"]),
    ("Tutow", "Roadbase Usadel", ["Altentreptow", "Neubrandenburg"]),
    ("Roadbase Usadel", "Dedelow", ["Prenzlau"]),
    ("Roadbase Usadel", "Larz", ["Neustrelitz", "Mirow"]),
    ("Roadbase Usadel", "Templin", ["Neustrelitz", "Furstenberg"]),
    ("Pinnow", "Kammermark", ["Parchim", "Pritzwalk"]),
    ("Pinnow", "Larz", ["Parchim", "Waren"]),
    ("Templin", "Schonefeld", ["Eberswalde", "Bernau", "Karlshorst"]),
    ("Neuruppin", "Bienenfarm", ["Kremmen", "Nauen"]),
    ("Bienenfarm", "Zerbst", ["Brandenburg", "Belzig"]),
    ("Bienenfarm", "Mahlwinkel", ["Brandenburg", "Genthin", "Burg"]),
    ("Schonefeld", "Altes Lager", ["Zossen", "Luckenwalde", "Juterbog"]),
    ("Schonefeld", "Brand", ["Konigs Wusterhausen", "Lubben"]),
]
ROADS = [r for r in ROADS if r[0] not in CUT and r[1] not in CUT] + REROUTES

#: (from, to, waypoints as (lat, lon)): HandyWind sea lanes.
SEA_LANES: list[tuple[str, str, list[tuple[float, float]]]] = [
    ("Kiel", "Lolland-Falster", [(54.48, 10.30), (54.60, 11.00)]),
    ("Kastrup", "Bornholm", [(55.50, 12.90), (55.25, 14.00)]),
]

#: Fulda Gap 1985's probed rail lines (2026-10-24), drawn again as they are.
RAIL_FROM_FULDA = ("Frankfurt-Fulda Rail", "Frankfurt-Fritzlar Rail")

# --- garrisons: division headquarters, summer 1989 -------------------------------

#: (side, label, town). Armor-group markers; the faction fills them.
GARRISONS = [
    # Group of Soviet Forces in Germany
    ("red", "16 GTD", "Neustrelitz"), ("red", "21 MRD", "Perleberg"),
    ("red", "94 GMRD", "Schwerin"), ("red", "207 MRD", "Stendal"),
    ("red", "7 GTD", "Dessau"), ("red", "10 GTD", "Altengrabow"),
    ("red", "12 GTD", "Neuruppin"), ("red", "47 GTD", "Hillersleben"),
    ("red", "27 GMRD", "Halle"), ("red", "39 GMRD", "Ohrdruf"),
    ("red", "57 GMRD", "Naumburg"), ("red", "79 GTD", "Jena"),
    ("red", "25 TD", "Vogelsang"), ("red", "32 GTD", "Juterbog"),
    ("red", "35 MRD", "Krampnitz"), ("red", "90 GTD", "Bernau"),
    ("red", "9 TD", "Riesa"), ("red", "20 GMRD", "Grimma"),
    ("red", "6 GMRB", "Karlshorst"),
    # Nationale Volksarmee
    ("red", "NVA 1 MSD", "Potsdam"), ("red", "NVA 4 MSD", "Erfurt"),
    ("red", "NVA 8 MSD", "Gadebusch"), ("red", "NVA 9 PD", "Eggesin"),
    ("red", "NVA 11 MSD", "Weissenfels"),
    # NATO
    ("blue", "6 PzGrenDiv", "Neumunster"), ("blue", "3 PzDiv", "Buxtehude"),
    ("blue", "1 PzDiv", "Hannover"), ("blue", "11 PzGrenDiv", "Oldenburg"),
    ("blue", "7 PzDiv", "Unna"), ("blue", "2 PzGrenDiv", "Kassel"),
    ("blue", "5 PzDiv", "Diez"), ("blue", "12 PzDiv", "Veitshochheim"),
    ("blue", "1 (BR) Armd Div", "Verden"), ("blue", "3 (BR) Armd Div", "Soest"),
    ("blue", "4 (BR) Armd Div", "Herford"), ("blue", "41 (NL) Armd Bde", "Seedorf"),
    ("blue", "16 (BE) Armd Div", "Neheim"), ("blue", "17 (BE) Armd Bde", "Siegen"),
    ("blue", "3 (US) Armd Div", "Frankfurt"), ("blue", "8 (US) Inf Div", "Bad Kreuznach"),
    ("blue", "11 ACR", "Fulda"), ("blue", "3 (US) Inf Div", "Wurzburg"),
    ("blue", "Berlin Brigade", "West Berlin"), ("blue", "4 CMBG", "Offenburg"),
]  # fmt: skip

# --- IADS nodes beyond the two campaigns' own -----------------------------------

#: (kind, label, town). kind: hq, comms, power.
IADS_NODES = [
    # S3ntry's template has the air-defense HQs; these are the army ones it lacks.
    ("hq", "GSFG-Wunsdorf", "Wunsdorf"),
    ("hq", "2GTA-Furstenberg", "Furstenberg"),
    ("comms", "Berlin", "Berlin TV Tower"),
    ("comms", "Rostock", "Rostock"),
    ("comms", "Schwerin", "Schwerin"),
    ("comms", "Magdeburg", "Magdeburg"),
    ("comms", "Potsdam", "Potsdam"),
    ("comms", "Stendal", "Stendal"),
    ("comms", "Juterbog", "Juterbog"),
    ("comms", "Szczecin", "Szczecin"),
    ("power", "Lubbenau", "Lubbenau"),
    ("power", "Rostock", "Rostock"),
]

#: Ammunition depots and factories, (side, kind, town).
ECONOMY = [
    ("blue", "factory", "Essen"), ("blue", "factory", "Hamburg"),
    ("blue", "factory", "Frankfurt"), ("blue", "factory", "Stuttgart"),
    ("red", "factory", "Magdeburg"), ("red", "factory", "Halle"),
    ("red", "factory", "Brandenburg"), ("red", "factory", "Rostock"),
    ("red", "factory", "Szczecin"),
]  # fmt: skip


# --- helpers --------------------------------------------------------------------


def _xy(terrain: Any, lat: float, lon: float) -> tuple[float, float]:
    p = Point.from_latlng(LatLng(lat, lon), terrain)
    return (p.x, p.y)


def _read_mission(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as z:
        return loads(z.read("mission").decode("utf-8"))["mission"]


def _strings(node: Any) -> Iterable[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)


def _site_kind(types: Iterable[str]) -> Optional[str]:
    t = set(types)
    if "S-200_Launcher" in t:
        return "SA-5"
    if "S_75M_Volhov" in t:
        return "SA-2"
    if "5p73 s-125 ln" in t:
        return "SA-3"
    if "Kub 2P25 ln" in t:
        return "SA-6"
    if "Osa 9A33 ln" in t:
        return "SA-8"
    if "Hawk ln" in t:
        return "Hawk"
    if "Patriot ln" in t:
        return "Patriot"
    if "Roland ADS" in t:
        return "Roland"
    if "rapier_fsa_launcher" in t:
        return "Rapier"
    if t & {"ZSU-23-4 Shilka", "S-60_Type59_Artillery", "KS-19", "ZU-23 Emplacement"}:
        return "AAA"
    if t & {"p-19 s-125 sr", "RLS_19J6", "FPS-117 Dome", "FPS-117", "Roland Radar",
            "1L13 EWR", "55G6 EWR", "Hawk sr"}:  # fmt: skip
        return "EWR"
    return None


#: Template support trucks that are not part of a site (S3ntry's "SPT" groups).
SUPPORT_ONLY = {"M 818", "Soldier stinger", "Ural-375", "Ural-4320T", "GAZ-66",
                "KAMAZ Truck", "ZiL-131 APA-80", "UAZ-469", "Hummer"}  # fmt: skip


#: The NVA's one S-300PMU, 43rd SAM Brigade, 1989: at or beside the Retschow S-75 site.
RETSCHOW = (54.05, 11.87)
_RETSCHOW_POINT = Point.from_latlng(LatLng(*RETSCHOW), GermanyColdWar())
RETSCHOW_XY = (_RETSCHOW_POINT.x, _RETSCHOW_POINT.y)


def _near_xy(
    unit: dict[str, Any], xy: tuple[float, float], within_m: float = 4000
) -> bool:
    return math.hypot(unit["x"] - xy[0], unit["y"] - xy[1]) < within_m


def template_sites(path: Path, flagged_only_ok: bool) -> list[dict[str, Any]]:
    """Every SAM, AAA and EWR group of a template, as units with positions."""
    mission = _read_mission(path)
    nav = []
    for coalition in mission["coalition"].values():
        for p in (coalition.get("nav_points") or {}).values():
            comment = str(p.get("comment", ""))
            nav.append((p["x"], p["y"], "missing in DCS" in comment))
    sites = []
    for side, coalition in mission["coalition"].items():
        for country in (coalition.get("country") or {}).values():
            for group in (country.get("vehicle") or {}).get("group", {}).values():
                units = list(group["units"].values())
                types = [u["type"] for u in units]
                if set(types) <= SUPPORT_ONLY:
                    continue
                kind = _site_kind(types)
                if kind is None:
                    continue
                first = units[0]
                if flagged_only_ok and nav:
                    nx, ny, missing = min(
                        nav,
                        key=lambda n: (n[0] - first["x"]) ** 2
                        + (n[1] - first["y"]) ** 2,
                    )
                    # Retschow has no revetment in DCS, but the 1989 SA-10 stood there
                    # and needs none.
                    if (
                        missing
                        and math.hypot(nx - first["x"], ny - first["y"]) < 3000
                        and not (kind == "SA-2" and _near_xy(first, RETSCHOW_XY))
                    ):
                        continue
                sites.append(
                    {
                        "side": side,
                        "name": str(group["name"]),
                        "kind": kind,
                        "units": [
                            {
                                "type": u["type"],
                                "x": u["x"],
                                "y": u["y"],
                                "heading": u.get("heading", 0.0),
                            }
                            for u in units
                            if u["type"] not in SUPPORT_ONLY
                        ],
                    }
                )
    return sites


def template_command_centres(path: Path, side: str) -> list[tuple[str, dict[str, Any]]]:
    """A template's command-centre statics, labelled from their map point's unit line."""
    mission = _read_mission(path)
    nav = [
        (p["x"], p["y"], str(p.get("comment", "")))
        for c in mission["coalition"].values()
        for p in (c.get("nav_points") or {}).values()
    ]
    out = []
    coalition = mission["coalition"][side]
    for country in (coalition.get("country") or {}).values():
        for group in (country.get("static") or {}).get("group", {}).values():
            u = list(group["units"].values())[0]
            if u["type"] != ".Command Center":
                continue
            _, _, comment = min(
                nav, key=lambda n: (n[0] - u["x"]) ** 2 + (n[1] - u["y"]) ** 2
            )
            units = [ln[2:] for ln in comment.splitlines() if ln.startswith("* ")]
            label = units[0] if units else str(group["name"])
            label = label.split(" | ")[-1].replace(".", "").replace(" ", "")
            label = "".join(ch for ch in label if ch.isascii())[:24]
            out.append(
                (label, {"x": u["x"], "y": u["y"], "heading": u.get("heading", 0.0)})
            )
    return out


def _vehicle_type(type_id: str) -> Any:
    return vehicles.vehicle_map[type_id]


def _static_type(type_id: str) -> Any:
    for table in (
        statics.fortification_map,
        statics.warehouse_map,
        statics.groundobject_map,
        statics.cargo_map,
    ):
        if type_id in table:
            return table[type_id]
    raise KeyError(type_id)


def add_site(
    mission: Mission, country: Any, name: str, units: list[dict[str, Any]]
) -> None:
    terrain = mission.terrain
    first = units[0]
    group = mission.vehicle_group(
        country,
        name,
        _vehicle_type(first["type"]),
        Point(first["x"], first["y"], terrain),
        heading=math.degrees(first["heading"]),
    )
    for u in units[1:]:
        unit = mission.vehicle(
            name + f" #{len(group.units) + 1}", _vehicle_type(u["type"])
        )
        unit.position = Point(u["x"], u["y"], terrain)
        unit.heading = math.degrees(u["heading"])
        group.add_unit(unit)


# --- the SA-10 swaps ------------------------------------------------------------

SA10_LAUNCHER = "S-300PS 5P85C ln"
SA10_LAUNCHER_B = "S-300PS 5P85D ln"
#: Drawn radar -> the SA-10's radar for that spot.
SA10_RADAR_FOR = {
    "RPC_5N62V": "S-300PS 40B6M tr",
    "SNR_75V": "S-300PS 40B6M tr",
    "RLS_19J6": "S-300PS 64H6E sr",
    "p-19 s-125 sr": "S-300PS 40B6MD sr",
}
SA10_LAUNCHERS = {"S-200_Launcher", "S_75M_Volhov"}


def as_sa10(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """An SA-10 on a drawn S-200 or S-75 site: a launcher on every pad."""
    out = []
    pads = [u for u in units if u["type"] in SA10_LAUNCHERS]
    radars = [u for u in units if u["type"] in SA10_RADAR_FOR]
    for u in radars:
        out.append(dict(u, type=SA10_RADAR_FOR[u["type"]]))
    if not any(u["type"] == "S-300PS 40B6M tr" for u in out) and radars:
        out.append(dict(radars[0], type="S-300PS 40B6M tr", x=radars[0]["x"] + 60))
    if not any(u["type"] == "S-300PS 64H6E sr" for u in out) and radars:
        out.append(dict(radars[0], type="S-300PS 64H6E sr", x=radars[0]["x"] - 120))
    cx = sum(u["x"] for u in radars) / max(1, len(radars))
    cy = sum(u["y"] for u in radars) / max(1, len(radars))
    out.append({"type": "S-300PS 54K6 cp", "x": cx + 40, "y": cy + 80, "heading": 0.0})
    # A battalion has 12 launchers; Northern Shield's Magdeburg pads number 18.
    for i, pad in enumerate(pads[:12]):
        launcher = SA10_LAUNCHER if i % 3 == 0 else SA10_LAUNCHER_B
        out.append(dict(pad, type=launcher))
    # Radars first: the loader reads a site's position from its first unit.
    return out


def as_sa2(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """An SA-2 on a drawn S-200 site, as Fulda's Eckolstadt (DM call, 2026-10-24)."""
    out = []
    for u in units:
        if u["type"] == "S-200_Launcher":
            out.append(dict(u, type="S_75M_Volhov"))
        elif u["type"] == "RPC_5N62V":
            out.append(dict(u, type="SNR_75V"))
        elif u["type"] in ("p-19 s-125 sr", "RLS_19J6"):
            out.append(dict(u, type="p-19 s-125 sr"))
    return out


#: The S-200 sites by their first unit's place (lat, lon), and what each becomes.
SA5_FATE = [
    ((54.033, 12.385), "SA-10", "Sanitz"),
    ((52.975, 13.221), "SA-5", "Badingen"),
    ((52.160, 12.032), "SA-10", "Magdeburg"),
    ((51.050, 11.623), "SA-2", "Eckolstadt"),
]


def _near(
    terrain: Any,
    units: list[dict[str, Any]],
    latlon: tuple[float, float],
    within_m: float,
) -> bool:
    x, y = _xy(terrain, *latlon)
    return any(math.hypot(u["x"] - x, u["y"] - y) < within_m for u in units)


# --- which side of the 1989 border ----------------------------------------------

BLUE_COUNTRIES = {"Germany", "Denmark"}
RED_COUNTRIES = {"GDR", "Poland"}


def border_sides(terrain: Any, s3ntry: Path) -> Any:
    """A function (x, y) -> "blue", "red" or None, by the 1989 borders.

    West Berlin is S3ntry's drawn border line; the terrain border file has the GDR
    whole.
    """
    import yaml
    from shapely.geometry import Point as SPoint
    from shapely.geometry import Polygon

    raw = yaml.safe_load(
        (REPO / "resources" / "borders" / "germany.yaml").read_text(encoding="utf-8")
    )
    zones = [(z["country"], Polygon(z["border"])) for z in raw["zones"]]
    west_berlin = None
    for layer in _read_mission(s3ntry)["drawings"]["layers"].values():
        for obj in (layer.get("objects") or {}).values():
            if obj.get("name") == "BORDER - West Berlin":
                west_berlin = Polygon(
                    [
                        (obj["mapX"] + p["x"], obj["mapY"] + p["y"])
                        for p in obj["points"].values()
                    ]
                )
    assert west_berlin is not None, "S3ntry's West Berlin border line is missing"

    def side(x: float, y: float) -> Optional[str]:
        point = SPoint(x, y)
        if west_berlin.contains(point):
            return "blue"
        for country, polygon in zones:
            if polygon.contains(point):
                if country in BLUE_COUNTRIES:
                    return "blue"
                if country in RED_COUNTRIES:
                    return "red"
                return None
        return None

    return side


def drop_cross_border_scenery(
    zones: list[Any], owned: list[tuple[float, float, str]], side_of: Any
) -> list[Any]:
    from game.scenery_group import SceneryGroup

    dropped: set[int] = set()
    for zone in zones:
        if not SceneryGroup.is_blue(zone):
            continue
        x, y = zone.position.x, zone.position.y
        _, _, nearest = min(owned, key=lambda o: (o[0] - x) ** 2 + (o[1] - y) ** 2)
        where = side_of(x, y)
        if where is not None and where != nearest:
            dropped.add(id(zone))
            for child in zones:
                if SceneryGroup.is_white(child) and (
                    math.hypot(child.position.x - x, child.position.y - y)
                    <= zone.radius
                ):
                    dropped.add(id(child))
    return [z for z in zones if id(z) not in dropped]


# --- the build ------------------------------------------------------------------


def drawn_groups(path: Path) -> list[dict[str, Any]]:
    """Every vehicle and static group of a campaign .miz except its roads and lanes."""
    mission = _read_mission(path)
    groups = []
    for side, coalition in mission["coalition"].items():
        for country in (coalition.get("country") or {}).values():
            for cat in ("vehicle", "static"):
                for group in (country.get(cat) or {}).get("group", {}).values():
                    units = list(group["units"].values())
                    if units[0]["type"] in ("M-113", "Train"):
                        continue
                    groups.append(
                        {
                            "side": side,
                            "cat": cat,
                            "name": str(group["name"]),
                            "units": [
                                {
                                    "type": u["type"],
                                    "x": u["x"],
                                    "y": u["y"],
                                    "heading": u.get("heading", 0.0),
                                }
                                for u in units
                            ],
                        }
                    )
    return groups


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--s3ntry", type=Path, default=S3NTRY_MIZ)
    parser.add_argument("--carsten", type=Path, default=CARSTEN_MIZ)
    parser.add_argument("--out", type=Path, default=DST)
    parser.add_argument(
        "--no-placement", action="store_true", help="skip the placed markers"
    )
    args = parser.parse_args(argv)
    if args.out.exists() and not args.force:
        raise SystemExit(
            f"Refusing to overwrite {args.out.name}: once the DM saves it in the Mission"
            " Editor it is the record. Pass --force to rebuild from these tables."
        )

    m = Mission()
    m.load_file(str(BASE_MIZ))
    terrain = m.terrain
    assert isinstance(terrain, GermanyColdWar)

    # 1) Ownership. Red points carry the invert flag; neutral fields never spawn.
    blue = set(BLUE_FIELDS) | {f for f, s in FARP_FIELDS.items() if s == "blue"}
    red = set(RED_FIELDS) | {f for f, s in FARP_FIELDS.items() if s == "red"}
    names = {ap.name for ap in terrain.airport_list()}
    assert blue <= names and red <= names, (blue | red) - names
    for ap in terrain.airport_list():
        if ap.name in blue:
            ap.set_blue()
            ap.unlimited_aircrafts = False
        elif ap.name in red:
            ap.set_red()
            ap.unlimited_aircrafts = True
        else:
            ap.set_neutral()
            ap.unlimited_aircrafts = False
            ap.dynamic_spawn = False

    cjtf_blue = m.country("Combined Joint Task Forces Blue")
    cjtf_red = m.country("Combined Joint Task Forces Red")
    for c in (cjtf_blue, cjtf_red):
        c.vehicle_group.clear()
        c.static_group.clear()
        c.ship_group.clear()
        c.plane_group.clear()
        c.helicopter_group.clear()
    # Red Tide's scenery target zones stay. Its CP influence zones (the red circles)
    # bind objectives to its own bases, so they go, as on Fulda.
    from game.controlpoint_influenceradius import ControlPointInfluenceRadius

    m.triggers._zones = [
        z for z in m.triggers._zones if not ControlPointInfluenceRadius.is_red(z)
    ]
    # A scenery set binds to the nearest base. One on the far side of the border
    # from it (East Berlin's plants next to Tempelhof) would hand red's targets to
    # blue, so it goes.
    side_of = border_sides(terrain, args.s3ntry)
    fob_groups = {
        g["name"]: g
        for g in drawn_groups(CAMPAIGNS / "Northern Guardian.miz")
        if g["name"] in NG_FOBS
    }
    assert set(fob_groups) == set(NG_FOBS), set(NG_FOBS) - set(fob_groups)
    blue |= {f for f, s in NG_FOBS.items() if s == "blue"}
    red |= {f for f, s in NG_FOBS.items() if s == "red"}
    base_xy = {
        ap.name: (ap.position.x, ap.position.y)
        for ap in terrain.airport_list()
        if ap.name in blue or ap.name in red
    }
    base_xy |= {
        n: (g["units"][0]["x"], g["units"][0]["y"]) for n, g in fob_groups.items()
    }
    owned = [(x, y, "blue" if n in blue else "red") for n, (x, y) in base_xy.items()]
    m.triggers._zones = drop_cross_border_scenery(m.triggers._zones, owned, side_of)

    country_for = {"blue": cjtf_blue, "red": cjtf_red}
    taken_sites: list[tuple[str, float, float]] = []
    used_names: set[str] = set()

    def unique(name: str) -> str:
        base, n = name, 2
        while name in used_names:
            name, n = f"{base} {n}", n + 1
        used_names.add(name)
        return name

    def site_taken(kind: str, x: float, y: float) -> bool:
        # A Patriot beside a Hawk is two sites; the same SAM twice is one.
        return any(
            k == kind and math.hypot(x - tx, y - ty) < SAME_SITE_M
            for k, tx, ty in taken_sites
        )

    cross_border: list[str] = []

    def nearest_side(x: float, y: float) -> str:
        return min(owned, key=lambda o: (o[0] - x) ** 2 + (o[1] - y) ** 2)[2]

    def wrong_side(x: float, y: float) -> bool:
        """An object binds to the nearest base; one across the border would change sides."""
        _, _, nearest = min(owned, key=lambda o: (o[0] - x) ** 2 + (o[1] - y) ** 2)
        where = side_of(x, y)
        return where is not None and where != nearest

    def place_site(
        side: str, name: str, kind: str, units: list[dict[str, Any]]
    ) -> None:
        first = units[0]
        # The S-200 swaps, and Retschow's SA-2.
        if kind == "SA-5":
            fate = min(
                SA5_FATE,
                key=lambda f: math.dist(_xy(terrain, *f[0]), (first["x"], first["y"])),
            )
            if math.dist(_xy(terrain, *fate[0]), (first["x"], first["y"])) < 5000:
                kind, place = fate[1], fate[2]
                if kind == "SA-10":
                    units = as_sa10(units)
                elif kind == "SA-2":
                    units = as_sa2(units)
                name = f"FIXED {kind} {place}"
        elif kind == "SA-2" and _near(terrain, units, RETSCHOW, 4000):
            units, kind, name = as_sa10(units), "SA-10", "FIXED SA-10 Retschow"
        if site_taken(kind, first["x"], first["y"]):
            return
        if wrong_side(first["x"], first["y"]):
            cross_border.append(name)
            return
        taken_sites.append((kind, first["x"], first["y"]))
        add_site(m, country_for[side], unique(name), units)

    # 2) Fulda's and Northern Shield's drawn objects, as the DM left them. Their SA-5
    #    site at Magdeburg is swapped like the template's.
    carried = 0
    for path, prefix in ((FULDA_MIZ, "CF85"), (SHIELD_MIZ, "NS88")):
        for g in drawn_groups(path):
            first = g["units"][0]
            lat_lon = Point(first["x"], first["y"], terrain).latlng()
            # Northern Shield's Swedish objects stay neutral: Sweden is not at war.
            if lat_lon.lat > 55.3 and lat_lon.lng > 12.85:
                continue
            if g["name"].startswith("FIXED"):
                kind = _site_kind(u["type"] for u in g["units"]) or "EWR"
                place_site(g["side"], g["name"], kind, g["units"])
                carried += 1
                continue
            # Fulda's red block holds its blue base markers; ownership is by distance.
            if wrong_side(first["x"], first["y"]):
                cross_border.append(g["name"])
                continue
            country = country_for[g["side"]]
            name = unique(g["name"])
            if g["cat"] == "static":
                u = g["units"][0]
                m.static_group(
                    country,
                    name,
                    _static_type(u["type"]),
                    Point(u["x"], u["y"], terrain),
                    heading=math.degrees(u["heading"]),
                )
            else:
                add_site(m, country, name, g["units"])
            carried += 1

    # 2a) Northern Guardian's FOBs (the block declares the owner) and every FARP pad
    #     drawn in Red Tide (Crossing the Rubicon's are the same pads) and Northern
    #     Guardian; a pad joins its nearest base.
    for name, g in fob_groups.items():
        u = g["units"][0]
        fob = m.vehicle_group(
            country_for[NG_FOBS[name]],
            unique(name),
            _vehicle_type(u["type"]),
            Point(u["x"], u["y"], terrain),
            heading=math.degrees(u["heading"]),
        )
        # Late activation is a FOB's invert flag: red ones change hands inverted.
        fob.late_activation = NG_FOBS[name] == "red"
    pads = 0
    for path in FARP_SOURCES:
        for g in drawn_groups(path):
            u = g["units"][0]
            if g["cat"] != "static" or u["type"] not in ("Invisible FARP", "FARP"):
                continue
            side = nearest_side(u["x"], u["y"])
            m.farp(
                country_for[side],
                unique(f"CF89 FARP {pads + 1}"),
                Point(u["x"], u["y"], terrain),
                heading=math.degrees(u["heading"]),
                farp_type=u["type"],
            )
            pads += 1

    # 2b) Statics from the other Germany campaigns (DM ask, 2026-11-29): depots,
    #     motor pools, factories and Baltic Fury's C2 cells. Their FARPs would be
    #     new bases, so they stay out.
    static_spots: list[tuple[str, float, float]] = [
        (u["type"], u["x"], u["y"])
        for g in drawn_groups(FULDA_MIZ) + drawn_groups(SHIELD_MIZ)
        if g["cat"] == "static"
        for u in g["units"][:1]
    ]
    for path in OTHER_GERMANY_MIZ:
        for g in drawn_groups(path):
            u = g["units"][0]
            if g["cat"] != "static" or u["type"] in ("Invisible FARP", "FARP"):
                continue
            if any(
                t == u["type"] and math.hypot(u["x"] - x, u["y"] - y) < 500
                for t, x, y in static_spots
            ):
                continue
            if wrong_side(u["x"], u["y"]):
                cross_border.append(g["name"])
                continue
            # NATO has no IADS nodes: Baltic Fury's red Copenhagen cell would bind
            # to Kastrup and network the Danish Hawks.
            if u["type"] in IADS_STATICS and nearest_side(u["x"], u["y"]) == "blue":
                cross_border.append(g["name"])
                continue
            static_spots.append((u["type"], u["x"], u["y"]))
            m.static_group(
                country_for[g["side"]],
                unique(f"{path.stem[:12]}-{g['name']}"),
                _static_type(u["type"]),
                Point(u["x"], u["y"], terrain),
                heading=math.degrees(u["heading"]),
            )
            carried += 1
    # S3ntry's Pact air-defense and army headquarters: the IADS's command centres.
    for label, u in template_command_centres(args.s3ntry, "red"):
        if wrong_side(u["x"], u["y"]):
            cross_border.append(label)
            continue
        m.static_group(
            cjtf_red,
            unique(f"CF89-IADS-HQ-{label}"),
            statics.Fortification._Command_Center,
            Point(u["x"], u["y"], terrain),
            heading=math.degrees(u["heading"]),
        )

    # 3) S3ntry's sites on revetments, then Carsten's.
    s3 = template_sites(args.s3ntry, flagged_only_ok=True)
    for n, site in enumerate(s3, start=1):
        place_site(
            site["side"], f"FIXED {site['kind']} S3-{n}", site["kind"], site["units"]
        )
    cg = template_sites(args.carsten, flagged_only_ok=False)
    for site in cg:
        place_site(site["side"], f"FIXED {site['kind']} {site['name']}", site["kind"],
                   site["units"])  # fmt: skip

    # 4) Markers placed by job on DCS-read ground.
    placer = Placer(terrain, "central_front_1989")
    airports = {ap.name: ap for ap in terrain.airport_list()}
    have = {g.name for c in (cjtf_blue, cjtf_red) for g in c.vehicle_group}
    have |= {g.name for c in (cjtf_blue, cjtf_red) for g in c.static_group}

    def has_marker(field: str, suffix: str) -> bool:
        return any(n.endswith(f"-{field}-{suffix}") for n in have)

    for field in BLUE_FIELDS + RED_FIELDS:
        ap = airports[field]
        if not has_marker(field, "SHORAD"):
            placer.request(f"CF89-{field}-SHORAD", Job.AIR_DEFENSE, ap.position.x,
                           ap.position.y, airport=ap)  # fmt: skip
    fronts = {a for a, b, _ in ROADS if (a in blue) != (b in blue)}
    fronts |= {b for a, b, _ in ROADS if (a in blue) != (b in blue)}
    for field in sorted(fronts):
        ap = airports[field]
        if not has_marker(field, "Ammo"):
            placer.request(
                f"CF89-{field}-Ammo", Job.DEPOT, ap.position.x, ap.position.y
            )
        if not has_marker(field, "Garrison") and not has_marker(field, "Armor"):
            placer.request(f"CF89-{field}-Garrison", Job.GARRISON, ap.position.x,
                           ap.position.y)  # fmt: skip
    for side, label, town in GARRISONS:
        x, y = _xy(terrain, *TOWNS[town])
        placer.request(f"CF89-{label}-{side}", Job.DEPOT, x, y)
    for kind, label, town in IADS_NODES:
        x, y = _xy(terrain, *TOWNS[town])
        placer.request(f"CF89-IADS-{kind}-{label}", Job.DEPOT, x, y)
    for side, kind, town in ECONOMY:
        x, y = _xy(terrain, *TOWNS[town])
        placer.request(f"CF89-{side}-{kind}-{town}", Job.DEPOT, x, y)
    try:
        placements = placer.resolve()
    except NeedsCheck as needed:
        print(needed)
        if not args.no_placement:
            return 2
        placements = {}

    shorad = vehicles.AirDefence.Strela_1_9P31
    armor = vehicles.Armor.M_1_Abrams
    unplaced = []
    for name, p in placements.items():
        if p.x is None or p.y is None:
            unplaced.append(name)
            continue
        # Potsdam's garrisons and anything outside West Berlin's wall would bind to
        # a West Berlin field, Gadebusch's to Lubeck.
        if wrong_side(p.x, p.y):
            cross_border.append(name)
            continue
        pos = Point(p.x, p.y, terrain)
        side = "blue" if any(f"-{f}-" in name for f in BLUE_FIELDS) else "red"
        if name.endswith("-blue") or "-blue-" in name:
            side = "blue"
        country = country_for[side]
        if name.endswith("-SHORAD"):
            m.vehicle_group(country, unique(name), shorad, pos)
        elif (
            name.endswith("-Garrison")
            or name.endswith("-blue")
            or name.endswith("-red")
        ):
            label = name.rsplit("-", 1)[0] if name.endswith(("-blue", "-red")) else name
            m.vehicle_group(country, unique(label), armor, pos, group_size=1)
        elif name.endswith("-Ammo"):
            m.static_group(
                country, unique(name), statics.Warehouse._Ammunition_depot, pos
            )
        elif "-IADS-hq-" in name:
            m.static_group(
                cjtf_red, unique(name), statics.Fortification._Command_Center, pos
            )
        elif "-IADS-comms-" in name:
            m.static_group(
                cjtf_red, unique(name), statics.Fortification.Comms_tower_M, pos
            )
        elif "-IADS-power-" in name:
            m.static_group(
                cjtf_red, unique(name), statics.Fortification.GeneratorF, pos
            )
        elif "-factory-" in name:
            m.static_group(country, unique(name), statics.Fortification.Workshop_A, pos)

    # 5) Roads, sea lanes and the rail lines, all in CJTF Blue (the loader reads them there).
    for a, b, towns in ROADS:
        points = [base_xy[a]]
        points += [_xy(terrain, *TOWNS[t]) for t in towns]
        points.append(base_xy[b])
        draw_path(m, cjtf_blue, "route", f"CF89 Road {a} - {b}", points)
        # An On Road first or last leg the editor cannot path crashes the Mission
        # Editor (dcs.log, 2026-10-20 and 2026-11-29): the ends leave the base off road.
        road = cjtf_blue.vehicle_group[-1]
        road.points[0].action = PointAction.OffRoad
        road.points[-1].action = PointAction.OffRoad
    for a, b, waypoints in SEA_LANES:
        points = [base_xy[a]]
        points += [_xy(terrain, lat, lon) for lat, lon in waypoints]
        points.append(base_xy[b])
        draw_path(m, cjtf_blue, "lane", f"CF89 Lane {a} - {b}", points)
    fulda = dcs.Mission()
    fulda.load_file(str(FULDA_MIZ))
    from campaign_routes import route_groups

    for kind, name, points in route_groups(fulda):
        if kind == "rail" and name in RAIL_FROM_FULDA:
            draw_path(m, cjtf_blue, "rail", name, points)

    m.save(str(args.out))
    counts = {
        k: sum(1 for kk, _, _ in taken_sites if kk == k) for k, _, _ in taken_sites
    }
    print(f"saved {args.out}")
    print(f"sites: {json.dumps(counts, sort_keys=True)}; carried {carried} groups")
    print(f"S3ntry usable {len(s3)}, Carsten {len(cg)}; unplaced markers: {unplaced}")
    print(f"left out, across the border from their nearest base: {cross_border}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
