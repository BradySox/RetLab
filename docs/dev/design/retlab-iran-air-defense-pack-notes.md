# RetLab Iran Air Defense Pack — 3rd Khordad, Bavar-373 and missile launchers (§105)

**Status (2026-09-27):** repo side BUILT, unit-tested. The DCS mod v0.1 is BUILT and flown in
tests 41-46: all twelve air-defense units, all eleven models with their own wrecks, and the
three missiles at the §3 numbers, in the separate private repo
`BradySox/RetLab-Iran-Air-Defense` (DM call: its own pack, like HDS and CurrentHill; not public
yet). Remaining steps are in
[`retlab-iran-air-defense-pack-HANDOFF.md`](retlab-iran-air-defense-pack-HANDOFF.md).
Row **B148** owns the flight.

Two Iranian SAM systems that DCS has no model of, chosen because the 2026 Iran war made them
the SEAD problem of the theatre. CurrentHill's Iran pack carries the Shahed-136 and the IRGCN
boats, but no SAM.

## 1. The contract

The type ids are the contract between the mod's `Database` lua and this repo. **Do not rename
one on either side alone.** The pydcs ranges are the best estimates in §3; the mod's own
missile and radar numbers must match them, or this table is updated to what the mod does.
Ranges are in nautical miles, altitudes and sizes in feet; the pydcs file holds the same
values in meters because pydcs requires it.

| Type id | Display name | Class | Detection | Threat |
|---|---|---|---|---|
| `IRAD_Bashir_SR` | `[IRAD] 3rd Khordad Bashir SR` | SearchRadar | 108 NM | — |
| `IRAD_3Khordad_TELAR` | `[IRAD] 3rd Khordad TELAR` | TELAR | 49 NM | 27 NM |
| `IRAD_AlamAlHoda_TEL` | `[IRAD] 3rd Khordad Alam al-Hoda TEL` | Launcher | — | 27 NM |
| `IRAD_Meraj4_SR` | `[IRAD] Bavar-373 Meraj-4 SR` | SearchRadar | 243 NM | — |
| `IRAD_Hafez_SR` | `[IRAD] Bavar-373 Hafez AR` | SearchRadar | 108 NM | — |
| `IRAD_Bavar373_STR` | `[IRAD] Bavar-373 STR` | TrackRadar | 108 NM | — |
| `IRAD_Bavar373_CP` | `[IRAD] Bavar-373 CP` | CommandPost | — | — |
| `IRAD_Bavar373_LN` | `[IRAD] Bavar-373 TEL` | Launcher | — | 86 NM |
| `IRAD_MatlaUlFajr_EWR` | `[IRAD] Matla ul-Fajr EWR` | EarlyWarningRadar | 135 NM | — |
| `IRAD_Rasool_Comms` | `[IRAD] Rasool Comms Shelter` | CommandPost | — | — |
| `IRAD_Sejjil_TEL` | `[IRAD] Sejjil-2 TEL` | Missile | — | 216 NM (40 NM minimum) |
| `IRAD_Emad_TEL` | `[IRAD] Emad TEL` | Missile | — | 216 NM (40 NM minimum) |
| `IRAD_Kheibar_TEL` | `[IRAD] Kheibar (Khorramshahr-4) TEL` | Missile | — | 216 NM (40 NM minimum) |
| `IRAD_Fattah2_TEL` | `[IRAD] Fattah-2 TEL` | Missile | — | 216 NM (40 NM minimum) |
| `IRAD_Shahed238_TEL` | `[IRAD] Shahed 238 launcher` | Missile | — | 540 NM |

**One Bavar-373 launcher since 2026-09-30 (DM call):** the TEL, firing the Sayyad-4B. In the
debug run of test 48 a Sayyad-4 site was live, weapons free, its STR locked on a Hornet from 56 NM
to 22 NM, and it never fired; the 4B fired in tests 42-46. The Sayyad-4, the Sayyad-4B TEL and the
Bavar-373-II TELAR were removed from the pack and here. The history below keeps their names.

The five launchers were added to the pack 2026-09-28 and to RetLab 2026-09-29, replacing the
third-party ones (`retlab-iran-iads-deployment-notes.md` §6). Row B166 owns their flight.

The four ballistic missiles fly ED's 9M723 Iskander exactly since 2026-09-30 (DM call): its
scheme, flight model, motor and aiming tables, with the pack's own shapes and warheads, 75-400 km.
Two attempts first: DCS's old model flew every shot flat at ~6,000 kt (test 48); ED's scheme with
our own motors and stretched tables lofted past 2,000,000 ft (test 49) and then, depressed, flew
into the ground under power 23-73 NM out (test 50). ED's motor always burns out, so a motor is only
right for the ranges its tables were calibrated at. RetLab picks missile targets inside that band
(`MISSILE_MIN_RANGE_M`). The published 1,400-2,000 km ranges are not modelled.

A launcher's threat is the range it fires at, capped inside the lock range (85 % of detection) of the radar that guides it. The STR guides every Bavar launcher, so both Sayyad-4B launchers threaten 86 NM; the missile's 108 NM stays its flight limit. The cap does not move where DCS launches (test 45: 118 km against a closing target).

The Bavar-373-II TELAR is a launcher only: its mast radar is decorative (DM call 2026-09-27), and the site works like an S-300 site, the search radars and the STR its only illumination.

The Sayyad failures in tests 42-46 were the missile, not the radars: ModelData[13], the angle of attack available by thrust vectoring, is 1.0 on ED's 48N6 and was 0 on ours. Every Sayyad left its canister vertically, was still climbing at ~60° at burnout and coasted to 100,000-128,000 ft over its target. Fixed in the pack 2026-09-27; unflown.

`IRAD_` is the pack's prefix; `[IRAD]` marks the display names the way `[CH]` marks
CurrentHill's.

## 2. What the repo carries

| Piece | File |
|---|---|
| pydcs unit types | `pydcs_extensions/iranairdefensepack/` |
| New Game toggle `iranairdefensepack` | `game/theater/start_generator.py`, `qt_ui/windows/newgame/` |
| Strip when off | `game/factions/faction.py` |
| Unit data | `resources/units/ground_units/IRAD_*.yaml` |
| Presets | `resources/groups/3rd_Khordad.yaml`, `Bavar-373.yaml` |
| Layouts | `resources/layouts/anti_air/3rd_Khordad_Battery.yaml`, `Bavar-373_Battery.yaml` |
| Radar db | `game/data/radar_db.py` |
| Skynet | `samTypesDB['3rd Khordad']`, `samTypesDB['Bavar-373']` in `skynet-iads-compiled.lua` |
| Factions | `Iran 2015`: 3rd Khordad. `[CH] Iran 2020`: + Bavar-373 (Sayyad-4 only; 2019). `[CH] Iran 2025`: + Bavar-373 (Sayyad-4B) (2022) and Bavar-373-II (2025) |
| Tests | `tests/retlab/test_iran_air_defense_pack.py`, plus the two layouts in the redundancy and support-section tests |

### Layout choices

- **3rd Khordad Battery** — `6_Launcher_Circle.miz`. 1 Bashir SR, **1 TELAR in the Track Radar
  slot** (2 until §60 was removed 2026-09-29), 4 Alam al-Hoda TELs. The slot is mandatory, so a
  site can never roll zero (a TEL-only site is blind).
- **Bavar-373 Battery** — `S-300_Site.miz`, the HQ-22 pattern: Meraj-4 and Hafez in SR1/SR2,
  CP, 1 STR (2 until §60 was removed 2026-09-29), LN1 = 3 Sayyad-4, LN2 = 3 of either Sayyad-4B or Sayyad-4. Full §85 support
  section, Soviet kit.
- **Bavar-373-II Battery (Single Radar)** — the same template with six TELARs and **one** STR. The
  TELARs' mast radars are decorative (DM call 2026-09-27), so the STR guides every TELAR and a
  HARM on it silences the site. The single STR is kept on purpose (DM call 2026-09-27: not
  doubled). `Single Radar` in the name is the redundancy test's marker for a deliberate single
  engagement radar.
- Bavar-373 is a strategic system placed as a single site. **Record the switch here if a
  campaign ever authors it regiment-style.**

## 3. Research and best estimates

Sources are listed at the end. Labels: **IR** = Iranian official claim, **W** = Western analyst
estimate, **INF** = inferred. Every best estimate leans conservative against Iranian claims.
The research agent's web fetches were blocked, so these come from search summaries of the
listed pages; re-check before treating any as settled.

### 3rd Khordad (Sevom Khordad), Raad family — unveiled 2014

| Item | Sources | Best estimate |
|---|---|---|
| TELAR | 6x6 truck, 3 Taer-2B on an inclined trainable launcher, flat X-band phased array on the same vehicle; engages alone (IR/W) | as sourced |
| Engagement radar | tracks 100, engages 4, 2 missiles per target (IR); no range published | **49 NM detection** (INF: must outreach the missile) |
| Search radar | Bashir 3-D S-band, one per battalion, 189 NM (IR) | **108 NM** |
| Extra launchers | 2 Alam al-Hoda TELs per TELAR, electro-optical tracker, no fire-control radar (IR) | 2 per TELAR |
| Taer-2B range | 27 NM; 2B claimed 40–57 NM (IR) | **27 NM** — the 57 NM is unproven, 27 NM fits the 9M317 lineage |
| Altitude | 82,000–98,000 ft (IR) | **82,000 ft** |
| Min range / altitude | not published | **1.6 NM / 65 ft** (INF, 9M317) |
| Speed | Mach 4 (IR) | **Mach 3–3.5** (INF) |
| Guidance | "active radar homing" (IR) | **command + SARH, Buk-style** (INF: TELAR illuminator architecture) |
| Warhead | 90–110 lb frag (IR/W) | **110 lb** |
| Missile size | not found | **18 ft long, 16 in wide, ~1,540 lb** (INF, 9M317) |
| Reaction / setup | not found | **~22 s / ~5 min** (INF, Buk) |
| DCS analogue | — | **SA-11 Buk**: same TELAR-plus-loaders-plus-3D-SR concept; analysts tie Raad to Buk-M2E |

### Bavar-373 — unveiled 2016, operational 2019; upgrade and Sayyad-4B shown 2022

| Item | Sources | Best estimate |
|---|---|---|
| TEL | 8x8 truck (Tasnim photograph); press infographics say Zoljanah 10x10. 4 vertical cold-launch canisters in two towers; up to 6 TELs per battery (IR/W) | **8x8, 4 canisters, 6 TELs** — the photograph wins |
| Meraj-4 search | S-band rotating AESA, 189 NM, later 243 NM claimed (IR) | **243 NM** (DM call 2026-12-06; was 135 NM) |
| Hafez acquisition | S-band AESA, 162 NM, 100 targets, Zafar 8x8 (IR) | **108 NM** |
| Engagement radar | X-band AESA on a mast, 173 NM, engages 6 targets with 12 missiles (IR) | **108 NM detection, 8 targets, 2 missiles each** |
| Command post | Zafar 8x8 (IR) | as sourced |
| Sayyad-4 range | 108 NM (IR) | **81 NM** — the S-300PS-class missile it resembles is well under that |
| Sayyad-4B range | 162 NM, some say 216 NM (IR) | **108 NM** |
| Altitude | Sayyad-4 88,600 ft; 4B 105,000 ft (IR) | **88,600 / 98,400 ft** |
| Min range / altitude | not published | **2.7 NM / 82 ft** (INF, S-300PS) |
| Speed | Mach 5; 6–8 claimed (IR) | **Mach 5** |
| Guidance | inertial + datalink midcourse, SARH/TVM terminal; 4B active seeker (IR/W) | Sayyad-4 **TVM-style**; 4B **command-guided by the STR, then its own active seeker for the last 13.5 NM**, with HDS's 40N6E seeker fields (DM call 2026-12-06). Unflown: as an active seeker it never guided in tests 42-43, but every Sayyad then lacked thrust vectoring |
| Warhead | 400 lb (IR/W) | **400 lb** |
| Missile size | 24.6 ft long, 20 in wide, 4,520 lb (IR/W) | as sourced, both missiles |
| Reaction / setup | Meraj-4 emplaced in 30 min (IR) | **~12 s / ~5–30 min** (INF, S-300PS) |
| DCS analogue | — | **SA-10 S-300PS**: 4 vertical canisters, mast-mounted X-band STR, rotating 3-D SR, 6-TEL battery with a command vehicle |

### Bavar-373-II — shown February 2025

| Item | Sources | Best estimate |
|---|---|---|
| Launchers | each TELAR carries its own radar and can detect, track and engage alone (IR) | **Launcher**, guided by the STR: the mast radar is decorative (DM call 2026-09-27) |
| Battalion | 6 TELARs, an acquisition radar, a fire-control radar, a command post (IR) | as sourced |
| Missiles per launcher | "24 ready-to-launch missiles" (IR, one outlet); "up to six launchers with four rounds in separate canisters", any of Sayyad-2/3/4/4B (W, Washington Institute table, 2023, before the -II); "two or four vertical-launch containers, each housing a single Sayyad-4 or Sayyad-4B" (W, armyrecognition.com), with no source tying a count to a missile; the overhead photograph of an erect launcher shows one nose cap per tower | **4** on every Bavar launcher (DM call 2026-09-27) — the towers are two canisters deep |
| TELAR radar | a dish on a tall mast (photograph); no range published | **not modelled** (DM call 2026-09-27); was 65 NM through test 46 |
| Missile | extended range claimed (IR) | **Sayyad-4B, 108 NM** |
| DCS analogue | — | **SA-10's 5P85**: a launcher the battery's STR guides (DM call 2026-09-27; was the SA-12's 9A83, a launcher with its own fire-control radar) |

Sources: armyrecognition.com (2025, Bavar 373-II), nna-leb.gov.lb (2025).

### Matla ul-Fajr and the Rasool/Fakour network — added 2026-09-26 (DM call)

| Item | Sources | Best estimate |
|---|---|---|
| Matla ul-Fajr | VHF early-warning radar: a Yagi array on a mast over a shelter truck; one deployed beside Fordow with two HAWK batteries at about 2 and 5 NM (satellite imagery, 2012) | **135 NM detection**, same band as the 1L13 |
| Rasool | communications shelter linking radars, SAM batteries and fighters by microwave relay, fiber and VHF/UHF (Iranian press diagram) | a **Skynet connection node**: the C2 van at a comms site |
| Fakour | command system built from operations, communications and relay sections (Iranian press diagram) | the same shelter, in the command-center van slot |

Both join the factions' `air_defense_units`. The Rasool fills the existing C2 van whitelists
at comms, command-center and EWR sites, so a network node in an Iranian IADS is one; the
faction access-gating keeps it off every other nation.

### In the 2026 war

- **Neither system is confirmed as the weapon in a US loss.**
- F-15E, 3 April: US officials (NBC) say probably a Chinese-made MANPADS. The NYT names 3rd
  Khordad as possible. Iranian outlets credit a Bavar-373 with a Sayyad-4B or an upgraded 15th
  Khordad.
- A-10, 3 April, near the Strait of Hormuz during the rescue: Iran claims an unnamed SAM.
- The IDF struck a 3rd Khordad site at Kermanshah on 28 February and claims over 70 air
  defense batteries hit. On 10 March Gen. Caine said Iran's higher-end SAMs were "not
  factors". Iran claims its Bavar-373 units survived.

## 4. 3D models

Built by script, now in the pack repo's `Source/models/` (they were in this repo until the
2026-09-25 DM call made the mod its own pack). Written for Blender 5.0; rebuilt, baked and
exported in 5.1.2, because ED's EDM exporter supports 4.2, 4.5 and 5.1 LTS only. The pack's
model README has the export steps and the argument table. Proportions are matched to a Tasnim photograph of the TEL
and to reference renders the DM supplied; the photograph wins where they disagree. The cloud
network policy blocks every photo source tried, so all references came from the DM.

What the references settled, against the first spec-only draft:
- The launcher carries **two separate canister towers**, two canisters deep, with a gap
  between them, not one 2x2 block. Dense horizontal ribbing; square ports on the
  truck-facing face near the top.
- The TEL is an **8x8**, not the infographic's 10x10.
- The erector is a **grid frame**, solid in its lower half, raised by **two rams** from
  mid-deck at a shallow angle.
- An **AC platform** over the cab carries four large round fans; tall cabinets with a ladder
  sit behind the cab, and two fan boxes mid-deck.
- The cab has rounded corners, a high two-pane windscreen and two red beacons.
- Paint: sand base, soft orange clouds, dense black three-bladed splinter marks.
- Towers measured off the photograph: about 0.6 of the truck's length, 4.4 ft deep.

| Model | Status |
|---|---|
| Bavar-373 TEL | Built, ~30.5k triangles, animated erector, matched to the photograph, camo baked to a 4096 texture; renders in `renders/` |
| Bavar-373 STR | Built, ~33.7k triangles, fold and azimuth animations, matched to a photograph and two renders |
| Meraj-4 SR | Built, ~29.8k triangles, azimuth animation, plain khaki; a trailer radar deployed on four jacks |
| Hafez AR | Built, ~31.8k triangles, fold and azimuth animations; a tall panel spinning on a drum turret, the Pantsir search-radar layout at truck scale, from the DEFA infographic |
| Bavar-373-II TELAR | Built, ~46.5k triangles; telescopic mast with a dish (raised to the photograph's height, about 46 ft to the dish), hourglass erector, one ram; matched to a photograph |
| Bavar-373 CP | Built, ~22.0k triangles; a 6x6 with one tall shelter set back from the cab, the net rolled upright at the rear; matched to a parade photograph |
| Matla ul-Fajr EWR | Built, ~28.8k triangles; Yagi boom on a telescopic mast, long shelter and a separate generator box on a semi-trailer, woodland camouflage |
| Rasool comms shelter | Built, ~18.3k triangles; white-cab 4x4, pale sage framed shelter with the door open on its racks, telescopic rear mast |
| 3rd Khordad TELAR | Built, ~30.5k triangles; a 6x6 with a raked wedge cab, a turret carrying the wedge radar over the cab and three Taer-2 on an elevating cradle, turret and elevation animations, band camouflage; matched to two photographs (parade and exhibition) |
| Alam al-Hoda TEL | Built, ~29.8k triangles; the 3rd Khordad truck with no radar, three Taer-2 lying on a truss launcher over one long housing, turret and elevation animations, grey band camouflage; matched to a parade photograph |
| Bashir SR | Built, ~21.9k triangles; a green 6x6 with a shelter and whip mast, a lattice tower at the rear carrying a planar array of thirty element rows, azimuth animation; deployed only (§5); matched to two photographs and a render |

Every model after the TEL had a second and third pass (DM call 2026-09-26: they read lower
quality than the TEL). Each pass compared the model against its reference and added what was
missing: doors, grilles, ladders, handrails, screw jacks, cable reels and chassis clutter
from a shared kit, then the model's own details. The passes also corrected three proportions:
- the TELAR mast was about 10 ft short of the photograph;
- the command post's shelter was too low and sat against the cab;
- the Matla ul-Fajr's shelter ran over the generator box on the trailer neck.

Every wheel spins and the front axles steer (`wheel_spin_*` and `wheel_steer_*` empties;
both front axles on the 8x8s). Each model has its own wreck, exported from the same build:
the travel pose burnt, moving parts frozen mid-move, fittings blown off.

The `.edm` export happens on a PC with a DCS exporter; see the handoff, step 3b.

## 5. Deferred

- **The Meraj-4's towed travel fit.** A parade photograph shows the array turned lengthwise and folded
  flat on the trailer behind a tractor. The model is deployed only: SAM sites do not move in
  Retribution, and a fold without the real mechanism would read wrong.
- **The Bashir's travel fit.** The same reason: no reference shows how the 17 ft array stows
  on an 8 ft wide truck, so the tower stands erect.
- **15th Khordad** (Sayyad-3, 65 NM, S-300PS-lite). The third system; not in v0.1.
- **Iran's own short-range kit** (Majid, Herz-9). MANPADS-class threat is already covered by
  vanilla units.

## Sources

- https://en.wikipedia.org/wiki/Sevom_Khordad
- https://en.wikipedia.org/wiki/Taer_2
- https://en.wikipedia.org/wiki/Raad_(air_defense_system)
- https://en.wikipedia.org/wiki/Khordad_15_(air_defense_system)
- https://en.wikipedia.org/wiki/Bavar-373
- https://en.wikipedia.org/wiki/Sayyad-4_(missile)
- https://en.wikipedia.org/wiki/2026_United_States_F-15E_rescue_operation_in_Iran
- https://www.armyrecognition.com/military-products/army/air-defense-systems/air-defense-vehicles/khordad-3
- https://www.armyrecognition.com/military-products/army/air-defense-systems/air-defense-vehicles/bavar-373-air-defense-system
- https://www.army-technology.com/projects/bavar-373-surface-to-air-missile-system-iran/
- https://www.overtdefense.com/2022/11/14/iran-unveils-new-sayyad-4b-missile-together-with-upgraded-version-of-bavar-373-air-defense-system/
- https://www.missiledefenseadvocacy.org/other-news/irans-bavar-373-missile-system-has-vertical-launchers-commander-confirms/
- https://www.globalsecurity.org/military/world//iran//15th-khordad.htm
- https://www.nbcnews.com/news/military/us-fighter-jet-went-iran-search-rescue-mission-underway-officials-say-rcna266523
- https://theaviationist.com/2026/05/31/chinese-missile-used-to-shoot-down-f-15e/
- https://theaviationist.com/2026/04/03/a-10-thunderbolt-ii-crashed-near-the-strait-of-hormuz/
- https://www.theweek.in/news/defence/2026/04/05/how-did-iran-strike-the-us-f-15-meet-the-irgcs-third-khordad-air-defence-missile-system.html
- https://time.com/article/2026/04/04/f-15-shot-down-iran-search/
- https://defence-blog.com/israel-over-70-iranian-air-defense-systems-knocked-out/
- https://www.washingtoninstitute.org/sites/default/files/pdf/2023-iran-airdefense-systems-table-POL3813.pdf (read 2026-09-27: Bavar-373 launchers carry four rounds; fire-control radar 320 km detection, 260 km tracking; 27 km engagement altitude. Every best estimate here stays under it)
