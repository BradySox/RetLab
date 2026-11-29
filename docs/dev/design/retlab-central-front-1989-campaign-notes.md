# Germany — Central Front 1989

**Status: BUILT 2026-11-29; headless-verified (a fresh turn 0 stocks 562 NATO and 572 Pact
aircraft and plans 56 blue and 45 red packages). Not flown. New game required.**

Owner: this note. CI lock: `tests/retlab/test_central_front_1989.py`.

| | |
|---|---|
| Files | `resources/campaigns/central_front_1989.yaml` + `.miz` |
| `.miz` | Built by `tools/build_central_front_1989_miz.py` from `red_tide.miz`. Once the DM saves it in the Mission Editor, his save is the record and the tool is deleted |
| Factions | `NATO Central Front 1989`, `Warsaw Pact Germany 1989` (both new, stock DCS) |
| Squadrons | 60 squadrons, about 560 NATO and 610 Pact aircraft; 54 new presets named `* 1989.yaml` (the cut units keep theirs) |
| Checklist row | see `docs/dev/checklist-rows/` (Central Front 1989) |

## Why it exists

The DM asked (2026-11-29) for the biggest, most historically accurate Germany campaign the
map allows, performance ignored, with real SAM sites and real order-of-battle units.

## The DM's calls (2026-11-29)

- **Summer 1989** (start 1 August), over the 1985 recommended for his squadron's F-4Es.
  USAFE flies F-16Cs; DCS's is a Block 50, a 1991 jet, so it stands in.
- **The whole map**: both Germanies, West Berlin, Denmark and western Poland. Sweden,
  Austria and Switzerland stay neutral; France sides with NATO.
- **Day 1 of the Pact attack**: both sides start in their peacetime garrisons.
- **Real strength**: a Soviet or East German regiment 36 aircraft, a USAF squadron 24, a
  Luftwaffe wing 36. Helicopter units are cut to company size (8 to 24), or the count
  would have passed 2,000.
- **Cut to stock Retribution's largest campaign** (same day). Sinai - Operation Desert Sabre
  starts about 1,100 aircraft (Caucasus - Full about 1,090). The rear units went, with their
  bases: NATO's army aviation at Wiesbaden, Mainz Finthen, Gelnhausen, Giebelstadt,
  Stuttgart, Celle and Fassberg, Lahr, and Denmark's Vaerlose; the Pact's Baltic coast
  (Damgarten, Laage, Peenemunde, Neubrandenburg), east Brandenburg (Finow, Werneuchen,
  Marxwalde), Parchim, Sperenberg, Briest and all six Polish fields. Holzdorf's JG-1
  MiG-21s stay, the one East German squadron left (DM call, same day). Hildesheim, Fritzlar and Tempelhof hold fronts and
  Oranienburg holds Berlin's northern SAM sites, so they stay as bases with no squadrons.
  The roads that ran through cut bases are rerouted (`REROUTES` in the build tool).
- **SA-10s**: there was one, the NVA's S-300PMU battalion of 1989 in the 43rd SAM Brigade,
  at or beside the Retschow S-75 site (exact spot never confirmed). The DM asked for more.
  The two S-200 sites nearest NATO, Sanitz and Magdeburg, became SA-10s on their pads.
- **One SA-5**, at Badingen, the site farthest from NATO ("can't have S-200 cover the
  entire map"). Eckolstadt keeps Fulda's SA-2 conversion.
- **West Berlin** is a cut-off NATO pocket: Tegel, Gatow and Tempelhof, one road to
  Schonefeld and no supply line to the west.

## The laydown

**Ownership.** 42 NATO fields (West Germany's military and main civil fields, West Berlin,
Denmark) and 33 Pact fields (East German military fields), after the cut above. Other helipads, race tracks and small civil strips stay neutral with
dynamic spawn off. Every red field and FOB carries the invert flag.

**FARPs and FOBs** (DM ask, 2026-11-29). Red Tide's FARP pads (Crossing the Rubicon draws the
same ones) make bases of the helipad fields they stand on: H FRG 20 in the Harz, H FRG 09 by
Wolfsburg and H FRG 12 by Ratzeburg for NATO, Bienenfarm by Nauen for the Pact. Northern
Guardian's FOBs come with their pads, by their 1989 side: Fehmarn for NATO; Schwerin, Schwaan
and the Usadel road base for the Pact. Each is joined by road to its nearest base of the same
side, so none is a front. 83 bases in all. H FRG 20 costs the Brocken comms tower: it is
nearer than any Pact base, so the tower would have changed sides.

**Fronts.** One road across the border per corps sector, north to south: Lubeck–Wismar
(LANDJUT), Luneburg–Pinnow, Uelzen–Gardelegen (I NL Corps), Braunschweig–Mahlwinkel over the
Helmstedt autobahn (I GE Corps), Hildesheim–Cochstedt through Goslar and Halberstadt (I BR
Corps), Fritzlar–Obermehler through Eschwege (I BE / III GE Corps), Fulda–Haina up the Fulda
Gap (V Corps), Schweinfurt–Bindersleben over the Meiningen road (VII Corps), and
Tempelhof–Schonefeld in Berlin. Every road traces real towns in driving order; the tables are
in the build tool.

**Air defense, 200 sites.** In this order, each skipped within 1,500 m of an earlier site of
the same type:

1. Fulda Gap 1985's and Northern Shield 1988's `FIXED` sites, as the DM edited them.
2. S3ntry's Germany CW Template, only sites not flagged "(missing in DCS)" (the exception is
   Retschow, see above; an SA-10 needs no revetment).
3. Carsten's Cold War Germany Framework.

A site or marker on the far side of the border from its nearest base is left out, because it
would bind to that base and change sides. The build prints the list: on 2026-11-29 the SA-3
at Meiningen, the S-60 at Potsdam, the Brocken comms tower, one AAA site and five EWRs. Placed markers go the same way: Tegel's SHORAD and Tempelhof's depot (outside
the Wall), the garrisons at Potsdam, Krampnitz and Karlshorst and the Potsdam comms tower
(they bind to West Berlin fields), and the NVA 8th division at Gadebusch (it binds to Lubeck).
Red Tide scenery sets on the wrong side go the same way; Hotensleben's border
checkpoint is within the line's error and stays with Braunschweig.

**Carried from Fulda and Northern Shield.** Their markers (base SHORAD and guns, garrisons,
depots, the Weimar Scud), their IADS statics (the 8th Guards Army HQ at Weimar, the 3rd Air
Defense Division at Neubrandenburg, the 20th Guards Army at Eberswalde, their comms towers
and power plants) and their strike statics. Northern Shield's Swedish objects are dropped.

**Statics from the other Germany campaigns** (DM ask, 2026-11-29): Red Tide's, Baltic Fury's,
Crossing the Rubicon's and Northern Guardian's depots, motor pools, factories and Baltic
Fury's Rostock, Szczecin and Peenemunde C2 cells, each skipped within 500 m of one already
there. Their FARP pads are above. Baltic Fury's Copenhagen
C2 cell: it would bind to Kastrup and give NATO an IADS node. S3ntry's template adds 21 Pact
command centres at the real air-defense brigade, division and army headquarters (the 43rd
FRBr at Sanitz, the 3rd LVD at Trollenhagen, the Soviet SA-4 brigades, Strausberg); they are
the IADS's command nodes. Its NATO command centres and its parked static aircraft stay out.

**Placed by job** (`tools/campaign_placement.py`, ground read in DCS by the DM's check run):
a SHORAD marker at every base that has none, a garrison and an ammo depot at every front
base, an armor garrison at every 1989 division headquarters town, two more IADS command
centres (GSFG at Wunsdorf, 2nd Guards Tank Army at Furstenberg), eight comms towers, two power plants and nine factories.

**Rail.** Fulda's two probed lines out of Frankfurt. New lines need a probe first (Fulda's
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
