# RetLab — a development fork of DCS Retribution

A development fork of [DCS Retribution](https://github.com/dcs-retribution/dcs-retribution),
the turn-based dynamic campaign generator for
[DCS World](https://www.digitalcombatsimulator.com/en/products/world/).

Based on upstream `dev` at `dce851ea`, plus this fork's feature set and selected later
upstream fixes. The unmodified upstream README is kept as
[`README.upstream.md`](README.upstream.md).

This is not a replacement for DCS Retribution and is not offered as one. It exists so the
features here can be built and flown before they are carved back upstream. If you want a
supported build, use [DCS Retribution](https://github.com/dcs-retribution/dcs-retribution).

> **AI assistants:** read [`CLAUDE.md`](CLAUDE.md) first — architecture, feature locations,
> branch layout.

---

## Download

Pre-built `.exe` releases are published automatically on every push to `main`. No GitHub
account needed.

**[Download latest build](https://github.com/BradySox/RetLab/releases/tag/latest)**

1. Download `retlab-latest.zip`.
2. Extract anywhere.
3. Run `retribution_main.exe`.
4. Point it at your DCS World install on first launch.

`latest` is a rolling pre-release tracking current `main`. Versioned releases (`v1.x.x`) are
pinned campaign builds.

---

## What's different from upstream

Most of this is opt-in. Full list with toggles, defaults and known limitations:
[`docs/dev/retlab-features.md`](docs/dev/retlab-features.md).

### Recon and intelligence

- Every enemy site is on your map from turn one, at its real position. What is parked there —
  unit types, counts, threat and detection rings — stays hidden until you engage it.
- Engaging means ordnance on the site, or any ground-attack sortie that reaches it. A TARPS
  overflight does not reveal; a Recon or KICAS pilot's F10 report does (below).
- Once engaged, a site is known completely and permanently, damage included. There is no
  separate BDA pass.
- Fixed SAM sites (SA-2, SA-3, SA-5, SA-10/20, S-400, Patriot and Hawk) are always known.
  Mobile SAMs (SA-6, SA-11 and the rest) are fogged like any other site.
- Enemy command posts are hidden outright. TARPS recon (F-14, RF-101B, RA-5C) finds one within
  3 NM of its target; capturing the enemy commander reveals them all.
- **Recon and KICAS** (from upstream #1004): right-click bare map to place a 100 NM Recon box
  or a 50 NM KICAS box. Player-flown only, planned by hand. Sites you see go in the F10
  **Overlord Intel** menu; a reported site is known for good after the mission. On KICAS,
  call the area SAFE to send your AI wingmen at it. A KICAS jet that destroys a civilian
  building loses the next turn's income.
- Also: mobile SAMs hidden from player datalink, a fog reveal toggle for the host.

### Air defense

- Enemy air defenses run on Skynet IADS: radars go active as targets come into range.
- A campaign group named `FIXED ...` generates exactly as drawn, every unit on its spot. Many
  Syria and Germany campaigns use real drawn SAM sites; six Germany campaigns carry 118 real
  SAM, AAA and early-warning sites.
- SA-2 and SA-3 sites hold fire until a target is within 70% of their missile range.
- **GPS jamming.** A JDAM, JSOW, JASSM or SLAM-ER released inside an enemy jamming bubble lands
  off the aimpoint, further the deeper inside you released. Laser and TV weapons are
  unaffected. Killing the jammer restores accuracy at once.
- **Neutral countries defend their borders.** Every nation is drawn with its real border. A
  country not in the war that refuses you transit stands SAM batteries inside its border,
  sized to the country and the era. Cross and it warns you; stay or release a weapon inside
  and the whole country turns hostile. AI flights are never fired on. Off by default.

### Combat SAR

- An ejected pilot becomes a survivor on the campaign map and stays there across turns. Rescued,
  they recover for a few turns and return to duty; not reached in time, they go missing. AI
  ejections count.
- Coming down beside a base settles it: inside friendly lines the pilot walks back, inside enemy
  lines they are captured. Take the base back and they come home.
- CSAR is a normal auto-planned mission type for both sides. Any helicopter with a cabin
  qualifies. Several survivors close together go on one lift.
- The survivor keys an **ADF beacon on 260 kHz**, briefed on your kneeboard. The C-130J, UH-1H and
  Mi-8 home it directly.
- Two pickup styles: land and let the survivor walk aboard, or hoist on a hover. A pilot in the
  water is always hoisted. Human crews get an F10 menu for smoke, flare or IR strobe.
- The C-130J flies the **King** on-scene commander: F10 DF cuts on the beacon make a fix, a
  threat sweep reports what is near the pilot, and **Pass picture** puts it on the rescue
  flights' F10 maps. The King cues; it never lases.
- The A-10 and the Apache fly the **Sandy** rescue escort over the survivor.
- The King and the Sandy are added to a rescue package by hand. The auto-planner never frags
  either.

### Air war planning

- QRA intercept reserve holds fighters for base defense. Part of it can be player-manned as
  cold alert.
- In Red Tide, Northern Shield 1988 and Northern Flank 1985, red's alert jets fly
  Warsaw Pact GCI intercepts: radar off until about 16 NM, an approach from below, and
  fire held until a nose-on or tail shot. Setting: *OPFOR QRA flies Warsaw Pact GCI
  intercepts*.
- **AI fills if no player.** If nobody takes a marked player flight's seats in the first 5
  minutes, an AI copy launches at the planned takeoff time and flies the same tasking.
- A package can be timed behind SEAD, DEAD or Fighter Sweep flights of other packages: its TOT
  stays at least 5 minutes after theirs. Pick them under **Waits for** in the package window.
- AI strike packages into a defended area are timed just behind the SEAD servicing that SAM.
  A TARCAP with SEAD or DEAD arrives with the suppression.
- Front-line CAS gets a SEAD escort, and the Sidearm-armed Harrier flies it.
- A package flies the join-to-ingress leg at one speed, so escorts stay with their strikers.
- Flights route around known enemy SAM rings when going round costs no more than half again
  the distance. The package window names any ring a flight still crosses. On for new games.
- Edit a route on the map: drag a point, double-click to add one, right-click to delete. The
  package's shared legs (join to IP, target to split) move for every flight in it.
- **Fill support** in the package window adds a 2-ship escort (TARCAP for CAS) and one 2-ship
  SEAD flight where the route needs them, from free jets in range.
- Player flights get an **ALIGN** point 15 NM out on final (on a carrier, 50 NM astern on the
  angled deck). AI flights keep the usual route.
- At a busy airfield, flights queue for the runway at 45 seconds per jet and spawn early by
  their wait. The mission starts up to 30 minutes early when a flight needs it to make its TOT.
- Cold-start allowances follow the airframe where the time is known.
- One continuous clock: time advances a few hours per turn and weather evolves from the last
  turn. Optionally, with the ATMOS-X cloud pack, the turn's weather is a live METAR.
- Also: overlapping BARCAP waves, ASAP tankers and AWACS, weighted off-mission combat
  resolution, a custom briefing-screen picture (`briefing.png` in `Saved Games\DCS\Retribution`).

### Tankers and fuel

- A wing flying both boom and probe receivers gets a theater tanker of each.
- A theater tanker flies a 40 NM racetrack. Drag its first point to move the track, its second
  to swing it. **Set orbit speed** on its Waypoints tab sets the KIAS it flies.
- **Refuel before the push** tanks a flight between Hold and Join; **Refuel before station**
  does the same for BARCAP and TARCAP. The TOT and station times stay put.
- A flight only gets a tanker leg when it needs the gas. AI CAPs refuel on station.
- The Payload tab shows the sortie's fuel plan live, ground time and holds included, and says
  when a sortie needs the tanker. The F-4E's burn is measured from flown sorties.
- Tanker and AWACS orbits are drawn on the F10 map with callsign, frequency and TACAN.

### Your seat and data cartridges

- Native DCS data cartridges load in Hornets, Vipers, F-14B(U)s and Apaches: route with push
  times, boat TACAN/ICLS/ACLS, radio presets, and the SA/HSD picture (front line, your orbit,
  tankers and AWACS, known SAM rings).
- Hornet radio presets are named after what they tune: your flight, AWACS and tankers by
  callsign, then STRK, JTAC, DEP, ARR and DVT.
- A per-flight DTC tab picks what the cartridge carries. A new flight's ticks suit its task,
  and **Save as my default** keeps yours for that aircraft and task in every campaign.
- **My aircraft** (top bar) is one window for your seat: saved points, drawings, payload and
  cartridge.
- Save a point from the map's crosshair as a waypoint, IP, target, hold or orbit, or draw a
  line or area. Each jet gets them where its cartridge has room, and every aircraft gets them
  on a kneeboard page.
- **Dynamic slots** are built from a player flight of that type already fragged at the base,
  so a late joiner gets its loadout and properties.

### Loadouts and comms

- Planned flights use RetLab's shipped loadouts, which carry the newest weapons and step down
  for the campaign date. Loadouts saved in the DCS Mission Editor are not read.
- Save your own loadouts from the Payload tab. One shows as `Saved: <name>` for that aircraft in
  every campaign and can be a blue squadron's fit for a task.
- The payload editor hides practice, inert, smoke and pod-travel stores until you tick **Show
  training and non-combat stores**, and picks the A-10's gun ammunition per flight.
- Flights into darkness carry night-vision goggles where the jet can wear them with its helmet
  sight.
- **Strike channel.** Each package has its own frequency, named Strike on the comm card and
  kneeboard. Only the AI flights in your package are on it.
- **Squadron standards** (File > Squadron standards). Type your squadron's AWACS, tanker and
  JTAC callsigns, their frequencies, Strike frequencies, tanker TACANs and preferred
  supercarrier once. Every campaign you generate uses them; a blank box
  stays random. Export the file to share it.
- **JAMMING** turns the player C-130J into an EC-130H/RC-130H-style EW and ISR platform.
- **Growlers and Prowlers jam.** A blue EA-18G or EA-6B with ALQ-99 or ALQ-249 pods jams SAM
  radars and can defeat radar missiles near it, on any task. Players use F10 > AEA MENU; AI crews
  jam when threatened. The script is by
  [_Timberwolf_](https://forum.dcs.world/topic/385186-ea-18g-style-electronic-warfare-script-v2/).
- Fixed-wing transports fly Air Assault as a paradrop, players with the CTLD *Drop Troops*
  call, AI automatically over the drop zone.
- Squadrons spawn under their own DCS country, for nation-specific voices and pilot names.
  Squadron presets cover the real units in stock DCS liveries.
- Carrier comms match the hull (Roosevelt 71X TRO, Stennis 74X STN). Navy jets wear sequential
  per-squadron modexes, and the Payload tab can pin a flight's board number.

### Red's planning

- Red's attack packages fly in 2 or 3 grouped raids, SEAD and DEAD first in each.
- Red plans no package that cannot arrive before the mission ends.
- **Red flies air patrols only** (Campaign Doctrine): red flies its CAPs, support and CAS over
  its own front, nothing offensive. On in Syrian Shield.
- **Outside AI.** Developer tools > Copy AI connect link gives an AI on your PC (Claude Code,
  for example) a read-only view of red's turn to review. With **Outside AI plans red** ticked,
  it plans red's packages, stances and buys instead. It never sees your packages. Ported from
  juanjux/dcs-escalation.
- **Smart threat reaction.** Only the AI flight a missile is guiding on goes defensive, and only
  until that missile is gone.

### Battlefield and world

- Each side's territory is filled on the F10 and campaign maps, with the front line as the edge.
  The map is cut into named sectors about 10 NM across.
- Each front fights a battle in every sector along the shared border. In new games, sectors
  decide the ground war: a won battle takes the enemy's nearest sectors, and a base falls when
  its sector is taken.
- The front line follows supply, armor strength and terrain, and bows where the ground is good.
  An arrow shows which way each front moved last turn.
- Supply convoys drive 120 road miles (60 off-road) a turn and keep their place, so they can be
  hit on the way. On for new games.
- **Move...** sends a friendly armor group, a base's spare armor or a whole SAM site to a point,
  a base or the front. Short-range batteries stop and fight a jet that comes at them on the road.
- **Trains.** A Train group drawn in the mission is a rail line; supply between its bases goes by
  train, and a dead train loses its whole cargo.
- Sea shipments sail as convoys of cargo ships, each carrying a share. Coastal anti-ship
  batteries fire on enemy shipping in range.
- Ship groups generate as mixed task groups. Missile batteries generate with a support park of
  trucks, loaders and fuel bowsers.
- Carrier decks carry dressing clear of every parking spot, and carriers steam for wind down the
  angled deck.
- Also: civilian air traffic all mission (Off / Light / Normal / Busy), an option to silence AI
  towers at airfields and FARPs, RetLab-tuned Splash Damage 3.

### Kneeboards and debrief

- The kneeboard is the stock deck with RetLab content folded in. Mission Info opens on a BLUF:
  task, target, TOT, threat picture, loadout, SAR drill.
- The fuel ladder in the flight plan charges the whole sortie, time on station included.
- A SITREP page reports last turn: both sides' losses, base changes, pilots recovered.
- A Threat Intel Brief gives one card per enemy air-defense system. Un-engaged sites show only a
  threat tier.
- Cold War missions carry navaid pages: every TACAN, VOR and ADF beacon near the campaign,
  with its bearing and distance from bullseye.
- Missions report back each flight's track, time airborne, fuel, shots and hits.
- Every generated mission is archived to a dated copy DCS's mission browser lists.
- Also: target intel panels, impact-first debriefs, custom kneeboard import, era-gated cockpit
  options.

### Campaign systems

- **Export to Foothold.** A toolbar button writes the campaign's bases, owners and sites into
  Leka's Foothold mission for the same map, run by his own scripts.
- **Export for DKS.** File > Export for DKS saves a copy of the turn's mission to import into
  Digital Kneeboard Simulator, without the enemy sites your side has not found.
- **Upload to DKS.** File > Upload to DKS makes the turn's player flights as a package on the
  Digital Kneeboard Simulator site, in the squadron you pick. The nearest AI flights and the
  front line are drawn with yours, and a cleaned mission is saved to import for
  the rest of the map.
- **Command-post strikes matter.** Destroying enemy command posts thins its offensive tempo.
- **Victory conditions.** Campaigns can author them: hold bases, kill named targets or every
  command post, grind enemy air down, deny its airfields. The map ribbon shows a live checklist.
- **Cruise missile raids.** Mark a target and call the strike; the nearest warship ripples a
  salvo from a finite magazine.
- **Naval magazines.** Warships can be released a group at a time, and anti-ship missiles fired
  are gone for the war.
- **Ships keep their damage** into the next mission and get 34 points back each turn.
- **Missile-site targets.** Pick a target for your own SCUD site in its window.
- **Target priorities** weight the auto-planner by base, single target or kind of target. Off by
  default.
- **Why it matters.** A target's panel says what losing it costs the enemy and where it ranks
  among targets of its kind.
- **HQ requests.** Each turn HQ asks for up to three targets the auto-planner left alone, ringed
  in gold on the map. No prize; the SITREP notes the ones you destroy.
- **The bullseye stays put** for the campaign, never on a ship, and the kneeboard names the
  place.
- **Pilot logbooks.** Each pilot keeps a record of sorties, hours, kills and rank, from what the
  mission recorded. A **Pilot Logbook** button keeps your own record across every campaign. A
  record, not a reward.
- **What's New** on the toolbar lists recent changes, each with what to look for next mission.
- **Lua profiler** (diagnostic, off by default): writes
  `Saved Games\DCS\Logs\MooseProfiler.txt` for a flight where the sim keeps hitching.
- Also: strikeable motor pool depots, a host F10 menu to scramble bandits.

---

## Campaigns

| Campaign | Map | Setting |
|---|---|---|
| Red Tide | Germany | 1988 NATO counteroffensive through the Fulda Gap |
| 1968 Yankee Station | Caucasus | Vietnam air war, coastal ladder from Hanoi to the DMZ |
| Rolling Thunder 1967 | Caucasus | Vietnam laid north to south: Hanoi at Krasnodar, Thailand at Tbilisi |
| Air Cav 1968 | Marianas WWII | The NVA hold Guam; Hueys from Rota take it back by air assault |
| Red Flag 81-2 | Nevada | The exercise, played as the war it rehearses |
| Umm al-Ma'arik | Iraq | Desert Storm 1991, fought from the H-3 strips inward |
| Desert Aladeen: The H-3 Front | Iraq | Starfire's Desert Aladeen reversed: 2012, east from H-3 |
| Second Island Chain | Marianas | 2027 China fight up the chain from Guam |
| Northern Flank 1985 | Kola | The coast road from Narvik to Murmansk, and the sea beside it |
| Operation Corporate 1982 | Falklands | The Falklands War from the San Carlos landing, either side |
| Mount Pleasant 2032 | Falklands | Hold the islands against a rearmed Argentina, either side |
| Red Bear 1985 | Afghanistan | USAF F-4Es against the Soviet 40th Army across the top of the map, in winter |
| Fulda Gap 1985 | Germany | The 52nd TFW's Phantoms at Spangdahlem against the 8th Guards Army and the 16th Air Army |
| Northern Shield 1988 | Germany | Red Tide from the north: NATO across the Baltic takes the East German coast by air assault |
| Central Front 1989 | Germany | Day 1 of a Pact attack: the 1989 squadrons at their real fields, four fronts |
| Hatay 1975 | Syria | Turkey alone against Syria with F-100Ds, F-104Gs and its first F-4Es; no tankers or AWACS |
| Eastern Reach 2025 | Persian Gulf | Marines at Jask drive up the highway to Kerman; every deep strike needs a tanker |

- **Red Tide** — the Pact overran the Fulda Gap, took Hamburg and seized Copenhagen; the thrust
  has culminated. Every squadron is a named historical unit in matching livery. Fulda is a
  forward helo FARP under artillery fire.
- **1968 Yankee Station** — Hanoi inland behind its SA-2 ring, route packages laddering down
  the coast to a DMZ front at Tuapse, Khe Sanh besieged on Route 9, carriers on Yankee Station
  and a battleship off the DMZ, the Air Force crossing from the Thailand fields. The Ho Chi Minh
  Trail runs over the mountains to Tchepone and is a real, cuttable supply line.
- **Rolling Thunder 1967** — the same war with the map the other way up. Hanoi, Phuc Yen and
  Kep sit on the Krasnodar plain behind 16 SA-2 sites, the DMZ is the Tuapse coast, Khe Sanh
  is the valley above Sochi, and the Trail comes out of Laos at Beslan and over the Mamison
  road to Kutaisi. The Air Force flies from the Tbilisi fields, the Navy from off Sochi.
- **Air Cav 1968** — on the Marianas WWII map. The NVA hold Guam end to end and fly
  nothing. The 1st Cav stages its Hueys from Rota; F-100Ds, F-4Es and A-4Es fly from the old
  bomber fields on Saipan and Tinian, and a carrier stands off Guam.
- **Red Flag 81-2** — Aggressor F-5Es, the Constant Peg MiGs out of Tonopah, an emulator SAM
  array, KS-19 flak belts. The Groom Lake box never opens.
- **Umm al-Ma'arik** — blue holds only the three H-3 desert strips seized on the border, with
  the tanker bridge and AWACS flying from the Saudi rear, and climbs the pipeline-road ladder:
  H-2, then Qadessiya (Al-Asad) where the Foxbats live, then the Habbaniyah line toward
  Baghdad. The French-built KARI network ties the SA-2/SA-3 rings back through sector operations
  centres to one destroyable ADOC — decapitate it and the net goes autonomous, leave it and it
  repairs. Night-one start (17 Jan 1991, 0300), a Scud hunt in the western baskets, real-highway
  convoy interdiction, and a GCI-alert Iraqi Air Force on hot-pad QRA. Every squadron is its
  real 1991 unit.
- **Desert Aladeen: The H-3 Front** — a rebuild of Starfire's *Operation Desert Aladeen* with the
  sides reversed. Wadiya holds Baghdad, Al-Salam and every field from Mosul to Al-Kut, plus Kharg.
  Blue holds the three H-3 strips, with the AWACS, tankers, B-1Bs and C-130Js flying from a Jordan
  rear. The front starts at FOB Wadi Hauran, about 85 mi east of H-3, then climbs Al-Asad and
  Al-Taquddum to Baghdad. North-west Iraq holds Scud sites, SA-10 and SA-11 rings and 10 strike
  targets. Two new factions, stock DCS units only: USA 2012 and Republic of Wadiya 1991
  (early-90s jets, no AWACS or tankers). Blue wins by taking FOB Wadi Hauran and every Iraqi
  airfield; Kharg does not count. Losing H-3 Main loses the war.
- **Second Island Chain** — a Taiwan crisis went kinetic; the opening salvo cratered Guam's ramps
  while amphibious groups took Rota, Tinian and Saipan. Hold the remaining ramp and fight north.
  A modern PLA air-defence belt (S-300PMU-2 on Tinian, HQ-22 on Rota, HQ-7 and HQ-17A point
  defence), road-mobile PLARF launchers, three PLAN carrier groups and a
  Badger regiment. Both fleets trade cruise missiles from finite magazines. The islands aren't
  connected, so no ground front forms — islands change hands by air assault, helicopter off the
  LHA or C-130J paradrop.
- **Northern Flank 1985** — the Soviets hold Kirkenes, Banak and Alta and push down the one
  coast road toward Bardufoss. Sweden and Finland are neutral and defend their borders, so
  nobody flies round the front. A carrier in the Norwegian Sea, the Northern Fleet out of
  Murmansk, Soviet supply ships to sink and Backfires hunting the boat. Stock DCS units only.
- **Operation Corporate 1982** — 21 May 1982: the commandos are ashore at San Carlos, Hermes and
  Invincible stand off to the east, and Argentina holds Stanley, Goose Green and Mount Kent. The
  Skyhawks, Daggers and Super Étendards fly 350 to 430 NM from the Patagonian coast; the Navy's A-4Qs fly off the
  Veinticinco de Mayo. Take Stanley to win, lose San Carlos and you lose. Chile is neutral. Play
  it as Argentina with Invert Sides. Stock DCS plus the community A-4E; the AV-8B stands in for
  the Sea Harrier.
- **Mount Pleasant 2032** — fictional: Argentina has landed at Goose Green and San Carlos with
  HQ-7 batteries. The UK garrison holds Mount Pleasant and Stanley with Sky Sabre, Apaches and a
  Type 45, and a US Air Force detachment of F-16s and F-15Es fights beside it, its AWACS and
  tankers flying in from Ascension. Take both landings to win, lose Mount Pleasant and you lose;
  the mainland can't be taken. Play the landing with Invert Sides. Needs the CurrentHill UK
  pack and the community A-4E.
- **Eastern Reach 2025** — fictional: Marines hold Bandar-e-Jask and drive north up the real
  highway through Sirik, Minab, Kahnuj, Jiroft and the Jebal Barez pass to Kerman, where Iran
  keeps its missile works and most of its Tomcats and Fulcrums behind Bavar-373 batteries.
  Strikes on Kerman fly 300 NM or more from the UAE fields, and the missile country beyond
  it 400 to 440 NM. A carrier and an LHA sit in the
  Gulf of Oman. Take Kerman to win, lose Jask and you lose. Bandar Abbas is out of the war.
  Needs the CurrentHill Iran and USA packs, the RetLab Iran Air Defense Pack, and the CJS Super
  Hornet, F-22A and UH-60L mods.
- **Red Bear 1985** — fictional: a USAF F-4E wing holds Herat and Shindand in January 1985,
  and the Soviet 40th Army holds the north and Kabul. One axis follows the ring road through
  Maymana and Mazar-i-Sharif to the Salang; the other crosses the mountains through Chaghcharan
  and Bamyan. Take Bagram and Kabul to win, lose Herat and you lose. A networked Soviet IADS runs
  from the 40th Army HQ in Kabul: bomb its comms towers, power plants and HQs to blind it. The
  B-52s, tankers and E-3A fly from Camp Bastion, behind the fighting. Stock DCS units only.
- **Fulda Gap 1985** — fictional: the 8th Guards Army crosses the inner German border in
  September 1985. Seven NATO fields from Spangdahlem to Schweinfurt face five Soviet and
  East German fields from Obermehler and Erfurt to Merseburg, across two crossings: the
  Fulda Gap and the Meiningen road, both to Erfurt. Built for the 23rd TFS's
  F-4Es at Spangdahlem, flying with the 480th TFS; F-15Cs at Bitburg, Luftwaffe and RAF
  Germany Tornados, A-10s at Frankfurt. The SAM sites stand where Carsten's Cold War Germany
  Framework puts the real ones, and a networked Soviet IADS answers to Weimar. Take Erfurt and Merseburg to win, lose
  Frankfurt and you lose. Stock DCS units only.
- **Northern Shield 1988** — fictional: Red Tide's war on the northern edge of the map. NATO
  holds Copenhagen, Bornholm and Sturup in Sweden; the Soviets and East Germans hold the coast
  from Barth to Peenemunde and the fields south to Templin. There is no land front at the start:
  clear Barth's garrison and take it by air assault, then drive south through the SA-2 and SA-3
  sites where Carsten's Cold War Germany Framework puts them, with an SA-5 at Magdeburg and its SA-2 belt behind them. Take Neubrandenburg and Templin to win, lose Copenhagen and you lose. Stock DCS
  units only.

- **Central Front 1989** — fictional: the Group of Soviet Forces in Germany and the East
  German army attack on 1 August 1989. 13 NATO and 9 Pact bases, one squadron of each type
  per side at its real 1989 field at half strength, about 300 aircraft, across four fronts: the North
  German Plain, the Helmstedt autobahn, the Fulda Gap and the Meiningen road. About 90 SAM
  and radar sites near the fronts stand where S3ntry's Germany CW Template and Carsten's framework put the
  real ones, with one SA-5 at Badingen and three SA-10s. Take Gotha, Allstedt and Magdeburg
  to win, lose Frankfurt and you lose. Stock DCS units only.

- **Hatay 1975** — fictional: Syria attacks across the Hatay border on 6 October 1975, while
  Turkey is under the American arms embargo. Turkey fights alone with about 65 fighters
  (F-100D, F-104G, F-5E and one F-4E squadron) and no tankers or AWACS. The short-legged jets
  sit forward and the Phantoms fly from Diyarbakir. Two fronts, Gaziantep to Minakh and Hatay
  to Aleppo, under SA-6s with an SA-2 and SA-3 belt behind. Take Aleppo and Abu al-Duhur to
  win, lose Incirlik and you lose. Stock DCS units only.

The Vietnam campaign layer also changes how the enemy fights: Hanoi answers the campaign clock
by surging the Trail or opening a Tet-style ground push on a scheduled window, and its MiGs fly
a period GCI ambush — scramble late, one slashing pass, run for home.

**Mod content:** CurrentHill Iran assets, the RetLab Iran Air Defense Pack (3rd Khordad and
Bavar-373, and the Sejjil-2, Emad, Kheibar, Fattah-2 and Shahed 238 missile sites; Retribution
support is in, the mod is not released yet), High Digit SAMs (Ultimate Compilation — S-400, SAMP/T,
Pantsir-SM, period EWRs), and the optional Expanded F-4E Weapons Pack (check it on the Mods page
to arm the Heatblur Phantom for Weasel SEAD; without the mod the jet falls back to stock Shrike
fits). Plus a rebuilt settings screen with difficulty presets and a seven-mechanic Vietnam Ops
page (Arc Light, flak gauntlet, naval gunfire, trail convoys, Super Gaggle, FAC(A) marking,
snake and nape).

Existing campaigns keep whatever settings they were saved with.

---

## Running from source

Same as upstream. Windows, PowerShell:

```powershell
.\scripts\bootstrap-env.ps1
.\scripts\check-env.ps1
.\venv\Scripts\python.exe -m qt_ui.main
```

You need a working DCS World install. MOOSE-dependent features assume the bundled plugins under
`resources/plugins/` are present. Full upstream setup and dependencies:
[`README.upstream.md`](README.upstream.md).

### Environment health

This repo is sensitive to Python drift on Windows. If `.venv` was created from a Python install
that later moved or was removed, every repo-local command fails the same confusing way.

```powershell
.\scripts\bootstrap-env.ps1  # find Python 3.14, recreate .venv, install requirements
.\scripts\check-env.ps1      # verify Python, venv, and Git LFS auth
```

`check-env.ps1` also warns on unauthenticated Git LFS, a common cause of push failures.

### Checks before pushing

```powershell
.venv\Scripts\python.exe -m black --check .      # formatting
.venv\Scripts\python.exe -m mypy game tests      # type checking
.venv\Scripts\python.exe -m pytest tests -q      # unit tests
```

---

## Relationship to the mission-building workspace

A separate, private mission-building workspace sits alongside this repo (campaign plans,
`.miz` files, and Mission-Editor scripts not yet integrated here).

These started as standalone ME scripts and are now integrated — do not use the standalone
versions:

- **C-130J EW/ISR** → `resources/plugins/c130j/` (`FlightType.JAMMING`). Supersedes the retired
  generic `ewrj` / "EW Jammer Script".
- **QRA / MOOSE EASYGCICAP** → `resources/plugins/intercept/` (per-squadron `intercept_reserve`)

This repo is the engine-level side: capabilities planned and spawned by the campaign generator
rather than hand-placed in the Mission Editor.

---

## License

DCS Retribution is LGPL (see [`LICENSE`](LICENSE)). Upstream authorship and history are
preserved; RetLab additions are under the same terms.
Upstream: <https://github.com/dcs-retribution/dcs-retribution>.
