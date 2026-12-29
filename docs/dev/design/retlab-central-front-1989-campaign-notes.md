# Germany — Central Front 1989

**Status: BUILT 2026-11-29; headless-verified (a fresh turn 0 builds in about 40 s, stocks 562
NATO and 608 Pact aircraft and plans 34 blue and 16 red packages). Not flown. New game
required.**

Owner: this note. CI lock: `tests/retlab/test_central_front_1989.py`.

| | |
|---|---|
| Files | `resources/campaigns/central_front_1989.yaml` + `.miz` |
| `.miz` | Built by `tools/build_central_front_1989_miz.py` from `red_tide.miz`. Once the DM saves it in the Mission Editor, his save is the record and the tool is deleted |
| Factions | `NATO Central Front 1989`, `Warsaw Pact Germany 1989` (both new, stock DCS) |
| Squadrons | 29 squadrons at half strength, about 153 NATO and 142 Pact aircraft; 53 new presets named `* 1989.yaml` (the cut units keep theirs) |
| Checklist row | see `docs/dev/checklist-rows/` (Central Front 1989) |

## Why it exists

The DM asked (2026-11-29) for the biggest, most historically accurate Germany campaign the
map allows, performance ignored, with real SAM sites and real order-of-battle units.

## The DM's calls (2026-11-29)

- **Summer 1989** (start 1 August), over the 1985 recommended for his squadron's F-4Es.
  USAFE flies F-16Cs; DCS's is a Block 50, a 1991 jet, so it stands in.
- **The whole map**: both Germanies, West Berlin, Denmark and western Poland. Sweden,
  Austria and Switzerland stay neutral; France sides with NATO. Trimmed later the same day
  to the bases that fly (below).
- **Day 1 of the Pact attack**: both sides start in their peacetime garrisons.
- **Real strength**: a Soviet or East German regiment 36 aircraft, a USAF squadron 24, a
  Luftwaffe wing 36. Helicopter units are cut to company size (8 to 24), or the count
  would have passed 2,000.
- **Cut to stock Retribution's largest campaign** (same day). Sinai - Operation Desert Sabre
  starts about 1,100 aircraft (Caucasus - Full about 1,090). The rear units went: NATO's
  army aviation at Wiesbaden, Mainz Finthen, Gelnhausen, Giebelstadt, Stuttgart, Celle and
  Fassberg, Lahr and Denmark's Vaerlose; the Pact's Baltic coast, east Brandenburg,
  Parchim, Sperenberg, Briest and the Polish fields. Holzdorf's JG-1 MiG-21s stay, the one
  East German squadron (DM call, same day).
- **Only bases with squadrons** (same day). Every empty base went: the civil fields, the old
  front ends, West Berlin, Denmark, the FARP fields and Northern Guardian's FOBs. 33 bases.
  Hanover went with them, so the lose condition is Frankfurt alone. Denmark and Poland hold
  no base, so `neutral_border_postures` pins them NATO and Pact.
- **Half strength** (same day). At full strength the turn-1 mission spawned 568 aircraft and
  2,118 vehicles and DCS ran slowly. Every unit is halved (a regiment 18, a USAF squadron 12),
  and the armor garrisons at the 1989 division headquarters went; the front bases keep
  theirs. A headless turn-1 mission spawned 291 aircraft and 2,690 vehicles, most of them
  air defense and its support trucks, so the rear SAM sites went too (DM call, same day):
  a site stays within 50 miles of a front road or 10 miles of a base, or if it is an SA-10
  or the SA-5. About 100 sites; the turn-1 mission spawns 1,883 vehicles.
- **One unit per aircraft type per side** (same day: "no need for so many multiples of the
  same aircraft"). Kept: the 81st (F-4E Weasel stand-in) and 23rd TFS (F-16C) at
  Spangdahlem, the 22nd TFS (F-15C), the 313th (F-16A), JaBoG 31 (Tornado), 409 Squadron
  (CF-18), the 43rd ECS, the airlift, tanker and E-3; the 85th (MiG-29), 73rd (MiG-23), 19th
  (MiG-27), 357th (Su-25) and JG-1 (MiG-21). The front bases keep all theirs (Gutersloh's two
  Harrier squadrons, Ahlhorn's A-10s, the army helicopters at Fulda, Schweinfurt, Haina,
  Mahlwinkel and Stendal, Allstedt's Su-17s), and JaBoG 35's F-4Es stay at Pferdsfeld as a
  second Phantom unit to fly (DM call). Bases left empty went: 22 remain (13 NATO, 9 Pact).
  A headless turn-1 mission spawns 158 aircraft and 1,757 vehicles.
- **SA-10s**: there was one, the NVA's S-300PMU battalion of 1989 in the 43rd SAM Brigade,
  at or beside the Retschow S-75 site (exact spot never confirmed). The DM asked for more.
  The two S-200 sites nearest NATO, Sanitz and Magdeburg, became SA-10s on their pads.
- **One SA-5**, at Badingen, the site farthest from NATO ("can't have S-200 cover the
  entire map"). Eckolstadt keeps Fulda's SA-2 conversion.
## The laydown

**Ownership.** 13 NATO fields and 9 Pact fields, every one with squadrons. Every other
field stays neutral with dynamic spawn off. Every red field carries the invert flag. The
FARP and FOB machinery (`FARP_FIELDS`, `NG_FOBS`) is in the build tool with nothing in it:
Red Tide's pads at H FRG 20, 09 and 12 and Bienenfarm, and Northern Guardian's FOBs at
Fehmarn, Schwerin, Schwaan and Usadel, were bases for an hour and went as empty bases.

**Fronts.** Four, along real roads between bases that fly: the North German Plain
(Ahlhorn–Stendal through Verden, Soltau, Uelzen and Salzwedel), the Helmstedt autobahn
(Gutersloh–Mahlwinkel through Hanover, Braunschweig and Magdeburg), the Fulda Gap
(Fulda–Haina through Eisenach) and the Meiningen road (Schweinfurt–Allstedt through
Meiningen, Suhl, Erfurt and Weimar). The front roads trace real towns in driving order; the
tables are in the build tool.

**Air defense, about 90 sites.** In this order, each skipped within 1,500 m of an earlier site of
the same type:

1. Fulda Gap 1985's and Northern Shield 1988's `FIXED` sites, as the DM edited them.
2. S3ntry's Germany CW Template, only sites not flagged "(missing in DCS)" (the exception is
   Retschow, see above; an SA-10 needs no revetment).
3. Carsten's Cold War Germany Framework.

A site or marker on the far side of the border from its nearest base is left out, because it
would bind to that base and change sides; so is a NATO system (Hawk, Patriot, Roland, Rapier)
whose nearest base is a Pact one, or the reverse. The build prints the list. With only 33
bases this takes the Danish Hawks, most of Schleswig-Holstein's and Hamburg's sites and
radars (their nearest base is Pact), the Kassel Hawk and the Brocken comms tower. Red Tide
scenery sets on the wrong side go the same way.

**Carried from Fulda and Northern Shield.** Their markers (base SHORAD and guns, garrisons,
depots, the Weimar Scud), their IADS statics (the 8th Guards Army HQ at Weimar, the 3rd Air
Defense Division at Neubrandenburg, the 20th Guards Army at Eberswalde, their comms towers
and power plants) and their strike statics. Northern Shield's Swedish objects are dropped.

**Statics from the other Germany campaigns** (DM ask, 2026-11-29): Red Tide's, Baltic Fury's,
Crossing the Rubicon's and Northern Guardian's depots, motor pools, factories and Baltic
Fury's Rostock, Szczecin and Peenemunde C2 cells, each skipped within 500 m of one already
there. Baltic Fury's Copenhagen C2 cell stays out: NATO has no IADS nodes. S3ntry's template adds 21 Pact
command centres at the real air-defense brigade, division and army headquarters (the 43rd
FRBr at Sanitz, the 3rd LVD at Trollenhagen, the Soviet SA-4 brigades, Strausberg); they are
the IADS's command nodes. Its NATO command centres and its parked static aircraft stay out.

**Placed by job** (`tools/campaign_placement.py`, ground read in DCS by the DM's check run):
a SHORAD marker at every base that has none, a garrison and an ammo depot at every front
base (Ahlhorn's, Gutersloh's, Stendal's and Allstedt's wait for a ground check of their
spots; the build writes the check mission), two more IADS command
centres (GSFG at Wunsdorf, 2nd Guards Tank Army at Furstenberg), eight comms towers, two power plants and nine factories.

**Rail.** Fulda's probed Frankfurt–Fulda line, beside the Frankfurt–Fulda road (a rail line
between bases with no road made the map's supply-route layer raise, 2026-11-29). Its
Frankfurt–Fritzlar line went with Fritzlar. New lines need a probe first (Fulda's
note: two lines ran away from their next station).

## Sources

- 16th Air Army regiments and types, early 1989: de.wikipedia *16. Luftarmee* ("Stand: Anfang
  1989") and en.wikipedia *16th Air Army* ("In 1989 it consisted of").
- NVA air force: en.wikipedia *Air Forces of the National People's Army* (a 1988 structure).
- NATO army aviation: en.wikipedia *Northern Army Group (1989) order of battle* and *Central
  Army Group (1989) order of battle*.
- USAFE, RAF Germany, Canadian Forces Europe: the wing and command pages on en.wikipedia.
- Soviet divisions and garrisons: en.wikipedia *Group of Soviet Forces in Germany*.
- Luftwaffe wings: no page with a 1989 list was found; JaBoG 31, 33 and 35 are from the
  existing presets and common knowledge.

## Not confirmed

- The 35th IAP at Zerbst: no source gives its 1989 type; it keeps its MiG-23s.
- The army helicopter regiment at Stendal and the 337th at Mahlwinkel: base and number from
  memory. (Parchim's, and the Polish fields' Su-27s and MiG-21s, went with the cut.)
- The 1989 NVA garrisons (1st, 4th, 8th, 9th, 11th divisions) are from memory.

## Stand-ins

F-16CM for the F-16C Block 25 and 30; F-4E for the F-4G (81st TFS) and F-4F (JaBoG 35);
AV-8B for the Harrier GR5; F/A-18C for the CF-18; AH-1J for the AH-1F; CH-53E for the CH-53G;
SA 342M for the PAH-1 (HFR 35's CH-53s fly from Cologne: Mendig takes two); Gazelle AH.1 for the AAC's Gazelles and Lynx; C-130J-30 for the
EC-130H (43rd ECS, Jamming), the C-130H and the Danish C-130H; MiG-23MLD for the MiG-23ML and
MF; MiG-21bis for the MiG-21MF and M; Su-17M4 for the Su-22M4, Su-17M3 and Su-17M4R; MiG-27K
for the MiG-27D; M1A2 for the M1A1; Challenger 2 for the Challenger 1.

Left out, no fair stand-in: Alpha Jet (JaBoG 43, Oldenburg), F-104G, Jaguar, Draken, NF-5,
RF-4C (Zweibrucken), Transall (Wunstorf), Atlantic, Sea King, Puma, Lynx, Bo 105.

Off the map: RAF Bruggen, Laarbruch and Wildenrath; NATO's E-3As at Geilenkirchen (they fly
from Norvenich); the Luftwaffe's northern and Bavarian wings; the Danish and Dutch fighter
bases; the KC-135s in England (they fly from Rhein-Main).

## Constraints

- **A site binds to its nearest base.** The cross-border filter in the build tool keeps red
  sites red; move a base and re-run it, or a SAM site changes sides.
- **Influence zones from Red Tide are removed.** They bound objectives to Red Tide's bases.
- **Fulda's and Northern Shield's markers keep their names** (`CF85-`, `NS88-`). A rename
  breaks nothing here, but their own tests pin them in their own `.miz` files.

## Supply roads

20 roads, all on DCS's own roads (2026-12-28). The DM drew which stay: the four fronts, what
feeds them, and the rear roads he wants. Kothen and Baden-Soellingen have none; aircraft and
airlifts still reach them, and only an air assault can take them. `ROADS` in the build tool
lists the roads and any towns they go through; `--redraw-roads "<DCS folder>"` traces them and
removes a road that is no longer listed. A full rebuild keeps the roads the current `.miz` has. Numbers and side effects:
[retlab-supply-road-redraw-notes.md](retlab-supply-road-redraw-notes.md).

## Real buildings as targets

26 placeholder targets are real buildings on the Germany map (2026-12-28): 15 factories, 9
command posts, the Brocken transmitter and the Neubrandenburg power plant.

- The building positions come from the Germany building list in Magman102's
  [RetroCampaign](https://github.com/Magman102/RetroCampaign) (LGPL-3.0), used with
  Magman102's agreement.
- `REAL_BUILDINGS` in `tools/build_central_front_1989_miz.py` holds them.
  `--buildings-only` swaps them into the current `.miz`.
- The full build needs the S3ntry and Carsten template `.miz` files. They were not on the DM's
  PC on 2026-12-28, so this change used `--buildings-only`.
- Each target keeps its name, base, side and building count, so income is unchanged. A
  headless New Game before and after gave the same 389 IADS links, point defense aside
  (it is rolled at random).
- Buildings are matched by place, never by object id: ids differ between the list and the
  zones already in RetLab's campaigns.

Left as placeholders:

| Target | Why |
|---|---|
| Erfurt power plant | The real plant is 2.26 miles away; moving there drops EWR S3-130's power link |
| Sperenberg factory | Only scattered sheds nearby |
| Northern Guardian Workshop A-2 | Nearest buildings are on Peenemunde airfield or across the border |
| Lubmin power plant | Only power hubs on the map |
| Rostock CommandCenter-16 | Only a town hall nearby |
| Comms at Erfurt, Dessau, Stendal and Juterbog | Only airfield beacon huts nearby |
