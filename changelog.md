# Retribution v1.7.2 (RetLab)

## Features/Improvements
* **[Mods]** RetLab Iran Air Defense Pack: the Meraj-4 search radar sees 243 NM, and the Sayyad-4B homes on its own radar for the last 13.5 NM.
* **[Campaigns]** Fulda Gap 1985, Baltic Fury and Northern Shield 1988 use airfields new in DCS 2.9.32: the CF-18s at Baden-Soellingen; Ahlhorn and Kluczewo take Bremen's and Szczecin's overflow; Vaerlose and Sjobo take the AWACS, tankers, airlift and Viggens.
* **[Performance]** Base-capture triggers test their flag before scanning the zone, and Skynet checks each radar contact once per update instead of once per SAM site. Both from Drexyl's Retribution-Moose branch.
* **[Campaigns]** New campaign: Germany - Central Front 1989. Day 1 of a Pact attack in August 1989: 22 bases, one squadron of each aircraft type per side at its real 1989 field at half strength (about 300 aircraft), about 90 real SAM and radar sites near the fronts, four fronts. New factions NATO Central Front 1989 and Warsaw Pact Germany 1989. Stock DCS only.
* **[Data]** DCS 2.9.32 map data: 20 new Cold War Germany airfields (among them Lahr, Baden-Soellingen, Ahlhorn, Oldenburg, Strasbourg, Stuttgart and Vaerlose) and Kola's Hasvik, Honningsvag and Vardo, plus the patch's parking and beacon changes on both maps.
* **[Loadouts]** The A-6E Anti-ship fit carries 2 Walleye II, the AWW-13 datalink pod and 2 tanks; campaigns before 1972 get Walleye I.
* **[Mission Generation]** Soviet-style FARPs can also field the civilian ATZ-5 fuel truck.
* **[Mission Generation]** The mission-start pop-up is now one card. The second card ("Get started up, Contact ground @ 249.50 when ready to taxi") and its beep are gone, and so is the plugin option that set its ground frequency.
* **[Foothold export]** An options window before the export: the start (Foothold style with blue at one base, a neutral middle, or the campaign as drawn), blue's starting base, the era, starting credits and ground groups per zone. Choices are kept per campaign.
* **[Campaigns]** Red Tide, Crossing the Rubicon, Baltic Fury, Northern Guardian, Fulda Gap 1985 and Northern Shield 1988 add 118 real SAM, AAA and early-warning sites from S3ntry's Germany CW Template, each drawn unit by unit in its revetment.
* **[Campaign doctrine]** New setting *Red flies air patrols only* (Campaign Doctrine > General): the red auto-planner flies its air patrols, support flights and close air support over its own front lines, and nothing offensive. Off by default; on in Operation Syrian Shield.
* **[Campaign AI]** Red's attack packages fly in 2 or 3 grouped raids spread from their earliest arrival to the end of the mission, with SEAD and DEAD first in each raid.
* **[Campaign AI]** Red no longer plans attack packages that cannot reach their target before the mission ends (a far escort or a long takeoff queue); their jets stay free for other tasks.
* **[Campaigns]** Removed COIN and its two campaigns, Operation Enduring Resolve (Afghanistan) and Operation Inherent Resolve (Iraq): the insurgency settings, the `coin` plugin, the suspected-activity circles and the HVT chip on the map ribbon. Old saves drop the settings.
* **[UI]** Removed the debrief's flight report cards and the local chart base map buttons. The debrief is one column again; a campaign saved on a local chart opens on Clarity. Per-flight sortie records stay.
* **[Settings]** Removed three options nobody used: auto-planner target unpredictability, Approximate target precision and Record radios for Tacview. Targets are always exact, and the planner works its targets in priority order. Old saves drop the settings. Command-center kills still cut the enemy's offensive packages, but no longer reorder its targets.
* **[SkyEye]** Removed Voice ATC: the Ground, Tower, Departure and Approach bots, their frequencies, chart points and the ATC kneeboard card. Player flights preset each field's DCS tower again. Old saves drop the setting.
* **[Voice bots]** Removed the SkyEye voice bots: Voice AWACS on SRS, the ABCCC package controller, Vacuum's radar calls and File > Voice bots. Vacuum still flies as a silent ELINT orbit. The package frequency is named Strike on the comm card, kneeboard and DTC. Silence AI ATC is off by default, as upstream.
* **[Campaign]** The Export to Foothold toolbar button writes the campaign's bases, owners and SAM and ground sites into Leka's Foothold mission for the same map, for a persistent server.
* **[Mission Generation]** New setting **Silence AI ATC**, off by default as upstream: every airfield and FARP tower starts the mission silent; carriers keep theirs.
* **[Factions]** New faction Syria 2011 (S-300): Syria 2011 with the SA-10 (S-300PS). Operation Syrian Shield uses it, with one SA-10 and one SA-5 at Deir ez-Zor.
* **[Campaigns]** Operation Syrian Shield: blue starts with 68 aircraft (was 43): 8 A-10Cs at a new blue Rayak, helicopters at Shayrat, one 24-ship Hornet squadron plus 4 F-14Bs on the carrier, 4 F-15Cs at Ramat David, and no LHA. Red uses Syria 2011 and adds MiG-21bis, Su-17M4 and MiG-29A at Tiyas plus 4 armor groups. Both sides start with 1500, and every squadron starts full.
* **[Campaigns]** Operation Syrian Shield follows the JTF-191 airframes: 4 F-15E Suite 4+ at Ramat David, 4 CH-47F at Shayrat in place of the UH-1Hs, and the carrier sails as CVN-73 George Washington (a Supercarrier hull). Dynamic player slots with hot start are on by default.
* **[Campaigns]** Operation Syrian Shield: red has no AWACS or tankers. The A-50 and IL-78M squadrons are gone and their spots go to more MiG-29As and MiG-23s.
* **[Campaigns]** Operation Syrian Shield: Tabqa is a red airfield with 12 MiG-21bis, 8 L-39ZA and 4 Mi-8, two SAM sites, two SA-9s, four ZSU-23-4s, an early-warning radar and IADS nodes.

## Fixes
* **[Campaign]** A drawn (FIXED) SAM site the owner cannot field gets a random one of the owner's systems for the task, instead of SA-6 every time when the drawn site has a P-19 search radar.
* **[Foothold export]** Exports on Caucasus no longer fail with "no bc:addZone loop"; the export finds Leka's zone list however his map writes it.
* **[Foothold export]** Airfields outside the campaign start neutral, not red or blue as Leka's mission had them; the campaign's own airfields start on their owner's side.
* **[Foothold export]** Every map's export gets its own save file. Germany, Sinai, Syria, Afghanistan and Kola name their save in a form the export missed, so those exports loaded the last Foothold save for that map.
* **[Foothold export]** Every campaign airfield gets Leka's dynamic-spawn setup, so the starting base and captured fields have player slots; red's AWACS is the red faction's AEW&C (an A-50 when it has none) instead of his E-3A.
* **[Plugins]** JTAC lasing call: bullseye in nautical miles plus an MGRS grid, the unit's display name, and one target per JTAC at a time (was up to four on the same code, with kilometers and internal type names).
* **[Air Defense]** KS-19 flak sites no longer join the red air-defense network: the Fire Can is a gun-laying radar, not early warning. The guns still fire on their own.
* **[Campaigns]** Operation Syrian Shield: Siyah Brigade has an ammo depot. Whoever holds it can put 60 or more vehicles on the front instead of 15; blue takes it on turn 1, so the front was capped at 15.

# Retribution v1.7.1 (RetLab)

## Features/Improvements
* **[Campaigns]** Eight RetLab campaigns preset fewer settings, so your saved defaults decide more: no mission range on Fulda Gap, Red Bear or Northern Shield, no host red scramble, no cautious blue planner on Red Tide and Baltic Fury, and none of Red Flag 81-2's skill, label, day-only or automation picks. New games only.
* **[Mission Generation]** An AI BARCAP running low on fuel with more than 20 minutes of station left flies to a tanker it can use, refuels and returns to its orbit. Setting: AI CAPs refuel on station (on).
* **[Mission Generation]** Civilian air traffic is rebuilt: real civil types only (Yak-40, An-26 on the ex-Soviet maps, light planes, civil helicopters), a steady number in the air all mission, routes clear of the front and every known SAM ring, and an Off / Light / Normal / Busy setting (default Light).
* **[Plugins]** CTLD runs on MOOSE's CTLD instead of the old CTLD script. The F10 cargo menu is MOOSE's (CTLD > Manage Troops > Drop Troops). Fixed-wing paradrops need 540 to 3,000 ft AGL and under 150 kt.
* **[Campaigns]** Persian Gulf - Eastern Reach 2025: Marines at Bandar-e-Jask drive up the Minab-Jiroft highway to Kerman, with strikes flown 300 NM or more from the UAE. Needs the CurrentHill Iran and USA packs, the RetLab Iran Air Defense Pack and the F-15EX V3 mod.
* **[Campaigns]** Eastern Reach 2025: six missile launch sites, a Bavar-373, a 3rd Khordad, a radar and a missile works north and east of Kerman, 400 to 440 NM from Al Dhafra. The mission range cap is 460 NM.
* **[Modding]** Blufor Current, NATO Baltic 2027 and WRL - Task Force Blue list the F-15EX (CFTs) when the F-15EX V3 mod is ticked.
* **[Modding]** Support for the F-15EX V3 mod (Spino v3.0): the F-15EX (CFTs) and F-15IA, with air-to-air loadouts. USA 2020, Israel 2017 and Bluefor Modern list them when the mod is ticked in New Game.
* **[UI]** Campaign, unit, faction and other data files load about six times faster; the New Game campaign list opens in under a second.
* **[Flight Planning]** Every airplane's route bends around known enemy SAM rings it does not need to enter, not only a package's join and split legs, when the way round is no more than half again as long. Your flights avoid only the sites you know. The package window names any ring a flight still crosses. On for new games.
* **[Campaigns]** Fulda Gap 1985 and Northern Shield 1988: every drawn SA-2 site has 6 launchers; 8 sites had 4.
* **[Campaign]** Send a friendly armor group, or part of it, to a map point, a base or a front line from its window. It drives one turn's distance after each mission, trucks towing its guns.
* **[Campaign]** Supply convoys drive a set distance a turn (120 road miles, 60 off-road) and keep their place, so a long road takes more than one turn. On for new games.
* **[Outside AI]** An outside AI that plans red can move red armor groups, red base reserves and red SAM batteries through /retribution-ai/ground/movement. Red's own planner never moves ground units.
* **[Campaign]** Send spare armor from a base's stock out as its own group, and a moved group that its side's front sweeps over joins the base behind that front.
* **[Campaign]** Short-range SAM batteries checked in DCS (Osa, Tor, Buk-M3, C-RAM and others) stop and fight a jet that comes at them while they are moving, then drive on.
* **[Campaign]** Move a whole friendly SAM or radar site to a new spot. It is off the IADS while packed and rejoins it, wired by range, where it stops.
* **[Plugins]** Missions no longer load MIST. Every script that used it runs on MOOSE or the plain DCS API; Skynet keeps the few MIST functions it calls in its own file.
* **[Plugins]** The bundled MOOSE is updated to its develop build of 2026-11-08 (from 2025-10-13).
* **[Mission Generation]** Flights that take off or land in the dark get night-vision goggles where the jet can carry them alongside its helmet sight (A-10C II, Harrier, Strike Eagle, Mirage 2000C). The F-16C and F/A-18C keep JHMCS.
* **[Campaigns]** Northern Shield 1988: the Magdeburg SA-5 has a launcher on every pad of its two batteries, 18 in all.
* **[Campaign]** Operation Gazelle: the A-4E Skyhawk flies from Hatzor again, the E-2C Hawkeye and Egypt's SA-5 are gone (neither existed there in 1973), Fayed, Kibrit and Abu Suwayr are Egyptian airbases, and Egypt has a Scud site east of Cairo.
* **[Faction]** Egypt 1973 fields the T-62, AT-3 Sagger teams, the BTR-60 in place of the BTR-80, KS-19 guns and the Scud-B; it loses the SA-5. Israel 1973 has no AWACS.
* **[Mission Planning]** The package window has a **Fill support** button. After you add your main flight, it adds a 2-ship escort and one 2-ship SEAD flight where the route needs them, counting only SAM sites on your map.
* **[Plugins]** Removed five plugins nobody switched on: Moose Soundhandler, F10 marker commands, Moose ATIS (and its kneeboard ATIS column and Airfield Directory), BigEye EWR and the LotATC export.
* **[UI]** Save your own loadouts from the payload tab. A saved loadout is listed as "Saved: <name>" for that aircraft in every campaign, and can be a blue squadron's loadout for one task. Its missiles step up to the newest variant, then the campaign date steps them down.
* **[Loadouts]** Loadouts in the DCS Mission Editor's UnitPayloads folder are no longer read, so none can replace a shipped loadout.
* **[Mission Generation]** A mission leaves out the scripts that have nothing to do in it: Airboss without a carrier, CTLD without transport flights or JTACs, C-130J Mission Systems without a C-130J-30, CSAR when it is off, Skynet without air defenses, and the scripts of settings that are off.
* **[Squadrons]** About 220 new squadron presets for real units whose paint ships with DCS, among them the F-100D, P-51D, F4U-1D, early F-14A, JF-17 and J-11A, which had none, and 34 presets gain their unit's other stock tail-number skins.
* **[Mission Generation]** F-16 and F/A-18 presets follow the order of a sortie: Ground, Tower, Departure, AWACS, STRIKE, Vacuum, tankers, Approach on COMM1; the other flights in the package on the second radio.
* **[Campaigns]** Caucasus - 1968 Yankee Station: re-laid at about 1.5x scale. The DMZ moves up the coast to Tuapse, Da Nang to Novorossiysk and Haiphong to Kobuleti; Khe Sanh is besieged on Route 9 by a second front fed by the Trail, which runs over the Shaumyan pass to Tchepone; a battleship gun line sits off the DMZ. Needs a new game.

## Fixes
* **[Loadouts]** A-4E Skyhawk CAS fit: two Mk-82 Snakeyes instead of plain Mk-82s, so a low CAS pass lays snake-and-nape fire.
* **[Campaigns]** Anatolian Reach: 14 Syrian and Gaziantep air-defense sites move to new spots, each under a runway approach or on high ground near the field it defends and checked in DCS for slope and buildings. New games only.
* **[Vietnam Ops]** Arc Light: the B-52 flies over its target with its bombs aboard and the carpet is the whole strike; it used to drop its own load on the same target as well.
* **[Campaigns]** Northern Shield 1988, Fulda Gap 1985, Desert Storm, Red Bear 1985 and Anatolian Reach now credit the work they are built on: Starfire's campaigns and faction, Carsten's Cold War Germany Framework and Fuzzle's Operation Allied Sword.
* **[Campaign]** An unrescued pilot is taken prisoner only in enemy territory and within the new capture radius (default 30 NM) of the nearest enemy base; anyone else is missing in action. Before, the nearest enemy base anywhere on the map held them. Adopted from upstream #929.
* **[Campaign]** Ending a turn no longer crashes with "Only downed pilots may go missing in action" when a downed pilot's record outlived the pilot, and an ambient supply convoy on a road with no path is skipped instead of stopping the turn.
* **[Campaigns]** Eastern Reach 2025: New Game ticks the Super Hornet, F-22A and UH-60L mods. Unticked, the carrier's Super Hornets came out as F-14Bs, the F-22s as AH-1Ws and the Black Hawks as SH-60Bs.
* **[Flight Planner]** A player escort's route turns for home at its Escort Hold. Before, it ran on to a point on top of the target, through the SAM rings its package launched from outside of.
* **[Modding]** F-15EX V3: the fuel plan no longer counts AMRAAMs on the conformal stations as drop tanks.
* **[Fuel]** The Payload tab's fuel plan counts ground time, the hold and low legs; the F-4E burns at rates measured from flown sorties (cruise 25 lb/NM, was 17); the line leads with what the jet lands with and names the tanker only when it is needed.
* **[Campaign]** Operation Gazelle: Melez's MiG-15s fly fighter tasks instead of ground attack (two 50 kg bombs could not hurt tanks), and Hatzor's A-4s fly only air-to-ground tasks, never fighter escort.
* **[Faction]** Israel 1973's description names the later units that stand in for 1973 equipment DCS lacks.
* **[Campaign]** Operation Gazelle: AAA guns no longer spawn on the Tel Nof runway or beside the Hatzor runway, and Kedem is an Israeli field instead of an Egyptian base behind Israeli lines.
* **[Plugins]** QRA alert jets scramble again. The 2026-11-12 MOOSE update dropped the dispatcher QRA used; QRA now runs on MOOSE's EASYGCICAP, with a hidden anchor static placed clear of each alert field.
* **[Campaigns]** Red Flag 81-2: types that do not fit January 1981 are gone. The CH-47D Chinooks are now CH-53E Sea Stallions (the USAF flew CH-53s, never Chinooks). The RF-101B photo squadron (retired 1975) and the AH-1W Cobras are dropped. New games only.
* **[Campaign AI]** With *Auto-planner reads the weather* on, a thunderstorm now holds front-line CAS behind the strike, OCA and SEAD packages, as the setting says. CAS used to be planned first whatever the weather.
* **[Campaign]** A campaign marker outside every base's zone now goes to a base up to 35 km away (was 25 km) when its fallback owner is over 50 km off. In Desert Trident the warehouse beside King Abdullah II is red, as the base it sits beside. Six markers move across the shipped campaigns. New games only.
* **[Campaigns]** The Syria campaigns are back on their stock SAM markers: the Levant template sites added to Anatolian Reach and 15 other campaigns sat off the current map's revetments.
* **[Plugins]** Smart threat reaction follows a missile that locks late or switches targets, and keeps the targeted flight evading until the missile is gone.
* **[Campaign]** A turn no longer fails when the trail convoy's drawn road runs through enemy ground; that road is skipped and the next one used. Seen on turn 1 of COIN Enduring Resolve.
* **[Mission Generation]** A carrier with no curated comms card (the Vietnam War Vessels carriers, Vinson, Invincible, 25 de Mayo, Bennington, Type 071, Canberra, Juan Carlos) keeps the same TACAN channel and ident every mission instead of a new random ident each turn.
* **[Mission Generation]** Parked aircraft no longer spawn at the field under the bullseye, or along a line to it, as if a player flight passed there.
* **[Vietnam Ops]** The Super Gaggle only takes helicopters and jets no flight already flies that mission, and is planned when the mission is built, so the first mission has one too. Naval call-for-fire only answers a map marker a player placed. The flak gauntlet's gun scan is spread over 30 seconds instead of one frame.
* **[UI]** The top-bar weather strip and the Time & Weather window describe the weather the same way: the same cloud names, wind heights in feet, and the strip now shows cloud base, temperature, altimeter and fog or dust. A cloud-preset sky with fog no longer reads "No fog" on the strip. Fog and dust numbers in the window show only when their box is ticked.
* **[Mission Generation]** On the Syria and Sinai maps the West Bank counts as Israel, so the F-16 HSD draws the Jordan River as the Israel-Jordan border.

# Retribution v1.7.0 (RetLab)

## Features/Improvements
* **[Campaigns]** A drawn FIXED air-defense site keeps its spots when the owning faction fields a different SAM: support units it lacks are left out, and its own radars and launchers go into the drawn spots.
* **[Mission Generation]** The ABCCC calls "push to join" when the package leaves its hold, then "execute" once the strikers and escorts are at the join point. A late flight gets 3 minutes, then the package executes without it. AI flights that reach the join early orbit there until execute.
* **[Mission Generation]** The ABCCC calls "All players, check in" 3 minutes before the push; a player who stays silent holds or misses the push by their role in the package.
* **[Campaigns]** New Caucasus campaign, Abchazian Blitz: Georgia and a European air force against Russia's Southern Military District in 2018, with its two factions and six squadrons. Adopted from upstream #976.
* **[Mission Generation]** A player flight can be marked "AI fills if no player" on its General tab. If nobody takes its player seats in the first 5 minutes, an AI copy of those seats starts in the air at the planned takeoff time and flies the same tasking. A setting ticks the box on every player flight by default.
* **[Campaign AI]** The AI connect link says whether the enemy base behind each front can be captured yet, lists the ground groups that still block it as targets, and says how many more aircraft each red squadron can order. (ideas from Hussar2477)
* **[Campaign AI]** The AI connect link's last-turn page says what killed each side's losses: enemy aircraft, SAM, AAA, ship, ground fire, own side or unknown, and which types and weapons shot aircraft down. The mission now records the killer of each kill. (idea from Hussar2477)
* **[Campaign AI]** The Outside AI plans red setting (Campaign Management) hands red's missions and purchases to an outside AI on the AI connect link: it plans packages, sets TOTs and front stances, and buys and sells. If red has no packages at Take Off, the game plans red's missions as before. Off by default.
* **[UI]** Developer tools > Copy AI connect link gives an outside AI (Claude Code, for example) a read-only view of the enemy's turn, so it can report problems in red's plan. It cannot change anything. Ported from juanjux/dcs-escalation.
* **[Campaign]** Anatolian Reach: red keeps one S-300 (an SA-10 at Incirlik) instead of six, and blue adds a Patriot and a Hawk at Tel Nof and at Ben Gurion.
* **[Campaign]** Anatolian Reach: Diyarbakir adds a Russian Tu-22M3 regiment and its MiG-31s wear the 174th Guards paint; Bassel Al-Assad and Aleppo fly the Syrian Arab Air Force (MiG-29A, Su-24M, Mi-24P in Syrian paint). Sanliurfa's Su-25Ts wear Russian paint, Turkey no longer flies an E-3A, and the carrier and Israeli F-16 squadrons are fixed units instead of random picks. Red adds the Syrian MiG-21, MiG-23, MiG-25 and Su-22 and swaps the Ukrainian T-80UD for the T-80B; blue can no longer buy US bombers, attack jets or a KC-130.
* **[Campaign]** Anatolian Reach: Akrotiri no longer has an E-3A; blue's AEW&C is the IAF 192nd's E-2Cs at Tel Nof and the carrier's VAW-125.
* **[Campaign]** Anatolian Reach: blue's ground units are Israeli (Merkava IV, M60A3 as the Magach, M113, Vulcan, Chaparral; no US-only vehicles), and red adds the Syrian army's T-55, BMP-1, BRDM-2 and S-60 guns.
* **[Campaign]** Anatolian Reach: Tel Nof adds the IAF 192nd Squadron's E-2C Hawkeyes (user-files livery).
* **[Campaign]** Anatolian Reach: the 133rd Squadron flies F-15E Strike Eagles in Baz 2000 paint, the 106th stays on F-15C BARCAP, Ben Gurion adds the 131st Squadron's C-130Js and Tel Nof the 125th Squadron's OH-58Ds (user-files liveries).
* **[Campaign]** Anatolian Reach: Tel Nof adds the 113th Squadron's Apaches and the 124th Squadron's Black Hawks (UH-60L mod) in IAF paint. They can't reach Turkey from Israel, so they wait for a forward base.
* **[Campaigns]** Syria - Anatolian Reach draws 41 real Syrian and Turkish air-defense sites unit by unit from the Levant SAM template (freeware, DCS user files), so each launcher and radar sits in the map's own emplacement. Red gains the SA-2 and SA-5. A drawn group of radars alone now builds as an early-warning site.
* **[Campaign]** Syria - Anatolian Reach: 12 more air-defense sites and 6 more early-warning radars. Northern Syria gets a ring around Aleppo, Latakia, Tabqa and Tal Siman, Gaziantep gets a site, and Konya gets an S-300 group at Seydisehir and a site at Bozkir on the approach from the sea.
* **[Campaign]** Anatolian Reach: Tel Nof and Ben Gurion are Israeli bases. Tel Nof has both F-15C squadrons, an F-4E Kurnass squadron and a CH-53E squadron; Ben Gurion has a C-130J transport squadron.
* **[Campaign]** Anatolian Reach: Konya adds the 132nd Filo's F-4E 2020s and an F-5E squadron; Chukurova adds Army UH-1Hs, Gendarmerie Mi-8s and Land Forces CH-47Fs; the AH-1W squadron wears Turkish paint.
* **[Mission Generation]** Anti-ship flights are dealt across the ships of a sea group instead of all attacking the same one. The first two flights take the escort with the longest-reach SAM, the next two the carrier, then one flight per remaining ship. The deal covers every anti-ship package on that group, for both sides. A flight whose ship is already sunk attacks the next in line.
* **[Plugins]** Voice ATC: Ground names your spawn spot ("from spot 42, taxi to runway 23") and sends you back to it after landing; a chart file can give SOP departure turns ("cleared for takeoff, right turn 280") with the exit your route leaves by.
* **[Plugins]** Voice ATC: Approach clears an ILS, TACAN or LOC approach in low weather or when you ask for one ("request ILS"), from the Kola, Falklands and Nevada plates, or a generated 12-mile straight-in at any other ILS runway; Tower then clears you to land. The ATC card lists the approaches.
* **[Mission Generation]** New ABCCC task for the C-130J-30 (ABCCC): it runs player packages on a common STRIKE frequency through SkyEye with check-in, push, hold or abort, and egress calls, and the package's AI follow them. Off by default.
* **[Plugins]** Removed the Ballistic missile strikes plugin (the F10 radio menu that called rounds from a Scud, Iskander or ATACMS launcher onto a map marker). The launchers themselves are unchanged.
* **[Mission Generation]** The briefing screen picture is drawn for each mission: campaign, turn, date and time, weather, and your flights.
* **[Mission Generation]** Briefing flight lines start with the callsign, use the aircraft's display name, label the target, and list ally flights in departure order.
* **[Campaign]** No campaign turns on the EA-6B Prowler mod or has a Prowler squadron. Anatolian Reach, Gran Polvorin, Desert Storm, Inherent Resolve, Operation Blackball, Pacific Repartee, Scenic Merge and Scenic Route each lose their one Prowler squadron. The mod can still be turned on for a new game.
* **[Campaign]** Carrier and LHA groups sail the faction's supply ship as a third group behind the carrier and its escorts.
* **[Flight Planner]** With front line battles spread along the border, a CAS flight's FLOT start and end sit on the outer battles, with up to 3 battle stops between. The AI searches its engagement range around each stop.
* **[Mods]** Support for the CurrentHill German Military Assets pack (1.5.0), behind a New Game checkbox: 25 units, with the combat units, artillery, air defense and the F124 frigate in Blufor Current. The Patriot KAT1 battery moved here from the USA pack, and saves follow it. Ported from juanjux/dcs-escalation.
* **[Mods]** Frenchpack 5.0: the FELIN rifleman, LRAC gunner and PGM marksman are selectable; the pack's own VAB Mephisto is gone and saves move to DCS's native one. From juanjux/dcs-escalation.
* **[Mods]** Spanish Naval Assets pack 3.3.0: the Juan Carlos I spawns as the hull whose deck elevators move. The Aegis frigates carry a 150 km threat ring and the unarmed amphibious ships none. From juanjux/dcs-escalation.
* **[Units]** The eight CurrentHill units built into DCS 2.9.31 can be used in factions: ZTQ-15, BMD-2, AMN-2 Atlet, PGZ-09, ZU-23-2 on Ural 4320, Ural Typhoon-U, ZIL-131 and ZIL-131 Kung C2. They need no mod.
* **[Campaign]** Removed the friendly convoy ambush: the hidden enemy teams on your supply roads, the **Friendly convoy ambushes** setting and the TROOPS IN CONTACT trigger. Supply convoys themselves are unchanged. A save that still holds ambush teams loads with them deleted.
* **[Flight Planner]** A package made from the map is Coordinated by default: its TOT moves to 2 to 8 minutes after the SEAD or DEAD package hitting a SAM that covers its target, and is worked out again at Take Off. With no such package it flies ASAP and the package window names the uncovered SAM.
* **[Campaigns]** New Falklands campaign, Operation Corporate 1982: the war from the San Carlos landing, playable as either side with Invert Sides. Ships two factions, UK Falklands Task Force 1982 (stock DCS) and Argentina Falklands 1982 (stock DCS plus the community A-4E), and 20 squadrons named for the real 1982 units.
* **[Campaign AI]** An automatic cruise missile raid no longer picks a target whose straight-line path passes inside the ring of an enemy SAM site with point defense. It takes the next-best clear target, or holds its missiles that turn.
* **[Campaigns]** New Iraq campaign, Desert Aladeen: The H-3 Front. A rebuild of Starfire's Desert Aladeen with the sides reversed: blue fights east from the three H-3 strips against a red that holds Baghdad and the rest of Iraq, with a north-west target set. Ships two stock-DCS factions, USA 2012 and Republic of Wadiya 1991.
* **[Mission Generation]** A new flight's data cartridge now waits for the pilot to load it from the DTC page. Set Load at spawn on the flight's DTC tab to keep the old behavior.
* **[Mission Generation]** A new flight's DTC tab starts with ticks for its task: the front line only on CAS, every known SAM on SEAD and DEAD, the long-range SAMs on CAP, the SAMs within 40 NM of the route on strike, CAS and escort. Save as my default keeps your own ticks for that aircraft and task.
* **[Flight Planning]** Removed escort jamming: the Escort Jammer task, the Escort jamming plugin and the **Max escort jammers airborne per side** setting. The EA-18G Growler and EA-6B Prowler fly SEAD and SEAD Escort, at upstream's priorities. A saved Escort Jammer flight loads as a SEAD Escort.
* **[Campaign Design]** A campaign `.miz` group named with the prefix `FIXED` generates as drawn: every unit of the air-defense site keeps its position and heading instead of a stock layout around one marker.
* **[Mission Generation]** Tanker, AWACS and CAP orbits on the F10 map are outlines in one colour per job (tanker green, AWACS amber, CAP cyan) with larger labels, so overlapping boxes stay readable over the sea.
* **[Settings]** Removed five options: **QRA radio scramble callouts**, **Battle damage at depleted bases**, the auto-planner's recon flight on Strike, DEAD and Armed Recon packages (TARPS can still be fragged by hand), the **Domination victory** and **Attrition victory** sliders (a campaign's own victory conditions are unchanged), and **Package code words**. An old save with any of them set loads normally.
* **[Campaign]** Fixed SAM sites (SA-2, SA-3, SA-5, SA-10/20, S-400, Patriot and Hawk) are always known: their composition and threat rings show from turn one, on the map and in the jet's data cartridge.
* **[Mission Generation]** Each front's ground units fight a battle in every sector along the border between the two sides' territory, out to the Maximum frontline width, instead of on one short line across the road. Setting: Front line battles spread along the border (on by default).
* **[Campaigns]** New Germany campaign, Fulda Gap 1985: the Central Front in September 1985, built for the 23rd TFS's F-4Es at Spangdahlem, against the Group of Soviet Forces in Germany and the East German air force. Ships two stock factions, NATO Central Front 1985 and Warsaw Pact Central Front 1985.
* **[Campaigns]** Fulda Gap 1985's Hawk, SA-2, SA-3, SA-5 and S-60 sites are drawn unit by unit at Carsten's Cold War Germany Framework positions, and the Kaltennordheim SA-5 has its launchers.
* **[Campaigns]** Fulda Gap 1985: RAF Germany Phantoms (No. 92 Squadron, 8 at Bitburg) and Canadian CF-18s (409 Squadron, 6 at Ramstein) join NATO.
* **[Campaign]** Fulda Gap 1985: the Bundeswehr fields the Leopard 2A4 beside the Leopard 1A3.
* **[UI]** The payload editor picks the A-10's GAU-8 ammunition (Combat Mix, HEI or Target Practice) and saves it with the payload. Ported from juanjux/dcs-escalation.
* **[Mission Generation]** The Germany Cold War map has country borders. East Germany is drawn as its own country until October 1990 and as part of Germany after it, so kneeboard maps, data cards and neutral border defense match the campaign's year.
* **[Data]** The AV-8B can fly fighter patrols and escorts on four AIM-9L Sidewinders. The auto-planner picks it last, after any real fighter.
* **[Mission Generation]** A player Heatblur F-4E or A-6E spawns at Aircraft Condition 90 (75 before 1980) instead of the module's showroom 100, unless you set it.
* **[Campaign]** A Heatblur F-4E or A-6E squadron's player jets spawn with Wear and Tear that rises with the hours the squadron flew and falls each turn, up to 50.
* **[Mission Generation]** The F/A-18C data cartridge names each radio preset after what it tunes: your flight, AWACS and tankers by callsign, then PKG, JTAC, DEP, ARR and DVT.
* **[Mission Generation]** The F/A-18C data cartridge draws the nearest land border as the SA page's dashed line and the next border as its solid line, the front line on CAS flights only, the package's lane from the IP over the target, and lists the boats, the home, arrival and divert fields and the map's other TACANs, nearest the route first, as TACAN stations.
* **[Campaign]** HQ requests now favor IADS nodes (EWRs, and the command posts, comms and power wired into the IADS network), then strike targets. SAM sites, armor and ships are asked for less often.
* **[Campaign Management]** HQ requests: each turn HQ asks the players to take out up to three enemy targets the auto-planner put no package on, one easy, one mid and one hard to reach. Each stays open for 2 to 5 turns. They are listed under HQ REQUESTS on the map's status bar, ringed in gold on the map, marked in the target panel and on the kneeboard of a flight sent against one, and the SITREP notes the ones destroyed. A request pays nothing. On for new games; older saves keep it off.
* **[Factions]** New `[CH] Iran 2025` faction with the RetLab Iran pack's later kit: the Sayyad-4B Bavar-373, the Bavar-373-II, and the Fattah-2, Kheibar and Shahed 238 launchers. `[CH] Iran 2020` no longer fields them, so a 2020 campaign keeps a 2020 lineup.
* **[Mods]** The RetLab Iran Air Defense Pack's own Sejjil-2, Emad, Kheibar, Fattah-2 and Shahed 238 launchers fill Iranian missile sites. They replace the third-party Iranian missile mods, and their Mods-page tick box is gone.
* **[Factions]** Iraq 1991 and Iraq 2000 can fly the MiG-25RBT, which DCS now lists for Iraq.
* **[Kneeboard]** Mission Info always shows QNH (with the departure field's QFE) and the surface wind, also when the Departure page carries the full weather. The flight plan has the Brg (true course) column again, at 15 pt so ten columns fit.
* **[Kneeboard]** Daytime kneeboard pages are less bright: text pages are mid grey instead of light grey, map pages light grey instead of near white. Colored text is darker to keep its contrast. The dark kneeboard is unchanged.
* **[Mission Generation]** SkyEye voices: American and British bots speak with Kokoro voices (Eric, Michael, Heart, Sarah; Daniel, Lewis, Emma, Isabella), which sound far more natural than the Piper ones. Needs RetLab's SkyEye build 5 and the Kokoro model in SkyEye's voices folder.
* **[UI]** The Loadout editor hides practice, captive, inert, smoke and illumination stores, TCTS pods and travel pods until "Show training and non-combat stores" is ticked. White phosphorus marking rockets are always listed.
* **[Campaign Management]** A player's Scud-type missile site can be given a target in its window: any enemy base or enemy site on your map in range. The pick is kept until the target is destroyed or captured. With no pick the site fires at a random enemy base as before. Based on Juan Jose Ruiz's dcs-escalation missile targets (LGPL-3).
* **[Campaign]** The auto-planner attacks a stocked enemy motorpool depot with Armed Recon, right after the front-line BAI targets, instead of a BAI or Strike package.
* **[UX]** A motorpool depot's map tooltip lists its parked reserve, the armor expected there next turn, the reserve too large to park and the armor leaving in transfers, and updates as you buy and transfer.
* **[Campaigns]** New Falklands campaign, Mount Pleasant 2032: a defensive war in which the UK garrison and a US Air Force detachment throw an Argentine landing off the islands. Playable as either side with Invert Sides. Ships two factions, UK-US Falklands Garrison 2032 (stock DCS plus the CurrentHill UK pack) and Argentina 2032 (stock DCS plus the community A-4E).
* **[Units]** The Airboss carrier rescue helo is the SH-3W Sea King in campaigns that start before 1992, and the SH-60B from 1992.
* **[Units]** Added the SH-3W Sea King (US Navy factions before 1990) and the Ka-27 Helix (Russian factions with the Admiral Kuznetsov) as carrier-capable transport helos.
* **[Factions]** Sea supply ships vary by faction: Soviet, Russian and Warsaw Pact factions sail the Bulker Yakushev; China, North Korea, Iran, Syria and Iraq the Cargo Ivanov; the UK Falklands 1982 task force the SS Atlantic Conveyor.
* **[Mission Generation]** The Radio discipline setting is removed. Every SkyEye voice bot accepts every call: ATC checks no readback and calls no rule bust, a call without the station or the controller's name is answered, and the ABCCC never waits on a player who stays quiet.
* **[Campaigns]** **New campaign: Kola - Northern Flank 1985.** The Soviets hold Finnmark and push down the one coast road toward Bardufoss while the Northern Fleet leaves Murmansk. Sweden and Finland are neutral and defend their borders. Blue flies from Bodo, Evenes, Andoya, Bardufoss and a carrier in the Norwegian Sea. Stock DCS units only, with two new factions: `NATO Northern Flank 1985` and `USSR Northern Fleet 1985`. Built from Starfire's *Able Archer 83*, which still ships unchanged.
* **[Campaigns]** New Germany campaign, Northern Shield 1988: Red Tide's war from the north. NATO holds Copenhagen, Sturup and Bornholm across the water and has to take the first East German coastal field by air assault before a land front opens, then drive south to Templin. Stock DCS only.
* **[Flight Planning]** Strike and DEAD flights plan one target steerpoint per site instead of one per unit. The Strike kneeboard page and the F-14B(U) JDAM page still list every unit.
* **[Mission Generation]** Waypoint times in the mission briefing show whole seconds.
* **[UI]** Take off no longer opens a "Waiting for mission completion" window: the mission's status and buttons fill the map area until you accept or abort. With Voice bots on, SkyEye runs with no window (a SkyEye log button shows its output) and the SRS server starts minimized.
* **[Cheats]** The OPFOR buy/sell/transfer cheat can buy, sell and transfer red's ground units from red bases that deploy them, and a transfer with no route or to the other side's base is refused before anything moves.
* **[UI]** Outside AI plans red is now a setting on Campaign Management > HQ automation, so it can be ticked on the new game wizard's Campaign options page as well as in Settings. The Developer tools tick box is removed; a save that had it ticked keeps it ticked.
* **[Kneeboard]** The F-4E's receive-only AUX radio now has presets: the flight, AWACS, Vacuum and STRIKE, so you can listen to one while you talk on COMM. They show in the AUX column of the comm card. COMM keeps every station you talk to.
* **[UI]** Removed File > Phone link: the phone map, its phone layout and the ntfy turn ping.
* **[Plugins]** Six plugins that only run a setting (GPS jamming, cruise missiles, naval magazines, the briefing popup, red scramble, neutral border defense) no longer have their own checkbox. The setting is the one switch.
* **[Plugins]** Plugin options use feet, NM and lb, every number has a sensible maximum, and the labels and descriptions are shorter and clearer. A few timing options players never needed are gone.
* **[Plugins]** Old saves drop the stored options of plugins and options that no longer exist.
* **[Plugins]** Alert (QRA) fighters scramble on what their side's AWACS sees, not only on ground radars. A side with an AWACS and no EWR used to get no scramble at all.
* **[Mission Generation]** Radio frequencies on the kneeboard, briefing, F10 map and in the app name the band the way a pilot reads them: `UHF 239.000`, `VHF 124.000`, with FM named where used. Beacon frequencies in kHz are unchanged.
* **[UI]** The Time & Weather window has a Randomize weather button. It fills the form with new weather near the turn's own, and ACCEPT applies it and keeps the flight plans. The RE-ROLL TURN button is gone, and Re-roll RED is renamed Re-plan RED.
* **[Mission Generation]** New setting **Record radios for Tacview (SkyEye)**: SkyEye records the AWACS, STRIKE, Vacuum, Ground, Tower and each player flight's frequency, one WAV each, which Tacview plays with the replay. Needs the matching SkyEye build.
* **[Campaigns]** New Afghanistan campaign, Red Bear 1985: a fictional winter war across the top of the map, a USAF F-4E wing out of Herat and Shindand against the Soviet 40th Army. Ships two stock factions, USAF 1985 and USSR 40th Army 1985.
* **[Factions]** Russia 1980 (Red Tide) fields the S-60 57mm gun, so Carsten's Prenzlau S-60 site in Northern Shield 1988 generates as drawn. Red Tide's AAA sites can roll it too.
* **[Mission Planning]** A flight's Waypoints tab has **Refuel before the push**: the flight tanks at a theater tanker between Hold and Join instead of after the strike. The stop after the strike is kept only if the jet cannot get home without it. AI flights fill to 90% there.
* **[Mission Planning]** BARCAP and TARCAP flights get **Refuel before station** on the Waypoints tab: the flight tanks at a theater tanker on its way out, and the station times stay put. AI flights fill to 90% there.
* **[Mission Planning]** Next to **Refuel before the push** and **Refuel before station**, **Minutes on the tanker** sets how long the stop is planned to take (1 to 60 min). It starts at 4 minutes a jet plus 1; **Reset** puts that back. Only the departure moves; the TOT and station times stay put.
* **[UI]** The top bar's Re-plan RED button is now Re-plan..., which re-plans RED, BLUE or both for the current turn. Blue packages with a player seat are kept as they are, and the planner skips their targets.
* **[UI]** New RetLab startup splash and mission briefing picture: an F-16 over a chart grid.
* **[Campaign]** Every campaign draws its supply routes and shipping lanes in its .miz (M-113 and cargo-ship route groups, waypoints set On Road), as upstream campaigns do. The yaml supply_routes and shipping_lanes lists are retired; the loaded routes are unchanged.
* **[Flight Planner]** Player flights get an ALIGN waypoint on final for the active runway (15 NM out, 2 NM for helicopters; carriers 50 NM astern on the angled-deck course) and hold straight out the departure runway. Two settings on the RetLab Features page, both on. Adapted from juanjux's dcs-escalation.
* **[Air defense]** Skynet's plugin options have **SA-2 go-live range** and **SA-3 go-live range** sliders (default 70%). They apply whether or not *Change when long-range SAMs go live* is ticked.
* **[UI]** The first save of a new campaign suggests a file name: the campaign name and today's date, e.g. `Fulda Gap 1985 2026-10-24.retribution`.
* **[UI]** Saved aircraft points are pins on the map: click one to rename or delete it, drag it to move it. The My aircraft window and the map follow each other. Ported from juanjux/dcs-escalation.
* **[Campaign Management]** Sectors decide the ground war in new games: a won front line battle takes the enemy sectors nearest the front, the front line sits on the sector edge, a base falls with its sector, and a road through enemy sectors carries no convoys. Setting: Sectors decide the ground war (on for new games).
* **[Mission Generation]** The F10 map fills each side's territory, blue-grey for blue and orange-brown for red, with the front line as the edge between them. A country holding no base is left unfilled.
* **[UI]** The campaign map has a Territory layer (on) and a Sectors layer (off) showing the named sectors, about 10 NM across, that the map is cut into.
* **[Campaign]** Ships keep their damage between turns and get 34 points of health back each turn. On by default; Campaign Management, **Ships keep their damage between turns**. The set-life trigger action is adapted from juanjux's DCS Escalation (LGPL-3.0).
* **[Mission Generation]** Flight group names are shorter: `MANTIS DEAD|31|FA-18C_hornet|` instead of `MANTIS DEAD|2|31|F/A-18C Hornet (Lot 20)|`, in the multiplayer slot list, LotAtc, Tacview, the C-130 handoff menu and the flight report cards.
* **[UI]** Settings: every SkyEye voice-bot setting (Voice AWACS, its frequency and callsigns, ABCCC, Vacuum, Voice ATC) is in one SkyEye voice bots section, with its own group on the RetLab Features page.
* **[Mission Generation]** SkyEye's AWACS and the ABCCC speak with voices from their squadron's country when SkyEye's extra Piper voices are installed.
* **[UI]** Removed SP Pilot Mode: the *Accept results & fly next* button, the sortie board, the pre-turn brief and the setting. The normal *Accept results* path is unchanged.
* **[Voice ATC]** Spangdahlem sends arrivals and departures through the 52 TFW SOP fixes: ALPHA, LAKE, BANGOR, BRAVO and TUCSON.
* **[Factions]** Added the DCS AI-only F/A-18A, Su-25TM, Mirage F1CR, F1JA and F1AZ, with loadouts taken from DCS's own fits. The Yak-40 and the F-14A Block 135-GR Early now appear in factions.
* **[Factions]** The base game's CurrentHill units join the modern factions: the Tiger UHT attack helicopter, BMP-3 ERA, Titan, M1296 Dragoon, and the HX77, HX81 and SLT-50 trucks. No mod needed.
* **[Mission Generation]** Factions from 2000 on build their FOBs inside a HESCO wall with watchtowers, tents and a gated entrance, and put a few tents and props beside the FOB's helipads.
* **[Mission Planning]** Auto-planned tankers and AWACS, and the first BARCAP wave at each station, are ASAP packages. Tankers were spread at random through the mission, so one could arrive long after the strikes that needed it. Relief BARCAP waves still arrive as the wave before them leaves.
* **[Campaigns]** 15 more Syria campaigns put 140 of their SAM and radar sites on the real sites from the Levant SAM template, drawn unit by unit. Only a marker with a real site of the same kind within 10 NM moves, so each campaign's balance is unchanged. Single-unit systems such as the SA-8 now build as drawn too.
* **[Flight Planner]** A tanker's **Set orbit speed** moved from the Payload tab to the Waypoints tab.
* **[Options]** Desired tanker on-station time can be set up to 300 minutes, up from 150.
* **[Plugins]** Removed the Troops In Contact (TIC) plugin. Front-line ground units now fight with DCS's own ground AI and drive the routes their stance gives them. Saves that had the plugin ticked load with its options dropped.
* **[UI]** The Time & Weather window shows sunrise, sunset and the moon for the chosen date and time, and sets temperature, altimeter, turbulence, fog and a dust storm. Wind altitudes read in feet.
* **[Data]** The F-14 squadrons carry their real radio callsigns (VF-11 Ripper, VF-32 Gypsy, VF-103 Victory, VF-143 Dog and the rest). They show on the F10 map, labels, kneeboard and briefing. DCS's radio voices cannot say a callsign the game does not ship. (callsign list from rmac7664)
* **[Campaign]** Trains: a Train group drawn in a campaign .miz is a rail line between the two bases at its ends. Supply between them goes by train, which can be hit with BAI and Armed Recon. Fulda Gap 1985 has four rail lines.
* **[Mission Generation]** Vacuum calls each radar awake (on now) or asleep (found earlier, off now), with a tight fix (within about 1 NM) or a loose one (up to 15 NM off). The fix tightens the longer Vacuum hears the radar, added up across blinks.
* **[Kneeboard]** Every player flight gets the Talking to Vacuum card when a Vacuum flies.
* **[Mission Generation]** Players can call Vacuum through SkyEye: check in, emitters, target status, mud and say again. Every player flight gets a Talking to Vacuum kneeboard card when a Vacuum flies.
* **[Mission Generation]** New setting, Vacuum ELINT (SkyEye): on turns with SEAD or DEAD a KC-135 (Vacuum, or a C-130J-30 when none is free) joins the AWACS package and calls each red radar by bullseye through SkyEye as it comes on. Off by default.
* **[Campaign]** A red site whose radar Vacuum hears is fully known after the turn, as if it had been engaged. The next Vacuum starts with that site's fix.
* **[Mission Generation]** Vacuum speaks of SAMs only. Early warning and search radars are never called or named in its answers; a site whose radar it hears is still revealed after the turn.
* **[Mission Generation]** The F-16C data cartridge carries the jet's own auto countermeasure program for every threat when Countermeasure programs is ticked, draws a box on a CAS or SEAD flight's working area on the HSD, and gives the front line's HSD points to the borders when Front line is unticked.
* **[Mission Generation]** The F-16C data cartridge draws the land borders within 40 NM of the route on the HSD, ahead of the front line. When the 4 lines and 25 points run short, your drawings come first, then borders, the tanker box, and the front line. New National borders option on the flight's DTC tab.
* **[Mission Generation]** Each F-16C HSD line gets a 3-letter tag on the Destination page: a country code on each side of a border, FLT on the front line, the tanker callsign in its box. Up to 8 tags; the recovery fields keep the other 11.
* **[Mission Generation]** Voice ATC gains Approach, which also works departures: an exit going out, an entry coming in (the DCS kneeboard chart points on Caucasus, a point 10 miles out elsewhere), and a handoff to Tower that needs no repeat.
* **[Mission Generation]** Voice ATC uses military calls. Ground gives the altimeter with taxi; Tower gives the wind with takeoff and approves the frequency change, so no airborne call is needed. Inbound gets "report initial" (or a straight-in to a 3-mile final), and the landing clearance comes at base or final with the gear down. A formation is answered as "<callsign> flight"; "have the numbers" leaves out the altimeter and wind. The ATC card and F10 menu show the new calls.
* **[Mission Generation]** New setting, Voice ATC (SkyEye): Ground and Tower for player flights through SkyEye, with readback checks and an F10 ATC menu. Off by default.
* **[Mission Generation]** New setting, Voice AWACS on SRS (SkyEye): blue AWACS go radio silent, the SkyEye frequency is kept free, and the kneeboard and briefing list it. Off by default.
* **[Mission Generation]** Voice ATC, the ABCCC and Vacuum no longer show their spoken calls as on-screen text. Without LuaSocket in DCS, ATC and the ABCCC still answer in on-screen text.
* **[UI]** New File > Voice bots: Take off starts the SRS server, SkyEye and your SRS client, connected to your own server; SkyEye stops when the mission results come in. Off by default.
* **[Plugins]** Voice ATC, package control and Vacuum name their station on every line, so a SkyEye that supports it shows each bot under its own name in SRS: "Hatzerim Ground [BOT]", "Vacuum [BOT]".
* **[Kneeboard]** The ABCCC, AWACS, ATC and Vacuum cards list only the common calls each bot recognizes, each with its answer on one line. The explanations, the ABCCC flow chart and the Vacuum radar table are gone; the Vacuum card keeps one line that a SAM with its radar off is invisible to it.
* **[Plugins]** The voice bots understand callsign-first readbacks, "two ship", check-ins such as "with you" or "on station", and a bare "ready" to the roll call. The ABCCC says "Ford package, Blackjack, push" with push times read digit by digit, names the package in its roll call, and says again in its own voice. Under Strict, ATC asks for a readback it never heard. The AWACS finds a player by flight callsign whatever their DCS name.
* **[Campaign]** **SAM sites field one guidance radar again.** The fork had doubled the track radar on every SAM layout so one HARM could not kill a site; that is removed. Existing saves keep the sites they were generated with; new games and newly bought sites get one radar. SA-5 and SA-2 sites also field twice the launchers, so twice the missiles.
* **[UI]** **The debrief grades each flight.** A Flight report cards box lists one card per blue flight that flew, player flights first: timing at the target, the package target, kills, shots and hits, losses and the player's fuel on landing against the jet's reserve, graded Unsat, Below average, Average or Above average with the faults listed. Built from the sortie records the mission already writes; nothing in the campaign reads the grade.
* **[UI]** **Settings rows line up with their checkboxes.** On a wide window the label sat at the left edge and its checkbox at the right, with nothing between them, so it was hard to tell which box belonged to which label. Every settings page now shades alternate rows, draws a thin divider under each one, and highlights the row under the mouse across its full width. Nothing to configure.
* **[Mission Generation]** **Carriers and LHAs join their side's Skynet IADS as radars.** Skynet rejected every flagship at mission start ("EW Radar that does not exist"), because the ship spawns under its hull name and the IADS data used a different one. Takes effect on the next generated mission.
* **[Mission Generation]** **A carrier keeps the same TACAN channel every mission.** Where the map already uses a carrier's hull-number channel, the boat's TACAN moved by one or two channels each time the mission was generated: on Persian Gulf, CVN-71 flipped between 69X and 72X and the Tarawa between 40X and 41X. The generator was reserving the boat's own channel from the last mission before choosing it again. It now keeps one channel (72X and 41X on Persian Gulf). A channel you set in the carrier's base dialog is unchanged. Takes effect on the next generated mission.
* **[Mission Generation]** **Target steerpoints in the hills sit on the ground.** The data cartridge replaces the jet's route, and it gave every target steerpoint the elevation of the nearest airfield, so a target on a ridge could read hundreds of metres off and a pod slaved to it looked short or long. The steerpoint now carries DCS's own ground height, from a height grid sampled in DCS: every 330 ft on Syria and the Persian Gulf, 1,090 ft on the Caucasus, 3,280 ft on Afghanistan, Iraq, Falklands, Germany Cold War, Kola, Marianas, Nevada and Sinai. Normandy, The Channel and Marianas WWII keep the old estimate. Takes effect on the next generated mission.
* **[Mission Generation]** **Parked aircraft with no flight spawn only at airfields a player will see.** An airfield keeps its untasked aircraft when a player flight takes off from it, lands at it, diverts to it or passes within 20 NM of it, or when an OCA/Aircraft package targets it. Every other airfield's ramp is left empty, on both sides. With dynamic slots on, every OWNFOR airfield keeps them; with **Convert untasked OPFOR aircraft into client slots** on, every OPFOR airfield does. The two boxes are now **Disable untasked OWNFOR/OPFOR aircraft at every airfield**: ticked, they leave the ramps empty everywhere, as before. There is no longer an option to spawn every untasked aircraft. Takes effect on the next generated mission.
* **[Mission Generation]** **The tanker boxes on the Viper HSD, Hornet SA and Apache TSD are the size the tanker flies.** A tanker flying the experimental four-point box drew in the cockpit as a **7 x 5 NM square** at its first corner instead of its 40 x 20 NM box, because the box ends where it starts and the cartridge measured it as a zero-length racetrack. The cockpit now draws the four corners the tanker flies. Every tanker box, racetrack or four-point, is also as wide as the F10 map's marker, sized from the tanker's own speed, instead of 2.5 NM either side of the leg. Takes effect on the next generated mission.
* **[UI]** **New cheat: instant carrier and ship moves.** Settings → Cheats → **Enable Instant Carrier and Ship Move Cheat**. With it ticked, a carrier or ship dragged on the map arrives as soon as you let go, with no 80 NM limit, and the destination only has to be open sea. Flights flying from the boat or against it are replanned on the spot; other flights keep their plans. Off by default.
* **[Mission Generation]** **The briefing screen shows a RetLab picture, or your own.** A generated mission used to load with upstream's Ghost of Kyiv picture. It now shows a plain RetLab one. To use your own, save it as `briefing.png` or `briefing.jpg` in `Saved Games\DCS\Retribution`. Takes effect on the next generated mission.
* **[Mission Generation]** **Kneeboard coordinates west of Greenwich and south of the equator are correct.** pydcs printed 115°18'W as `-115°42'00"W`: a stray minus and the wrong minutes and seconds. Every coordinate on the Nevada and South Atlantic kneeboards was wrong, and any point west of Greenwich on Normandy/Channel. The briefing page's bullseye, the SEAD/DEAD target table, the strike page's target locations and the recon aimpoint table now print `115°18'00"W`. A seconds value that rounded to 60 (`42°07'60"N`) now carries to the next minute. Every other coordinate prints exactly as before. Takes effect on the next generated mission.
* **[UI]** **Settings, plugin options and the map say what the game does.** An audit of every settings page, the New Game wizard, the other windows, the map and the plugin pages corrected text describing removed or changed features: cruise-missile raids "respecting ROE zones", AI procurement "reading the strategic picture", the threat-intel page waiting for "a TARPS overflight", COIN effects draining a "mandate" that no longer exists. False instructions are fixed too: closing Air Wing Configuration discards your changes, it does not keep them. Plugin options now show their written explanations. The plugin pages are **Lua Plugins** and **Lua Plugin Options**; the CSAR settings sit together under **Difficulty & Realism → CSAR flights**; UI text is US English. The SITREP lists downed pilots still waiting as "Awaiting rescue" instead of "MIA". Nothing to configure.
* **[Campaign]** **UH-60L, OH-6, JAS 39, Frenchpack and the Spanish navy pack can be turned on again.** The New Game Mods page had no toggle for them, so their units were stripped from every new game even where the campaign preseeds them: the UH-60L in 13 campaigns, the OH-6 in Yankee Station and Velvet Thunder. The toggles are back and follow the campaign's preseed; untick any mod you do not have installed. NEW game required.
* **[Campaign]** **CAS and Armed Recon engagement ranges default to upstream's 10 and 5 NM.** The wider 15 and 10 NM from June were never part of the planner re-convergence; the one-click **RetLab suite** on the RetLab Features page now sets them. Existing saves keep their values, and so does a saved Default.zip.
* **[Campaign]** **A campaign that preseeds a renamed setting keeps its value.** The New Game wizard skipped the migration a save load runs, so a campaign preseeding an old key (for example `eplrs_enabled`) got the new setting's default.
* **[Campaign]** **Pilot awards are removed.** The logbook no longer grants awards, and the SITREP no longer lists an award line for each pilot who earned one. On a first turn that was nearly every pilot who flew, AI included. Ranks, the logbook numbers and the lifetime pilot profiles are unchanged, and `resources/pilot_career.yaml` now carries rank ladders only. A save made before this loads without its awards.
* **[Mission Generation]** **The carrier deck cap and the Tomcat spawn delay are removed.** Every carrier flight parks on the deck again, and Tomcats spawn with the rest of the deck. A boat fragged past what its deck holds can lose flights to DCS again, as it did before the cap. Takes effect on the next generated mission.
* **[Mission Generation]** **A wing flying both boom and probe aircraft gets one tanker of each, not two of the same.** The planner is meant to put up one theatre tanker per refuelling method, and on a Syria turn it put up **two boom KC-135s and no probe tanker** — the KC-135 MPRS sat untasked while the probe-fitted Mirages had nothing to tank from. The first tanker was left free to take the best squadron available, which happened to be the boom one, and the second was then asked for boom again. Each tanker is now tied to one method, the first included, and a method only counts if a land tanker that can actually reach the station dispenses it — so a probe tanker that exists but cannot get there never costs you the boom one. A wing with only a boom tanker still gets it, and a wing short of tankers still buys one. Takes effect on the next planned turn.
* **[Mission Generation]** **The land AWACS no longer orbits on top of the carrier.** The planner picks one AEW&C station per carrier plus one over land, and when every friendly airfield sat inside the enemy threat zone the "land" pick fell back to one that never checked whether it was land. On one Syria turn it chose **the amphibious ship parked 3.3 NM from the carrier**, so the carrier's single E-2C squadron flew **two racetracks 15 NM apart**, stacked beside the carrier's own tanker — while Incirlik, with an E-3A sitting untasked, was skipped. The land station is now always an airfield; when every field is threatened the least-exposed one that actually hosts the aircraft is used rather than none; and the same station can no longer be planned twice. The land tanker station on that turn moves too, from a field with no tanker to the one with the KC-135s. **A second AWACS fragged onto a station now sits 20 NM further from the threat** instead of stacking on the first; the first stays where it is. The same step for a second tanker used to move it back *toward* the threat when its field sat inside the zone, and now moves it away. The front-line orbit placement removed in August stays removed. Takes effect on the next generated mission.
* **[Mission Generation]** **An escort whose striker never flew used to orbit enemy territory until the mission ended.** Escorts are released by a flag the flight they are escorting raises at its split point. If that flight never gets there — wedged on a carrier deck, never spawned, shot down on the ingress — nothing raises the flag and the escort holds its anchor forever. On the same Syria turn **five escorts were still circling at mission end, four of them 168–310 km inside enemy airspace**. A release now fires on time regardless: the striker's own signal is still the normal path, with a timed backstop under it. Players leading a package are unaffected — they already had this. Nothing to configure.
* **[Mission Generation]** **The Viper's bullseye steerpoint is the bullseye again.** Steerpoint 25 is the F-16C's bullseye, set from the mission when it loads, and the data cartridge was writing a tanker or AWACS orbit over it — so the DED read one place and the kneeboard read another. On one Syria turn steerpoint 25 held the AWACS orbit while the card read Aleppo, 200 km away. The cartridge now stops at 24 and leaves 25 to the jet. **The trade:** a flight with a full 20-waypoint route gets four support anchors instead of five, so the farthest one is dropped. Takes effect on the next generated mission.
* **[Mission Generation]** **The tanker and AWACS boxes on the F10 map are as wide as the turn the aircraft flies.** The racetrack was drawn 2 nm either side of the leg, which is narrower than the turn a tanker makes at the ends, so the aircraft spent **about half its time on station outside its own box** — two KC-135s ran 17.7 and 19.0 km off the leg, an E-3A 13.8 and an E-2C 8.9. The box is now sized from that flight's own orbit speed, so a fast tanker gets a wide one and a Hawkeye a narrow one, never below the old 2 nm. Combat air patrol stations keep the thin marker: a CAP chases contacts and no box can contain it. Takes effect on the next generated mission.
* **[Mission Generation]** **A flight only gets a tanker leg when it needs the gas.** The refuel waypoint was planned whenever the coalition owned a tanker anywhere in theatre, without ever asking whether the flight could get home without one. On one Syria turn a **B-1B that had burned 11% of its fuel flew 66 km past its own field** to reach a tanker, arrived with 89% remaining, and was still out there when the mission ended. The waypoint is now dropped when the planned sortie lands with fuel to spare — measured against the airframe's own landing reserve, and measured **without** counting any top-off, so a flight that clears the bar never needed the tanker. **Every airframe, not just the bombers.** An airframe with no measured fuel data has to clear a wider margin, and one with no fuel model at all keeps its tanker, so nothing is dropped on a guess. Takes effect on the next generated mission.
* **[Fork]** **The fork is renamed from 414Ret to RetLab and is no longer squadron-branded.** It is a development fork of DCS Retribution, not a replacement for it. What you will notice: the release asset is **`retlab-latest.zip`** instead of `414th-retribution-latest.zip` (the download page URL is unchanged), the settings page is **RetLab Features**, and the planner switch reads **RetLab suite**. Three squadrons are gone -- **414th JFG Hornets**, **414th Voodoo Squadron** and **414th Aviation Detachment** -- because each pinned a livery that only existed in the squadron's own Saved Games, so they were already broken for anyone else. Red Tide's three slots now fly **23rd FS**, **VMFA-251** and **HMLA-269 (UH-1H)**, which match the same aircraft and tasks. The real **414th Tactical Fighter Squadron** stays, without its private livery pin, and the 512th, 526th and 480th TFS are unchanged. Authored ground-group names inside the Red Tide and Desert Storm mission files lose the `414th ` prefix. **Existing saves load**: the `game/fourteenth` package is now `game/retlab`, and because a save stores the module path, the loader remaps the old one. Nothing to convert and nothing to configure.
* **[Campaign]** **A ground object on an airfield's runway strip or apron is named at New Game.** DCS holds every AI fixed-wing taxi at a field that has a ground unit on its taxiways; on Long Road to H3 the campaign's own Incirlik EWR marker sat 265 m off the runway centreline on the south-west taxiway and nothing launched until it was moved by hand. Generation now checks every ground object against each field's runway band (300 m either side, 1.6 km along) and its stands (80 m) and logs a warning naming the group, the field and the offsets. Warn only; nothing is moved. In the Long Road to H3 campaign file the Incirlik EWR marker is deleted and the Al Qusayr armor and Gaziantep EWR markers are moved 700–860 m off their taxiways. NEW game required for the campaign fix.
* **[Mission Generation]** **Airbase harassment is removed.** The Vietnam Ops standoff rocket/mortar barrage on forward fields, and the frontline artillery mode that reused it, are gone. A scripted explosion on an airfield puts it into DCS's under-attack state and every AI fixed-wing launch there is then held on the ramp; with a barrage every four minutes the hold never cleared, so on one Yankee Station turn the Ubon and Da Nang wings sat for the whole mission after the first ten minutes, and the same happened at Damascus, Batumi and Anapa on earlier turns. The two settings and the plugin's harassment options no longer exist; campaigns that preseeded them (Yankee Station, Velvet Thunder, Red Flag 81-2, Enduring Resolve, Inherent Resolve, Red Tide, Baltic Fury) simply lose the barrage. The COIN campaigns' insurgent mortar fire on FOBs is a separate feature and stays.
* **[Campaign]** **Helicopters are no longer sent on Armed Recon.** Any airframe with a CAS or BAI role was also given Armed Recon, and Armed Recon targets bases and supply corridors across the whole theatre, so a transport Huey was being fragged to hunt a FOB two hours away at 200 ft, and a Mi-8 to sweep an enemy airfield. Helicopters keep CAS and BAI at the front; Armed Recon is fast movers only unless a helicopter's own data authors it. Applies to both sides on the next planned turn.
* **[Campaign]** **1968 Yankee Station: the blue air wing is halved.** 116 blue airframes put 31 blue packages into a 60-minute turn and the campaign was unplayable. Blue is now 61: one E-2 and one tanker shared between the two carriers, one Arc Light B-52 cell instead of two, a 4-jet Alpha Strike squadron, single photo birds, no Saigon fighter squadron or KC-130, and every attack squadron at a pair or two. Red is untouched. NEW game required.
* **[Mission Generation]** **A pilot who ejects during the mission keys the briefed 260 kHz too.** The kneeboard has always briefed one survivor beacon channel, and survivors already down at mission start keyed it, but a pilot who went down during the mission was registered by MOOSE's own path and got a random channel from its pool (620 and 820 kHz on one Syria turn). Every survivor now keys the briefed channel. Nothing to configure.
* **[Mission Generation]** **A deleted player flight no longer leaves a dynamic-spawn link behind.** With dynamic slots on, a base's warehouse entry links to the player flight that seeds its dynamic spawns. The link was written onto the map's airfield object, which lives for the whole session, so a flight you removed after generating once left its link in every later mission and it then pointed at whatever group had taken that id — on one Syria turn, a red bomber. Links are now cleared before each generation writes its own.
* **[Campaign]** **A second pilot in your flight gets a sortie record on a multiplayer host.** The recorder told humans from AI by asking the unit for its player name, and on a listen host the remote pilot's jet answered that only in shot and hit events, not in the recorder's sweep, so he was filed as an AI wingman with no track and no logbook or lifetime profile entry. The sweep now also takes the server's own player list, and a name that arrives with a later event fills the record in.
* **[Campaign]** **The auto-planner frags the EWR before the SAM it covers.** A Skynet-held SAM stays dark until its target is inside its kill zone, and DCS AI fires a HARM only at a radar that is emitting, so an AI DEAD flight sent at a covered site never got a shot off: on one Persian Gulf turn a DEAD four-ship and its escort died to an SA-11 without firing, while the same fit at an SA-11 that had already lit up killed two launchers. Opportunistic DEAD now offers the detectors covering a planned target before the long- and medium-range SAMs; once the EWR is dead, Skynet runs the site autonomous and live from mission start and the next DEAD can shoot. A SAM that threatens a planned strike is still serviced first, as before. Nothing to configure.
* **[Mission Generation]** **Neutral countries are shaded to their border on the F10 map.** A detailed border was thinned for the fill in a way that could make it cross itself, and MOOSE stops filling at a crossing. Saudi Arabia on the Persian Gulf map was 18.7 % shaded; nine countries were under 95 %. Every shipped country now shades at least 98 %.
* **[Mission Generation]** **Enemy air defences run on Skynet again.** The MOOSE MANTIS IADS bridge the fork ran from June is removed and the IADS engine is upstream's Skynet-IADS, on upstream's MIST; the MIST-to-MOOSE shim went with it. The reasons, measured: the June parity note recorded no Skynet defect, every IADS bug since was in MANTIS or the fork's bridge, and the engine swap was 5% of the fork's diff from upstream rather than the bulk of it. The compiled Skynet carries the High Digit SAMs Ultimate Compilation profiles (S-400, S-300V4, SAMP/T, Pantsir-SM — the fork's own #851 work, as upstream #956 ships it) and the CurrentHill Russia, US, UK, Germany and China SAM profiles from HFXLegion's Skynet fork, so modded sites join the network. Two fork additions to the bridge, both harness-tested: a comms, power or command node destroyed on an earlier turn is registered as a dead stand-in — Skynet reads a site with no such object as fully connected, so without this the SAMs behind a bombed power station came back next mission — and a ground-starting AWACS is added to the net once it spawns instead of being skipped. The MANTIS options page is gone; Skynet's options (mobile-SAM shoot-and-scoot, go-live ranges, the F10 status menu) are back. Campaigns that preseeded `mantisiads` now preseed `skynetiads`. Existing saves load; the old engine pin is dropped on load. Every other MOOSE plugin is untouched. Design note `docs/dev/design/retlab-skynet-return-notes.md`; in-game row G42.
* **[Mission Generation]** **The King can find the survivor and brief the rescue.** A player-flown C-130J fragged as CSAR now gets a **KING | On-Scene Commander** F10 menu. **Take DF cut** gives a bearing to the survivor's beacon; two cuts from positions at least 15° apart make a **fix**, marked on the map with its error, which tightens with more cuts and closer range — inside 15 nm with line of sight the pod simply has the survivor. **Threat sweep** looks 8 nm around the fix and reports the closest five ground threats as a class (SAM, AAA, MANPADS, armour, troops) with a bearing and range **from the survivor**, each marked roughly — never a unit type, never an exact point. **Pass picture** sends the brief and the same marks to any player-crewed Sandy or rescue helicopter, or to all of them. The King cues only: nothing lases, and no task is ever pushed onto an AI flight. **One or the other:** a C-130J tasked CSAR gets this menu and not the EW/ISR one; tasked JAMMING it gets EW/ISR and not this. Nothing to configure; it needs a human in the King.
* **[Mission Generation]** **The A-10 and the Apache fly Sandy again.** A rescue escort is a mission type once more: create a package on a downed pilot, add a flight, and pick **Sandy**. The flight gets a short armed track centred on the survivor — covering the pickup while the helicopter works — instead of the front-line track a CAS flight flies, and it defaults to the Sandy callsign. **Only the A-10A/C/C-II and the AH-64A/D/D-II offer it**, and capability comes from the aircraft data, so no other airframe in the wing can be fragged for it. **Frag it by hand: the auto-planner never adds one**, because coordinating a rescue is a job for a human and an AI Sandy would orbit while the helicopter did the work. This is not the removed SCAR feature restored — that had a plugin and a scenario runtime, and both stay gone. Nothing to configure, nothing to convert; it appears on the next mission you plan.
* **[Mission Generation]** **The front line in the cockpit did not match the front line on the map.** The data cartridge drew each front as a straight line between its two ends, while the F10 map and the web map both draw the bowed trace the front-line model actually produces — so a salient you planned against showed up in the jet as a ruler. And each front went on its own display line, which on a theatre with three or four fronts drew three or four disconnected 50-mile dashes rather than a border. The cartridge now draws **one continuous boundary** with the same bulges the map shows, ordered across the theatre and joined between fronts. It is the same change in all four cartridges — Hornet, Viper, Tomcat and Apache. **The trade, stated plainly:** the stretches of border nobody is fighting over are joined with a straight line, because the campaign has no model of where an unopposed border runs; a straight join cannot invent a bulge that is not there, but on a wide theatre it will cut across rear-area ground. The Viper also had an invented limit of 8 points per line set; the jet's own editor caps the page at 25 points with no per-set limit, so the boundary now takes the whole first line set and three sets are free. Takes effect on the next generated mission.
* **[Mission Generation]** **The tanker and the AWACS are drawn as boxes you can see.** Their orbits already reached the jets as points, but a point is not an area — and on the Hornet's situational-awareness page only the **selected** orbit draws its racetrack, so the gas was invisible unless you went looking for it. Each tanker and AEW&C orbit is now a closed box around the real racetrack: the straight legs plus the room the turns need, aligned to the orbit's own heading. The Hornet draws them on the three area lines that **shipped empty in every cartridge ever generated**; the Viper on its second, third and fourth map lines; the Tomcat as closed plot lines; the Apache as extra lines on the TSD. **The trade on the Viper only:** its map-line page holds 25 points for everything, so three boxes cost 15 and the front line is thinned to fit. Boxes win that contest deliberately — a box missing a corner is nonsense, a front line with fewer bends is still a front line. Follows the existing "Own orbit + tanker/AWACS orbits" checkbox on the Edit Flight DTC tab.
* **[Mission Generation]** **The Viper can carry its countermeasure programs, off by default.** MAN 1 dispenses flares only and MAN 5 chaff only, so one button answers an infrared shot and another a radar one; the three AUTO programs and BYP keep the jet's own values, and the bingo counts are the stock 10 and 10. **Default off, deliberately:** the F-16C manual says the CMDS MODE knob must be at STBY before a cartridge writes the MPD page, and the cartridge auto-loads on a cold jet where the knob is elsewhere — nobody has yet read the CMDS page after an auto-load to see what happens. Tick **Countermeasure programs** on the Edit Flight DTC tab to use it. The Hornet cannot have this: its cartridge format has no countermeasures section at all.
* **[Campaign]** **A pilot logbook that outlives the campaign.** The per-pilot career added alongside this lives in the save, so a new campaign starts it over. This one does not: a **Pilot Logbook** button on the toolbar — it opens with no campaign loaded — shows lifetime sorties, combat sorties, hours, air/ground/naval kills, ejections, a breakdown per aircraft type, the campaigns flown, and the individual flights. Pilots are identified by their **DCS player name**, which the mission recorder already read and discarded, so there is no setup and a host running a squadron event records every pilot who flew to their own profile rather than collapsing them into one. The store is `pilot_profiles.json` beside the other Retribution settings under Saved Games, never the save game, which is what lets it survive starting over. A mission is folded exactly once, guarded on a per-game id rather than the campaign name so that replaying a campaign records its sorties again instead of being mistaken for the playthrough already on file. Only slots a human actually occupied are recorded, and only aircraft that actually flew. No ranks or awards here — those stay with the campaign career. Setting `lifetime_pilot_profiles`, default on; turning it off writes nothing and keeps what is already recorded.
* **[Campaign]** **Pilots keep a career logbook.** Every pilot now carries a permanent record across the campaign: sorties, combat sorties, hours airborne, air/ground/naval kills, ejections, a rank and awards. A **Logbook** button in the squadron dialog opens it. The numbers are folded from the per-flight sortie records the mission already writes, so they count aircraft that actually flew — a counters-only wingman entry and a jet parked on the ramp both log nothing. Kills are new: `S_EVENT_KILL` is the only DCS event that names a killer, and it is now recorded onto the shooter's sortie record and split by what was hit. A kill counts only when both coalitions resolve and differ, so a blue-on-blue is never credited. Ranks and awards live in `resources/pilot_career.yaml` rather than in code — three rank ladders and nine awards ship, and a squadron ranks against the ladder naming its DCS country. This is a record, not a reward: nothing in it unlocks an aircraft, changes availability or gates a mission. The SITREP gains a line when one of your pilots earns an award. Setting `pilot_career_logbook`, default on; a campaign carried over from an older save starts its careers at zero, because the sortie records those turns would have been folded from are gone. Answers upstream issue #965.
* **[Mission Generation]** **Escorts flew ahead of the strikers they were escorting.** The leg between the join point and the ingress was the one piece of a package's route that every flight priced on its own, so nothing held a package together across it. Measured on a Syria turn: an F-16CM SEAD escort held **542 kt at 22,000 ft** while the F/A-18C it was escorting held **478 kt at 21,000 ft** — mach 0.89 against mach 0.78, with both briefed the same mach 0.85. That leg is now flown at the package's speed, as the join, the target and the split already were. **The cause was not the loadout**, which is worth saying because it is the obvious suspect and it is wrong: the faster Viper carried the *larger* share of stores (4,401 kg against 3,249 kg of internal fuel, versus the Hornet's 4,693 kg against 4,900 kg), so weighing the bombs predicts the wrong aircraft. What is left is the airframe itself, and DCS publishes no drag figures — so **cruise speed is now set per aircraft type wherever one has been measured**, instead of assumed identical for every supersonic jet. **The F/A-18C is the first and so far the only one authored, at mach 0.78.** **The trade, stated plainly:** that figure comes from a Hornet carrying two 2,000 lb JDAMs and two tanks, and the setting is per aircraft type with no way to tell one loadout from another — so **every** Hornet now transits about 5% slower, combat air patrol included. The Hornet's own measured fuel data was taken at mach 0.85 on a lighter jet, so a clean Hornet reading near 0.85 on the F10 map is the evidence that would reopen the figure. **Every other aircraft is unchanged.** Existing saves need nothing; it takes effect on the next generated mission.
* **[Mission Generation]** **Theatre-missile sites no longer try to relocate during the mission.** The shoot-and-scoot feature never once moved a site in a flown mission, across three attempts to make it work. The launchers hold a scripted fire mission, and a DCS group that has fired refuses the route push that would drive it away afterwards; the two fixes for that (holding a site until its fire window passes, then giving the fire task a stop condition so it completes) both landed and neither helped. The final measurement, on a 72-minute Caucasus turn with six sites: **maximum movement 44.5 metres against a 4-kilometre scoot radius**, with two of the six held past the end of the mission by fire windows scheduled after it ended. The setting, its plugin and its four campaign preseeds are gone. **Missile sites themselves are unchanged** — they still generate, still carry their full support section, and still fire their volleys; they are stationary targets, which is what they were before this was built and what they have been in practice the whole time. Existing saves need nothing.
* **[Mission Generation]** **Every country on the map now has its real border, and the ones staying out of the war defend them.** Countries that are nobody's ally used to be scenery. Each nation on the map -- including the one the map is named after -- is now drawn with its actual border, taken from public-domain map data and shipped with the terrain, so no campaign authors anything. **Whose side a country is on is read from the airfields inside it**: a country whose fields you hold is yours, one where both sides have a field is contested and claimed by neither, and one already in the war is drawn as an outline only. **Whether you may cross comes from the same airfields** -- you can fly over a country you fly from, and over one both sides fly from. Everything else is closed. **A country that is closed stands surface-to-air batteries inside its own border**, on the map from the moment the mission starts, so you can find it on radar before you cross rather than discovering the border by tripping it. **What it fields follows the era and the country's size, and so does how many it stands** -- a legacy campaign sees SA-2, SA-3 and SA-5, a modern one SA-10 and SA-11, with Rapier, Hawk and Patriot for the nations on western kit; a small country gets one short-ranged battery and a large one several long-ranged ones, spread along the stretch of border the war is near, each sitting far enough back that its reach only just covers the frontier. Cross anyway and it calls you on the radio immediately, and again if you stay. **Keep pressing -- stay past the engage timer, or drop something inside the border -- and the battery changes sides and engages.** Leave promptly and nothing happens. If both sides violate the same country it puts up a second battery. **This is for players only**: an AI flight that strays is never attacked, and the auto-planner does not know the borders exist, so it will still route you through one -- crossing is your call to make or avoid. Batteries are free and untracked; killing them changes nothing at the turn boundary. **Nobody has flown this yet.** An earlier version defended with a fighter patrol and was proven in game; the patrol was dropped and the battery replaces it, so that evidence does not carry over. Off by default: **Mission Generator -> General -> "Neutral-faction border defense"**, which also needs the **"Neutral border defense"** plugin ticked. Both the warning and engage timers, and whether the borders draw on the F10 map at all, are plugin options. Takes effect on the next generated mission.
* **[Campaign]** **New campaign — Syria: Anatolian Reach (2004).** Israel and a US carrier group against a Turkey–Russia bloc, with Syria as the third partner. The subject is range: every target that matters sits 250–400 nautical miles from the Negev, so Israeli strike squadrons launch from Hatzerim and Ramat David, tank off a US package flying out of Akrotiri, and press into Anatolia. Akrotiri deliberately carries **no combat aircraft** — only tankers, AEW&C and lift — because it is the closest blue base to seven of the nine Turkish fields and anything armed based there would simply fly the war instead of Israel. Red is a Turkish and Russian force in one order of battle: Turkish F-16s and Phantoms holding the south and west, Russian MiG-31s, Flankers and Fencers holding the deep east and the Syrian corridor, with an S-300 belt that makes the long transit a fight rather than just a long flight. 14 airfields, 17 control points, a carrier in the eastern Mediterranean, and a night mission roughly one turn in three as the campaign clock marches.
* **[Mission Generation]** **The data cartridge now covers the Apache, and on the Viper it fills the new ROE tab with this campaign's actual sides.** DCS's 2026-08-26 patch gave the AH-64D a data cartridge and the F-16C an ROE tab, and both now arrive pre-loaded at spawn like the Hornet/Viper/Tomcat cartridges before them. **The Apache** gets its briefed route as named waypoints with the ALPHA route sequenced over them (leg speeds and ETAs computed), every enemy SAM site your side has actually found as named target points, and the front line drawn on the TSD -- both seats, no DTU work. **The Viper's ROE tab** ships from the factory with every aircraft type set UNKNOWN; the cartridge now sets the table from the campaign itself -- a family only your side flies is declared FRIENDLY, one only the enemy flies HOSTILE, and anything flown by both sides (or by nobody) stays UNKNOWN, so a shared type can never be vouched for. Friendly declarations are what draw the green circle from a single ROE factor, so the practical payoff is fewer blue-on-blue setups on the FCR. Both are checkboxes on the Edit Flight DTC tab and on by default; earlier saves pick the new sections up on their next generated mission with nothing to convert.
* **[Campaign]** **A Huey and a C-17 used to airlift the same amount, and a tank cost what an infantry squad cost.** Moving ground units between bases by air was sized by one number for the whole game -- a helicopter carried 1 unit, anything else carried 2 -- multiplied by a plain count of vehicles that knew nothing about what was in it. So a Gazelle and a C-5 Galaxy differed by a single unit, an An-26 lifted as much armour as a C-17, and a Huey could airlift a main battle tank. Capacity is now measured in **lift slots**, worth about seven tonnes each -- one army truck -- on both sides of the sum. **Cargo costs what it weighs**: an infantry squad 1, an APC 2, an IFV 3, artillery 4, a main battle tank 8. **Aircraft carry their real payload**: C-5 17, C-17 11, Il-76 7, A400M 5, Hercules 3, Mi-26 3, Chinook 2, An-26 1. Both tables come from the same anchor, so they stay proportional to each other. **A helicopter can no longer fly a tank anywhere** -- the heaviest helo in the game carries 3 slots and a tank needs 8 -- and a transfer led by armour will wait for a road or a ship rather than go by air. **The trade, stated plainly:** heavy transfers to a base with no road or sea link can now stall where they used to fly. Airlift is the fallback when no ground route exists, so an island or a cut-off field is where you would see it. Nobody has played a full campaign against this yet. **Aircraft nobody authored are unchanged**: 16 transports carry a real figure and every other airframe keeps the old constant, so nothing regresses quietly. Existing saves need nothing -- this is unit data, not saved state.
* **[Campaign]** **The bullseye stays put for the campaign, and the kneeboard says where it is.** It used to be re-derived every turn from whichever two opposing bases happened to be nearest each other, so the point a squadron memorizes moved whenever the front did -- and it moved again mid-turn on a base capture, a front-line shift, or any SAM bought or sold. It could also be planted on a **ship**: on a Marianas save blue's bullseye was a red carrier in open water, and because your own carrier is draggable on the map, repositioning it moved *red's* bullseye. The bullseye is now picked once and kept, and the anchor can never be a ship or an off-map field. It moves only if the front carries it more than 80 NM from where it would be picked now -- and on that one turn the kneeboard's Bullseye line reads **MOVED THIS TURN** so nobody flies to the old number. That line also **names the place** rather than only giving coordinates: `Bullseye: King Abdullah II - 32°00'20"N 36°13'25"E`. Nothing to configure, and it works on any campaign without authoring. **Existing saves:** the bullseye is re-picked once on the next turn, then held -- on the four saves tested, three land campaigns kept the same point and the Marianas one moved 61 NM off the carrier onto a land field.
* **[Mission Generation]** **One SAM launch no longer sends every jet in the area defensive.** DCS' stock threat reaction breaks an aircraft when it *perceives* a launch, not when a missile is guiding on it -- so a single S-300 or naval salvo scatters every flight in perception range, most of them from packages the missile was never aimed at. One measured salvo put **around 45 aircraft defensive, about 43 of them with nothing guiding on them**: transiting strikers broke formation, tankers and AWACS left their orbits, and packages arrived late or not at all for a shot that was aimed at somebody else. AI aircraft now fly the route and use chaff and flares as their default, and **only the flight the missile is actually guiding on** switches to evasive, until that missile is gone. Which flight that is comes from the engine itself -- the weapon is asked what it is tracking -- rather than being guessed from geometry, so it is neither a false break nor a missed one. DCS sets this per flight rather than per aircraft, so the targeted **flight** evades, not the single jet; two to four aircraft instead of forty-five is the change. **The trade, stated plainly:** a flight facing a missile the engine will not name a target for flies straight instead of breaking, so **AI losses in heavy SAM country can go up**. Nobody has measured that yet. **Helicopters are untouched** and keep stock behaviour. The host's F10 scramble bandits are exempt by design -- they exist to fight. Toggle is **Mission Generator -> Plugins -> "Smart threat reaction"**, on by default; turning it off restores stock DCS exactly, with nothing else changed. A **DEBUG** option prints every tagged shot on screen for testing and is off. Adopted from juanjux's fork. Takes effect on the next generated mission.
* **[UI]** **Two BARCAP settings described themselves wrongly, and one of them can schedule an air tasking order hours past the mission.** A **carrier doubles the number of BARCAP waves planned**, and **"Max simultaneous carrier BARCAP waves"** is what turns that doubling into aircraft on station together rather than more waves one after another. At **1** it never stacks, so the doubled count is spent stretching the schedule. Measured on a Caucasus turn — 100-minute mission, 19 blue packages: at 1 the carrier flew four single waves at 4/64/124/184 minutes and **three packages were scheduled past the end of the mission**; at the default 2 the same four became two pairs, the last package moved to **95 minutes, and nothing fell off the end**. Every non-carrier package finished by 95 minutes either way, so this setting is the whole effect. Separately, **"Desired BARCAP on-station time"** said the wave count is *mission duration divided by on-station time*; that is true upstream, but this fork subtracts **BARCAP wave overlap** first, so the real divisor is the **fresh** coverage each wave adds — overlap does not add cover on top, it shortens each wave, which plans *more* of them. Both descriptions now say all of this. Text only — no planner behaviour changed.
* **[Campaigns]** **New campaign: Caucasus - Iron Gate.** Plob's *Northern Russia* is a good map layout with a 1995 date bolted to a modern premise — its own description has Russia invading Georgia through the eastern mountains, and it fought that out against **Russia 1975**. Iron Gate is RetLab's version of it: **June 2018 against Russia 2020**, all vanilla DCS. Red's Cold War regiments are re-equipped with their successors (MiG-21 and MiG-23 to the MiG-29S and Su-27, MiG-25 to the MiG-31, Su-17M4 to the Su-24M) and **every squadron is sized to the stands its base actually has** — the campaign used to ask for 324 red aircraft across 171 stands, which quietly left eleven squadrons with **no aircraft at all**, red's only AWACS and only tanker among them. Blue no longer flies everything out of Kutaisi, and now flies from **three fields at three different distances from the pass**: **Kutaisi at 27 miles is the helicopter field** — Hueys, Kiowas, Apaches, Chinooks and the Hercules, nothing else; **Kobuleti at 55 miles holds the strike wing** — Strike Eagles, Vipers and the Warthogs, 12 each on its 42 stands; and **Batumi at 73 miles holds the Eagles and nothing else**, because it has exactly ten stands and so exactly ten F-15Cs. The tankers and AWACS **spawn airborne** from a new off-map point over Turkey instead of taking up ramp. Squadrons of the same airframe at the same base are merged rather than duplicated, so the campaign runs **39 squadrons instead of 46 for the same aircraft** — and a merge takes the **union** of both units' tasks, so nothing loses a role on the way. **The LHA is gone**: it carried only Apaches and Chinooks, so they came ashore to Kutaisi and the ship came out of the mission. That one costs 20 aircraft — Kutaisi has 58 stands but only **25** take a helicopter, so five rotary squadrons now share what two used to, and the Huey and Kiowa halve. On the other side, **red's Hinds fly from its two FOBs**, not from airfields: four pads each, both closer to the fighting than the fields they came from, and the ten stands they vacate at Tbilisi-Lochini go to its jets — so red comes out four aircraft ahead. **Plob's Northern Russia still ships, completely unchanged.** **Two of blue's squadrons flew as nobody and now fly as real units**: the Warthogs named their own airframe, so they had no name, nickname or livery at all, and the Kiowas were a Taiwanese Army squadron wearing a fictional livery in a US-led coalition. They are now the **81st FS “Termites”** out of Spangdahlem and **1-17 Cavalry “Saber”**, both with their real liveries and both flying as USA so they get US radio voices and pilot names. NEW game required.
* **[UI]** **"Save Air Wing" wrote only the tab you were looking at.** The saved file was built from the front tab and recorded nothing about which coalition it held, so saving Red over a file that held Blue replaced it with no warning and nothing to recover from -- and loading a Red file with the Blue tab open handed blue the enemy's squadrons just as quietly. **Save now writes both coalitions to one file.** On load, a file holding both asks whether to restore both or only the side whose tab is open. **Air wing files you already have keep working**: they have no coalition marker, so they are treated as the old format and load into the current tab exactly as before -- nothing needs re-saving, though re-saving one converts it. The save prompt now says both sides are being written.
* **[UI]** **Editing a faction mid-campaign changed nothing you could buy.** A coalition's forces are built from its faction once, when the campaign starts, and each force group freezes the units it could reach at that moment. The rebuild was wired to preset-group changes alone, so **adding a unit did nothing** — add an early-warning radar and every EWR site still offered the SAM search radars it had fallen back to. Every kind of edit now rebuilds. **Two more in the same dialog:** the tick boxes never removed anything outside the New Game wizard — untick a unit from the in-campaign Air Wing button, close, and it was still there — so entries there get a remove button instead, which refuses while squadrons still fly the type or the map has it deployed. And both lists were ordered by internal DCS id rather than the name on screen, so they looked shuffled; they now sort alphabetically. The New Game wizard was never wrong and is unchanged. Adopted from juanjux's upstream dcs-retribution#953, with all three defects verified in our own tree first.
* **[Campaigns]** **Northern Russia asked its airfields for twice the aircraft they have room for.** Every squadron defaulted to 12, so Beslan's six squadrons wanted 72 aircraft on a **15-slot** ramp and Mineralnye Vody's eight wanted 96 on **28**. Squadrons are filled in list order until the ramp runs out, so the ones near the bottom got **nothing** -- in a turn-1 save that was 11 empty red squadrons including **the A-50 and the IL-78M, red's only AWACS and only tanker**. Adding `squadron_start_full` in the previous entry is what made this visible; the oversubscription was always there, hidden because squadrons used to start small and grow into whatever parking was free. **Every squadron now has an authored `size:` that fits its base**, and four red squadrons move from the two starved fields to Tbilisi-Lochini, which was sitting on 38 spare slots. Nothing is deleted: all 27 red and 23 blue squadrons survive, and red fields **171 aircraft instead of 133**. Support aircraft get sensible numbers rather than the default dozen -- AWACS and tankers 2, the Tu-95MS 4. **Tbilisi-Lochini is now red's biggest base at 7 squadrons**, and it is the red field closest to Kutaisi, so expect red air to answer faster in the west. NEW game required.
* **[Data]** **The Su-24MR could only fly combat air patrol.** DCS's dedicated recon Fencer declared exactly one task in its unit data -- `BARCAP: 0` -- so the only thing the planner could ever offer an unarmed photo-recon jet was fighter cover, and no faction fielded it at all. It is now **TARPS only**, matching the RF-101B and RA-5C. It also gets a `Retribution TARPS` loadout, without which a TARPS-tasked Su-24MR fell through every candidate loadout name and **spawned clean** -- no pods, no missiles, no tanks. The fit is a verbatim splice of the one DCS already ships (`SHPIL,ETHER,R-60M*2,Fuel*2`): Shpil-2 recon pod, ETHER ELINT pod, an R-60M pair for self-defence and two 3,000 L bags. The five shipped fits are untouched and still selectable in the payload editor. The airframe natively supports the DCS Reconnaissance task, so the recon behaviour resolves without a fallback. **Russia 2020 now fields it.** Seeing it fly needs the auto-planner's recon add-on switched on (**Campaign Doctrine -> "Auto-planner adds a recon flight to Strike/DEAD/Armed Recon packages"**, off by default since the planner re-convergence), or a hand-fragged TARPS flight. NEW game required for the faction change.
* **[Campaigns]** **Caucasus - Northern Russia moves to June 2018.** It was dated 1995-06-13 against **Russia 1975**, so a campaign about a modern Russian invasion of Georgia was fought against a Brezhnev-era air force. It now starts **2018-06-13** against **Russia 2020** (vanilla DCS, no mods), with **squadrons starting at full strength**. The 17 red squadrons that named a Cold War airframe are re-equipped with its successor rather than left to the assigner: MiG-21bis and MiG-29A become the MiG-29S and MiG-29A Fulcrum, MiG-23MLD becomes the Su-27, MiG-25PD becomes the MiG-31, and the Su-17M4 SEAD and Strike squadrons become Su-24Ms. **That part is not cosmetic.** A campaign squadron whose airframe is missing from the faction falls back to the first unclaimed squadron that can do the task, in dictionary order with no priority weighting -- and Russia 2020 has a BARCAP-capable L-39ZA, so 15 of the red fighter squadrons could have come up as jet trainers. All 27 red squadrons now resolve to the airframe the file names. Blue is untouched, including the MiG-23MLD squadron at Kutaisi. Fork-only: the campaign ships upstream and this re-dating is a RetLab call, not a defect fix. NEW game required.
* **[Factions]** **Russia 2020 is now vanilla DCS, and picks up what base DCS has gained since the roster was written.** It required the Su-57 mod, quietly drew on three more (Su-30 pack, Su-35S, MiG-31BM), and took eight of its eleven preset groups from High Digit SAMs -- so a player without those mods got a Russia whose best fighters and every SAM above the Buk silently vanished. The whole roster now resolves against base DCS and `requirements` is empty. **Removed:** Su-57, Su-30MKA/MKI/MKM/SM and their A-G variants, Su-35S, MiG-31BM; the S-400, S-300V/VM/V4, S-300PMU-1/PMU-2, S-300PS-B and SA-17 preset groups; Pantsir-SM and the Nebo-U/Nebo-SVU EWRs. The vanilla Su-30 Flanker-C carries the same task set the modded Flankers did, so multirole coverage survives; the long-range ceiling drops to the S-300PS. **Added, all base DCS.** ED shipped the CurrentHill assets pack into the core game, which is where most of the new kit comes from: T-90M, BMPT Terminator, TOS-1A, Iskander-M and Iskander-K, Pantsir-S1, Tor M2, and both Project 22160 patrol ships. Alongside those: T-72B3, T-80B, BTR-82A/80/70/60/D, BRDM-2, MT-LB, BMP-1, T-55A; Grad, Smerch (HE and cluster), Gvozdika, Akatsiya, Nona-S; KAMAZ, GAZ-66 and ZIL trucks; the 2B11 mortar and the earlier Igla; the cruiser Moskva, a Grisha corvette and a second Kilo; and the An-26B, An-30M and Mi-26. Preset groups gain SA-6, the single-radar S-300PS (for regiment-style belts) and the SA-9/SA-15/SA-19/ZSU-23-4 SHORAD sites. **The JTAC drone was an MQ-9 Reaper** -- an American UAV spotting for Russia -- and is now the WingLoong-I, matching Redfor (Russia) 2020. The modded rosters are untouched: **[CH] Russia 2020** and **Redfor (Russia) 2020** still carry the CurrentHill and High Digit SAMs kit. A save stores its faction, so an existing campaign keeps the old roster -- NEW game required.
* **[UI]** **The New Game map filter names the map instead of its folder.** The Map dropdown was built from each campaign's raw `theater:` key, so it listed `MarianaIslands` against `MarianasWWII` -- two maps of the same islands, next to each other, near-impossible to tell apart. It now shows each theater's own name, so those read `Mariana Islands` and `Marianas WWII`. `GermanyCW` and `SinaiMap` were pydcs identifiers showing through for the same reason and are now `Germany Cold War` and `Sinai`. Filtering is unchanged -- it still matches on the key behind the label.
* **[Campaigns]** **Marianas - Operation Forager (1944).** The first campaign on the Marianas WWII terrain. 15 June 1944: the Marines hold the Charan Kanoa beach strip on Saipan and nothing else, Task Force 58 stands off to the west, and the other nine airfields across Saipan, Tinian, Rota and Guam are Japanese. Blue grinds north to Aslito and then across the strait; the islands are joined to each other only by sea. Corsairs fly from the Essex, Thunderbolts from the beach strip, and the Japanese garrison fights with its own guns -- a Type 88 and Type 96 flak battery per field. DCS ships no Japanese aircraft, so the I-16 and Fw 190 A-8 stand in for the defenders in the IJN liveries DCS ships for that purpose.
* **[Mission Generation]** **The kneeboard's theater map was drawn from the wrong part of the picture.** Every page that falls back to the shipped theater image — the recon pages when satellite tiles are unavailable, which is any offline generation — located its crop using pydcs's `terrain.bounds`, then clamped the crop to the image rather than failing when it did not fit. The result looked like terrain and was not: it was ground from somewhere else, with your steerpoints and threat rings drawn on top. `terrain.bounds` does not bound the map — **24 of Syria's 224 airfields sit outside it**, the entire Jordanian corner and the Negev among them (King Abdullah II, Muwaffaq Salti, Nevatim, Hatzerim), plus 23 of Normandy's 89, 4 of Persian Gulf's and 2 of Nevada's. Worse, pydcs declares Syria, Normandy and Persian Gulf upside down relative to its own convention, which made the north-south scale negative and collapsed **every Syria crop to a single row of pixels stretched over the whole page**. This was not confined to the map edges: a Tabqa page, comfortably inside the picture, drew ground centred **215 km south and 58 km east** of what it asked for, and a Batumi page came out **116 km east** showing 38×33 km where 80×80 km was requested. Each theater image now carries a measured world rectangle, taken from the two reference airfields the old pre-2021 map used to place these same pictures and re-derived against each image's current size — checked against the airfields independently, with none of Caucasus's 21 or Nevada's 17 landing in the sea. **The crop now refuses instead of stretching.** Ask for ground the picture does not cover and you get the plain coastline map instead: less pretty, but every marker is where it belongs. That includes **Cyprus**, which `syria.gif` never drew at all — all 25 of the island's airfields sit over open water in it, so pages there fall back too. **The Package Targets Map now shows terrain as well.** It used to draw land as a flat tan fill; it now uses the same theater imagery wherever that imagery reaches, which on the shipped campaigns is **15 of the 42** on a theater that has one. Compact campaigns win (Red Flag 81-2, the WRL battles, Scenic Route, Golan Heights); theater-wide ones keep the flat fill, because these pictures were drawn for smaller maps than DCS now ships — `syria.gif` covers 619×905 km of a theater whose airfields span 763×709 km. Where the page's own margin is the only thing pushing it off the picture, the map slides sideways to stay on the imagery rather than give it up, so **your packages may sit slightly off-centre**; they are never cropped, and no airfield name is lost. This map never touches the network. Takes effect on the next generated mission.
* **[Campaign]** **A sunk carrier now takes its squadrons down with it.** Grounding the air wing keyed on the hull being classed an aircraft carrier, and both the LHAs and the WWII Essex are classed helicopter carriers -- so sinking one left its squadrons flying from a ship on the seabed. The Essex carries that class deliberately, because it is what the engine tests before swapping in the straight-deck carrier control point, so the hull was exempt from its own sinking. A second fault hit the supercarriers as well: squadrons were removed while the list holding them was being walked, so wherever two squadrons shared one aircraft type the second survived.

* **[Mission Generation]** **Package target names no longer drift away from their targets.** On a busy map the Package Targets Map pushed a crowded name down the page looking for a clear spot, with no limit on how far it could travel — so a name could end up a third of the page from the dot it belonged to, sitting beside some unrelated airfield, and an airfield name could end up over open water. Measured on a Syria BAI turn, one target name landed **166 px** from its own marker. A name now stays within reach of its marker, and one that still has to be offset gets a thin leader line back to it. Nothing is dropped that used to be drawn.
* **[Mission Generation]** **The threat page told you to fly a sortie that cannot answer the question.** Every unidentified contact on the Threat Intel kneeboard — AAA, EWR, MERAD and SHORAD alike — was briefed "Fly TARPS to ID". Photo recon stopped revealing sites when *engaging* a site became the only thing that identifies it, so that instruction sent pilots after an answer no TARPS pass could bring home. The page's own opening line already said "engage them to ID", so the card contradicted itself top to bottom. Every row now reads **"Engage to ID."** The same dead instruction in the COIN high-value-target test notes went with it. Takes effect on the next generated mission.
* **[Mission Generation]** **The loadout line was hiding stores you are carrying.** The one-line ordnance summary under the BLUF dropped external fuel tanks entirely, and counted a rack carrying two bombs as one. A flown F-16CM briefed `2× AIM-120B · 2× AIM-9M · Mk 82 · CBU-97 · HTS` while actually carrying two Mk-82s, two CBU-97s **and two 370 gal tanks** — the tanks being the reason its fuel ladder started at 11,921 lb rather than 7,163. It now reads `2× AIM-120B · 2× AIM-9M · 2× CBU-97 · 2× bag · 2× Mk 82 · HTS`. **The fuel figures themselves were always right** and are unchanged; it was the store list that disagreed with them. ECM pods are still left off the ordnance line and the HTS still collapses to its own tag. Takes effect on the next generated mission.
* **[Campaign]** **Ground objects no longer spawn on an enemy airfield's doorstep.** A campaign's authored markers are bound to a control point by influence zone: a marker inside a zone joins that base, and a marker inside none falls back to the nearest base **with no zone at all**. That second rule has a sharp edge nobody noticed — a base whose zone hugs its runway cannot adopt its own outlying markers, so they skip it and land on whatever unzoned field is nearest, however far away that is. In **Syria - Desert Trident** six armour groups and a fuel depot sitting 15–25 km from red King Abdullah II belonged to **blue Ben Gurion, 110–140 km away**, which put blue armour on the doorstep of a red airfield and made Ben Gurion the owner of 26 ground objects scattered across half the map. A nearby zoned base now adopts a marker the fallback would otherwise strand: within 25 km of the base, and only when the fallback would place it more than 50 km from its owner. Both limits matter — without the first, a base claims anything it happens to be nearest to; without the second, healthy campaigns get reshuffled (proximity alone moved 14 Marianas markers between neighbouring fields that were already 2–12 km away, for no reason). Measured across every shipped campaign: **16 of 7,653 bindings move and not one ends up farther from its owner** — old distances of 53–142 km become 9–25 km. Eight campaigns are affected, Desert Trident most; its placement warning goes from seven objects to none. NEW game required — bindings are decided when the campaign is generated.
* **[Campaign]** **The front line behaves like a front line.** Where the front sat was one number divided by another: each base's abstract strength, a figure between 0 and 1, with the line placed at their ratio along a fixed route. It knew nothing else. Two bases both at full strength met exactly in the middle whether one held five vehicles or five hundred; every base healed a fixed amount every single turn whether or not anything could reach it, so ground you took drained back on a timer; winning a battle cost the same whether you were assaulting or dug in, which let a front slide back and forth over the same ground for free; and the line ran dead straight regardless of what it was crossing. Five changes, each with its own setting and all of them on: **Bases only rebuild if supply reaches them** — a road or sea route back to a rear area recovers in full, air resupply alone at a quarter, cut off entirely at nothing. Take the crossroads behind an enemy base and it stops replacing what you kill. (The route's *kind* is what counts, not whether one exists — every friendly airfield is connected to every other by air, so "is there a path" is true almost everywhere.) **Attacking costs more than defending** — win while pushing forward and you keep part of the ground, not all of it; win dug in and it costs you nothing. Fronts hold until pushed and give when they break. **The line counts the forces actually there** — how much armour each side has at that base now matters as much as how well it is holding up. **Terrain slows an advance** — pushing through ground your vehicles cannot cross costs several times what the same distance of open country costs, so fronts stall at passes and river crossings. An even fight still sits at the midpoint whatever the terrain, so no existing campaign's front starts anywhere new. **And the line bows instead of running straight** — sectors facing open ground sit forward of sectors backed against bad terrain, ground units are placed along the bulge, and the F10 map draws it. Existing saves pick all five up on their next turn; turning any of them off restores exactly the old behaviour. Settings are under **Campaign Management → Campaign features**, and on the RetLab Features page under **Ground war**.
* **[Campaign]** **Missions now report back what the flying actually was.** When you landed, the campaign learned one thing: which units died. Everything else about a two-hour mission was thrown away — where anyone went, how long they stayed, what they shot. Every feature that needed more than a casualty list had to cut its own private channel back from the mission, and there are seven of them. There is now one record per flight covering its track, time airborne, fuel, shots and hits, and the campaign summary reports the day's flying: *"14 sorties, 22.5 hours airborne, 31 shots for 12 hits"* — the first thing the campaign has ever been able to say about a mission that is not a count of the dead. **No third-party software is needed.** Tacview does this and more, but it is a paid separate program, so anything built on it would quietly do nothing for most players; this reads DCS itself. Deliberately cheap, and careful about multiplayer: **every human-crewed cockpit is tracked separately**, because four people in one flight do not fly the same route — one can be shot down fifty miles from the others. An AI flight tracks one aircraft, since wingmen hold formation. Positions are read every 30 seconds and each aircraft keeps four hours of them, so a tanker or AWACS orbiting all mission still has its start. The track is written **once, at mission end** rather than into every periodic save, because the results file is rewritten every fifteen seconds and a big mission's worth of track is expensive to encode on the same thread that is flying the sim. If DCS crashes mid-mission you lose the track but keep everything the results file carried before this feature existed. If the recorder ever faults it is isolated — the loss reporting it shares a file with keeps working. Takes effect on the next generated mission.
* **[Mission Generation]** **Flights that finished before your startup now actually leave jets on the ramp.** With the living-battlespace pre-roll on, a flight whose whole sortie ran before you walk out is supposed to park its jets, engines off, at its recovery field. In practice almost none ever appeared: the fast-forward removes a finished flight from the air tasking order the moment it completes, so by the time the mission was built there was nothing left to park — a one-tick window meant the ramp stayed empty however long the pre-roll ran. Finished flights are now handed to mission generation directly, so recovered jets sit on the ramp where they landed (they are real airframes — strafing them costs the enemy real aircraft), and the briefing's "The air war so far today" line counts them instead of always reporting `recovered 0`. Jets park where the flight actually landed, even if you order that squadron to move somewhere else before takeoff. Off by default like the rest of the pre-roll; with it off nothing changes.
* **[Mission Generation]** **The carrier's into-wind course turned the wrong way — fixed.** The angled-deck recovery heading shipped below solved its wind triangle to the wrong side of the wind: the boat offset its course *counterclockwise* of the wind reciprocal, which lines the relative wind up with a landing area angled to **starboard** — no carrier has one. On every hull with an angled deck the felt wind ended up twice the deck angle off the real landing area (about **7.7 kt of crosswind** on a Nimitz-class deck at 25 kt wind over deck), which is *worse* than the old bow-into-wind behavior (about 3.9 kt) the feature replaced. The course now offsets clockwise, and the relative wind runs straight down the angled deck with zero crosswind, which is the whole point of the feature. Found working checklist row B55 on a Baltic Fury generation: with wind from 191° at 9 kt, the boat sailed 166° pre-fix and sails 216° post-fix at the same 16.4 kt. Expect BRC to sit on the *other* side of the wind reciprocal than it did — up to ~25° in light wind — and the kneeboard and CV Operations Data page follow it. Escorts are unaffected (straight decks solve unchanged). NEW mission required.
* **[UI]** **Fixed 13 settings sections that did not render at all.** A section hid itself when it had no rows left to show, and the "Show N advanced options" link sits inside that section — so any section made up entirely of numeric tuning knobs disappeared, link and all. 47 settings were reachable only by typing their name into the search box: the **2/3/4-ship flight-size weights** and the primary-task distance factor (Campaign Management → Flight-planner automation), the procurement balance and reserve knobs (Commander economy), the motorpool cap, both alternate victory conditions, the comms-war and cargo-convoy limits, and **every Air Doctrine tuning group** — CAP and support timing, auto-planner behavior, altitudes, engagement ranges, SEAD standoff, support-orbit standoff and mission range limits. Nothing was lost or reset: the values were intact in the save and the planner was reading them the whole time. A section of nothing but knobs now shows them straight away, and collapsing one by hand leaves the link to bring it back.
* **[UI]** **Plugin options that do nothing now look like it.** A plugin option whose feature is switched off elsewhere in the same plugin used to sit there fully lit, inviting you to tune a number the script never reads. Those options are now greyed out along with their labels, and un-grey the moment you turn the thing they depend on back on. Thirteen options across five plugins are wired up: MANTIS' point-defense wake duration, radius and suppression reach (dead without SEAD-triggered point defense) and its C2 poll interval and comms-loss policy (dead without advanced C2); CTLD's JTAC smoke and FC3 laser code (dead without autolase); the cruise-missile defender-wake radius and hold time (dead without defender wake); Airboss' rescue duration, zone radius and UH-60 mod switch (dead without the rescue helo); and the Vietnam naval-gunfire auto interval (dead without automatic bombardment). Each one was checked against the plugin's own script rather than guessed from its name — three options that *looked* dependent turned out to still do something and were deliberately left alone. Nothing about how any of them behave has changed: a greyed option keeps its value and is still passed to the mission exactly as before. Display only.
* **[Mission Generation]** **The carrier now steams for wind down the angled deck, not down the bow.** Carriers pointed their bow straight into the wind. Real ones don't — the landing area is offset to port (9° on a Nimitz, 10.5° on a Forrestal or an SCB-125 Essex, 7.95° on Kuznetsov), so bow-into-wind leaves a permanent crosswind across the deck you're actually landing on. The boat now solves a heading and speed that put ~25 kt straight down the **angled** deck with near-zero crosswind, using each hull's own deck angle. In very light wind (below ~4 kt) it falls back to the old bow-into-wind behavior, because the crosswind term has no solution there. **Fixed along the way:** above 25 kt of ambient wind the old code computed a **negative** carrier speed and wrote it into the ship's route; speed is now floored at zero and the deck is aligned with the ambient wind instead. Expect BRC to sit up to ~15° off the wind reciprocal — that is the ship's real heading, and the kneeboard and CV Operations Data page follow it. Helicopter decks and straight decks are unchanged. Adopted from geofffranks' work on upstream issue dcs-retribution#865. NEW mission required.
* **[Air Doctrine]** **Air-defense planning geometry returns to stock Retribution.** The fork had rebuilt where CAP, AWACS and tankers sit and how many CAP waves each base gets. That work is removed and the stock behaviour is back, as part of a decision to return default auto-planner behaviour to upstream Retribution. What changes: **CAP volume is flat again** — every defended base gets the same number of waves (a fleet objective still gets double) instead of contested sectors earning up to twice as many; **the forward CAP line is gone**, so a base is defended because an enemy airfield is near it, not because it holds the front, and the AI can once again leave a front-anchor base uncovered when it decides to go offensive; **the extra forward CAP screen** the AI flew on large maps is removed; **AWACS and tanker orbits anchor on the objective they support** and stand off from the nearest threat, rather than sitting behind the front line — they no longer spread apart from one another when several are up, and the AI no longer holds its support aircraft deeper than yours; **CAP orbits no longer shift forward** in busy sectors; and **the front line is no longer an obstacle for route planning**, so transiting flights may again route over the ground battle. Escort planning also goes back to the stock test for whether a route is threatened by enemy fighters, which means **fewer packages near the front will be assigned a fighter escort** — including CAS, which is what pulls TARCAP. Kept: the overlapping CAP waves, the strike-escort reserve (Vietnam only), the fix for CAP orbits collapsing behind a base that sits inside a threat ring, and player QRA. Affects planning from the next turn; no new game needed.
* **[Campaign]** **The auto-planner's commander behaviour returns to upstream.** Thirteen RetLab planner changes that fired in every game, with no setting to turn them off, are reverted to stock DCS Retribution: the modern-doctrine BARCAP trim that held 8 fighters back for strike escorts; the extra CAS package on every contested front; the trimmed escort set (SEAD Sweep is proposed again, and DEAD composes its escorts the stock way); the DEAD reachability gate that deferred strikes behind a live SAM belt; the fixed 4-ship Armed Recon and the 2-ship floor on Strike (both back to the stock size roll); the escort-need test and the escort-availability test; simultaneous ASAP AWACS packages; the two theater-tanker changes (one tanker per boom/probe method, and moving it onto receiver demand after planning); the 3-minute SEAD lead (now 1); and the bounded SEAD loiter orbit (SEAD flies the stock search waypoint and attack tasking again). Vietnam doctrine keeps its own escort reserve, and the boom/probe compatibility data is untouched — only the planner's use of it changed. Existing saves load; a SEAD loiter waypoint in an old save reads as a nav point. Second slice of the 2026-08-09 planner re-convergence decision; the divergence audit (`docs/dev/design/retlab-autoplanner-upstream-divergence-audit.md`) is the map.
* **[Air Doctrine]** **Tanker planning returns to stock, and drop tanks are no longer fitted for you.** The fork planned tankers from fuel: it walked each sortie's route, worked out the burn, fitted drop tanks to empty stations to cover it, and only then decided whether the flight needed gas on the way in, on the way out, both, or not at all. That is removed. Tanker tasking is Retribution's again — **every non-helicopter flight in a strike package gets a refuel waypoint whenever your wing can plan a tanker**, on the egress leg only, with no fuel math behind it. What you will notice: no pre-target tanker stops, more flights carrying a refuel waypoint they may not need, and **aircraft fly the tanks their loadout actually specifies** — nothing is added at planning or at mission generation, so a jet fragged for a long leg on a short-legged preset is now your call to fix in the payload editor. The two settings that drove it (**Add fuel tanks when the route needs the range** and **Trade jammer pods for fuel tanks**) are gone; existing saves load fine and drop the stored values. Kneeboard fuel figures are unchanged — the ladder, the bingo estimate and the payload-tab fuel readout still count the tanks a jet is carrying, and a patrol still pays for its time on station. Part of a wider return of the auto-planner to upstream behaviour.
* **[Campaign]** **New games plan like upstream DCS Retribution by default.** The seven RetLab planner gates that used to ship enabled — overlapping BARCAP waves, SEAD-window strike timing, automatic recon add-on flights, weather-aware planning, escort jammers, adaptive procurement, and the continuous campaign clock — now default to upstream's stock values. A new **Planner behavior** bar at the top of the Campaign Doctrine settings page switches all seven together ("Stock (upstream)" / "RetLab suite"), and each can still be tuned individually afterward. Existing saves keep their current values; only new games see the new defaults. First slice of the 2026-08-09 planner re-convergence decision — the divergence audit (`docs/dev/design/retlab-autoplanner-upstream-divergence-audit.md`) is the map of what changes next.
* **[Data]** Aircraft task weights return to upstream's numbers (planner re-convergence, 2026-08-09). 194 aircraft yamls restored, 1,184 weights. Auto-planner airframe picks match upstream again. Kept: the fork task lanes (TARPS, Jamming, Escort Jammer, CSAR), every fork task deletion (Intercept stays retired; the F-14s and other no-ARM airframes still carry no SEAD), `secondary_tasks` blocks, the S-3B sea-control and A-6E attack/tanker split, and the C-130J-30 task set. The two Intercept entries the retirement missed (F-14A-95-GR, F-100D) are deleted. The EA-18G and EA-6B keep SEAD Escort at 400 so strike fighters win that slot and the jammers stay on escort jamming. Applied by tools/restore_upstream_task_weights.py.
* **[Campaign]** Fuel estimates for aircraft without measured data are less pessimistic. For the ~217 airframes with no hand-measured fuel figures, the kneeboard fuel ladder and bingo estimate are derived from internal fuel capacity and one assumed cruise endurance. That figure was set to match the F/A-18C, the thirstiest aircraft measured at the time, so every unmeasured aircraft was treated as a Hornet — overstating cruise burn by up to 140%. Adopting the 12 measured blocks below grew the calibration set from 2 reference aircraft to 9, and the figure is re-derived from those: worst overshoot drops from +140% to +78%. A Fulcrum now estimates 10.6 lb/nm instead of 14.3, a Flanker 29.6 instead of 39.9. The estimate stays deliberately on the cautious side (over-estimating burn is safe, under-estimating strands an aircraft), so it is not tuned to the lowest average error. Aircraft with measured data are unaffected, as are helicopters and transports. Tanker auto-planning uses this estimate as a fallback, so tanker decisions for unmeasured aircraft shift accordingly.
* **[Data]** Measured fuel-consumption data added for 12 airframes: A-10A, A-10C (Suite 3 and Suite 7), A-4E, AV-8B, F-100D, all four F-14 marks, F-15C and F-4E-45MC. These previously had no measured data and fell back to an estimate derived from internal fuel capacity, which overshot real cruise burn by +35% (A-4E) to +140% (F-14). The kneeboard fuel ladder and bingo figures for these jets were pessimistic by up to 2.4x and are now correct. Measured coverage goes from 22 to 40 aircraft types. Measured data also drives tanker planning and the in-flight fuel sim, so tanker tasking for these 12 airframes changes as well. Data adopted from DCS Liberation; the F-4E figures are sourced from Dash-1 Supplemental Data and the Heatblur manual. Remaining airframes still use the estimate.
* **[Mission Generation]** **A missile battery finally looks like a battery — and launchers cost money.** A SCUD, Iskander, CJ-10 or ATACMS site generated as **three launchers and a UAZ-469 jeep**; the real thing is a small convoy of support vehicles around the launchers (the Iskander's own system list runs to a transporter/loader, a command-and-staff vehicle, an information-preparation station, maintenance and life support). Every missile site in the game — 33 of the shipped campaigns author one, from Desert Storm's nine Scud batteries to Red Tide's two — now generates with a **support park**: two cargo trucks, a transporter/loader, a fuel bowser, and a command-and-staff vehicle where the faction has one, all in that nation's own kit (Soviet Urals and a ZIL-131 KUNG; US M818s, a HEMTT M977 and a Trojan Spirit; an Opel Blitz pair and an Sd.Kfz.7 at a 1944 V-1 ramp). It reads as a real emplacement from the air, which is the point — these are the sites hiding under a suspected-activity circle that shoot and scoot between your recon passes. **Fixed along the way:** the site's single logistics slot picked *one* vehicle, so the fuel bowsers added last week were **replacing** the cargo truck instead of joining it; fuel is now its own slot. And **every launcher in the game was priced at zero** — Scud-B, Iskander, CJ-10, Shahed, the V-1 ramp and the whole coastal anti-ship family — while missile and coastal sites are purchasable and repairs are charged at the unit price, so the buy menu was handing out theatre ballistic missiles for free and rebuilding a bombed launcher cost nothing. They are now priced against the artillery scale (Scud-B 40, Iskander-M 70, DF-21D 85), which makes a full battery roughly 135 against an S-300 site's 230. NEW game required — a site's composition is decided when the campaign is generated.
* **[Mission Generation]** **Working out which mod launchers can actually drive is now a one-line log read.** A handful of launcher models DCS refuses to move — the vanilla Silkworm emplacement, and the CH CJ-10, whose three Marianas sites were measured moving **0.00 km** across two flown missions — and each one had to be identified by flying a mission and reading a Tacview afterwards, because the shoot-and-scoot script only ever logged *which group* was stuck. It now logs the unit types too, so `dcs.log` names the culprit directly, and the verdict is recorded in the unit's own data file rather than a list in the code — meaning the next one found is a data edit. Still unmeasured either way: the Iskander-M/K, DF-21D and YJ-12B launchers.
* **[Mission Generation]** **Recon confirms what you actually saw — one system for you and the AI.** Photo recon ran two completely separate implementations of the same job: your sorties went through a MOOSE film system with an F10 "take photo" menu, AI recon went through a simple overflight check. They could never agree, and the player half rested on reading a field off a MOOSE object whose format was **never confirmed** — a comment in the code said as much — so if that guess was wrong your recon banked *nothing at all*, silently, while AI recon kept working. That is now one shared rule. **Recon is automatic: fly the recon profile over the target and it confirms — there is no film menu to remember and no per-sortie photo limit.** A TARPS tasking on any airframe feeds it, and so does any drone whatever it was sent to do. How much you bring home now depends on how you flew it: a **dedicated recon pod** sees wider than a drone's camera ball, a **high fast pass resolves less** than a proper recon run (full take up to 20,000 ft, tailing off to about 40% by 40,000 ft), and **cloud cover costs you part of the take** — the campaign's weather finally matters to the one mission it most obviously should. **The read-out arrives when you land**, not while you are still over the target; a flight that never makes it home still banks what it photographed, because missions routinely end before everyone recovers. A recon flight shot down before the target still confirms nothing. Takes effect on the next generated mission.
* **[Mission Generation]** **JTAC is back to one model: the standard forward air controller over the front line.** The fork had grown a second, competing JTAC — a drone that rode your air-to-ground packages and lased from there — sitting behind its own setting, with the standard FAC suppressed whenever it was on. That is removed. There is now a single JTAC, exactly as Retribution intends it: the faction's JTAC aircraft orbiting the front line, invisible and immortal, lasing for CAS on the front's own laser code. It needs no setting and is gated on nothing but whether your faction fields a JTAC at all. The two settings that governed the drone version are gone; an existing save loads fine and simply ignores them.
* **[Mission Generation]** **Civilian traffic looks like the part of the world you are flying in.** The background civil layer used one aircraft roster everywhere, so Antonov freighters and Mi-8s cruised over **Nevada and the Marianas** as readily as over the Caucasus — and, worse, modern airliners and freighters flew over **1944 Normandy and The Channel**. Fleets, operators and cruise levels are now chosen per region: the Antonovs and Ilyushins stay where they belong (Caucasus, Kola, Afghanistan, Syria, Iraq), western maps fly western kit, and **the WWII maps carry no civil traffic at all**, which is the honest answer for a 1944 combat theatre. Traffic is also named for who is flying it — you will see **`AEROFLOT 412`** on the F10 map instead of `CIV_An-26B_3`. And it flies like civil traffic now: a single long **transit across the map at a real flight level** rather than a meandering chain of short hops between rear airfields at 16,000 ft, which is both more convincing and far more likely to actually be *seen* from altitude. Traffic stays clear of the front and remains invisible to the AI. Takes effect on the next generated mission.
* **[Mission Generation]** **Convoy ambushes no longer depend on a LUA plugin.** The ambush spring was a runtime script doing something DCS's own mission triggers already do, which meant an unticked "Convoy ambush" plugin silently disabled the setting you had turned on -- the reason seven campaigns had to force that plugin on behind your back. It is now written straight into the generated mission: a hidden trigger zone on the road that springs only when *that* convoy drives into it. **Nothing about how the feature plays has changed** -- same 6 km radius, same startup grace, same "TROOPS IN CONTACT" call and F10 mark, same losses-count-natively discipline. Two things do improve: a passing aircraft can no longer set off an ambush meant for the convoy, and DCS watches the zone continuously instead of the old 15-second poll. What changes for you: the setting is now the *only* switch, so a host whose saved defaults had the "Convoy ambush" plugin unticked will start getting ambushes. The plugin is gone.
* **[Mission Generation]** **Enemy ships hold station under way instead of parking on a coordinate.** A ship only ever got a course when the campaign was *moving* it somewhere; the rest of the time it generated with no route at all and sat perfectly still for the entire mission. Last turn's recon photo was always still good, so a coordinate written down once stayed valid forever and every hull was a stationary target — while your own carrier, which turns into wind to recover aircraft, visibly did move. Ship groups now patrol a **racetrack centred on their station**: they are under way from mission start, but the pattern is centred on the position the campaign map draws them at, so a group never drifts more than about **1.6 NM** from its marker however long you fly — deliberately tight, because a ship's threat ring is drawn at that marker and a wider wander would leave a short-ranged escort sitting outside its own engagement circle. A lap takes about 50 minutes, so a hull is visibly under way the whole mission. Groups orient themselves along whatever water they actually have, so a ship in a strait patrols up and down it rather than steaming at the shore, and one moored somewhere too tight to manoeuvre simply stays where it is. Carriers and assault ships are unchanged — they still steam into wind for recovery. Takes effect the next time a mission is generated; no new campaign needed.
* **[UI]** **A What's New button on the toolbar, so you know what changed before you fly.** The fork lands several player-visible changes a week and most of them are runtime behaviour you have to go looking for. The window lists the recent ones, newest first, and each carries a **Watch for** line: what to actually look for in the next mission. It reads a curated list shipped with the build rather than this changelog, which is grouped by area and so cannot say what is recent. Available before you open a save, since it describes the build rather than the campaign.
* **[Mission Generation]** **No more parked jets appearing on the deck when the carrier respots for recovery.** The recovery dressing was allowed static aircraft on the reasoning that it only stands once launches are over. It does not: on a flown CVN-71, 14 aircraft spawned onto that deck between 9 and 35 minutes after the dressing appeared, five of them onto the six-pack row -- and a spawning aircraft does not skip a blocked spot, it spawns into it. The recovery deck is deck gear again: tow tractors, the P-25, the crane and deck crew, rotating over five sets.
* **[Mission Generation]** **An empty warship can no longer answer an attack forever.** A ship that runs dry stays weapons-free while the enemy is shooting at it, because a ship holding fire does not defend itself at all -- but nothing bounded what that cost: a carrier that began a mission with an empty magazine fired twelve anti-ship missiles over six minutes, and announced itself winchester four times doing it. It now answers for one salvo past empty and then holds, even under fire, and says winchester once.
* **[Mission Generation]** **A warship no longer empties every anti-ship tube in one mission.** Naval magazines already made anti-ship missiles finite across a campaign, but a ship's campaign stock is deeper than the missiles it carries loaded, so a cruiser could still ripple its whole ready loadout the moment it went weapons-free -- 16 rounds in 36 seconds, in the flight this came from. A ship group now also stops after a set number of anti-ship missiles per mission (**Naval magazines & weapons release** plugin, default 6, 0 = no limit) and holds fire for the rest of the day. The magazine bounds the war; the salvo bounds the day. A group the enemy is shooting at keeps firing either way.
* **[Mission Generation]** **The Carrier Strike Group 8 screen is now three Ticonderogas and one Arleigh Burke**, instead of four Burkes and one Ticonderoga. The Ticonderoga is the group's area-air-defence ship, and what a modern anti-ship salvo is survived by is SM-2 magazine depth rather than hull count. Only this one named US layout changes; the mixed carrier and LHA screens, and every other navy, generate exactly as before.
* **[Mission Generation]** **Fly today's real sky.** With the **ATMOS-X** cloud preset pack selected, a new **Use ATMOS-X live weather** switch (**Mission Generation → Weather**) throws away the generated weather for the turn and flies a **real METAR observation** instead — actual pressure, temperature, wind at three levels, visibility and the cloud layer that is over that airfield right now. It is the turn's weather, not a decoration on the mission file: the kneeboard QNH and winds, the active runway and the carrier's course into wind all read the same observation. **Your campaign keeps its own date and time** — a 1991 Desert Storm turn or a 2027 Marianas turn takes today's sky without being dragged to today's date. The station is picked for you (the field you are flying from if it reports, otherwise the nearest one on the map that does), or set it by ICAO. If ATMOS-X is not installed, the network is down or nothing is reported, the turn quietly keeps the weather Retribution generated. Needs the **ATMOS-X** mod and its CLI. Adopted from upstream [#927](https://github.com/dcs-retribution/dcs-retribution/pull/927).
* **[Mission Generation]** **Cloud presets: pick the weather mod you actually have.** The old **Use Bandit's clouds** checkbox only knew one community cloud pack, and that pack has been superseded — so anyone running a newer one had a tickbox that loaded the wrong presets. It is now a **Custom cloud preset pack** dropdown (**Mission Generation → Weather**) offering **None (stock DCS presets)**, **Bandit's Cloud Presets**, **Weather 2.0 (Bandit)** and **ATMOS-X**: pick whichever you have installed in DCS and the mission generator can use its presets. Only one can ever be active, because the packs reuse the same preset slots for different clouds — switching packs now ejects the previous one instead of layering on top of it. A save that had Bandit's clouds ticked keeps them. Adopted from upstream [#927](https://github.com/dcs-retribution/dcs-retribution/pull/927).
* **[Air Doctrine]** **The auto-planner stops spending your whole air force on CAP.** On a theater with more exposed objectives than fighters, BARCAP was planned first and took every airframe, so each strike, SEAD, DEAD and anti-ship package that came later found no fighter free for its mandatory escort and was **scrubbed** — producing an ATO that was 100% defensive while a dozen strike squadrons sat on the ramp. Modern doctrine now holds a small **strike-escort reserve** (8 airframes) back from BARCAP volume, exactly as the Vietnam era already did; the least-threatened bases give up CAP rounds first and never drop below one round each. Measured on the new Marianas campaign, whose four fleet objectives each demand double CAP: 26 packages of which 22 were BARCAP and **2 offensive flights** became 27 packages, 14 BARCAP and **25 offensive flights** — the same wing, 74 aircraft tasked before and 143 after. Cold War and WWII doctrines are unchanged. NEW game required (doctrine is stored in the save).
* **[Mission Generation]** **One unreadable mod payload file no longer costs an aircraft all its loadouts.** Some mods (the CJS Super Hornet pack among them) write their payload files in a Lua style pydcs cannot parse. That error escaped into whoever first asked for a loadout — which could **abort an entire turn's mission planning** — and, more quietly, it stopped the payload scan partway through, *before* Retribution's own bundled loadouts were reached. The measured cost: the **F/A-18F and EA-18G had zero loadouts** and the F/A-18E only two, despite thirteen apiece being shipped with the app, so those jets planned and flew with whatever was left. Unreadable files are now skipped with a warning and the scan continues, restoring all 13 / 13 / 4 fits. Affects any aircraft whose mod ships payloads in that style.
* **[Campaigns]** **Marianas 2027: the wing can now reach the fight.** The campaign shipped with the stock 150 NM mission-range cap, but Guam to the top of the chain is 421 NM — so the northern half of the PLA order of battle was not merely unattacked, it was **unreachable**, rejected before a target was ever considered. The campaign now authors a 400 NM cap and holds each CAP station for the full mission (one wave instead of two), which together with the escort-reserve fix above is what turns the opening turn from a purely defensive posture into a real air campaign. NEW game required.
* **[Campaigns]** **Dropped the CH Arleigh Burke Flight III from every blue faction.** The mod ships it with a **351 NM** detection *and* engagement range — more than twice any other destroyer in the pack, and enough for a single hull to blanket an entire theater with a threat ring, which distorts threat maps and mission planning for both sides. The Flight IIA (160 NM, the realistic figure) remains available and is what US, NATO and coalition fleets now field. NEW game required.
* **[Campaigns]** **New campaign: Marianas — Second Island Chain (2027).** The modern-day China fight, on the one DCS map that needs no fiction to host it: Guam *is* the Second Island Chain, and Andersen AFB is the target set the PLA Rocket Force was built around. A Taiwan crisis went kinetic; the opening salvo cratered Guam's ramps while amphibious groups took Rota, Tinian and Saipan. Guam held — now hold the ramp you have left and fight north up the chain to the Marine detachment still cut off on Farallon de Pajaros. **Road-mobile PLARF launchers shoot and scoot between recon passes**, so a site is never quite where the last photo froze it and every strike starts with finding it again; three PLAN carrier groups and a Badger regiment contest the sea, both fleets trading **cruise missiles from finite magazines that never rearm**; and sea shipments sail a coastal-battery gauntlet as multi-hull convoys you can bleed a few ships at a time. The islands aren't connected, so **no ground front ever forms** — islands change hands by **air assault**, off the LHA by helicopter or by C-130J paradrop. Blue flies a modern joint wing: F-15Es, Vipers and B-1Bs out of Andersen's big ramp, and a carrier air wing of **Super Hornets with a Growler electronic-attack det** jamming ahead of the strike packages — plus a legacy Hornet squadron kept aboard on purpose, so a pilot without the Super Hornet mod is never locked out of a carrier jet. Guam runs **both a boom and a drogue tanker**, because the bombers and the jets off the boat don't refuel the same way. Fuzzle's original *Pacific Repartee* is untouched and still there. Needs the **Chinese Military Assets Pack** and the **CJS Super Hornet** mod (both arrive pre-ticked). NEW game required.
* **[Mission Generation]** **Ship groups are task groups now, not four copies of one hull.** Every naval objective generated as N identical ships — four Arleigh Burkes ringing the carrier, two identical corvettes as a "naval group" — no matter how many classes the navy actually fielded, because a group picked **one** ship type and stamped it into every position. A group now gets a **type per position**: a US carrier screen comes out as Burkes with a Perry and a Ticonderoga, a PLAN group mixes Type 052B/052C/054A. The mix stays sensible rather than random — extra hulls are only drawn from the lead ship's own family (frigates, destroyers and cruisers screen together; **a patrol boat never joins a cruiser's screen, submarines pair with submarines, and a carrier is never doubled up**), and no group fields more than three classes, so you get a task group and not one of everything. A navy that genuinely only fields one hull of a class still generates the same coherent group it always did. The **carrier and LHA screens** were also opened up to every surface combatant (they were declared destroyers-only, which both forced the uniform look and locked the layout out of frigate-only navies), with the "frigate escort" variants kept as a deliberate lighter screen. Buying a group from a base's menu is unchanged — you still get exactly the hull you picked — and SAM sites, EWRs and armor groups are untouched. NEW game required (composition is decided when the campaign is generated).
* **[Mission Generation]** **The CJS Super Hornets get a data cartridge too.** Every player **F/A-18E, F/A-18F and EA-18G** now spawns with the mission already in the jet — comm presets named to match your kneeboard, the route with push times and ETAs, and the boat's TACAN/ICLS/ACLS pre-tuned — the same auto-loading cartridge the stock Hornet and Viper have had, because the mod ships its own cartridge support. One deliberate difference: these jets get **no SA picture** — no FLOT, no friendly CAP/tanker racetracks and no enemy threat rings — because the mod's cartridge format has nowhere to put one, so those sections are skipped rather than written somewhere the jet can't read them (the DTC tab's three SA switches simply do nothing on these airframes, and a flight with *only* those ticked gets no cartridge instead of an empty one). The Super Hornet tanker variants get none — the mod ships no cartridge support for them.
* **[Plugins]** **Fixed the BigEye EWR sensor toggles doing nothing.** The BigEye EWR plugin's *BLUE/RED has datalink / RWR / IRST* options were wired to the config but never reached the radar-picture engine — the picture was always built from visual + radar only, so ticking "BLUE has datalink" (or RWR, or IRST) changed nothing for either coalition. The plugin now applies those sensor choices when the mission loads, so a datalink-equipped coalition gets the fuller, networked picture the option promises. Only affects the (default-off) BigEye EWR plugin.
* **[Mission Generation]** **Your front-line JTAC is back.** Retribution's standard JTAC — a FAC orbiting the front line, lasing for your CAS runs — had been replaced fork-wide by a drone that flies inside your air-to-ground packages. That drone was built for the COIN campaigns, where it genuinely is the better model (Enduring Resolve has no front line at all, and Inherent Resolve's war is fought at the strongholds and in Mosul rather than along its one Highway-1 front, so a FAC orbiting the FLOT would circle empty ground for the entire campaign) — but it shipped everywhere, so every ordinary campaign lost the JTAC it should have had. The front-line JTAC is now restored and is **the default again for every campaign**, and the packaged drone is opt-in per campaign via the new `COIN packaged drone JTAC` setting (**Campaign Management → Insurgency**, default **off**, needs COIN replenishment on). The two are mutually exclusive by design — running both would double-laze the same targets and list two JTACs on your kneeboard. The two COIN campaigns turn it on for you; nothing else does. Related: the drone squadron that used to be **auto-added to every modern campaign's air wing** (`Auto-field a JTAC drone squadron`, which has moved to the same Insurgency section) now only appears on campaigns actually flying the COIN drone JTAC, so a campaign you didn't expect to have a Reaper no longer quietly gains one. NEW game required.
* **[UI]** **Fixed SAM sites that drew a threat ring with nothing at the centre.** If you ever unticked **Air defences** in the map layers panel, every air-defense site lost its map icon — *and* so did its "suspected activity" circle — while **Enemy SAM threat range** kept drawing the rings, because those are separate layers. The result looked like broken fog of war: a ring around empty ground that you could only identify by hovering it (on one save, 54 sites and 25 suspected-activity circles were invisible this way). Reveal fog of war itself was working correctly the whole time. The **LORAD / MERAD / SHORAD / AAA** rows are now **filters of the "Air defences" master** rather than four more layers: switch the master off and the four rows **grey out** so it's clear where the icons went; switch it on with none ticked and you get every class; tick some and you get only those. This also fixes air-defense sites drawing **two stacked icons** (and two tooltips) when the master and a class row were both ticked. If the panel was your problem, tick **Air defences** once — the choice is remembered in the campaign save.
* **[Campaigns]** **Three authored factories that never existed are back.** The campaign loader read factory markers from only one authoring block (and SAM/ship/missile markers from only the other — the same class of bug fixed for markers earlier this cycle), so a factory placed in the "wrong" block silently never generated: **The Tblisi Gap**, **Retake the Falklands**, and **Operation Allied Sword** each shipped one such factory, now restored as a real strike target at the enemy base it was authored beside. The rule is now total — every object class loads from **either** authoring block, so campaign authors no longer have to memorize which block each marker type demands. NEW game required to see the restored factories.
* **[UI]** **Set a loadout once and every future flight of that aircraft and task gets it.** Build the fit you want in *Edit flight → Payload* and hit the new **Set as default for &lt;task&gt;** — from then on every F-4E planned as CAS (or whatever airframe and task you're looking at) is generated carrying it, and **Clear default** hands the slot back to Retribution's built-in fit. This was always technically possible — a payload saved under the exact name the planner looks up would override the shipped one — but nothing told you that, and the Save Payload box pre-fills a name (`Custom CAS`) that the planner *never* reads, so the obvious action produced a preset that did nothing. The scope is spelled out before you commit, because it is wide: it applies to **both sides**, in **every campaign**, until you clear it, and only to **newly planned** flights. Your own hand-made Mission Editor payloads in the same file are never touched, and the file is backed up before the first change. The same panel already remembered your fuel and cockpit settings per airframe.
* **[UI]** The **Payload tab** got a cleanup pass. The laser-code rows now **disappear when the loadout has no use for a code** — a Phantom carrying Snakeyes and Rockeyes is no longer shown an "Assigned TGP laser code" row, while the stock Pave Spike + GBU-12 fit still gets one. With *Use custom loadout* ticked, the Loadout box now says **(customised)** instead of silently reading like the stock preset is loaded. The **fuel figure in the spinner and the fuel-plan line below it finally agree** (they could differ by a pound or two). Long store names that get cut off show the full name **on hover**. Saving over an existing payload name **replaces** it in the dropdown instead of adding a duplicate. Stepping through flight members can no longer overwrite a member's custom loadout. And the Edit Flight window **names the flight in its title bar**, so a stack of them is navigable. Also fixed: the weapon laser-code dropdown was meant to be disabled for AI but never actually was, and wrongly claimed "AI does not use laser codes" — AI *does* need a weapon code to drop LGBs on a JTAC's designation, so the dropdown stays available and the false label is gone.
* **[Campaigns]** **The S-3 Viking stops flying the A-6's missions.** The Viking's mission weights out-ranked the A-6E Intruder on *every* land-attack task (BAI 690 vs 675, Strike 480 vs 440, OCA 510 vs 480), so any carrier air wing that fielded both sent the **anti-submarine aircraft** on the **bomber's** strike missions while the Intruder sat on deck. The S-3B is now **sea control only** — it flies **Anti-ship** and nothing else, and it now out-ranks every carrier fast jet for that role, so a Harpoon shot draws the dedicated platform instead of a Hornet. Strike work went back to the **A-6E Intruder**, and carrier tanking to the **A-6E buddy tanker** (the KA-6D store), across 23 factions and 39 campaigns; carrier decks keep a small 4-6 aircraft Viking anti-ship detachment. Also fixes two silent bugs this turned up: Grabthar's Hammer had **16 Vikings assigned to DEAD**, a mission the airframe cannot fly (a squadron whose aircraft can't do its job never flies at all), and five modern factions' only carrier tanker was the **mod-gated** Super Hornet tanker — with the mod off they had no carrier gas whatsoever. NEW game required.
* **[Kneeboards]** **Recon kneeboard pages are ~6x smaller — and so is every mission.** The target-recon pages draw satellite imagery, but were being saved as PNG — a lossless format meant for text and line art — at ~1.2 MB per page. With recon pages switched on they were **~90% of the entire mission file**: 16.5 MB of a fully-crewed 22 MB event mission, re-downloaded by every pilot and re-loaded by the server every single turn. They are now saved as JPEG, the same format DCS's own campaigns use for their imagery pages (a scan of 2,945 shipped missions found 7,971 JPEG kneeboard pages to 2,542 PNG). A fully-crewed mission drops from **22.4 MB to 9.0 MB — 60% smaller, with nothing removed** and no visible difference on the page. Text pages are untouched (PNG is the right format there). Only affects campaigns running "Generate target recon kneeboard pages".
* **[Mission Generation]** **Every generated mission is now archived**, so the one you flew is still there next week. Retribution still writes each turn to `retribution_nextturn.miz` and you load it exactly as you always have — but a named, dated copy now *also* lands in `Missions/Retribution Archive/` (e.g. `germany_1980_red_tide_turn03_20260716-193205.miz`). DCS's own mission browser lists that folder, so a past turn re-opens straight from the game when you want to see what actually spawned, and hosts no longer have to hand-copy the miz to a named file before every event. Re-planning and generating a turn again keeps **both** copies instead of overwriting the one that was flown. The newest 20 are kept; anything you put in that folder yourself is never touched.
* **[Plugins]** Cruise missile auto raids now launch **staggered inside a random window** (default 240–900 s after mission start, both ends tunable in the plugin options) instead of one mass volley at exactly 240 s — the same stagger the SCUD fire tasks use, so campaigns with several launching naval groups (or groups on both sides) don't stack every salvo's missile count against the framerate, and the defender's LAUNCH WARNINGs arrive per raid. The old single-delay option is still honored as the window's opening edge.
* **[Mission Generation]** **Warships fire real cruise missile raids.** A Burke's Tomahawks (or the enemy's Kalibr ships, with the CurrentHill packs) finally do their job: put an F10 map marker on a shore target and call **F10 → Cruise Missile Strike** to ripple a salvo from the nearest capable ship (type just a number in the marker's text — `6` or `#6` — to fire exactly that many) — or turn on auto raids and each side commits one salvo a turn at its best reachable target (command bunkers and comms first, then war industry), announced to the defender only as a bare **LAUNCH WARNING**. The missiles are real weapons from real, sinkable ships: kills count at debrief, point-defense SAMs (Tor, Pantsir, your Patriots) get to intercept them, and every ship carries a **finite campaign magazine with no rearm** ("Magazine status" on the same F10 menu shows what's left) — a salvo spent on a truck park is a salvo you won't have for the command bunker. New settings `Ship-launched cruise missile strikes` + `Auto-plan cruise missile raids` (**Mission Generation → Naval strike**, both default **off**; keep the new `Cruise missile strikes` plugin enabled).
* **[Settings]** Era-gated **cockpit options** now have their **own toggle** — `Restrict aircraft options by campaign date` (Difficulty & Realism, next to the weapons restriction) — so you can enforce weapons, cockpit options, or both. Previously the helmet gate rode the weapons toggle; if your save relied on that, flip the new setting once. The gate also grew per-airframe data: alongside JHMCS (F/A-18C, F-16C · 2003) it now covers the A-10C II's **Scorpion HMCS** (2012) and the MiG-29's **HMS** helmet sight (1983) — hidden from the payload dropdown and clamped to the period-correct visor in the generated mission.
* **[Mission Generation]** **Reverted: flights carry identical loadouts again.** An interim rolling build mixed old and new stock across a jet's weapon stations, so a Hornet could come out with a couple of AIM-120s and a couple of Sparrows and no two flights were loaded quite alike. It was flown once and dropped: the objection was that **turn 1 arrives already downgraded**, and the feature had no third setting left to try — it had already shipped both the fully-supplied opening (which left every flight identical, the thing it was built to fix) and the mixed one. Loadouts are back to what they were, the `Mix old and new stock in loadouts` setting is gone, and an existing save loads fine and simply ignores it. If you ran an interim build and liked it, say so — the ladder-walking machinery is documented well enough to rebuild.
* **[Mission Generation]** **The Raptor stops flying hypersonics, and the F-22A/Super Hornet's modern missiles are era-gated.** Two related changes. First, **the AIM-260A is now blue's top-end air-to-air missile**: the F-22A mod's own loadouts put **two Mako hypersonic missiles in all six** of the Raptor's air-to-air fits, which is a bigger stick than this fork wants to hand out — those two stations now carry the AIM-260A instead, so no planned loadout in any campaign frags a hypersonic (it stays available in the payload editor if you want it). Second, the AIM-120D, AIM-260A, Block II Sidewinder and Mako stores had **no entry in Retribution's weapon date data**, and a weapon that isn't listed is treated as **available in every era with no fallback** — so with *Restrict weapons by campaign date* on, an F-22A in a **2006** campaign was flying ungated AMRAAM-Ds and hypersonics. All four now sit on a proper ladder (AIM-120C → AIM-120D → AIM-260A → Mako) and step down properly: in the six shipped pre-2019 campaigns that field these mods — Clash of the Titans, Operation Vectron's Claw, Red Sea Rising, The Anvil of War, Exercise Vegas Nerve and Operation Desert Aladeen — the Raptor now flies period-correct AIM-9Ms and AIM-120Bs, while **Baltic Fury and Marianas 2027 get AIM-9X, AIM-120D and AIM-260A**. Nothing changes unless you play with weapons-by-date enabled.
* **[Campaigns]** **The enemy's supply roads got the same treatment.** Nine campaigns had no road between two enemy bases, so the enemy side of the ambient convoys — the columns you hunt with Armed Recon/BAI — silently never existed there. A red corridor pass traced their real highways too: the Aleppo belt (Aleppo Insurgency, Battle for Syria North — which also gets its Turkish FOB supply line), the Iranian Bandar Abbas–Kerman/Shiraz–Bushehr mainland highways (both Noisy Crickets), Cyprus's motorways (Aegean Aegis), the Calais coastal roads (Operation Dynamo), the full Enduring-Resolve ratline for Operation Shattered Dagger, Saipan's Middle Road and Tinian's Broadway (Velvet Thunder — enemy convoys now run per island), and Guam's Marine Corps Drive for Pacific Repartee. Every campaign now runs at least one side's convoys unless its map genuinely has no two same-side land bases. NEW game required.
* **[Campaigns]** **21 more campaigns got their supply roads.** The ambient-convoy/ambush layer needs a road between two friendly bases, and most campaigns never authored one — so a corridor-authoring pass traced the **real highways** (by real-world lat/lon, following the driveable-corridor standard) and gave a blue rear corridor to: TblisiGap and Vectron's Claw (the Kakheti Highway), Battle4Georgia and Kutaisi2Vaziani (west Georgia's E60/S2), Slava Ukraini (Anapa–Novorossiysk), The Long Road to H3 / Syria Full Map / Aleppo Insurgency / Battle4SyriaNorth (the Turkish O-52 and E91), Task Force Thunder (the H4–H3 pipeline highway), Battle4Area51 (US-95), Noisy Cricket ×2 and Scenic Merge (the UAE E11), Operation Gazelle (Israel's route 40), Red Sea Rising (route 40 + the Egyptian Delta), Desert Aladeen (the Baghdad ring), Shattered Dagger (Highway 1, Kandahar–Bastion), Velvet Thunder (Guam's Marine Corps Drive), Final Countdown 2 (the New Forest A-roads), and The Anvil of War (the Swedish/Norwegian E10/E45/E6 chain). **48 of the 67 campaigns** now run convoys; the rest are island/sea-split maps with no road to author. NEW game required to see the roads.
* **[Mission Generation]** **The roads have traffic now.** Every turn, each side's supply-convoy flow is topped up to a small **randomized** number of real columns on its own road network — some sharing a road, some spread out, never a forced count — so every mission on a road-bearing map has convoys to see, hunt, and protect on both sides. Enemy columns are ordinary Armed Recon/BAI targets; every column is a real, tracked transfer whose losses count at debrief. New setting `Ambient supply convoys` (**Mission Generation**, default **on**; a map with no roads between friendly bases simply gets none).
* **[Mission Generation]** Your own supply convoys **might get ambushed** — and nothing warns you beforehand. Sometimes (a chance roll, never a certainty) hidden enemy ambush teams dig in along a friendly convoy's route: one contact, or a gauntlet of five or six down the same road. The convoy looks like any other friendly convoy, **no objective or escort package shows anywhere in the UI**, and the first sign of trouble is the **TROOPS IN CONTACT** call (plus an F10 mark at the fight) when an ambush springs mid-mission — fly to the column's aid and clear the ambushers, or let it fight through alone; your call. Both sides are real, tracked units: a ground-down column is reinforcements that never arrive, and dead ambushers are a real enemy ground loss at debrief. New setting `Friendly convoy ambushes` (**Mission Generation**, default **on** — keep the `Convoy ambush` plugin enabled; the COIN campaigns, 1968 Yankee Station, and Red Tide force it on over saved defaults).
* **[Campaign]** The campaign now runs on **one continuous clock**. Instead of every turn jumping to a random hour of the day and re-rolling the weather from scratch, the mission clock **marches forward a few hours per turn** from the campaign's start date, the date **rolls over at midnight** (not once every four turns), and the **weather evolves from the turn before** — fronts roll in and clear over several turns instead of a thunderstorm one sortie and clear skies the next. Time of day and weather now read as one believable timeline that moves in step with the campaign phases. New setting `Continuous time & weather` (**Campaign Management**, default **on**; requires day-and-night missions — the day-only / night-only mission-time settings keep the old per-turn behaviour). Turn it off for the stock per-turn clock and random weather.
* **[Campaign Layer]** 1968 Yankee Station's political-will economy now has a **real clock**. The Vietnam defaults left both meters passively *rising*, so the narrated race — "break Hanoi before Washington's patience runs out" — had no time pressure: a careful player was never on a timer and effectively couldn't lose by will, and the will-coupled ROE escalation almost never fired. Washington's patience now **erodes with the war's duration** (war weariness, offset by winning the air battle and compounded by losses), and Hanoi's resolve is no longer near-unbreakable, so **sustained trail interdiction genuinely strangles the regime** and the bombing halt's "just wait it out" finally costs you leverage. The result is a genuine three-way race: strangle the trail fast and Hanoi folds early; fly it clean and you ride the full Rolling Thunder → Linebacker II arc to a negotiated win; flounder and Washington orders the withdrawal. And **Hanoi's counter-moves are now legible** — when the enemy answers the arc (surging the Ho Chi Minh Trail during the halt, opening a Tet/Easter ground offensive under Linebacker), you get a "Hanoi's response" briefing instead of only feeling the levers. Per-campaign tuning; Velvet Thunder and Red Flag 81-2 are unchanged.
* **[Campaigns]** The three Caucasus Vietnam campaigns are **consolidated into one** — **1968 Yankee Station** now carries the whole in-country air war in its scenario, and the standalone **Khe Sanh: Operation Niagara** and **Steel Tiger: Trail Interdiction** are dropped. Nothing is lost: the **Steel Tiger** trail war folds in as an armed-recon/BAI order-of-battle tilt (Navy Intruders, Skyraiders and Broncos hunting the Ho Chi Minh Trail), and the **Niagara** siege folds in as the DMZ front — a depleted Da Nang starts the line pressed in near the wire, the forward strips draw rocket/mortar harassment, and the encircled FOB Khe Sanh lives on the Super Gaggle resupply. The order of battle was also **rebalanced** to a leaner ~3:1 (BLUE ~116 / RED ~40 airframes) so it plays as a tense will-economy fight instead of a turkey shoot: blue's income trimmed and the enemy given a real trail war chest, every base sized to fit its parking (so "squadrons start full" fields the whole wing), and the off-map Guam B-52 base folded into U-Tapao (Maykop). NEW game required.
* **[Aircraft]** Fixed two squadron liveries that pointed at personal **Saved-Games-only** skins (they rendered as a default/wrong skin for anyone without the custom pack, e.g. on a server): the UH-1H and the C-130J-30 now use real in-game liveries (**US ARMY 1972** and **USAF Air Mobility Command**). The C-130J one was the *only* C-130J-30 squadron definition, so this corrects the transport's livery across every campaign.
* **[Campaigns]** COIN now has **dispersed cells**: the insurgency operates out in the countryside between the strongholds, not just in them. Small recon-fogged cells appear in the open field — **patrol for them** (TARPS + CAS), don't just hit known positions. A cell you leave alone matures and slips into its home stronghold, bringing a **destroyed ammo cache back into operation** — re-opening the regeneration you worked to shut off (or reinforcing the garrison if no cache is down). Hunting the field cells is how you *keep* a stronghold starved. New setting `COIN dispersed cells` (default off, preseeded on in Operation Enduring Resolve; requires COIN replenishment on).
* **[Campaigns]** COIN now has a **high-value-target hunt**: a named insurgent leader periodically surfaces near a stronghold for a **limited strike window** — a real recon-fogged target. Kill him inside the window and you deal the insurgency's momentum a real blow — but he often shelters among his people (a stronghold on a population-center ring), so the strike carries the **collateral-damage dilemma the rings price**: take the shot dirty (a momentum blow *and* a mandate-draining ROE violation), wait for a clean one, or let the window close. New setting `COIN high-value targets` (default off, preseeded on in Operation Enduring Resolve; requires COIN replenishment on) with a campaign-priced `red_hvt_killed` will weight.
* **[Campaigns]** COIN now has **roadside IEDs**: the insurgent supply roads (the ratline) are mined. Hidden IED emplacements appear on the trail — ordinary recon-fogged targets you must **find (TARPS/ISR) and strike (CAS/Armed Recon)** within a few turns. An IED you clear costs the insurgency nothing but the device; one you leave un-swept **detonates on the coalition and drains your mandate**. Sweeping the trail is a real job now — the political price of an un-secured road. New setting `COIN roadside IEDs` (default off, preseeded on in Operation Enduring Resolve; requires COIN replenishment on) with a campaign-priced `blue_ied_detonation` will weight.
* **[Campaigns]** COIN now has **re-infiltration**: the insurgency can **retake ground you cleared but did not hold**. An under-garrisoned base near a healthy stronghold draws a staged, announced pipeline over ~4 turns — first an infiltration cell appears, then a supply cache, then the base changes hands — each stage a real unit on the map you can strike to stop it. Garrison the base, kill the cell or cache, or strangle the source stronghold's caches to break the attempt. Total insurgent bases never exceed the campaign start (relocate, never grow), and a completed flip drains your **mandate** like any lost base. Clearing a stronghold is no longer enough — you have to *hold* it. New setting `COIN re-infiltration` (default off, preseeded on in Operation Enduring Resolve; requires COIN replenishment on).
* **[Kneeboard]** Fixed kneeboard content **clipping off the right edge**. Wide tables (the Comms & Coordination support ladders when a package is on three radio channels) now **wrap the over-wide column to fit the page** instead of running the FREQ / Departure / TOT columns off the edge, the package FREQ/TOT header line splits when it would overrun, and the enemy-AD threat **bullseye cue lists truncate to the page width** (with a "…" or "+N") instead of being cut mid-number. Narrow tables that already fit are untouched.
* **[Kneeboard]** The compact deck's **Threats & Targets** page no longer leaves its lower half blank when the enemy air defenses are still unidentified. When the target-recon photo takes the flex page (which drops the Fuel Ladder from the deck), the **Fuel Ladder now backfills that blank space** below the threat cards — so on a fogged-threat turn you get the ladder instead of empty page, and a page full of identified threats simply omits it.
* **[Planner]** New **long-range carrier ops** (`long_range_carrier_ops`, default off): when the carrier stands off far beyond the auto-planner's reach (Enduring Resolve parks it ~800 km out in the Gulf of Oman, the real OEF cycle), the stock range gate left the whole air wing on the deck. The campaign now raises the airplane range gate so the carrier Hornets join the wider war, and frags one deterministic **carrier strike package each turn** from the boat's own squadrons — a Hornet strike section, an A-6 tanker, and an E-2 on AEW&C — built through the engine's own package planner. The boat's **other** carrier flights (the SEAD Sweep/Escort Hornets the commander frags in their own packages) now **tank from that same A-6**: a post-planning pass pins their refuel point onto the A-6's held orbit — which sits right on their launch/recovery route — instead of the dry far-end refuel point the stock planner gave them. Preseeded on in Operation Enduring Resolve; other campaigns are untouched.
* **[Campaigns]** Enduring Resolve's supply lines now **follow the roads you'd actually drive** — Highway 1 (the Ring Road) out to Farah, Route 611 up the Helmand River valley (Gereshk → Sangin → Kajaki), and the Uruzgan mountain road (Kandahar → Tarin Kowt) — instead of straight lines across the ridgelines. Traced from the real Afghan road network (the DCS Afghanistan map is real-world-coordinate) via a new authoring helper, `tools/supply_route_geo.py`. This is now the **RetLab standard for every supply-line drawing**: trace the corridor you'd travel between the two points; the route still binds to the same bases (only its endpoints matter), the shape in between just follows the real road.
* **[Campaigns]** The corridor standard now reaches the built campaigns. **Red Flag 81-2's** supply routes are re-traced onto the **real NTTR road network** — US-95 out of Las Vegas (Nellis → Indian Springs → Camp Mercury), US-6 east out of Tonopah, and the Gold Flat / Kawich valley down to Pahute Mesa. The one line that genuinely cut country — the "US-95 west corridor" from the Tonopah Test Range to Beatty, which used to run straight down the Kawich Range — now doglegs the real way: **west to Goldfield, then south through Scotty's Junction**. **Yankee Station / Steel Tiger** (the shared Vietnam-on-Caucasus trail) get their worst offenders cleaned up too: the Senaki → Thanh Hoa line is no longer a bare straight shot across the Kolkheti plain, and the Ban Laboy trail legs no longer detour ~25 km east into the lowland and back. Every endpoint is untouched, so all routes still bind the same bases (engine-verified). `tools/supply_route_geo.py` is now multi-campaign (`coin`, `red_flag_81_2`, the Caucasus trail fixes). Red Tide (Germany) was already traced on the autobahns and is left as-is.
* **[Campaigns]** Enduring Resolve gets the **2006 OEF air war**: a new multi-national **OEF Coalition 2006** faction — **Dutch F-16s (322 Squadron) and RAF Harriers (IV (AC) Squadron) on the Kandahar ramp** beside the A-10s, Marine Harriers at Bastion, **carrier Hornets (VFA-113) and an E-2 flying from a REAL carrier in the Gulf of Oman** (the map has water — a user-proven placement; ~780 km cycles up the drawn safe corridor), and the **CENTAF heavies — Strike Eagles (391st FS), B-1s, and KC-135s — home-based at Kandahar** (the coalition airhead's long runway; no floating off-map spawn base), each squadron under its own nation's flag and voice. A new **COIN doctrine** (faction key `coin`) lets the coalition strike through gun/IR threat — against an enemy with no radar SAMs the stock suppress-first rule deadlocked every strike (0 legal targets in the probe), and there is nothing to SEAD. The insurgents answer with **ZU-23 sites at every stronghold, SHORAD at seven, and a light radar-SAM crust at the anchors** — an SA-6 battery over Farah, an SA-3 site at Tarinkot, a Kub at the Kandahar gate, SA-8/13/15 in the short-range mix (none inside the town rings, so SEAD/DEAD stays AI-playable) — enough to make SEAD a real job again, never enough to stop the war. The Navy tanks itself: **VA-165 A-6E buddy tankers** embark alongside the Hornets and the Hawkeye. NEW game required.
* **[Campaigns]** Enduring Resolve draws **the horror of COIN onto the map** as four big **positive-control valleys** — no-strike areas over the real populated river valleys of the 2006 campaign, drawn as two corridor lanes (the **Helmand green zone** Kajaki → Sangin → Gereshk → Lashkar Gah → Marjah; the **Musa Qala** Route-611 feeder Now Zad → Musa Qala → Kajaki) and two boxes (the **Tarin Kowt** bowl and the **Delaram** junction). The strongholds and much of the insurgency's cells and caches sit inside them, so every fixed strike near the people is **priced per kill** (the ROE violation weight drops 6.0 → 1.0: CDE pressure, not taboo — a careful town fight is survivable once, a carpet habit bleeds the mandate out). The open desert and the northern gate stay free; trail convoys and troops in contact are never gated and air assaults (captures) are never blocked, so you still retake your objectives — you just pay for the collateral when you fight where the insurgency hides. (This **replaces** the earlier 9-town-ring + invisible whole-map free-fire model with explicit, visible box/corridor no-strike zones.) NEW game required.
* **[UI]** ROE zones now **read as shaded areas, not thin lines** on the campaign map — the restricted/free-fire fill was bumped from a barely-there 6% to a legible 14%, so a large box or corridor shows its whole footprint over the satellite imagery instead of just a lone dashed edge. Enduring Resolve's four positive-control valleys were also **enlarged** (the Helmand and Musa Qala corridors widened, the Tarin Kowt and Delaram boxes grown ~3×) so they properly blanket the populated belt.
* **[Campaigns]** Enduring Resolve's **population-center ring now has teeth** (it was an empty circle — nothing inside to tempt you). **FOB Geronimo's ammo caches now hide inside Lashkar Gah** and the new Geronimo supply leg runs **through the town**: starve that stronghold or interdict its column in-town and the strike prices into the Coalition's mandate; the clean options (air-assault the FOB, catch the convoy in the open desert) cost more effort instead. The empty **Herat ring is cut** — a ROE ring must guard something. NEW game required.
* **[Campaigns]** Operation Enduring Resolve's **ratline is now real** (it was promised by the arc copy but nothing could run: the laydown had no supply routes, the trail picker required front lines, and the insurgent strongholds held no transferable stock). The campaign now authors **8 red-to-red supply corridors** (Farah and Tarinkot rear chains feeding the Helmand ring and the Kandahar gate — visible on the map), the §35 trail machinery orients toward the opposing bases when a campaign has no front lines, and on COIN campaigns the rear source is seeded with irregular kit (external support over the border) so a real, interdictable convoy is always flowing. Killing it is a real loss and a momentum drain.
* **[Factions]** **Toyota Al Gaib 2001** (the COIN insurgent faction) was missing most of the insurgent kit its sibling factions carry: it gains the four **DIM' Toyota technicals** (incl. the kamikaze truck), the **§41 HDS ERO ZU-23 family** (Toyota/armored technicals + open/closed emplacements + the ERO preset group — resolve only with the HDS mod, drop silently without it), and the **SA-9**. Deliberately still no armor — the 2006 insurgency stays light, and the COIN regen pool grows from 6 to 9 unit types. Operation Enduring Resolve now preseeds `high_digit_sams` so the ERO technicals actually appear.
* **[Campaigns]** New **Afghanistan - Operation Enduring Resolve (COIN)** — the first **living counterinsurgency campaign** (a fork of Starfire's Operation Shattered Dagger). The insurgency's 13 strongholds **regenerate**: cleared cells quietly come back toward their original strength each turn (and your last recon picture stands until you re-fly it — "we cleared that position last week; it's shooting again"), throttled by **hidden ammo caches** you can recon and strike; kill a stronghold's caches and its regeneration collapses to a trickle. The war is decided by the will meters — **the Coalition's mandate** (bleeds from airframes, lost bases, strikes near the Lashkar Gah/Herat population-center rings, and plain time) versus **the insurgency's momentum** (bleeds from caches, trail convoys, and strongholds — almost never from dead fighters). Three authored phases (Disrupt the Network → Clear and Hold → Break the Momentum), FOB standoff fire, and the supply-trail ratline round out the loop. The insurgent replenishment engine (`coin_insurgency`) is generic and default-off — any future COIN campaign can preseed it.
* **[Campaign Layer]** The **political-will economy is now campaign-generic**: the Washington-vs-Hanoi framing and every feed weight are just the *defaults* of a per-campaign **will profile**. A campaign YAML's `will:` block re-labels both meters and their exhaustion headlines (a Falklands can read "London recalls the task force") and re-weights every feed — plus a new **warship-loss feed** (`blue_ship_lost` / `red_ship_lost`), so naval wars bleed will from sunk ships the way Vietnam bleeds it from downed B-52s. The four Vietnam campaigns carry no block and play exactly as before; the authored labels follow through the per-turn will message, the map ribbon meters, the intel box, and the Stats chart.
* **[Campaigns]** The Vietnam-era campaigns (1968 Yankee Station, Velvet Thunder, Red Flag 81-2) now ship **`high_digit_sams: true`** and their laydowns carry **red EWR sites**, so the period **P-37 "Bar Lock"** the HDS faction pass added actually spawns — closing the "period red IADS has no early-warning net" gap in practice, not just in the faction files. New EWR markers: Hanoi + Vinh on the Yankee Station board, Saipan for Velvet Thunder (Red Flag 81-2 already had its two). **HDS Ultimate Compilation is now on the campaign Required-Mods lists.**
* **[Campaigns]** New **Nevada - Red Flag 81-2** campaign — the 1981 Red Flag exercise played as the war it rehearses (after a commercial F-4E campaign the squadron flies). An F-4E wing detachment at Nellis fights the historically-real Red Force: 64th/65th **Aggressor F-5Es** on MiG-21 GCI hit-and-run doctrine, the **4477th "Red Eagles" Constant Peg MiGs out of Tonopah Test Range**, an **SA-2/SA-3 emulator array around Tolicha Peak**, AAA belts on the ingress corridors, and a simulated enemy army on a FEBA north of Camp Mercury. Ships with two new era factions (**USA Red Flag 1981** / **Red Force 1981 (Nellis Aggressors)**, wired to the Vietnam doctrines) and the full **Vietnam mechanics stack preseeded**: political will as the TAC exercise assessment, the static exercise FEBA, the Vietnam Ops battlefield suite (no naval gunfire — no sea), and a three-phase authored escalation arc (**Week One → Force on Force → Surge Week**) whose **Groom Lake box never releases** — enter it and the assessment bleeds, exactly like the real range.
* **[Mods]** High Digit SAMs support retargeted from the abandoned original mod (v1.4.0) to the actively-maintained **[Ultimate Compilation](https://github.com/dcs-sams/HighDigitSAMs-Ultimate-Compilation)** (v1.4.3+), behind the same New Game toggle. Absorbs the compilation's breaking changes (renamed S-300PS radars re-pointed everywhere; the dropped HDS KS-19/SON-9/SA-24 replaced by their vanilla equivalents) and registers its new content: **S-400/SA-21** and **S-300V4** batteries (new presets on the extended S-300 site), the **S-300PT** launcher, **Pantsir-SM** SHORAD, the **SAMP/T** Aster battery (new Patriot-geometry layout, wired to France), **SA-7/SA-7b manpads** for 70s–80s red factions, four new **EWRs** — including the **P-37 Bar Lock**, which closes the "period red faction has zero EWR units" IADS blind-net gap across 16 factions — and the ERO **ZU-23 Toyota technicals** for insurgents. Also fixes a silent gating bug where the mod-off strip matched display names instead of DCS type ids, so HDS manpads/C2 units were never actually removed when the mod was disabled.
* **[Campaigns]** Audited every bundled campaign and swapped aircraft from **cut mods** for in-game (or kept-mod) equivalents, so the stock campaigns generate cleanly on RetLab's trimmed mod set. Replacements honour each campaign's faction and era: e.g. CurrentHill **[CH] B-21 → B-1B Lancer**, Swedish **[CH] JAS-39C → F-16CM**, Ukrainian **[CH] MiG-29MU2 / Su-24MU / Su-27P1M → MiG-29S / Su-24M / Su-27**, **KC-130J → KC-135**, **UH-60L → UH-60A**, **F-111C → F-15E**, and the Vietnam-era *1968 Yankee Station* carrier wing rebuilt on period **F-8E Crusader / A-6E Intruder / A-1H Skyraider**. Kept mods (F-22A, EA-18G/Super Hornet, the CurrentHill Russian pack, Vietnam War Vessels) are untouched; the **[CH] B-21 is removed** from the blue factions per squadron preference, and the period **A-6E Intruder / F-100D Super Sabre** are added to the Vietnam faction so the carrier/strike slots resolve. Each campaign's mod toggles are set to match, and a handful of genuinely-broken aircraft references (e.g. `IL-78MD`, `Mi-8`, `E-3`) are fixed along the way.
* **[Factions]** Extended the cut-mod cleanup to the **faction definitions** (#267 had only swapped the campaigns): the same trimmed-mod-set swaps now apply across all faction JSONs — **UH-60L → UH-60A**, **KC-130J → KC-135**, the Ukrainian **[CH] MiG-29MU2 / Su-24MU / Su-27P1M → MiG-29S / Su-24M / Su-27**, and **F-111C → F-15E** (removed outright in the Vietnam-era USA faction). It's dedup-aware (the cut entry is dropped where the modern equivalent was already in the roster, rather than duplicated), the matching `liveries_overrides` keys move with the aircraft, and the Swedish **JAS-39 (+ AJS37 Viggen fallback)** is intentionally kept. A new test (`tests/test_faction_modernization.py`) fails CI if any cut-mod aircraft is re-introduced into a faction or campaign — the faction loader otherwise drops it silently, so the regression would be invisible.
* **[Mods]** Updated the bundled **Community A-4E-C** mod definition to **v2.3.0** (upstream PR #840) — refreshed weapon set plus the Shrike payload-rail CLSID fix (`AGM-45B → LAU-34_AGM-45B`) in the SEAD/anti-ship presets.
* **[SCAR]** Strike Coordination and Reconnaissance reworked to a **loiter-and-task** model: the flight holds over a **static kill box** and services a **real, static enemy armor target** (still hidden among look-alike decoys + clutter — the discrimination puzzle survives). Because the target is a real campaign unit, destroying it attrits the enemy through the normal loss/debrief path — no bespoke SCAR scoring. The commander-capture path is preserved and **inverted**: a purchased SOF team (C-130 airdrop) assaults the **held** command vehicle and takes the commander alive if you leave him intact (revealing enemy command posts next turn), with a stranded-SOF CSAR recovery loop and enemy command-post intel fog. The old moving/fleeing-target chase is retired. Default ON for new campaigns. *(The C-130 "King" on-scene-commander designation/talk-on is a follow-on phase.)*
* **[Combat SAR]** A new bespoke pilot-rescue flight type: a CH-47 orbits near the front as the rescuer while a C-130 flies the overhead HC-130 "King" on-scene-command orbit (lighting an air-tracking TACAN every rescue helo can home on, plus an F10 LARS survivor-locator). When a human pilot ejects, the MOOSE CSAR engine spawns them with a beacon and the helo recovers them — and delivering a downed pilot to a friendly field now **spares that aviator** in the campaign (you still lose the jet, but the experienced pilot returns to the squadron instead of being killed). The same Combat SAR helo can also **extract a stranded SCAR SOF team** in-mission (a botched commander-capture leaves a team behind): fly out, pick it up, deliver it home, and the team is recovered + refunded — an alternative to the dedicated CSAR air-assault sortie. The rescue helo is the player-flyable CH-47F with its door M60D gunners for self-protection (AI CH-47D stays as a fallback), and the King is the player-flyable C-130J-30. Player-flown, with an optional AI standing alert (`auto_combat_sar`, default OFF).
* **[Aircraft]** Consolidated the C-130 transport fleet onto the player-flyable C-130J-30 (Airplane Simulation Company module, which the DCS AI can also fly): the stock AI-only C-130 "ugly model" is retired and every faction now fields the C-130J-30 for transport / SOF airdrop / the Combat SAR King. The KC-130 / KC-130J aerial tankers are unchanged. In-progress campaigns with an old C-130 squadron migrate to the C-130J-30 automatically on load. (The dead Anubis Hercules mod is fully out of Retribution.)
* **[Mission Generation]** DEAD and SEAD flights against a ground target now get one waypoint per individual target (with coordinates, matching the kneeboard), and the SEAD/DEAD kneeboard target list gains an "STPT" column. AI plain-SEAD reworked to loiter at a standoff orbit and engage reactively, and AI DEAD flights receive the best available standoff/PGM loadout.
* **[Kneeboard]** New recon kneeboard pages — target reconnaissance, a friendly-packages coordination list, and a package-targets theater map. Basemap tiles are fetched once at mission generation and cached under Saved Games; on offline or locked-down networks the pages fall back automatically to an offline coastline basemap (the cache is safe to delete). Ships the per-terrain airport-imagery dataset (satellite-mosaic alignment, runway thresholds, DCS-accurate field elevations) so airfield diagrams line up and the ATIS block shows a temperature-corrected altimeter setting (QNH) with QFE reduced to the field — matching the in-sim ATIS.
* **[Plugins]** ATIS for player flights via a MOOSE voice-ATIS plugin (per-airfield frequencies and spoken reports). Self-documenting Lua plugin options with a label/doc pass across plugins.
* **[Map]** Carrier/LHA ship groups and blue non-carrier ships appear on the campaign map with their air-defense rings; hovering a SAM/detection ring highlights its emitter (and vice versa); enemy IADS links are coloured by kind and state.
* **[UX]** Bulk-set altitude across a flight's en-route waypoints and step the per-waypoint altitude editor by 1000 ft; configurable altitude scatter band and patrol floor. Improved fast-forward with combat-skip and a "Player at IP" stop condition.
* **[Planner]** Opt-in, per-side auto-planner target unpredictability — weighted-random reordering of opportunistic offensive targets so the enemy stops hitting the same things every turn (reactive threat response stays deterministic).
* **[Target Intel]** The Approximate target-location cue offset is tightened to 1-3 NM, so players still have to visually acquire but aren't sent hunting across the map.
* **[Plugins]** CTLD updated to ciribob 1.6.1.
* **[Cleanup]** Removed the upstream Pretense campaign generator (unused by RetLab fork).
* **[Cleanup]** Retired the `dismounts` plugin (a MIST-only, performance-heavy infantry-dismount script with no MOOSE successor, not registered in the active plugin list). First step of the MIST → MOOSE framework consolidation; old saves drop any orphaned `dismounts` plugin keys on load.
* **[Cleanup]** Retired the `ewrs` plugin (legacy MIST-based EWR threat-callout script), superseded by the MOOSE `Ops.INTEL`-based `bigeye` EWR. Part of the MIST → MOOSE consolidation; old saves drop any orphaned `ewrs` plugin keys on load.
* **[Cleanup]** Removed the unused `arty` (CG ArtySpotter) and `artymbot` (Mbot Call-Artillery) player fire-support scripts. Both had been silently dropped from the active plugin list during the QRA-reserve integration and never re-enabled; their directories are now deleted and old saves drop any orphaned `arty`/`artymbot` plugin keys on load.
* **[Cleanup]** Deleted dead resource files that still shipped in the build: six orphaned Pretense mission files (`*_full.miz` / `normandy_small.miz`, left behind when the Pretense generator and its campaign descriptors were removed) and two legacy root landmap pickles (`channellandmap.p`, `cau_groundobjects.p`, superseded by the per-theater `theaters/<name>/landmap.p`).
* **[Plugins]** New experimental MANTIS IADS engine (MOOSE-based, alternative to Skynet). Inert by default — only active when a campaign's IADS engine is set to MANTIS; core SAM/EWR networking + emissions control (pending in-game validation).

* **[UI]** **Cruise missile strikes are visible outside the F10 menu now.** The mission briefing gets a CRUISE MISSILES section — your side's tasked auto raid (count, shooter, target) and each launcher's remaining magazine, plus the marker call-for-fire how-to; the naval group's info dialog shows its remaining missiles (friendly ships only); and the debriefing window reports what was expended per ship group with the post-mission remainder. Enemy residual stock is never shown anywhere — the other side's LAUNCH WARNING stays their only cue.
* **[Modding]** Support for CJS Super Hornet Mod v2.4.5.260726. Verified against a fresh pydcs export taken with the mod loaded: the declared weapon set (702 stores), every store's name and weight, and each pylon's weapon list are unchanged from v2.4.5.260501.RC1, so no loadout is affected and existing saves need nothing. The update is confined to aircraft properties -- the F/A-18F gains a `WSO Cockpit Type (Visual Only)` option (Advanced or Legacy crew station), the E/A-18G's cosmetic Demo option loses its `Installed` value, the E/F/G gain a read-only cockpit-version label, and all five variants carry the new package version label.
* **[Modding]** **US Super Hornets were calling with Australia's callsigns.** The mod ships four callsign pools -- USA, Australia, Kuwait and USAF Aggressors -- but the extension carried a single pool holding the Australian names, so every US Rhino, Growler and tanker drew from `Brutal`, `Buckshot`, `Cannon` instead of `Hornet`, `Squid`, `Ragin`, and the other three nations had no pool at all. All four are now present and keyed the way pydcs looks them up (by country shortname, not display name -- a block copied straight out of an export resolves for USA alone and silently drops the rest, which a new test now catches). Player-visible: US flights get different callsigns from the next mission, an Australian squadron finally gets the Australian pool, and a Combined Joint Task Forces squadron -- which chains every pool -- now draws from 67 names rather than 16.

## Fixes
* **[Mission Generation]** A player A-10C's CDU keeps each route waypoint's planned altitude and numbers waypoints as the F10 map and kneeboard do. Saved points carry the elevation entered for them, and the route uses 3D VNAV. Ported from juanjux/dcs-escalation.
* **[Campaign]** Loading a save no longer removes the search radars from a SAM site that sits in an AAA slot. A Bavar-373 battery lost both and could not fire.
* **[Mission Generation]** The ABCCC answers "flight is airborne" (or "wheels up"): a check-in from a flight that has not checked in, else "copy airborne". It used to say "say again".
* **[Plugins]** The ABCCC's egress call waits for every jet of every strike flight to be 10 NM out and opening, for the SEAD and escort, and for every weapon the package fired to land. It says "all flights off target, egress", never "RTB". Each AI strike flight gets an "off target" line, and a lost or landed flight no longer holds the call.
* **[Plugins]** Players can tell the ABCCC "off target" (or "off", "egressing"); it answers "copy off, cleared egress". Needs the matching SkyEye build.
* **[Kneeboard]** The ABCCC card shows your package's push time and hold angels, and the AWACS card names the tanker that can refuel your jet. Bearings, ranges and altitudes on the AWACS card are placeholders, not made-up figures. Push times are rounded to the nearest minute (09:31:57 is 0932).
* **[Mission Generation]** The ABCCC is never called "Crown": SkyEye heard it as "Ground". It rotates through Anvil, Ramrod, Blackjack and Sentinel.
* **[Mission Generation]** The ABCCC holds the push while no striker is airborne, naming the flights, and aborts after the second hold instead of pushing a package with no strikers up.
* **[Mission Generation]** The ABCCC reads out the AI flights in the roll call itself, so the read-out is no longer lost as a second call right behind it.
* **[Mission Generation]** AI flights in a player package the ABCCC runs fly on STRIKE again, with the players. Other AI groups stay off every voice bot frequency.
* **[Campaign AI]** The AI connect link lists the enemy armor groups outside a base's capture zone as targets, so a red package aimed at one can be read. Its plan check no longer reports a package that launches with the mission as arriving after the human's flying time.
* **[Campaign AI]** The AI connect link's plan check no longer fails a first-wave BARCAP, AWACS or tanker whose field's runway queue grew after it was timed. Take Off times those packages again.
* **[Campaign AI]** The AI connect link reports each red flight's loadout as the mission builds it, by weapon name, with the campaign's weapon-date rule applied. Its plan check no longer fails a package the early mission start covers, and a TOT after the mission length is a note instead of a failure. The campaign log it serves names the sides Blue and Red.
* **[Campaign AI]** With Outside AI plans red ticked, the game's own planner still plans and buys for red at the start of every turn and on every mid-turn re-plan; the AI edits that plan. Red no longer sits empty until Take Off, and a Time & Weather re-roll no longer leaves red with no packages and its orders refunded.
* **[Campaign AI]** The auto-planner plans convoy interdiction and anti-shipping strikes against enemy convoys and cargo ships. It was reading its own side's transports, so neither side ever planned one. Disable cargo ships now also stops the AI targeting them. (rmac7664)
* **[Mission Generation]** An anti-ship flight sent at a cargo ship gets an attack task for it instead of flying to the ingress point and turning back. (rmac7664)
* **[Mission Generation]** An airlift cargo stop on a carrier or LHA lands on the ship instead of using an airfield ID. (rmac7664)
* **[UI]** Buying or selling a ground object the enemy was targeting re-plans only the enemy, not your own ATO. (rmac7664)
* **[Plugins]** An AI aircraft landing on an LHA no longer raises a script error in the carrier (Airboss) script. The bundled MOOSE read an arresting wire on a ship that has none.
* **[Plugins]** An alert (QRA) squadron no longer launches more jets than its reserve. A jet shot down in the air was sometimes counted as landed and launched again; in one test a reserve of 4 flew 8.
* **[Plugins]** When a base has two alert squadrons, the second one launches once the first has no jets left. It used to sit out the mission.
* **[Mission Generation]** Alert (QRA) fighters and the host's scramble jets carry their squadron's CAP loadout. They used to launch with the aircraft type's default payload: practice bombs on an F-15E, nothing on a Mirage F1.
* **[UI]** The "Ground object placement problem" box on load no longer lists COIN cells that infiltrate beside a base. It checks campaign markers only.
* **[Campaign]** Anatolian Reach sets the airbase threat range to 200 NM: BARCAPs over every blue field no longer use up the escorts, so the Israeli strike squadrons get missions, and red still flies BARCAPs.
* **[Campaigns]** Anatolian Reach: every red field and FOB is now joined by road (it had one road, Incirlik to Kahramanmaras), and the enemy faction drops two F-16D types that could never appear.
* **[Campaign]** Syria - Anatolian Reach: the Hatzerim and Ramat David squadrons fly as Israeli squadrons, and all three Turkish F-16 squadrons wear Turkish paint.
* **[Mission Generation]** An AI anti-ship flight turns for home once it has no weapon left. Bombers that had fired every missile from stand-off range flew on to the target point over the ships.
* **[UI]** Debrief, sim clock and saved-point updates reach the UI on its own thread. Sending them from other threads is the likely cause of the app closing with no error 20-40 s after a mission ended.
* **[UI]** A native crash writes every thread's Python stack to `logs/faulthandler.log`.
* **[Mission Generation]** When the mission starts early for a flight, ASAP tankers, AWACS and the first CAP wave launch with it instead of waiting for the turn clock.
* **[Mission Generation]** Voice ATC addresses a formation by its flight ("Viper 1 flight"), not its lead seat.
* **[Plugins]** Voice ATC: a Departure readback gets silence, "clear the active" gets "taxi to parking", and "taxiing to parking" gets "roger".
* **[Mission Generation]** Voice ATC sends SkyEye the player flight callsigns, so its speech recognizer expects them.
* **[Mission Generation]** Voice ATC: Departure gets its own frequency, apart from Approach. Presets run Ground, Tower, Departure, Approach.
* **[Plugins]** Voice ATC: Departure hears a "10 miles" report, a taxi readback gets silence instead of the clearance again, and Ground says the runway once and names itself ("Kobuleti Ground, taxi to runway 25, ...").
* **[Plugins]** Voice ATC: the SOP departure turn comes from Departure, not Tower ("radar contact, turn right heading 280, climb and maintain 2,600, depart via Lake, report Lake"); Tower only clears the takeoff.
* **[Campaign]** Outside AI plans red: the AI can buy ground units without the enemy buy/sell cheat, a plan that fails hands back its aircraft and pilots, a task the target does not take is refused, a deleted package leaves the map at once, and a buy that stops part way says how many went through.
* **[Campaign]** Outside AI plans red: writes are refused once Take Off is pressed, and "Red planned by the game" is posted only when the game planned something.
* **[Campaign]** Last turn's losses by cause are filed under the right side on a turn a base is captured.
* **[Campaign]** Every route on the map server needs a key. The map's own routes, which serve blue's plan, were open to anything on the PC, the outside AI included; they now take a key only the map page holds, and the API index at `/docs` is off.
* **[Mission Generation]** Hornet DTC: a CAS or Sweep flight gets no attack corridor on the SA page. The corridor ran from the IP on to the landing, divert and bullseye points, because those flights have no split point.
* **[Mission Generation]** Viper DTC: a CAS flight near two borders with a tanker up keeps the front line on the HSD. The tanker box took the last line set; it is now left off in that case.
* **[UI]** The LORAD, MERAD, SHORAD and AAA map layer rows no longer sort air-defense sites you have not engaged: such a site carries no class and shows whenever the Air defenses layer is on.
* **[UI]** An enemy motorpool you have not engaged lists no inventory in its tooltip. It printed None four times, which read as an empty depot.
* **[UI]** An engaged enemy motorpool's tooltip no longer shows red's pending purchases or outbound transfers.
* **[UI]** Dragging a saved-point pin clears the point's elevation when the ground lookup fails. It kept the old spot's elevation at the new spot. The pin's popup says that moving it re-reads the ground elevation.
* **[Flight Planning]** Take Off no longer discards dragged or inserted waypoints on a package aimed at a motorpool depot. Only the list of parked vehicles on the plan is updated, and only when it changed.
* **[Campaign]** A motorpool depot belongs to the nearest land base from the start of a new game. It used to change owner on the first reload or capture; Abchazian Blitz's two depots near Sukhumi were affected.
* **[Saves]** An old save holding a transfer order filed under the wrong side loads; the order is given to the side that holds it. It used to be reported as an incompatible save.
* **[Mission Generation]** A CAP station's relief waves move with the first wave when the mission starts early. Only the first wave moved, which left the station empty for as long as the start was early.
* **[Mission Generation]** The mission start is checked again after tankers, AWACS and the first CAP are retimed, so no flight is given a startup before the mission begins.
* **[Campaign]** The planner lists an enemy convoy or cargo ship once. One bound for a base on two front lines was listed twice and could draw two packages.
* **[Campaign]** A side with no land base gets a tanker and an AEW&C station over its nearest ship when no carrier bases one.
* **[Mission Generation]** The carrier recovery tanker's 150-minute limit also applies to how long it stays, not only to where its station sits.
* **[UI]** A weapon's settings on a pylon (fuze, laser code) are no longer wiped when Edit Flight is opened after loading a save, and the store is no longer listed twice.
* **[UI]** Airfield Command rows keep "(N idle)" and "transfer ordered to" after a buy, a sell or a turn update.
* **[New Game Wizard]** A start date picked on the calendar with the keyboard is used; it used to leave Use preset ticked and start on the preset.
* **[Mission Generation]** Voice AWACS: your side's AI AWACS flight takes SkyEye's callsign for the turn (Chalice, Chainsaw or Image), so the F10 map, kneeboard and voice all say the same name.
* **[Campaign AI]** BARCAP is planned over carriers first, then over the land bases nearest an enemy base, instead of in campaign-file order. A side short of fighters no longer covers its rear fields and leaves the front fields bare.
* **[Mods]** RetLab Iran Air Defense Pack: a Bavar-373 site spawns on red alert, so its launchers raise. Left to the air-defense script they stayed in travel all mission.
* **[Mission Generation]** With Restrict weapons by campaign date on, an aircraft with no weapon in service at the campaign date keeps its loadout instead of flying empty. The Tu-95MS (Red Tide, Northern Flank 1985), the Tu-142 (Northern Flank 1985) and the H-6J (Desert Storm) flew with empty pylons.
* **[Mission Generation]** Fixed a hang in mission generation with Restrict weapons by campaign date on: the R530F EM and R530F IR missiles named each other as fallback, so a Mirage 2000C carrying the S-530D before 1988 never finished its loadout.
* **[Units/Factions]** The B-52H's default anti-ship loadout carries 16 Harpoons: 8 x AGM-84D on the wing racks and 8 x AGM-84A in the bay. It carried the wing racks only.
* **[Units/Factions]** The Tu-160 and the H-6J are no longer tasked BAI or DEAD. Their only loadout for those tasks was cruise missiles. Both keep Strike; the H-6J also keeps Anti-ship, CAS, OCA/Aircraft and OCA/Runway.
* **[UI]** The campaign map draws each country's border only to the edge of the playable map, where the territory and sector fill also stop. Turkey on Syria used to run about 85 NM past it.
* **[Mission Generation]** The briefing text no longer prints "AEW&C" as "AEW&amp;C".
* **[Campaigns]** Mod ticks corrected in eight campaigns. Anatolian Reach ticks the EA-6B, and its Konya BARCAP flies the F-16CM Block 50 instead of an F-16D that could never be enabled. Scenic Route Merged ticks the CurrentHill Iran pack and The Anvil of War the Swedish pack, as their descriptions ask. Into the Hornet's Nest, Clash of the Titans and Velvet Thunder drop ticks their factions never use, and Crossing the Rubicon and Exercise Able Archer drop a stale F-111C note.
* **[Campaigns]** Ground units no longer sit on or beside the runways at 19 fields in 7 campaigns, where they could hold every AI jet at the stands: Retake the Falklands, Caen to Evreux, Final Countdown II, Golan Heights, Canary Islands, Dynamo and Second Island Chain 2027.
* **[Campaigns]** The three Caucasus Multi-Part campaigns, Mozdok to Maykop and Task Force Thunder show in the New Game list again; they were hidden as out of date.
* **[Campaigns]** The WRL campaign names no longer carry their release history, Multi-Part Georgia is spelled right and has its own description, and Operation Frostbite drops "(Test Build)".
* **[Flight Planning]** A CAP, AWACS or tanker that takes off from the ground is no longer planned on station seconds after takeoff when its station is over its own field. The leg out of the field takes at least 2 minutes of join-up plus the climb at 3,000 ft/min.
* **[Campaign]** A downed pilot no longer captures an enemy base. Only ground forces count toward a capture, and a downed defender no longer holds one.
* **[Mission Generation]** Player carrier flights spawn when the mission starts again. The "Carrier six-pack usage" setting is removed: its default late-activated player groups, which showed their multiplayer slots as a delayed start nobody could fly.
* **[Campaign AI]** A carrier gets its own AWACS or tanker station only when a squadron aboard can fly it. A carrier with none no longer has a second A-50 or IL-78 flown from the nearest land base onto nearly the same track as the land station.
* **[Briefing]** The CAS ingress waypoint names its front line instead of printing an internal object name.
* **[Campaign AI]** With SEAD-before-strike coordination on, a front-line CAS flight is no longer held behind a DEAD package that arrives after the mission length. It keeps its own time. Strike and BAI still wait for their SEAD.
* **[Mission Generation]** Civilian airliners no longer fly to helipads. They land only at fields with a runway.
* **[UI]** The loadout editor lists Clean, now named Clean (pylon removed), only on stations where DCS can take the pylon off. Elsewhere it did the same as None, so stations like the F-4E Sparrow wells showed two empty choices.
* **[Plugins]** A cluster bomb now counts one hit for its canister when its bomblets strike, so a Rockeye flight's report card no longer reads 0 hits after destroying its target.
* **[Kneeboard]** The Comm Card page (left out of the presets change): every preset by name, your flight on channel 1 of both radios where it can tune, TACANs next to tankers and fields. STRIKE, VACUUM and ATC no longer show as fake flights in the package table, and an old "Sentinel" Voice AWACS callsign becomes the Chalice, Chainsaw, Image rotation.
* **[Kneeboard]** Comm card: the enemy's AWACS frequencies no longer take a preset (they showed as unnamed rows).
* **[Campaigns]** Operation Corporate 1982 ticks the A-4E Skyhawk mod at New Game, so Argentina keeps its Skyhawk squadrons.
* **[Plugins]** An automatic cruise missile raid avoids SAM sites whose point defense is AAA guns, not only those defended by a short-range SAM.
* **[UI]** An empty Voice Callsign Label, Voice Callsign Number or STN box in a flight's aircraft settings reads "Auto". The mission generator already fills a blank box; the box looked unset.
* **[Mission Generation]** An STN typed for an aircraft is no longer handed to a second aircraft, and that aircraft still gets its voice callsign. Typing an STN used to skip the voice callsign.
* **[UI]** Save as default no longer stores the STN or voice callsign, so new flights of that type do not all start with the same STN.
* **[UI]** The Debriefing window is two columns: the mission summary and both sides' lost units on the left, flight report cards on the right. The report cards and lost-units lists were squeezed to two rows each, and the lost-units lists sat in a narrow strip of their box. The banner picture is removed.
* **[UI]** A flight report card is titled with its task and package target, then its squadron and aircraft. It showed the mission's internal group name.
* **[Kneeboard]** The Departure page reads DCS weather presets: a rain overcast shows as `OVC 3500 FT RA`, visibility `1.9-3.1 SM`, not `CLR` and `7+ SM`. Fog visibility shows in statute miles.
* **[Campaigns]** Desert Aladeen: The H-3 Front can be won: blue wins by taking FOB Wadi Hauran and every Iraqi airfield, since Kharg can never be captured, and loses if H-3 Main falls. Kirkuk's MiG-29S squadron flies Escort, a task it can fly. The off-map rear moved into Iraq, out of Jordan's border defense. Kharg's SA-10 no longer puts a launcher in an exclusion zone. USA 2012 drops units outside 2012 (F-14B, F-117A, A-6E tanker, E-2D, M1A2C SEP v3).
* **[Mission Generation]** No aircraft is parked on Diyarbakir stands 116 and 117 (Syria). AI Su-27 pilots ejected on both before moving.
* **[Mission Generation]** SkyEye voices: the Hindi, Korean, Mandarin and Vietnamese accents are dropped; those countries' AWACS and ABCCC sound British.
* **[Flight Planning]** An escort on a stand-off package holds where its shooters launch, not 7 to 9 NM from the target. A Patriot DEAD's escorts held 7 NM from the Patriot while its Kh-59M shooters launched 62 NM out.
* **[UI]** On the map, an escort or SEAD escort flight's shaded reach follows the package route around SAM rings, and an attack flight's run line follows the route's detours on the way out. Both used to be drawn straight.
* **[Mods]** F-22A 2.1.0: the shipped loadouts no longer use the AMRAAM-plus-IRST stores the mod removed, which left two bays empty; the IRST pod is on station 6. GBU-32, the anti-radiation Mako and the mod's smoke are in the pylon editor. From juanjux/dcs-escalation.
* **[Payload]** The F-4E payload editor no longer lets an inboard rack sit beside loaded Sidewinder rails. Picking one empties the other, as in the DCS Mission Editor. DCS had kept the Sidewinders and dropped the rack at spawn, so a flight could launch with 4 of its 10 Mk-83s.
* **[Loadouts]** F-4E BARCAP carries Heatblur's stock medium-range fit: 4x AIM-7M, 4x AIM-9M and two wing tanks. Its centerline tank blocked the two forward Sparrows, and it still carried the AIM-9P.
* **[Loadouts]** F-4E SEAD, DEAD and SEAD Sweep fits drop the centerline tank, so all their Sparrows can fire.
* **[Loadouts]** F-4E BAI and OCA/Aircraft carry Heatblur's stock Rockeye fit. Their CBU-87 dates from 1986, so campaigns before then got plain Mk-82s. OCA/Aircraft also gains wing tanks.
* **[Loadouts]** F-4E SEAD Escort carries four AIM-9M, as SEAD does.
* **[Payloads]** The Heatblur F-4E's SEAD, SEAD Sweep, SEAD Escort and DEAD presets carry two Mavericks and outboard fuel tanks instead of Shrikes, which the AI was not seen to fire. A Maverick stepped down for an older campaign date keeps the F-4E's Special Weapons Adapter mount.
* **[Debriefing]** A flight report card times an attack flight at its ingress point and an escort at the join point. It measured both within 5 NM of the target, so every flight that fired from range was marked "Never reached the target area", and so were its escorts.
* **[Debriefing]** A flight whose time on target was after the mission ended is no longer faulted for missing it.
* **[Debriefing]** A ship sunk counts for an Anti-ship flight and a ground kill for a CAS flight. Anti-ship and SEAD flights are not faulted for firing with no hits, and a SEAD flight is not faulted when the site survives.
* **[Mission Generation]** A flight's jets park on neighbouring stands, the lead on the stand nearest the departure runway end. Before, a flight took the next free stands by name wherever they sat, and a split four-ship could meet nose to nose on the taxiway and freeze.
* **[Mission Generation]** Front line units spread over every border battle the bigger side can fill, instead of one cluster when one side has a single tank group.
* **[Mission Generation]** Front line battles cover twice the Maximum frontline width of border, so long borders get more of the fighting.
* **[Campaign]** Fulda Gap 1985: Belgium, the Netherlands, Denmark, France and Luxembourg are friendly to NATO, and Czechoslovakia, Poland and Hungary to the Pact. Before, every neighbour with no airfield on the map was a hostile neutral with SA-2s. Austria, Switzerland and Sweden stay neutral.
* **[Parking]** Bitburg stand 142 is never assigned. An AI F-15C pilot ejected on it as the jet began to taxi.
* **[Campaign]** Fulda Gap 1985: NATO's neighbours stay friendly and the Pact's stay with the Pact after a save loads. The side list was dropped on the first load, so Belgium, the Netherlands, Denmark, France and Luxembourg stood up hostile SAMs again. A game already under way gets the sides back when it loads.
* **[Campaigns]** Fulda Gap 1985: the 23rd TFS has 24 F-4Es and the 480th TFS 16.
* **[Campaigns]** Fulda Gap 1985 has 13 bases instead of 26 and about half the squadrons, and its two SA-5 sites are SA-2s.
* **[Campaigns]** Fulda Gap 1985: Haina and Meiningen are no longer red bases, so both fronts run from Fulda and Schweinfurt to Erfurt, 57 and 64 NM apart.
* **[Campaigns]** Fulda Gap 1985: the 23rd TFS Phantoms wear the 52nd Fighter Wing Spangdahlem liveries, a different tail on each jet, and the 480th TFS wears its Euro One Warhawks livery; the 23rd pointed at a livery that was no longer installed.
* **[Campaigns]** Fulda Gap 1985 has two fronts: the Fritzlar to Obermehler road up the Werra is gone.
* **[Mission Generation]** No aircraft is parked on Hatzerim stands 131-134 (Syria). AI pilots there ejected on the ramp as soon as the jet started to taxi.
* **[Mission Generation]** No aircraft is parked on Hatzerim stand 116 (Syria). An AI F-15C there ejected on the ramp as its lead started to taxi.
* **[Mission Generation]** No aircraft is parked on Hatzerim stand 158 (Syria). A survey of every Eagle-sized stand found it is the last one where an AI F-15C ejects on the ramp.
* **[IADS]** A SAM site with a live generator (Patriot EPP-III, SAMP/T MGE, S-300 5I57A) keeps running when the nearby power station is destroyed. Killing its generator puts it back on the station. From juanjux/dcs-escalation.
* **[Squadrons]** The IAF 113th Squadron Apache wears its Israeli paint, and the IAF 160th Squadron Cobra no longer names an Apache livery.
* **[Mods]** RetLab Iran Air Defense Pack: an Iranian missile site fires only at a field 40-216 NM away, the band the pack's Sejjil-2, Emad, Kheibar and Fattah-2 reach now that they fly ED's Iskander.
* **[Mission Planning]** A package's join and split points are the safe spot nearest its attack start, so a long-range package no longer flies a dogleg to the edge of a distant threat ring to join up.
* **[Mission Generation]** Every orbit in a package ended at the same time, whichever flight was generated first, so an AWACS or tanker packaged with a BARCAP left station early. Each flight now ends its orbit at its own time. (upstream #964, juanjux)
* **[IADS]** An air-defence site the campaign's IADS config does not name lost its power and comms links when one of its units died or was repaired, and the load-time repair never put them back. Existing saves are repaired on load. (juanjux)
* **[IADS]** Ships are no longer wired to power stations and comms towers ashore; bombing a coastal plant no longer shuts down a carrier group's air defence. Existing saves are unwired on load. (juanjux)
* **[Campaign]** A carrier or LHA whose flight deck has sunk no longer accepts squadron relocations, transfers or new squadrons. (juanjux)
* **[Mission Generation]** **The kneeboard drops a few dead lines.** Mission Info no longer prints an empty Divert row, the Friendly Packages page no longer repeats its own title as a heading, and the QFE storm-cell note no longer shows `â€”` for a dash.
* **[Mission Generation]** **The LOADOUT line counts what the jet carries.** An Apache with two four-round Hellfire launchers read `2× AGM-114L * 1`; it now reads `8× AGM-114L`, rocket pods read as rockets (`38× Hydra 70 M151 HE`), a rack counts its bombs (`6× Mk 82`), drop tanks read `fuel tank` instead of `bag`, and the Apache radar and Strike Eagle nav pod are left off. The SAR line fits on one line.
* **[Kneeboard]** The airfield tables show every ILS DCS has, with its ident ("108.10 ISPA"). Germany Cold War listed 22 of its 57 ILS runway ends, and the Marianas none.
* **[Kneeboard]** In surface wind under 12 kt the RWY column shows both runway ends ("28L / 10R"). In light wind DCS's AI often takes off on a fixed end at each field, with or without a tailwind.
* **[Kneeboard]** The Package Targets Map no longer draws sea past the edge of a map's land data (Iraq showed an ocean over Jordan, Syria and Turkey), draws national borders, and finds the land data for Sinai and Marianas WWII again.
* **[Kneeboard]** Kneeboard review: the package table lists only flights (yours first); silent AI AWACS leave the AEW&C table under SkyEye; a tanker your jet cannot use is marked boom or probe only; the ABCCC and AWACS cards show each frequency's preset channel and call you by your seat ("Ford 5-1"); unused presets repeat channel 1 instead of the module's fillers; AI groups left on DCS's default 251.000 move off SkyEye's frequency.
* **[Mission Generation]** **The kneeboard SAR drill no longer tells a downed pilot to squawk 7700.** A pilot on the ground has no transponder; the line now reads: call on GUARD, stay hidden, rescue homes your beacon.
* **[Kneeboard]** The flight plan's Brg column, the bullseye bearings on the task and threat pages, and the recon pages' attack axis are true courses. They were map-grid courses, about 10° off true on the Germany map.
* **[UI]** Loading a save no longer crashes the app with no error: two map requests checking the land zones at the same time crashed the shape library.
* **[Mission Planning]** An LHA within 80 NM of a friendly carrier no longer gets its own BARCAP, so the two ships stop drawing two stacks of CAP over the same spot.
* **[Mission Generation]** A carrier's Link 4 is now 320.1 to 320.9 MHz instead of 336.1 to 336.9. The F-14's data link panel dials 300.0 to 324.9 MHz only, so a Tomcat could not tune the old numbers. A Link 4 picked at random, and the Set LINK4 dialog, stay inside the same range. A save carrying one of the old numbers gets the new one. (range fix from red-one1)
* **[UI]** A livery changed in a flight's Payload tab shows again when the flight is reopened, instead of the squadron's livery.
* **[UI]** The Air Wing screen no longer swaps a squadron's paint for one of the faction's: it lists liveries for the squadron's own nation, so Anatolian Reach's Israeli squadrons keep their IAF paint.
* **[Campaign]** Passing a turn no longer fails with a KeyError when a front line is more than 100 NM long and one side has twice the other's ground units there. Kola - Northern Flank 1985 and Operation Desert Aladeen crashed on turn 1 when blue bought no ground units.
* **[Campaign]** Long Road to H3 keeps its Incirlik AWACS and tankers on the map: a red SA-5 covers Incirlik, and the stock buffers stood them 105-150 NM north.
* **[UI]** The map no longer comes back blank after a mission: the sector names layer read the map's bounds before the map had a center.
* **[UI]** The campaign map draws on the video card again, so it is smooth. While the mission window is open the map is closed to leave video memory to DCS, and rebuilt when the window closes.
* **[Data]** The Mi-24P presets carry the 9M120 Ataka on the outboard wing pylons under the store DCS lists for those pylons. Same missiles; Take Off no longer logs "Pylon 2 cannot equip" for a Hind.
* **[Data]** The MiG-29A (full module) loadout presets use the module's own store ids. DCS already swapped the old ones at mission load, so the jet carries the same weapons; Take Off no longer logs "Pylon N cannot equip" for it.
* **[Data]** The Mirage F1 DEAD and OCA/Aircraft presets carry the BLG-66 Belouga under the store id DCS has (`{BLG66_AC}`). The old id matched no store, so the preset was dropped and the jet flew a fallback fit. Eight Mirage F1 variants.
* **[Mission Generation]** AI strikes on a motorpool depot drop on each parked vehicle, a BAI flight gets one waypoint on the depot, and the parked vehicles hold their grid under fire.
* **[Campaign]** A motorpool depot changes hands when its base is captured, and belongs to the nearest land base or FARP rather than a distant base whose zone holds it.
* **[Loadouts]** Shipped loadouts carry the newest variant of their missiles where the pylon takes it: AIM-9M or AIM-9X for AIM-9L, AIM-7M for AIM-7E-2 and AIM-7F, Maverick K for G, R-27ER for R-27R, Shrike B for A. With Restrict weapons by campaign date on, an early campaign steps them back down. 169 pylons on 17 aircraft, most of them on the F-4E.
* **[Flight Planning]** Aircraft that cannot refuel in the air in DCS (Su-25, Su-17M4, MiG-23MLD, MiG-25PD, Su-27, MiG-29 and others) no longer get a refuel waypoint or count toward tanker demand. `air_refuel_type: none` marks one in the aircraft data.
* **[Loadouts]** Planned flights always use RetLab's shipped loadouts. A loadout saved in the DCS Mission Editor under a Retribution name no longer replaces the shipped one; it did so for both sides in every campaign and kept old weapons in modern campaigns. The Save Payload, Create Backup, Set as default and Clear default buttons are gone. Editing one flight's pylons is unchanged, and your saved files are not deleted.
* **[Loadouts]** The F/A-18C, A-7E and AV-8B payload files no longer list an "Aerial Minefield" preset left over from the removed minefields.
* **[Campaign AI]** With weapon dates restricted, the planner no longer sends an aircraft on SEAD, SEAD Escort or SEAD Sweep when the campaign date removes every anti-radiation missile from its fit (a JF-17 before 2013 flew SEAD escort with a jammer pod and two PL-5).
* **[Campaigns]** Kola - Northern Flank 1985 sets the airbase threat range to 300 NM, so both sides fly BARCAP over their forward fields. At the stock 100 NM neither side patrolled a land base, because the nearest opposed fields are 116 NM apart. New games only.
* **[Campaigns]** Kola - Northern Flank 1985: each red fighter squadron holds four aircraft on QRA alert instead of two, so red has 20 alert fighters. Blue stays at two per squadron. New games only.
* **[Mods]** RetLab Iran Air Defense Pack: one Bavar-373, the TEL firing the Sayyad-4B. A Sayyad-4 site locked a target at 22 NM and never fired. The Sayyad-4, the Sayyad-4B TEL and the Bavar-373-II are gone; an old save's sites load with the TEL.
* **[Campaign]** A campaign squadron pinned to another nation than its faction's (Anatolian Reach's Israeli squadrons) gets that nation's squadron name and paint. It was generated as "Squadron 00N" in the default paint.
* **[Plugins]** Package control no longer counts a late-activated flight that has not activated yet as airborne.
* **[Mission Planning]** A SEAD package's escorts hold where the SEAD jets start their search, not out on the ingress.
* **[Mission Planning]** A cloned package keeps each flight's "Refuel before the push" choice.
* **[UI]** Switching the flight member on the payload tab no longer clears that member's weapon settings.
* **[Campaign]** Old saves stop auto-planning a task that an aircraft can no longer fly, such as BAI and DEAD on the Tu-160 and H-6J.
* **[Mission Generation]** AI fill waits for a late-spawning player group before deciding it is empty, and the package's escorts fly with the AI copy.
* **[Mission Generation]** "Fast forward until: Player at IP" now fast forwards a player flight set to In Flight start. The fast forward was skipped and the flight spawned at its takeoff point.
* **[Mission Generation]** AI wingmen in a player's flight no longer stay in trail for the whole mission. Only AI-only flights take off in a loose trail.
* **[Plugins]** Skynet's F10 debug menus are off by default. They gave every player a menu that printed the red air defense's status and contacts.
* **[Plugins]** LotATC exports only the red air defenses blue has found.
* **[Plugins]** The Airboss option that sets the carrier controlled area radius is labeled as such. It was labeled as the rescue helo's distance.
* **[Plugins]** MarkerOps' zone commands use the radius typed in the marker. They always used 5 miles.
* **[Mission Generation]** A pylon with no weapon setting picked no longer carries the weapon's settings menu in the mission file. DCS applies the weapon's defaults, as it does for a mission built in the editor.
* **[Plugins]** QRA sends at most 4 alert jets against one raid. It sent one per raiding jet, escorts included, and emptied every alert squadron within 200 NM.
* **[Plugins]** QRA jets scrambled from one field at the same moment air-start about 500 ft apart instead of on top of each other.
* **[Mission Generation]** Alert (QRA) jets wear their squadron's paint. They launched in the type's stock paint.
* **[Map]** Rail lines draw as a thin dashed line in front of the roads, with "Rail line" in the tooltip; before, a rail beside a road was hidden under it.
* **[UI]** A red flight's Recreate buttons offer red's missions for its target. Against a blue airfield it now gets OCA instead of BARCAP, AEWC, Escort and Refueling.
* **[Mission Planning]** With **Refuel before station** ticked, a TARCAP drops its refuel coming off station when the first top-off gets it home, as strike flights already did. A flight that keeps its second refuel says why on the Waypoints tab: how many lb under its reserve it would land without it.
* **[Campaigns]** A campaign that places an SA-15 site for a faction without a Dog Ear radar gets the SA-15 again, not a random SHORAD. Fixes 20 sites in Assault on Damascus, Battle for Georgia and Noisy Cricket (Redux).
* **[Air defense]** SA-2 and SA-3 sites hold fire until a target is within 70% of their missile range. One SA-2 spent all its missiles on flights at the edge of its ring before the strike it was meant to stop arrived.
* **[SEAD Escort]** SEAD Escorts fire their anti-radiation missiles. From the join they were on Open Fire, which never cleared a HARM shot, with or without an engage-SAMs task: a Tornado sat 8 NM from a firing SA-2 and shot nothing. They now go Weapon Free at the join.
* **[UI]** The planner map draws an AI SEAD or SEAD Sweep flight along the run it flies, not circling at its search point. Neither flight orbits there.
* **[Campaign Management]** Sector war: a side with no armor at a front takes no sectors there, so a base no longer falls when neither side has troops on its front.
* **[Campaign Management]** Sector war: after reloading a save and re-flying a turn, the map and the front battles use the new border, not the first attempt's.
* **[Campaign Management]** HQ requests: the saved reason line no longer shows an unscouted target's value when the host had the fog overview ticked.
* **[Loadouts]** The Shrike seeker head is matched to the target's radars whether or not weapons are restricted by date, keeps a head set by hand, and shows in the Weapon Settings window.
* **[Campaign Management]** Sinai campaigns load their country borders again: the territory fill covers all of Egypt, and neutral countries on the Sinai map defend their airspace.
* **[Mission Generation]** Presets laid out like a squadron comm card: COMM1 the support nets (SkyEye AWACS, Vacuum, STRIKE, JTAC, tankers), COMM2 your flight then Ground and Tower. STRIKE is the player package's own preset, the silent AI AWACS get none, and a new Comm Card kneeboard page lists every preset by name.
* **[UI]** Voice bots: the SkyEye window Take off opens shows SkyEye's text again (it was blank and looked broken) and still saves it to `skyeye-takeoff.log`.
* **[IADS]** Skynet now knows the KS-19 gun site's Fire Can radar. The Fire Can already joined the IADS as an early-warning radar but reported nothing; now its contacts reach the network. The guns still fire on their own.
* **[Plugins]** Skynet now knows the P-37, Nebo-SVU, Nebo-U and FPS-117 early-warning radars. Before, they reported no contacts to their network.
* **[Plugins]** Skynet recognizes the CurrentHill Patriot, Pantsir-S2 and Tor M2K, the Swedish LvS-103 and RBS 70/90/98, and the IRIS-T SLM. Before, those sites radiated from mission start outside the network.
* **[Plugins]** Skynet HARM defense: every radar that sees a HARM rolls its detection chance, one new contact no longer ends the check, and a site hiding from a HARM turns its AI off (a DCS multiplayer fix from Skynet 3.3.0).
* **[Plugins]** Skynet C-RAM point defenses now react to bombs, and a destroyed contact no longer stops the network's contact cycle.
* **[Plugins]** Skynet: an early-warning radar covers a SAM only if it can see over the SAM past the terrain. Before, a radar behind a mountain range kept a SAM dark all mission, waiting for a track the radar never got. A SAM no radar can see over now fights on its own radar.
* **[UI]** Voice bots: Take off restarts an SRS server whose window is open but stopped, instead of waiting a minute and giving up.
* **[Campaign]** When a base falls and its aircraft have no friendly field in range, they leave your roster. They were sold to the enemy but stayed listed at the lost base.
* **[Mission Generation]** With "Support aircraft (AWACS/tankers) start in the air" on, AI AWACS and theater tankers spawn on their track and are on station at mission start, instead of spawning over their home field and flying out.
* **[Flight Planning]** An AWACS or theater tanker track that would sit inside a neutral country slides along its own length until it is clear of the border.
* **[Mission Generation]** AI flights fly a loose trail from takeoff, so the lead climbs out sooner instead of holding slow and low until the flight joins up.
* **[Mission Generation]** The territory fill covers each country that holds a base out to its border. On Iraq it stopped 60 NM past the outermost bases and drew as a rectangle.
* **[Mission Planning]** Every theater tanker on a side flies its own altitude, 2,000 ft from every other, so tankers from different packages no longer share a track altitude.
* **[Flight Planner]** A theater tanker flies a 40 NM racetrack again. The 30 x 15 NM tanker box is removed: with a jet on the boom the tanker banks 15 degrees, could not make the box's corners, and never flew level. On the map, dragging the track's first point moves the whole track and dragging its second point swings the track around the first. A save made with a box loads as a racetrack.
* **[Kneeboard]** The Threat Intel Brief names each SAM by NATO name and shows DCS's own ceiling, its RWR symbol and a "how to beat it" line for that system. An SA-10 no longer takes the heat-seeker card of the SA-13 guarding it, and the HARM number is gone.
* **[UI]** ACCEPT in the Time & Weather window no longer re-rolls the temperature, altimeter, turbulence and fog.
* **[Mission Generation]** Fog reaches the mission when DCS automatic fog is off. It was written switched off, so DCS dropped it.
* **[Loadouts]** Tornado GR4 Strike, CAS, BAI, OCA and DEAD fits keep their bombs before 1999. They relied on the Litening pod, dated 1999, and lost their laser bombs with it, so 1985 and 1991 campaigns flew GR4s with only two Sidewinders. The Tornado now uses its own laser designator, as DCS models it.
* **[Loadouts]** Tornado GR4 and IDS presets are the stock DCS fits: 2 GBU-16 for Strike and DEAD, 4 BL755 (GR4) or 4 Mk-82 (IDS) for CAS, BAI and OCA/Aircraft, 4 ALARM (GR4) or 4 HARM (IDS) for SEAD. The IDS Strike fit no longer puts Mk-82s on stations DCS does not allow.
* **[Campaign]** Cancelling a transfer whose origin was captured in the meantime no longer hands the units to the enemy: they halt where they are, or escape, or are lost.
* **[Transfers]** Changing a transport flight's squadron no longer fails with "TransferOrder.next_stop called with no transport assigned". The new flight takes the cargo it can lift; the rest waits for the next transport. A squadron whose aircraft cannot lift the cargo is refused. (rmac7664)
* **[Transfers]** A transfer split part-way along its route keeps the split part where the cargo is, instead of sending it back to its origin. (rmac7664)
* **[Loadouts]** 144 ground-attack fits the planner could never pick are gone from 68 airframes' Loadout lists. Among them are the MiG-25PD's STRIKE, CAS, ANTISHIP and SEAD fits, which held only air-to-air missiles.
* **[Mission Generation]** Vacuum calls the Dog Ear radar "search radar", not "MCC-SR Sborka", and names the NASAMS, Hawk CWAR, Patriot CR and Silkworm radars by their system.
* **[Mission Generation]** Vacuum's bearings in answers are true by lat/lon, then magnetic; on GermanyCW they read about 9 degrees high. A radar that goes tight and then dark before its call still gets its tight call.
* **[Campaign]** A campaign's win and loss conditions now follow Invert Sides. An inverted game no longer ends on its first turn, and the Victory panel reads from your side.
* **[Plugins]** Vietnam Ops naval gunfire fires on your F10 marker, not on a FAC(A) or Super Gaggle mark.
* **[Plugins]** The Super Gaggle's fast-mover suppressors spawn with their squadron's CAS load instead of empty pylons.
* **[Plugins]** COIN insurgent indirect fire shells FOBs and FARPs only, never a fixed-wing airbase.
* **[Mission Generation]** The F-16C HSD borders are capped at 12 points, so the front line keeps 4 and one tanker box keeps 5.
* **[Mission Generation]** An F-16C HSD border that leaves the 40 NM strip around the route and comes back is drawn as one line, not two pieces, so it no longer shows a straight stick with numbered tags (GR2, TU2). Two borders split the 12 points evenly.
* **[Mission Generation]** Voice ATC: "airborne, switching departure" is an airborne call, not a takeoff request, and "engine failure", "flameout" or "fire" without "mayday" is an emergency, not a start request. A Relaxed readback that includes the wind, altimeter or Tower frequency is no longer answered "negative".
* **[Mission Generation]** Voice ATC on Relaxed matches a misheard callsign as Casual does: the right numbers, the only flight at the field with that name ("Enfield 2" for Enfield 4-1), or the only player flight there. "Clear for takeoff 23" (clear, not cleared) is a readback, and "request runway in use" gets the runway and wind instead of "say again".
* **[Mission Generation]** Voice ATC reads the wind and the AI takeoff heading against true north from lat/lon, not the map grid. The spoken wind can change by up to about 9 degrees at fields far from the map's central meridian, such as on Germany Cold War.
* **[Plugins]** Voice ATC: a respawn in the same slot starts a fresh sortie, the F10 ATC menu speaks for the ship that uses it, a three-digit flight number is matched as its own flight, and the comm card names a field's Ground and Tower as the ATC card does.
* **[UI]** The SkyEye Take off started signs off SRS on debrief again instead of being closed by force after 5 seconds.
* **[Mission Generation]** AI groups moved off a voice bot frequency go to one frequency per side, never a frequency DCS gives a new aircraft group.
* **[UI]** Voice bots: debrief stops the SkyEye that Take off started even after Retribution was restarted in between, and asks it to close (so it signs off SRS) before forcing it. A second Take off while the first is still waiting for SRS no longer starts a second SkyEye.
* **[UI]** Voice bots: when Take off starts SkyEye, its output is saved to `skyeye-takeoff.log` in the SkyEye folder, and RetLab's log records each step and any SkyEye that quits within a minute.
* **[Mission Generation]** Voice ATC gives no squawk code. Ground clears "taxi to runway 25, hold short, contact Tower", a readback needs only the runway, and the ATC card and the Support page show no squawk. A readback that still says a squawk is accepted.
* **[Mission Generation]** The ABCCC runs the player packages again: red's generation pass no longer wipes blue's package list, so package control and Vacuum's STRIKE calls have their packages.
* **[Mission Generation]** Voice ATC's Ground and Tower are UHF on every jet, so the F-4E, F-5E and a Tomcat without a RIO can tune them. A campaign's old VHF pair is picked again.
* **[Mission Generation]** Radio presets carry only your own side's tankers and JTACs, never a frequency the radio cannot tune, and the F-15E has the support nets on COMM1 and the flight, Ground and Tower on COMM2.
* **[Mission Generation]** AI flights stay off every voice bot frequency (SkyEye, STRIKE, Vacuum, Ground, Tower), and the voice bots stay off DCS's default group frequencies. AI flights in a player package keep their own frequency; the players keep STRIKE.
* **[Plugins]** Package control answers "Ford 5-1" on Strict, Vacuum finds LuaSocket, and Voice ATC answers a start or airborne call instead of "say again".
* **[Weapons]** Weapon service dates checked against real service: the AIM-120C (2000), AIM-9X (2003), R-77 (1994) and other stores held back to 2018 now arrive on their real dates, mixed groups are split by variant (AIM-120C-7/C-8, AIM-9X Block II, R-77-1/M), and 30 more stores are re-dated.
* **[New Game Wizard]** Clicking a day on the start-date calendar sets that date and unticks Use preset. The calendar ignored clicks while Use preset was ticked. (CleeeCATCH)
* **[New Game Wizard]** Adding a unit to a faction no longer re-ticks the units you had unticked. (CleeeCATCH)
* **[Modding]** An aircraft mod installed while the app is open no longer shows "No available liveries" until a restart. (CleeeCATCH)
* **[UI]** The loadout editor offers Clean (pylon fitted, nothing on it) on every pylon. It was listed only when the loadout on show already used it on that pylon. (CleeeCATCH)
* **[Units]** The CurrentHill mod's ZTQ-15 light tank and PGL-625 can be picked in factions again. Their unit files had copied the names of the ZTZ-99A2 and the LD-3000 C-RAM, so a faction listing either of those could field the wrong vehicle.
* **[Mission Generation]** **F-15E: player-added JDAM targets no longer overwrite planned ones.** A Strike Eagle's planned targets are written as smart-weapon CC missions, 8 to a set. Targets you add by hand always started at set 2, so on a target with more than 8 aimpoints two missions shared one number. They now start at the next empty set. Nothing is written past the jet's 40-mission limit. The Strike kneeboard page labels each target `CC 1/1`, as the jet's Smart Weapons page shows it, instead of `DTC M1.1`. Takes effect on the next generated mission.
* **[Mission Generation]** **F-4E: the flight frequency is on COMM, not AUX.** AUX is receive-only, so a player Phantom could hear the flight but not talk to it. Channel 1 on COMM is now the flight frequency; the other presets follow from channel 2.
* **[Mission Generation]** **F-4E: the Pave Spike pod gets the flight's laser code.** The bombs were set to the allocated code while the pod stayed on 1688, so a Phantom lasing for its own bombs missed unless the WSO re-dialled the pod. The pod now starts on the kneeboard code.
* **[Mission Generation]** **P-51D and P-47D: Buttons B and C hold the tower's VHF frequency.** The SCR-522 tunes 100-156 MHz and was given the tower's UHF frequency (250 MHz on Normandy). A field with no VHF tower leaves the button empty. The kneeboard's airfield table shows the frequency on the button.
* **[Mission Generation]** **F-14A Early and F-14A-95-GR get the ST and IP points.** Only the F-14B and F-14A-135-GR had them. The same two variants and the F-14B(U) now spawn hot at a field with no ground power, as the others already did: the Tomcat has no APU.
* **[Mission Generation]** **Viper: the kneeboard no longer numbers steerpoints the jet does not have.** The data cartridge writes 20 route steerpoints; a longer route's kneeboard went on to "21 LANDING" while the jet's 21 was a support orbit. Rows past 20 now read "-".
* **[Mission Generation]** **Apache: data-cartridge target points sit on the ground.** They were written at sea level, so the TADS cued below a site on high ground. They now take the nearest airfield's elevation.
* **[Mission Generation]** **UH-1H: the kneeboard calls the presets UHF, not COM3.** Transmit selector 3 is the VHF radio; the presets are on the UHF set, selector 2.
* **[Mission Generation]** **F-15E: the flight frequency picker offers only UHF.** The flight frequency goes on radio 1, the UHF-only ARC-164, but the aircraft data named the radios the other way round, so the picker offered VHF and FM frequencies radio 1 cannot tune. Automatic frequencies were already UHF and do not change.
* **[Campaign]** **A campaign that placed IADS buildings but never set `advanced_iads` now runs in range mode.** The flag only chooses the network mode; the command centres, comms towers and power stations the author placed are what range mode wires to. Three shipped campaigns placed them without the flag — Desert Sabre, Allied Sword and Retake the Falklands — so their SAMs stood beside power stations that protected nothing. The flag is now on whenever the mission file places any of the three buildings, whatever the yaml says; the New Game wizard's Advanced IADS box is the per-game opt-out, and a campaign with no buildings is unchanged. NEW game required.
* **[Campaign]** **A SAM the campaign never named is in the IADS now.** A campaign with an `iads_config:` block only exported the sites the block named, so a SAM in an anonymous slot fought as a standalone DCS group: never dark, never cued, and bombing the power station beside it changed nothing. Sites the block does not name are enrolled after it and wired by range; the named sites keep exactly the connections the block gives them. An older save is repaired when it loads, and `IADS: wired …` in the log names the sites. Campaigns wired by range are unchanged.
* **[Mission Generation]** **Anti-ship packages began their run 30 nm inside the Harpoon's reach.** The AGM-84A and AGM-84D carried the real Block 1C figure, 67 nm, and the ingress point is placed at the weapon's range. DCS flies the missile to 180 km, 97 nm, and that is the number the yaml carries now. Takes effect on the next planned turn.
* **[Mission Generation]** **Mavericks now declare their range, 13 nm (6 nm for the laser E).** No AGM-65 carried one, so a Maverick flight was left out of its package's ingress number: fragged beside a Harpoon flight, it was dragged out to the Harpoon's 97 nm run-in. A package's run-in is set by its shortest shooter, so a mixed package now starts at the doctrine's bound. A package of Mavericks alone is unchanged: the ingress only ever widens.
* **[Mission Generation]** **The naval weapons-release stagger no longer hands one side a head start.** Groups were released in control-point order, which lists one coalition's fleets before the other's, so one side's last group was released up to 13 minutes after the other's first. The order now alternates sides. Only with *Stagger naval weapons release* on.
* **[Mission Generation]** **`dcs.log` was still three-fifths one MOOSE line.** The 2026-08-29 fix for `Could not get EVENTMETA data for event ID=61` keyed the wrong event. Id 61 is a new DCS 2.9.29 event raised on every AI option change, which the front-line battle does about ten times a second. MOOSE now ignores it the way upstream does. Log volume only; nothing in-game changes, and it is not what causes stutter on a big front.
* **[UI]** **The Time & Weather dialog's wind boxes showed stale numbers and accepted speeds DCS cannot fly.** Two problems in the wind override. The speed boxes allowed up to 200 knots, but DCS models no more than 97 and the campaign's own wind generator has always clamped to that figure — so anything above it was written into the mission and silently ignored. Both now read the same ceiling, and so does live weather, where it matters more: a real jet stream at 26,000 ft beats 97 knots routinely, so a live-weather turn could print a wind on the kneeboard that the sim was never going to fly. Separately, accepting the dialog left the wind readout on the top panel showing the previous wind: the refresh that runs on accept updates the forecast, not the wind labels, and a wind-only edit triggers nothing else. The mission itself always got the wind you set — only the display lagged. Existing saves need nothing.
* **[Flight Planner]** **A SEAD jet's steerpoints listed the whole site, fuel trucks included.** Planning SEAD against a ground target built one target steerpoint per unit at the objective. Against a six-launcher SA-2 that is thirteen steerpoints, and six of them are the site's support section: two cargo trucks, two fuel bowsers and two ZU-23 guns. A SEAD flight orbits at standoff and shoots HARMs, so none of those is something it can be pointed at — and the list also handed over the site's exact composition and unit count, which is what the SEAD kneeboard page is written to withhold until you have engaged the site. **SEAD now gets one steerpoint per emitter** — the search and track radars, self-contained launch vehicles, radar-directed point defence, and the launchers those radars serve. **DEAD is unchanged**: it goes after individual launchers, so it still gets a steerpoint for every unit. A site with no identifiable emitter still gets the full list rather than an empty one, and mod air-defence units are recognised on the same terms as stock ones. Flight plans are saved, so a flight planned before this update keeps the steerpoints it already had until it is re-planned.
* **[Mission Generation]** **Three lines were 59% of `dcs.log`, and two of them were ours.** A seven-minute Afghanistan turn wrote 7,569 log lines and hid another 7,863 that DCS collapsed as duplicates. **6,807 of those were a single MOOSE error.** The bundled framework lists DCS's task-complete event in one table and not in the other, so every time DCS fired it -- about fourteen times a second with a front-line firefight running -- the event was thrown away and an error written instead. An archived Germany Cold War log has 11,861 of them. The missing entry is now there. Nothing in the generator listens for that event, so no behaviour changes; the point is that a log you open after a bad mission is now readable. **The second was the front-line firefight's own retry line** (846 in the same seven minutes), which fired whenever a ground unit made no progress and had to be re-tasked off-road. That is a recovery, not a fault, but the line named no unit -- so it could equally have been thirty units recovering twice or one unit wedged from minute two, and those want opposite fixes. It now prints the unit and a per-unit count. Behaviour is unchanged pending a measurement. **The third is not ours**: `INVALID ATC` is written by DCS during terrain load, before any mission exists, for helipads the map itself ships -- Syria alone throws between 144 and 724 of them per session.
* **[UI]** **Your payload backups made DCS log an error on every launch.** Setting a default loadout for a task backs the payload file up first, and that backup went into a folder inside `Saved Games/DCS/MissionEditor/UnitPayloads`. DCS reads that directory expecting nothing but payload files, so it tried to open the folder as one and failed -- twice, every time the game started. The backups now live in `Saved Games/DCS/Retribution/PayloadBackups`, alongside the other folders Retribution already keeps. **Backups you already have are moved for you** the next time you open a payload tab, and the old folder is removed once it is empty -- if it holds anything the app did not put there, that is left alone rather than deleted, and you can clear it by hand.
* **[Flight Planner]** **The C-130J could not be planned into a rescue at all, despite the app offering it.** The Hercules carries the CSAR task so a player can fly the HC-130 "King" on-scene commander role, and the README has said so since the rescue system was replaced. Picking a survivor, choosing the C-130J-30 and adding the flight failed on "Could not create flight: CSAR is only usable by helicopters" -- a guard written to stop the auto-planner fragging a King for a pickup no AI can complete, which also blocked the hand-fragged one it was never meant to touch. A fixed-wing CSAR flight now gets its own plan: a racetrack near the survivor, 15 nm off on the side away from the nearest threat, pushed outside any SAM ring the survivor is sitting in, and no pickup. Add it by hand -- right-click the survivor, add the rescue helicopter, then add a second flight on the C-130J-30. **The auto-planner still will not frag one**, for the original reason: DCS only lets helicopters land at an unprepared site, so an AI King would orbit a survivor it can never collect. Helicopter rescues are unchanged.
* **[Mission Generation]** **The target recon kneeboard printed what the map was concealing.** A site you have never engaged keeps its composition hidden -- the map shows a circle at a deliberately imprecise position and tells you nothing about what is inside or how far it shoots. The recon kneeboard pages read none of that: the detail page listed every unit's exact position, type and whether it was already destroyed, and the overview drew accurate threat and detection rings for every enemy site near your route, engaged or not. Both now follow the same rule as the map -- **engage a site and its card fills in; until then it stays blank.** An un-engaged site is left off the overview entirely rather than drawn without its rings, because this page cannot blur a position the way the map does. **Nothing you were entitled to has been taken away**, and a site your side has hit is unchanged. These pages are off by default (**Mission Generator -> Kneeboard -> "Generate target recon kneeboard pages"**), so this was not reaching anyone who had not turned them on.
* **[Mission Generation]** **The recon flight was the one aircraft in the package with no picture of its own target.** Target reconnaissance kneeboard pages -- the target overview, the numbered aimpoint list, threat rings and approach context -- are built for every flight whose sortie is about a specific piece of ground: strike, BAI, CAS, SEAD, DEAD, both OCA tasks, anti-ship and armed recon. TARPS was never in that list, so the photo bird flew out to image a site while carrying nothing that showed it, even though it rides in the same package and is pointed at the same target. It now gets the same pages, and its aimpoint list doubles as the shot list. This matters more after the 2026-08-26 DCS patch, which made the F-14's TARPS far cheaper to run, let the pilot work the cameras without a human RIO, and added a panoramic camera plus automatic unit marking on the developed photos. The pages are still behind **Mission Generator -> Kneeboard -> "Generate target recon kneeboard pages"**, off by default until the imagery alignment fix gets a flight.
* **[Mission Generation]** **A generated mission containing a carrier could not be opened again by any tool.** Retribution switches on the carrier's automatic landing system whenever it sets up Link 4, but the library that reads and writes mission files could write that setting and not read it back — so every generated `.miz` with a boat in it was, in effect, write-only, and anything that tried to re-open one failed outright. Nobody hit it in normal play because only tooling re-opens a generated mission, but it broke mission inspection, debugging and analysis for any campaign with a carrier. The library now reads the setting it has been writing since 2022, and a test refuses any future task that can be written but not read.
* **[Data]** **The 2026-08-26 DCS patch's new units and the F-4E's Shrike B are now in the generator.** The unit database moved to the updated game the same day the patch dropped, read from a full export of the updated install: the AGM-45B on all four of the F-4E's LAU-34 stations, the German tank-transporter set (SLT-50 tractor and trailer, HX81 tractor), the HX77 heavy truck, the BMP-3 ERA variant, the Stryker Dragoon and ZA-SpN Titan, and the S-75 reload trailer and fuel trucks. Two F-4E defects went with it: the pack's own Shrike B entry was overriding the reworked missile with year-old borrowed settings (the patch rebuilt that missile's flight model from scratch), and the wing-station gun pods had been quietly wired as the centreline variant since July -- both now resolve to the real thing. The post-update audit of every registered mod unit came back **430 for 430** against the fresh export, fixing four drifts on the way (datalink flags on the two CJS trainer Hornets, livery names on the two Ukraine-pack jets). **RetLab's F-4E weapons OVGME mod is still unapplied after the update** -- it needs rebasing onto the new game files before it goes back on, and until then the expanded fits stay off the jet in-game.
* **[Mission Generation]** **BMP-3s stopped firing like armour after the 2026-08-26 DCS patch.** That patch folded the CurrentHill assets pack into the core game, and its BMP-3 replaces the old one in place -- same unit, new model, but the name on it changed from `IFV BMP-3` to `IFV BMP-3 [CH]`. Troops In Contact looks its per-unit firing profiles up **by that name**, and a name it does not recognise falls back to the generic profile without an error, so the BMP-3's deliberately slowed single-shot rate reverted to the infantry-carrier rate -- BMP-3 groups poured fire like a BTR-80. The lookup now also tries the name with a trailing vendor tag stripped, so both spellings resolve and older DCS installs are unaffected. **Nothing else was at risk**: the unit id is unchanged, so no campaign, layout or unit file was ever affected, and only the BMP-3 collided -- the other four units Troops In Contact tunes by name are untouched. Takes effect on the next generated mission.
* **[Performance]** **"Distant ground AI sleeps until aircraft approach" cancelled the air-to-ground half of a mission, and is now off on every campaign.** A sleeping group has its DCS controller switched off, and an AI strike or SEAD flight cannot prosecute one -- the attack task finds no target from the ingress point, and the flight flies the rest of its route home loaded. Measured on the same campaign turn generated twice: with the sleep on, 12 of 13 air-to-ground packages turned 66-86 km short of any enemy ground unit and released nothing (0 Mk-82, 0 HARM, 10 enemy vehicles killed in 104 minutes); with it off, the same turn released 31 Mk-82 and 6 HARM and killed 23, in 41 minutes. Anti-radiation shots fail for the matching reason -- a sleeping gun site does not radiate, so a HARM has nothing to home on. The setting already defaulted off; **Marianas - Second Island Chain 2027** and **Operation Baltic Fury** preseeded it on and no longer do. Expect both to run heavier than they did -- turn on **Culling of distant units** if a mission stutters. The setting is still there, and both its descriptions now say what it costs.
* **[Campaign]** **A campaign could reach a state where passing the turn crashed, and stayed crashed.** The error was `IndexError: list index out of range` while the ambient supply convoys were being laid out, it repeated on every attempt, and the save could not be advanced again. The cause was a supply route whose two ends were the same base. The campaign loader matches a route's first and last waypoint to the nearest control point independently, so a one-waypoint route -- or a road drawn back onto its own field -- linked a base to itself, and a convoy was then ordered from that base to that base. Both halves are fixed: the loader now rejects a supply route or shipping lane whose two ends bind one base, naming it in a warning, and the convoy planners skip one that is already stored in a save. Four shipped campaigns carried one -- Operation Syrian Shield (Palmyra and Tiyas), Operation Allied Sword (FOB Samandag), and Scenic Route / Scenic Merge (Havadarya) -- all of them stray single-point markers, so no real road or sea lane was lost.
* **[Squadrons]** **Every F-14B(U) in a mission wore the same board number.** The Tomcat paints its modex into the livery texture -- no F-14 livery declares a number material, so DCS never draws the mission's board number on one -- and all five F-14B(U) squadron presets pinned a single livery, which put one number on the whole squadron. Each squadron now carries a livery set and the generator hands them out in order: the first jet of the mission wears the squadron's CAG bird (VF-103 AA100, VF-32 AC100), the rest are line jets. VF-101, VF-11 and VF-143 ship only two liveries in DCS, so those three alternate. The F-14B(U) was also missing from the modex list, so its board numbers were random where the F-14B's ran in sequence. Squadron liveries are stored in the save, so an existing campaign keeps its old livery -- NEW game required.
* **[Layouts]** Generic AAA sites can no longer be handed a radar the guns cannot use. The SON-9 "Fire Can" gun-laying radar is now its own `AAARadar` unit class, so a gun site's radar slot can never match a SAM search radar, and it only appears where a preset bundles it with its own guns. Adopted from upstream PR #902 (issue #901), extended to the Cold War Flak Site layout.
* **[Campaign]** **Tankers stop crossing the map to reach their own station.** The planner put one tanker station on the friendly base nearest the enemy and asked nothing about where tankers are based. On a Caucasus turn that stationed both on a sector HQ — the KC-135 **151 nautical miles** from it, and the carrier's A-6E **173 miles** from its own boat. Every carrier now gets its own tanker station and the land station goes to the most forward field that actually hosts a tanker, which is the arrangement the AWACS already used. On that save both transits drop to zero, and boom and probe receivers still each get a tanker that fits them. A wing with no carrier and one tanker base sees no change.
* **[Mission Generation]** **Aircraft carrying a long-range missile flew past their own launch range and died at the target.** A flight does not begin its attack until it reaches the package's ingress point, and that point was placed at a fixed distance from the target — 45 nautical miles on a modern campaign — whatever the aircraft was carrying. Fine for a bomb. For anything that shoots from further out (a Harpoon, a cruise missile on a strike, a Kh-22 that reaches 270 nm, a long-range anti-radiation missile on a SEAD run) the flight was dragged from a range where it could have fired, straight into the defences, and was shot down or turned back without ever launching. **A weapon can now declare its range**, and a package's run begins at the reach of its shortest-ranged shooter — one ingress serves the whole package, so it can only stand off as far as its weakest member, which is also why mixing a short-legged flight into a stand-off package is a real planning mistake. Escorts and anything else carrying no long-range weapon are ignored rather than counted as zero. The distance is capped at 60% of the leg from base to target so the run cannot begin behind the package's own join point. **This does not promise brochure range** — DCS releases at its own distance whatever the plan says; what it buys is that the flight is not already inside the defences when its attack begins. 25 weapons are given ranges to start with (Harpoon, SLAM-ER, HARM, Kh-22, Kh-35, Kh-59, JASSM-ER, LRASM, CALCM, Storm Shadow, Taurus and relatives); everything else is unchanged, including every weapon that already shoots from inside 45 nm. Applies to both sides. Diagnosis is juanjux's, from his fork. Takes effect on the next generated mission.
* **[App]** **Retribution no longer freezes when DCS takes over the GPU.** Open Retribution, then launch DCS, and Retribution would hang — reliably, on at least one NVIDIA setup. Same root cause as the long-standing intermittent "Not Responding" when a dialog or panel is shown over the map. Qt 6.4 composites the embedded map through the **native desktop-OpenGL driver**, and that driver's context cleanup can deadlock while a fullscreen GPU application holds the card. Qt 6.8 composites the map through **Direct3D 11** instead, so the OpenGL context that deadlocked is never created — still hardware-accelerated, not the slow software path. PySide6 and Qt are upgraded 6.4.2 to 6.8.3 (with matching shiboken6); nothing else changes, and no application code needed altering — all 132 Qt calls the app makes resolve identically on both versions. **The deadlock is GPU- and driver-specific**, so it is worth a look on AMD and Intel hardware and on multi-monitor setups. Diagnosis and the in-game NVIDIA verification are juanjux's, from his fork of Retribution. Restart the app to pick it up.
* **[Campaign]** **Bombing a power station stopped mattering after one mission.** Killing an enemy comms mast or power station puts the air defences behind it out of action, and killing every command centre is supposed to leave the whole network fighting blind. That worked on the mission you flew right after the strike, and then quietly undid itself: the destroyed building was dropped from the network the next mission was built from, so the runtime had no dependency left to enforce and the SAMs came back fully operational. Losing every command centre was worse than useless — with nothing left to name, the network handed the enemy **perfect command back** instead of taking it away, while the campaign's own report still said their C2 was degraded. Destroyed command buildings now stay in the network as destroyed, so the suppression persists for as long as the rubble does, and the mission is told which ones died on earlier turns (it cannot work that out for itself — many of these are map scenery, not placed objects). Takes effect on the next generated mission.
* **[Mission Generation]** **Front-line ground units sat still and would not fight back.** Two separate faults, either of which was enough on its own. A group's initial hold was computed from a time difference that goes **negative** when a close air support package is due before the mission starts — and a negative difference was being read as **23 hours 59 minutes**, so the group was ordered to stand still for longer than any mission runs. Separately, defending groups were made to wait for the *enemy's* close air support to arrive before they could move or return fire, which is an attacker's concern, not a defender's; half an hour of standing there being shot at was an ordinary result. Both fixed: holds can no longer run past the mission, and only an attacking stance waits for air support. Worth knowing if you have tried to debug this in the Mission Editor — a hold is a running task, so putting the group on red alert or giving it a manual attack order does not shift it. Found in juanjux's fork of Retribution. Takes effect on the next generated mission.
* **[Mission Generation]** **A flight given an impossible time on target orbited the whole mission.** Flight plans are built backwards from the time on target, so a target time the flight cannot physically reach puts its push time *before* the mission starts. That negative time went into the mission as the hold's release condition, and DCS never fires a condition scheduled for a negative time — so the flight held at its orbit point until the mission ended and achieved nothing. The release is now clamped, and the flight goes and flies the mission. It will still be late; it just is not thrown away. Found in juanjux's fork of Retribution. Takes effect on the next generated mission.
* **[Campaign]** **The AWACS stops flying the map to reach its own orbit.** On a theater with no front line the planner put the AEW&C station at the friendly base nearest the enemy without checking whether any AWACS was based there. On a Syria turn that put the station at Ben Gurion while the wing's only E-3A sat on Cyprus, **182 nautical miles away**, and flew that each way — most of a sortie spent in transit. The station now prefers the most forward field that actually hosts an AWACS, which is the same rule already used on a theater with a front. On that save the transit drops to zero. Where no field hosts one — an all-carrier wing — nothing changes. One consequence worth knowing: the orbit sits where the aircraft can reach it from, so on a map where your AWACS is based well back, the station moves back with it.
* **[Mission Generation]** **How far a suppressed SAM drives is now a campaign setting.** When an anti-radiation missile is inbound, the IADS puts the site's alarm state to green and relocates it. That distance was fixed at 100–300 m inside the framework with no way to change it. **MANTIS IADS → SEAD evasion: how far a suppressed SAM relocates** takes 100–1000 m and defaults to 300, so nothing moves differently until you change it. Worth knowing before you raise it: the site goes weapons-free when the suppression window ends whether or not the drive has finished, and at the framework's 20 km/h relocation speed a 300 m move takes about 55 seconds against a window of roughly a minute and a half — so a large setting means the battery is still strung out on the road when it starts shooting again.
* **[Campaign]** **The mission summary's hit count is a hit count again.** The day's flying was reported as something like "106 shots for 381 hits" — more hits than shots, because a cluster weapon scores one impact per bomblet while counting as a single release. Hits are now matched back to the weapon that was actually fired, counted once each, so the figure reads as the hit rate it looks like. Gun hits are no longer included: the sim reports no shot for them, so there was nothing to rate them against.
* **[UI]** **Seven plugin options you could see but not change.** A plugin option whose value is text — the taxi card's ground frequency, the weapon-name lists that drive minefields, naval magazines and the Vietnam napalm and FAC options, and the red-scramble spawn mode — drew its label and then nothing at all, because the settings page only knew how to build a tick box or a number spinner. They now get a text field, and where the value is one of a fixed set, a dropdown: red scramble's spawn mode offers air, hot and runway, which is exactly what its script reads. A plugin shipping a default that is not one of its own listed choices is now caught when the plugin loads rather than when you first click the control.
* **[Mission Generation]** **Escorts let go of a package you are leading.** An escort or escort jammer stops escorting when the package's lead flight reaches its split point, and the mission signals that by having the lead run a script as it passes the waypoint. DCS does not run waypoint scripts for a flight a human is in, so whenever you led the package the signal never fired and your escorts stayed glued to you all the way home — landing at your field instead of their own. Measured on a Sinai SEAD mission: both EA-18Gs were fragged to recover on CVN-71 and instead followed the player's F-16 to Ramon Airbase. The signal is now also raised by the mission itself when your flight reaches the split point, which works whoever is in the cockpit, with a time backstop for a sortie that never flies through it. Escort jammers were additionally missing from the release entirely, even behind an AI lead. Knock-on effect worth knowing: an escort jammer that never releases keeps pulsing enemy SAMs into weapons-hold for as long as it trails you, so a SAM that felt strangely passive on the way out may simply have been held down by your own Growler. NEW mission required.
* **[Mission Generation]** **Takeoff and landing waypoints read the airfield's real elevation.** They were all written at zero — sea level, not ground level. That number is not cosmetic: it reaches the cockpit through the kneeboard card and the DTC steerpoint, so a field like Ramon Airbase at 2,031 ft read as being below the jet's own navigation solution. 105 of one flown mission's 192 waypoints sat at zero. Takeoff, landing and divert waypoints now carry the field's elevation above sea level, taken from the same elevation data the kneeboard already uses for QFE. Carrier and FARP recoveries stay at sea level, which is what they are. **Target waypoints still read zero on purpose** — that is what lets you slave a targeting pod to the mark. Campaigns already in progress pick this up on the next generated mission, not just new ones.
* **[Campaign]** **The mission report no longer counts anti-aircraft guns as flights.** The per-flight sortie record logged whatever DCS named as the shooter, so every AAA piece and Avenger that fired at a package turned up in the day's flying alongside the aircraft, along with one entry for cannon shells. Only aircraft are recorded now.
* **[Campaign]** **Support flights stop eating the escorts the strike packages needed.** Three taskings asked for an escort without marking it as one: front-line CAS asked for a SEAD Sweep, and the AWACS and tanker each asked for a fighter pair. An unmarked request is treated as part of the mission proper rather than as an escort, which means it is planned whether or not anything threatens the route, it can never be dropped when aircraft are short, and if it cannot be filled the whole package is cancelled — an AWACS with no spare fighter took the AWACS off the board entirely. On a Sinai turn-1 plan this put every one of the wing's twelve Growlers into escort slots, six of the sixteen escort fighters onto two AWACS orbits and a tanker, and left the one strike against an early-warning radar with no support at all. All three are now marked as escorts: planned when the route is threatened, dropped when it is not.
* **[Campaign]** **A package no longer takes three suppression flights while the package that needed them flies with none.** SEAD Escort, SEAD Sweep and a DEAD package's own SEAD flight all answer the same radar-SAM trigger, so one package could pull all three. The same Sinai plan put three Growler sections around two Harriers attacking a vehicle group. With **One SEAD flavour per package** on, a package takes the first suppression flight proposed and no more. Fighter escorts are unchanged — an anti-ship package still doubles them on purpose to saturate a ship's air defences. Off by default; part of the RetLab planner suite.
* **[Campaign]** **The AWACS orbits near the field it took off from.** The land AEW&C station was placed at whichever friendly base sat furthest from the threat, with no regard for where an AWACS actually was. On Sinai that base was 1.1 nm further back than the one the wing's only E-3 flew from, so the E-3 transited 245 nm to orbit beside a third field. The station now prefers an unthreatened base that has an AEW&C squadron, falling back to the old choice when none does. The same plan now flies 31 nm.
* **[Campaign]** **Carrier and LHA combat air patrols hand over instead of leaving a gap.** Land bases stagger each CAP wave to overlap the one before it. Ships queued theirs back to back on the previous wave's departure instead, so measured on Sinai a carrier's rounds sat 60 minutes apart against 45 for an airfield, leaving a hole every hour. Ships now use the same overlap. No change unless the overlap is set above zero.
* **[Campaign]** **Strategic bombers are no longer fragged onto a front line.** A B-52 or B-1 held a close air support priority just under the Harrier's, so the auto-planner sent one to bomb troops in contact. Heavy bombers already sit out armed reconnaissance for the same reason — they drop on called coordinates, not on targets they pick themselves — and they now sit out close air support too. Battlefield interdiction behind the lines is unchanged, as is the Arc Light carpet, which runs against a strike target.
* **[Mission Generation]** **The flight you are escorting no longer beats you to the target.** A flight sent to a tanker on the way in is given extra time in its schedule to sit on the boom, and it leaves its holding orbit that much earlier to pay for it — nine minutes for a two-ship, five for a single. That is right for a flight you are in, and wrong for every AI flight, because **AI never takes gas at a pre-vul tanker**: the refuel task ends as soon as each jet is at half fuel, which is already true when it arrives, and AI unlimited fuel (on by default until the join point) keeps the tanks full across that leg anyway. So the hold released the AI early and nothing used up the difference. Measured on one strike package: the AI strike reached the join **9 minutes early**, the AI recon Tomcat 5 minutes, and the one flight with no tanker stop exactly on time — so an escort that tanked as briefed arrived at the target after the bombs had already fallen. AI flights are no longer charged a stop they do not make, and now hold until the time their route actually needs. Player flights are unchanged, and the tanker still reserves the same on-station time. Takes effect on the next generated mission.
* **[Mission Generation]** **Civilian traffic no longer spawns below its stall speed, and now actually flies its flight level.** Two defects, both in the same layer. **The stall:** the civil layer plans cruise speeds in metres per second, but every pydcs speed argument is kilometres per hour, so a third of the intended figure reached the mission. Air-started transits — about 70% of the fixed-wing traffic — appeared at cruise altitude too slow to fly: An-26 at 65 kt at FL200, IL-76 at 108 kt at FL310, Yak-40 at 81 kt at FL260. Each dropped its nose and lost thousands of feet clawing back airspeed, and the slower ones did not recover. This is the same failure the QRA scramble hit when Moose air-spawned its interceptors at zero airspeed. The rotary layer's legs were commanded at 27 kt, and the ambient sampans and junks made way at 0.8 kt against a hull speed of 3. **The level:** rebuilding routes as single long transits removed the intermediate waypoints and nothing replaced them, so a civilian departing from a field had no waypoint at all between its takeoff and its landing — it flew a shallow climb straight into a descent and never reached the flight level its region assigns it, which is most of the point of assigning one. Transits now carry an explicit top of climb and top of descent. Both fixes take effect on the next generated mission.
* **[Campaign]** **Escort jammers now fly with the packages that need them.** The auto-planner had the distribution inverted: air assaults proposed an Escort Jammer while DEAD packages — the tasking that exists to penetrate a live radar-SAM ring — could never propose one at all. On a turn-1 Afghanistan ATO that meant both of blue's Growler sections escorted CH-47 assaults, launching from a base 89 nm away, joining 15 minutes behind the helicopters at 21,000 ft and turning for home on the second of the drop, while seven DEAD packages flew in unjammed. Air assault no longer asks for a jammer (its target area is already required to be clear of radar-SAM threat, so it never penetrates a ring), DEAD now does, and the escort-assignment rule that keeps fast jets off helicopter packages was extended to cover escort jamming — so no helicopter-led package, air assault or CSAR, pulls a Growler. Front-line CAS is unaffected.
* **[Campaign]** **A threatened package is escorted by one SEAD flavour instead of two.** SEAD Escort and SEAD Sweep were proposed on the same trigger, so any package on a radar-SAM-threatened route drew both — four jets against one threat on top of the A2A escort and the jammer, which put six escort aircraft around a two-ship helicopter insert. Packages now take the SEAD Escort, which rides with them; front-line CAS still gets a SEAD Sweep running ahead, where an independent path is the point. This generalises a trim DEAD packages already had.
* **[Campaign]** **An unavailable escort jammer no longer scrubs the whole package.** Under COIN and Vietnam doctrine, which are meant to fly unescorted rather than deadlock when fighters are scarce, the list of escorts a package may lose without being cancelled never included escort jamming. A strike whose Growler could not be filled was cancelled outright and a purchase order placed instead of the package simply flying without one.
* **[UI]** **The New Game wizard opens in the middle of the screen.** It had no placement of its own, so Windows parked it wherever it liked — usually off in a corner. It now centers on the monitor the app is already on, using the working area so a tall wizard clears the taskbar. Only on first open: a window you have dragged somewhere stays there.
* **[UI]** **The settings dialog no longer flashes a stack of empty windows as it opens.** Opening Settings threw up a run of bare little windows that appeared and vanished before the dialog showed. Each was a *section* of the settings page: the new filter pass decided which sections to show while they were still detached from their page, and Qt turns a visible detached widget into its own window. Sections now stay hidden until the page has adopted them.
* **[UI]** **Fixed "Save Settings" failing with "Circular reference detected".** Saving settings from any campaign started through the New Game wizard crashed with that error and wrote no file, because the record of which options your campaign pre-seeded couldn't be written to the settings file — and the error named nothing that would help you find it. Settings files now save (and load back) correctly; an unwritable value would now report its own type instead.
* **[Build]** **Fixed the release crashing on launch** with `mgrs.core.MGRSError: Unable to load libmgrs.cp311-win_amd64.pyd`. The recon-kneeboard map feature added the `mgrs` package as a dependency, and `mgrs` loads its compiled library via ctypes from *one level above* its own package folder — so PyInstaller's import analysis never saw the native `.pyd` and never bundled it, and the frozen app died on the first import at startup. The library is now bundled at the dist root, where both `mgrs`'s own lookup and the default DLL search next to the exe find it. This is the bug that made **v1.6.2-retlab crash immediately on a clean machine** (v1.6.1 predates the `mgrs` dependency, which is why it was unaffected); v1.6.3 supersedes it.
* **[Mission Generation]** Scenery objectives keep their kill-tracking trigger zones (and IADS command stand-ins) even when performance culling skips the rest of the objective. The map buildings backing a scenery objective exist whether or not the campaign spawns anything, so bombing one in a culled region used to visibly destroy a target whose death was never recorded at debrief.
* **[Mission Generation]** Cruise missile raid targets are no longer **performance-culled out of existence**. The auto raid usually strikes a rear-area objective no flight package is fragged against, so with performance culling on the target's buildings were never spawned into the mission — the missiles then visibly demolished the *map's* scenery at those coordinates while the campaign recorded no damage at all (flown and confirmed against a culled refinery: perfect impacts, zero effect). Planned raid targets and every launching ship group now get culling exclusion zones, so the campaign objects are really there when the salvo arrives. Marker call-for-fire into deep culled regions can still only hurt map scenery — aim marker strikes at campaign objects near the action, or widen the culling distance.
* **[Mission Generation]** Cruise missile strikes now see **carrier escorts**. The launching-ship scan only looked at standalone ship objects, but the vanilla Burke's usual home is a carrier task force — a different object category — so a CVBG's Tomahawk escorts got no magazine, no F10 "Cruise Missile Strike" menu, and no raids, silently (the feature looked enabled but nothing ever fired). Carrier and LHA task-force groups now count as launchers (the CVN itself carries no missiles — only its LACM escorts add to the group magazine), while enemy carrier groups remain un-raidable (moving naval targets stay the carrier-strike/ANTISHIP job).
* **[Mission Generation]** Fixed an unloadable-mission corner in the neutral-country pick: when every preferred neutral nation (UN Peacekeepers, Switzerland, USAF Aggressors) was already claimed by a belligerent — e.g. an Aggressors enemy faction against a coalition fielding UN and Swiss squadrons — the generator handed a claimed country to the neutral coalition anyway, putting one nation on two coalitions (DCS rejects the `.miz`). It now picks any genuinely unclaimed nation.
* **[Plugins]** Restored the **BigEye EWR** plugin to the active plugin list. It was the documented successor to the retired `ewrs` script, but had itself been silently dropped during the QRA-reserve integration — so the *BigEye EWR* option was missing from the Plugin Options page and players had no early-warning picture/threat-report calls despite the docs claiming the capability had moved to BigEye. (Off by default, like before.)
* **[Plugins]** Restored the **LotATC export** plugin to the active plugin list (it was silently dropped during the QRA-reserve integration, so the *LotATC Export* option had disappeared from the Plugin Options page even though its scripts still shipped). Also fixed a cross-wired option in its config: the "Export anti-air symbols" toggle was being read into the "Export BLUE anti-air" flag, so symbols couldn't be turned off and the blue-AA export was driven by the wrong checkbox. (Threat-circle export works on MANTIS; the optional NATO-name label on each ring relied on Skynet globals and stays blank now that Skynet is removed.)
* **[Air Defense]** Generic AAA sites are no longer auto-issued a search radar, so they generate as optically-guided guns instead of radar-directed flak. The shared `AAA Site` / `Cold War Flak Site` layouts kept a fill-by-default radar slot that pulled in *any* of the faction's search radars (sometimes even a SAM site's big search radar); the slot is now `fill: false`, so only groups that explicitly bring a radar (e.g. the KS-19's SON-9 Fire Can) are radar-directed.
* **[Air Defense]** Reworked the Cold War Flak Site, which previously fielded WWII German 8.8 cm Flak 18 guns for every faction that used it (US, Vietnam, Korea, Sweden, GDR, Israel, …). The hardcoded German gun preset is gone; the flak site is now a generic layout that each faction fills from its own era/nation-appropriate AAA pool.
* **[Air Defense]** In-progress campaigns self-heal on load: any stray search radar that an older build attached to an AAA site (e.g. a ZU-23 site wearing an SA-11 Buk search radar) is stripped, so the guns revert to optical and the site stops acting as a long-range radar/EWR node. The KS-19's SON-9 Fire Can is preserved.
* **[Mission]** Fixed a `woCharacterHuman` sim crash caused by orphaned civilian-helo spawns (civilian traffic is now airfields-only with deferred orphan despawn, and kept clear of the active battle).
* **[Debrief]** Player despawns are no longer counted as combat losses, and untracked ground-unit deaths are summarised in one log line.
* **[New Game]** Fixed a crash creating a new game from a malformed settings JSON member, and stopped seeded plugin-option defaults being dropped when merging campaign settings.
* **[Mission Generation]** Fixed crashes planning a strike against a fully-destroyed objective (divide-by-zero), the "Fix TOTs automatically" action, and player ground-start flights spawning in the air.
* **[Performance]** `is_on_land`/`is_in_sea` now test a prepared MultiPolygon, cutting ground generation from ~7 minutes to seconds.
* **[UI]** Player cold-start CAP is no longer flagged in the past-start-times warning.
* **[Server]** Bounded uvicorn's graceful shutdown so the app can no longer hang on exit.

# Retribution v1.6.0

## Features/Improvements
* **[RetLab]** Removed the Pretense campaign generator entirely (the "Generate a Pretense Campaign" menu action, the `game/pretense` generators, the `resources/plugins/pretense` Lua, the Pretense settings page, the `PRETENSE_CARGO` flight type, and the four `*_full.yaml` Pretense-tuned campaigns). RetLab fork no longer ships Pretense; old saves migrate cleanly (removed settings are dropped, any stray `Cargo Transport` flight type maps to `TRANSPORT`).
* **[Mission]** Add reactive GCI scramble support. RED untasked, uncontrolled, air-to-air-capable aircraft can sit cold on the ramp as dormant interceptors; when a Blue aircraft is detected by the RED radar network, `reactive_scramble.lua` wakes the nearest available group and tasks it to intercept.
* **[Mission]** Add JAMMING flight type for standoff electronic warfare aircraft (C-130J Compass Call). The aircraft holds an independent racetrack orbit at standoff range (same pattern as AEWC) rather than following a primary flight. Mixed packages pace their departure and TOT around the EW aircraft's slower transit. `c130j_mission_systems.lua` is automatically injected into any mission that includes a JAMMING flight.
* **[Kneeboard]** Use a light-grey daytime kneeboard background instead of near-white, to avoid glare under HDR / Auto-HDR while staying readable in daylight.
* **[UX]** Hovering a friendly flight's route line on the map highlights it in yellow, and clicking it selects that flight's package (and the flight) in the ATO sidebar.
* **[UX]** Press Delete with a package selected in the Packages list to cancel it, making it quick to clear several packages in a row.
* **[UX]** Avoid having escorts from wondering off too far while chasing a target.
* **[UX]** Improved fast-forward settings with the ability to skip combat.
* **[Data]** Add Refueling/Recovery tasks to A-6E Intruder mod
* **[Modding]** Add CurrentHill UK Assets Pack support (v1.1.2)
* **[Layouts]** Add signature to layouts' binary file for automatic reloading of updated layouts.
* **[Modding]** Add support for Su-35S mod (v2.0.27b)
* **[Plugins]** Update EW Script to version 2.1
* **[Options]** New option to spawn TACAN beacons at captured airfields
* **[UX]** Show an "End of Mission Detected, processing Mission Data" busy dialog while turn results are processed, so the wait is not mistaken for a missed detection
* **[Mission Generation]** DEAD and SEAD flights against a ground target now get one waypoint per individual target — the same targets (with coordinates) already listed on the SEAD/DEAD kneeboard page — so they can be designated quickly with TOO, just like Strike flights. The waypoints are player-only (AI tasking is unchanged), and targets the kneeboard does not list with coordinates (e.g. SEAD against a naval group) are unaffected. The SEAD/DEAD kneeboard target list also gains an "STPT" column showing each target's assigned waypoint number, matching the strike task page.
* **[Mission Generation]** Reworked AI plain-SEAD behaviour: instead of firing a scripted point-in-time attack at ingress, SEAD flights now loiter at a standoff orbit (a new SEAD_LOITER anchor held at a configurable multiple of the strongest threat range) and engage radars reactively as they come up, with a computed break-off window. New doctrine settings: standoff factor and maximum loiter window.
* **[Map]** Hovering a SAM threat or detection ring highlights its emitter — and hovering an emitter highlights its ring — making it easy to tell which site a ring belongs to. Can be disabled from the map's layer control.
* **[Mission Generation]** AI DEAD flights now receive the best available standoff/PGM loadout for their airframe instead of a generic anti-radiation fit.
* **[AirWing]** Squadron names in the Air Wing dialog are clickable and the list shows idle-aircraft counts.
* **[UX]** Auto-assigned TACAN codes are surfaced more clearly in control-point tooltips and the briefing.
* **[Cheats]** Give or take money to/from both OWNFOR and OPFOR.
* **[Map]** Blue non-carrier ships are movable on the campaign map — drag one to queue a destination; red ships and their queued moves stay hidden.
* **[Finances]** The Finances dialog shows income, automated HQ spending per category, and the net change per turn.
* **[Mission]** New "Player at IP" fast-forward stop condition, plus more robust fast-forward halting and combat-skip handling.
* **[UI]** The base menu intel summary is regrouped into Air / Ground / Status sections with a parking-slot breakdown; QRA-alert count and recon-fogged ammo/factory state are preserved.
* **[Map]** Carrier/LHA ship groups now appear on the map like other naval groups, including their air-defense rings; control-point tooltips list the surviving escort units.
* **[Mission Generation]** Non-DEAD-role aircraft can be hand-assigned DEAD as a secondary task (19 airframes gain a DEAD secondary task; auto-planner priorities unchanged).
* **[Map]** Selecting a flight draws a tactical overlay reflecting the AI's planned actions — strike attack geometry and the SEAD loiter/HARM-reach bubble (the latter keeps the fork's fixed-range bubble).
* **[UI]** Waypoint editing: reorder waypoints, edit ToTs and on-station timing, with a warning when manual timing may drift from the package's escorts.
* **[Mission Generation]** Player waypoint renames propagate to the aircraft CDU/HUD; the Strike Task page reflects renames without leaking the F-15E DTC slot tag into other pages.
* **[Plugins]** ATIS for player flights via a MOOSE voice-ATIS plugin (per-airfield ATIS frequencies and spoken reports).
* **[Kneeboard]** New recon kneeboard pages — target reconnaissance (aimpoints, threat rings, area context), a friendly-packages coordination list, and a package-targets theater map. Basemap tiles are fetched and cached at mission generation (offline coastline fallback); adds the `mgrs` dependency and new Kneeboard settings.
* **[Mission Generator]** New campaign setting "Default laser code for Player flights" controls whether newly-created player flights are assigned a unique allocated TGP/weapon laser code (the new default, matching existing behavior) or stay on 1688. When a code is allocated it is applied to both the TGP/kneeboard code and the weapon code by default, so LGBs home on the player's own code without extra clicks; both remain independently overridable in the payload tab.
* **[Engine]** Support for DCS 2.9.28.26283 including F-100D, F-14A (Export), and F-14BU.
* **[Options]** Add new option to fast forward until player is at the IP.
* **[Modding]** Update to CJS Super Hornet Mod to v2.4.5.260501.RC1
* **[Modding]** Update Community A4EC Mod to 2.3.0 (May 2025)
* **[Mission Generator]** Squadrons now spawn using the proper country instead of CTJF, enabling various DCS AI voiceovers
* **[Campaigns]** Ability to define motor pool objects which spawn reserve armor
* **[Campaigns]** Motorpool placement is Garage_A-anchored and empty reserve pools are excluded from attack planning; updated placement measurements are documented.
* **[UX]** Add the ability to filter campaigns by version, map, and performance — and, in Vietnam mode, by era.
* **[Engine]** Bump campaign version to 10.9 for motorpool support
* **[Modding]** Update UH-60L mod to v2.1.5 including MH-60L DAP

## Fixes
* **[Mission Generator]** Dynamically allocated TACAN channels no longer collide with map beacons: DME/VOR-DME beacons (which share TACAN's channelization) are now blacklisted alongside TACAN/VORTAC, and beacons whose DCS data omits a channel (e.g. Syria's KALDE "KAD" VOR-DME) have their channel/band derived from the beacon's VHF frequency per the ICAO VOR/TACAN channelling plan instead of being silently skipped. The "Assign TACAN" dialog now warns in real time when the selected channel/band is already in use by a map beacon or another carrier/airfield/flight. (#36)
* **[Map]** Right-clicking a front line under a blue flight-plan route now opens the new-package dialog instead of the browser context menu (the route's invisible hover overlay swallowed the click).
* **[Data]** The F-14A-135-GR Early's payload file declared the wrong unitType, so the Early Tomcat flew every tasking unarmed; its loadouts now resolve (with a guard test pinning the payload to the airframe). (#889)
* **[Mission Generator]** EWR sites now get the DCS "EWR" enroute task and come up on RED alarm, so their radars actually scan and report contacts (previously they could sit inert, especially with the "red alert state" performance option off). Complements the MANTIS IADS engine, which reads EWR detections but never managed the task list.
* **[Naval]** Fleets actively defend: warship groups spawn on RED alarm with weapons-free ROE instead of sitting passive (upstream #868).
* **[Plugins]** CTLD now treats a landed helicopter as on-ground using terrain AGL, so unload/extract works on sloped terrain.
* **[Plugins]** Fix the escort leash never running (DCS has no `Group.getByID`; look the group up by name via mist), so escorts are actually held to their engagement range.
* **[Kneeboard]** Fixed waypoint numbering for in-air-start flights.
* **[Mission]** Fixed DCS rejecting missions that had a locked-speed waypoint between two TOT-locked waypoints.
* **[Settings]** Legacy pre-#684 fast-forward settings are migrated on load instead of crashing; a stale or garbled enum setting now falls back to its default rather than failing the load.
* **[Flight Plans]** Fixed IndexError crash when a flight exits combat at its last waypoint
* **[AI]** Fixed enemy AWACS orbit placement — AI AWACS (A-50, etc.) was orbiting toward the threat boundary and loitering near the front line. It now orbits in the opposite direction, deep inside friendly airspace. Player-coalition AWACS keeps the existing forward-leaning behavior.
* **[App]** Retribution no longer stays alive in the background after its window is closed: the API server's graceful shutdown is now bounded (uvicorn otherwise waited forever on the long-lived event-stream websocket and the join hung).
* **[App]** Relaunching the executable while it is already running no longer spawns orphaned, windowless duplicate processes; a second instance detects the first via an OS file lock and exits immediately.
* **[Mission]** Reliably auto-detect end of mission, even when DCS wrote the final state.json before the wait dialog started watching
* **[Performance]** Faster post-mission turn processing
* **[AirWing]** Track per-squadron campaign aircraft stats (initial/destroyed/purchased, save-compatible) and expose pilot experience level and living/dead pilot views for the UI
* **[AirWing]** Squadron list shows living-pilot, aircraft and unassigned counts; squadron dialog shows each pilot's experience level, lists killed-in-action pilots separately and hides the redundant "Active" status
* **[AirWing]** Squadron dialog shows the aircraft type, an aircraft inventory (initial/current/destroyed/purchased), and buy/sell aircraft controls with price, on-order count and available parking slots
* **[AirWing]** Air Wing list shows a "transfer ordered to X" indicator, and Airfield Command lists the units transferring into the base next turn
* **[AirWing]** Squadron transfer-destination parking now accounts for already-ordered incoming transfers, matching the Airfield Command hangar count

## Fixes
* **[UI]** Avoid a crash dialog ("'QWidgetItem' object has no attribute 'width'") when a list using the two-column row delegate relayouts with a malformed style option under PySide6 6.4.x.
* **[App]** Fix Retribution sometimes staying alive in the background after the window is closed.
* **[Mission Generation]** Anti-Ship flights now attack the carrier group the flight plan routes to instead of the control point's first ground object, so strikes against carrier groups no longer leave the AI without a target (it would fly to the ingress point and turn back without engaging).
* **[Flight Plans]** Player flights with a ground start (Cold/Warm/Runway) no longer spawn in the air when their computed startup time falls before mission start (e.g. due to a long player startup estimate); they now wait and start on the ground at mission start.
* **[Mission]** Fix a crash when choosing "Fix TOTs automatically" in the past-start-times dialog at Take Off: the automatic fix called `TotEstimator.earliest_tot()` without the required current-time argument and raised a `TypeError`.
* **[Mission Planning]** Carrier/LHA targets now offer SEAD in the flight-task list and no longer list SEAD Escort twice (their escorts are SAM platforms, so they can be suppressed directly like any other naval group).
* **[Performance]** Improved robustness w.r.t. state.json handling to avoid corruption and thus save loss.
* **[Flight Plans]** Stabilized waypoint solver debug GeoJSON coordinate precision to avoid platform-specific floating point drift in debug output.
* **[Mission Generation]** Assign plane-specific laser codes to LGB weapons when building the mission
* **[Engine]** Fixed a bug where squadrons could transfer to enemy owned control points
* **[Mission Generation]** Air assault drop-off zones are kept on land, so coastal objectives no longer drop the troops into the sea.
* **[Mission Generation]** Relocate ground units that spawn on inland water (ponds, rivers, lakes) to the nearest land at mission start, fixing armor and SAM sites spawning underwater (#59).
* **[Mission Generation]** Relocate ships that spawn on land (e.g. carrier escorts when the carrier hugs the shore) to the nearest deep water at mission start (#59).

# Retribution v1.5.0

## Features/Improvements
* **[Campaigns]** Ability to define invisible FOBs
* **[Campaigns]** Ability to define influence zones for Control Points
* **[Plugins]** Improvements to AI support for EW Script 2.0
* **[Plugins]** Add moose as a base plugin
* **[Config]** New preference setting to trigger the first-start window on every start (could help in scenarios multiple Retribution instances need to run concurrently)
* **[Modding]** Update Grinelli Designs F-22A Mod to 2.0.0 (May 2025)
* **[Campaign Design]** Added support for Germany Cold War terrain by Ugra Media
* **[Options]** New option to control EPLRS-task injection in mission generator
* **[Modding]** Add Tornado F3 ADV (v1.0, requires FC3 fix)
* **[Modding]** Add Military Aircraft Mod 1.7.2 (See VSN Discord)
* **[Payload Editor]** Add Sniper POD
* **[Modding]** Update SU-30 mod to v2.8.04 Beta + CWS 3.72
* **[Plugins]** EW Script - DEAD added to applicable flight types.
* **[Plugins]** EW Script - Offensive Jamming restricted to aircraft with ALQ99/249 pods, or "has_built_in_jamming: true" in aircarft yaml (AI and Player)
* **[Modding]** Update to CJS Super Hornet Mod v2.4.5
* **[Engine]** Support for DCS 2.9.20.15010, including MiG-29A Fulcrum support.
* **[Campaigns]** Ability to define neutral FOBs and Airfields
* **[Modding]** Add Airboss Moose Module
* **[AirWing]** Use aircraft display names for easier differentiation between modules
* **[Campaign]** Add ability to define livery overrides also for JTAC units
* **[Campaign]** Pretense generator now applies ground unit livery overrides to zone groups as well, such as SAM sites
* **[Plugins]** Added BigEye EWR Script
* **[Modding]** Update CurrentHill Russia Assets Pack to 2.0.0
* **[UI]** Add campaign name to retribution window name
* **[Plugins]** MooseAirboss - Added option to despawn stuck AI aircraft on the carrier
* **[Plugins]** MooseAirboss - Automatically set TACAN/ILS from retribution
* **[Modding]** Added VSN F-35A/B/C mod support
* **[Modding]** Add F-111C Aardvark by Warpig Productions (v2.260208)
* **[Data]** Added ability to restrict weapons usage for a faction to a different year from the nominal weapon introduction year. Updated faction data to restrict more advanced missiles from Soviet client states during the cold war. Updated Egypt 2000 faction to restrict AIM-120 usage.
* **[Modding]** Update OH-6A mod to v1.7
* **[Engine]** Support for custom weapon settings, including settings overrides per target.

## Fixes
* **[Flight Plans]** Fixed bugs wrt planning escort flights
* **[Flight Plans]** Added AntiShipStrike as a fallback task for OCA/Aircraft to fix a bug where the S-3B could not do OCA/Aircraft
* **[Squadrons]** Fixed a bug where loading an air wing config would not properly load all squadrons
* **[Flight Plans]** Fixed a bug where SEAD flights would fire one ARM and RTB
* **[Plugins]** EW Script - Fix radar detection routine.
* **[Campaign]** Fixed a bug where sinking a destroyer in a carrier group would cause squadrons to be removed from the carrier
* **[Engine]** Fixed a bug with transfers to Helipads
* **[Engine]** Fixed a bug with parking allocation
* **[Flight Plans]** Fixed a bug where divert airfield was broken for opfor
* **[Engine]** Fixed a bug with state.json loading wrt transfers
* **[Engine]** Fixed a bug wrt pretense generation and moose script conflicts
* **[Engine]** Fixed a bug where frontline debriefing was not properly calculated
* **[Mission Generation]** Fixed an issue where blue and red units spawned next to each other on frontlines
* **[Mission Generation]** Fixed an issue where kneeboards showed both opfor and ownfor support aircraft
* **[Campaigns]** Fixed a bug where off map spawns could own ground objects, causing them not to spawn
* **[Performance]** Adjusted state.json writes to batch processing to reduce CPU utilization
* **[Kneeboard]** Fixed bug where additional target points did not show on the kneeboard

# Retribution v1.4.1 (hotfix)

## Fixes
* **[Plugins]** Avoid injecting jamming-tasks for player-controller aircraft when EW-Jamming plugin is disabled


# Retribution v1.4.0

## Features/Improvements
* **[Payload Editor]** Ability to configure liveries on flight/flight-member level
* **[Factions]** Support for definitions in yml/yaml format
* **[Campaigns/Factions]** Support for inline recommended faction in campaign's yaml file
* **[Squadrons]** Ability to define a livery-set for each squadron from which Retribution will randomly choose during mission generation
* **[Modding]** Updated support for F/A-18E/F/G mod version 2.2.5
* **[Modding]** Added VSN F-106 Delta Dart mod support (v2.9.4.101)
* **[Modding]** Added OH-6 Cayuse (v1.2) mod support, including the Vietnam Asset Pack v1.0
* **[Modding]** Added VSN EA-6B Prowler mod support (v2.9.4.102)
* **[Modding]** Added tripod3 Cold War assets mod support (v1.2)
* **[Modding]** Added VSN Mirage III mod support (2.5.7.01)
* **[Campaign Setup]** Allow adjustments to naval TGOs (except carriers) on turn 0
* **[Campaign Design]** Ability to configure specific carrier names & types in campaign's yaml file 
* **[Mission Generation]** Ability to inject custom kneeboards
* **[Options]** Extend option (so it can be disabled when fixed in DCS) to force air-starts (except for the slots that work) at Ramon Airbase, similar to the Nevatim fix in Retribution 1.3.0
* **[Options]** New option in Settings: Default start type for Player flights.
* **[AirWing]** Expose OPFOR Squadrons, giving the ability to change liveries, auto-assignable mission types & an easy way to retrieve debug information.
* **[ATO]** Allow planning as OPFOR
* **[Campaign Design]** Support for latest maps (Kola, Afghanistan, Iraq)
* **[UI]** Zoom level retained when switching campaigns
* **[UX]** Allow changing squadrons in flight's edit dialog
* **[Cheats]** Sink/Resurrect carriers instead of showing an error during cheat-capture (use AWCD-cheat to add squadrons upon resurrection)
* **[UI/UX]** Allow changing conditions such as Time, Date & Weather
* **[Modding]** Added support for Su-15 Flagon mod (v1.0)
* **[Plugins]** Support for Carsten's Arty Spotter script
* **[Plugins]** Support for MBot's Call Artillery script (using on-map artillery)
* **[Modding]** Added support for SK-60 mod (v1.2.1)
* **[Mission Generation]** Introducing the Armed Recon flight plan, i.e. CAS against any Theater Ground Object
* **[Doctrine]** Ability to customize the startup time allocated to the player
* **[Mission Generation]** Ability to choose whether player flights can spawn on the sixpack or not
* **[Options]** New options in Mission Generator section: Limit AI radio callouts & Suppress AI radio callouts.
* **[Options]** New option to use the combat landing flag in the landing waypoint task for helicopters.
* **[UI/UX]** Sync package waypoints when primary flight's waypoints are updated and recreate other flights within the package to ensure JOIN, INGRESS & SPLIT are synced
* **[UI/UX]** Allow changing loadout on flight creation
* **[UI]** Display TOT for all waypoints in the flight plan
* **[UI]** Edit basic datalink properties for applicable aircraft
* **[Mission Generation]** Automatic datalink network setup for applicable aircraft (_should_ in theory avoid the need to re-save the mission)
* **[Options]** New option to force-enable deck-crew for super-carriers on dedicated server.
* **[Mission Generation]** Enable Supercarrier's LSO & Airboss stations
* **[UX]** Default settings are now loaded from Default.zip
* **[Autoplanner]** Plan Air-to-Air Escorts for AWACS & Tankers
* **[Package Planning]** Ability to plan recovery tanker flights
* **[Modding]** Support for Bandit's cloud presets mod (v15)
* **[UX]** Reduce size of save-file by loading landmap data on the fly, which also implies no new campaign needs to be started to benefit from an updated landmap
* **[New Game Wizard]** Ability to save an edited faction during new game creation
* **[Options]** New option to make AI helicopters prefer vertical takeoff and landing
* **[Campaign Design/Mission Generation]** Introduction of "rebel zones" which randomly spawn units according to the campaign's definitions.
* **[Mission Generation]** Missile sites now fire at random times instead of all at the beginning of the mission
* **[Modding]** Support for CurrentHill's Chinese Asset Pack (v1.1.4)
* **[Modding]** Updated support for CurrentHill's Swedish Asset Pack (v1.1.0)
* **[Modding]** Support for CurrentHill's Russian Asset Pack (v1.2.0)
* **[Modding]** Support for CurrentHill's USA Asset Pack (v1.1.5)
* **[Modding]** Update CJS Super Hornet to 2.4.2
* **[Modding]** Support for Cowboy's E-7A Wedgetail mod (Supports EW Script Offensive Jamming)
* **[Modding]** Support for szcz's MiG-31BM (v2.0)
* **[Plugins]** Added initial AI support for EW Script 2.0
* **[Options]** Ability to configure certain forced-options via a file (WIP: https://github.com/dcs-retribution/dcs-retribution/issues/490).

## Fixes
* **[UI/UX]** A-10A flights can be edited again
* **[Mission Generation]** IADS bug sometimes triggering "no skynet usable units" error during mission generation
* **[New Game Wizard]** Campaign errors show a dialog again and avoid CTDs
* **[UI]** Landmap wasn't updating when switching to a different theater
* **[Mission Results Processor]** Squadrons of a sunken carrier are now disbanded
* **[Mission Generation]** Introduced option to switch alt-type to AMSL during mission generation to avoid helicopters wanting to submerge over certain parts of the sea.

# Retribution v1.3.1
#### Note: Re-save your missions in DCS' Mission Editor to avoid possible crashes due to datalink (usually the case when F-16C blk50s are used) when hosting missions on a dedicated server.

## Fixes
* **[UX]** Fix save-compatibility issue
* **[UX]** Avoid crash on startup due to incompatible save


# Retribution v1.3.0
#### Note: Re-save your missions in DCS' Mission Editor to avoid possible crashes due to datalink (usually the case when F-16C blk50s are used) when hosting missions on a dedicated server.

## Features/Improvements
* **[Engine]** Support for DCS v2.9.3.51704
* **[Package Planning]** Option to "Auto-Create" package
* **[Modding]** Custom weapons injection system (definition in aircraft's yaml file)
* **[Payload Editor]** Ability to save/back-up payloads
* **[Options]** New option in Settings: CAS engagement range (nmi)
* **[Options]** New option in Settings: Convert untasked OPFOR aircraft into client slots
* **[Options]** Split the **Disable idle aircraft at airfields** setting into **Disable untasked BLUFOR aircraft at airfields** and **Disable untasked OPFOR aircraft at airfields**
* **[Options]** Split off the **Automatic AWACS package planning** and **Automatic Theater tanker package planning** settings from **Automatic package planning behavior** so players can choose to have AWACS and theater tankers auto-planned, while managing everything else themselves
* **[Modding]** Updated support for Su-30 mod to V2.7.3 Beta
* **[Modding]** Updated support for Su-57 mod to build-04
* **[Modding]** Updated support for F-4B/C Phantom mod to 2.8.7.204
* **[Modding]** Updated Community A-4E-C mod version support to 2.2.0 release.
* **[Modding]** Added F/A-18E/F Super Hornet AI Tanker mod support (Chiller Juice Studios SuperBug Tanker AI version 1.4)
* **[Modding]** Added VSN Super Ã‰tendard mod support (v2.5.5)
* **[Modding]** Added F9F Panther mod support (version v2.8.7.101)
* **[Modding]** Updated Irondome support to IDF Assets Pack V1.1, adding support for the David's Sling
* **[Radios]** Added HF-FM band for AN/ARC-222
* **[Radios]** Ability to define preset channels for radios on squadron level (for human pilots only)
* **[Mission Planning]** Avoid helicopters being assigned as escort to planes and vice-versa
* **[Mission Planning]** Allow attack helicopters to escort other helicopters
* **[UI]** Allow changing waypoint names in FlightEdit's waypoints tab
* **[Waypoints]** Allow user to add navigation waypoints where possible without degrading to a custom flight-plan
* **[Campaign Management]** Improve squadron retreat logic to account for parking-slot sizes
* **[Autoplanner]** Support for auto-planning Air Assaults
* **[UI]** Improved frequency selector to support all modeled bands for every aircraft's intra-flight radio
* **[Options]** New options in Settings: Helicopter waypoint altitude (feet AGL) for combat & cruise waypoints
* **[Options]** New options in Settings: Spawn ground power trucks at ground starts in airbases/roadbases
* **[Options]** Option for hiding TGOs (with IADS roles) on MFD
* **[Plugins]** Splash Damage 2.1 with Clusters and Ship Radar effects.
* **[COMMs]** Aircraft-specific callsigns will now also be used.
* **[COMMs]** Ability to set a specific callsign to a flight.
* **[Mission Generator]** Channel terrain fix on exclusion zones, sea zones and inclusion zones
* **[Options]** Cheat-option for accessing Air Wing Config Dialog after campaign start (re-initializes turn if applied, thus plan your mission ___after___ making changes)
* **[Options]** Option to enable unlimited fuel for AI (player and non-player flights)
* **[Mission Generator]** F-15E Strike targets are automatically added as Mission Set 1 
* **[Mission Generator]** Set F-14's IP waypoint according to the flight-plan's ingress point
* **[Mission Generator]** Automatically de-spawn aircraft when arrival/divert is an off-map spawn
* **[Options]** Option to de-spawn AI flights in the air if their start-type was manually set to In-Flight
* **[Campaign Design]** Ability to add separate ground spawns for C-130 and other large aircraft to campaigns.
* **[Config]** Preference setting to use custom Liberation payloads instead of prioritizing Retribution's default
* **[Config]** Preference setting to configure the server-port on which Retribution's back-end will run
* **[Options]** Made AI jettisoning empty fuel tanks optional (disabled by default)
* **[Options]** Add option (so it can be disabled when fixed in DCS) to force air-starts (except for the slots that work) at Nevatim due to https://forum.dcs.world/topic/335545-29-nevatim-ramp-starts-still-bugged/
* **[Cheat]** Add cheat option to manually manage REDFOR's TGOs
* **[UX]** Buy/Replace TGOs for free before the campaign has started
* **[Data]** Ability to define "cruise" & "combat" altitudes for airplanes
* **[Options]** Option to randomize altitudes for flights with airplanes
* **[Options]** Options to configure/override maximum mission distance for airplanes & helicopters 

## Fixes
* **[Mission Generation]** Anti-ship strikes should use "group attack" in their attack-task
* **[New Game Wizard]** Faction selection overview doesn't update when inverting map
* **[New Game Wizard]** Aircraft mods are now handled better when they are disabled
* **[Payloads]** Added/Updated (missing) payloads
* **[Aircraft Tasking]** Revised aircraft tasking, filtering out incompatible tasks for several aircraft
* **[Data]** Corrected the class of the USS Samuel Chase from Logistics to LandingShip, in order to prevent it being spawned as part of AAA sites.
* **[Mission Generation]** Helicopters oscillating due to over-speeding
* **[Mission Generation]** Fix infinite loop when using "Fast-Forward to first contact"
* **[Capture Logic]** Release all parking slots when an airbase is captured
* **[Modding]** Swedish Military Assets Pack air defence presets are now correctly removed from the faction when the mod is disabled.
* **[Mission Generation]** Naval aircraft not always returning to carrier
* **[Mission Generation]** AI AirLift aircraft crashing into terrain due to insufficient waypoints
* **[Mission Generation]** Fix friendly AI shooting at fires on the front-line

# Retribution v1.2.1 (hotfix)

## Fixes
* **[Flight Plans]** SEAD Sweep not being auto-planned
* **[Modding]** Python-4 no longer overwrites AIM-9X
* **[Modding]** Restore original amount of pylons to F-16C when "ejecting" sufa mod

# Retribution v1.2.0

## Features/Improvements
* **[Preset Groups]** Add SA-2 with ZSU-23/57
* **[Campaign Design]** Ability to define almost all possible settings in the campaign's yaml file.
* **[Campaign Design]** Ability to add roadbases and/or ground spawns to campaigns.
* **[Campaign Design]** Ability to define SCENERY REMOVE OBJECTS ZONE triggers with the roadbase objects in campaign miz. This might not work reliably in multiplayer due to DCS issues. FARPs can be used to remove scenery objects in multiplayer.
* **[Options]** Implemented an option in settings to disable the above SCENERY REMOVE OBJECTS ZONE triggers.
* **[Campaign Management]** Improved squadron retreat logic at longer ranges.
* **[Options]** Ability to load & save your settings.
* **[Options]** Added a separate Doctrine page in settings with the following new options:
  * Minimum number of aircraft for autoplanner to plan OCA packages against 
  * Airbase threat range (nmi)
  * SEAD Sweep threat buffer distance (nmi)
  * SEAD Escort/Sweep threat buffer distance (nmi)
  * TARCAP threat buffer distance (nmi)
  * AEW&C threat buffer distance (nmi)
  * Theater tanker threat buffer distance (nmi)
* **[Options]** Improved the option to configure OPFOR autoplanner aggressiveness. The AI might now take even more risks and plan missions against defended targets.
* **[Options]** Added three new options in Settings:
  * Autoplanner plans refueling flights for Strike packages
  * Autoplanner plans refueling flights for OCA packages
  * Autoplanner plans refueling flights for DEAD packages
* **[UI]** Added fuel selector in flight's edit window.
* **[Plugins]** Expose Splash Damage's "game_messages" option and set its default to false.
* **[Mission Generation]** Improved AI SEAD capabilities, allowing for mixed loadouts using Decoys, ARMs & ASMs.
* **[Modding]** Support for A-7E Corsair II (presumed latest available version)
* **[Squadrons]** Added many new squadron's by Adecarcer
* **[Plugins]** Updated 'expl_table' in Splash Damage script.
* **[Mission Generation]** Also save kneeboards in txt-format, found under "kneeboards" within Retribution's installation folder after pressing take-off.
* **[Modding]** Support for SW mod v2.55
* **[Modding]** Support for Spanish & Australian Naval Assets v3.2.0 by desdemicabina
* **[Modding]** Support for Iron Dome v1.2 by IDF Mods Project
* **[New Game Wizard]** Re-organized generator options & show the regular settings menu instead of the limited "Difficulty & Automation" page.
* **[Campaign Management]** Ability to operate harriers from FOBs/FARPs for <ins>__human pilots only__</ins>. Please note that the autoplanner won't generate flights for harriers at FOBs/FARPs, which means you need to plan your missions manually.
* **[Mission Planning]** Allow NAV/REFUEL/DIVERT waypoints to be deleted without degrading to a custom flight-plan, also warning the user before actually degrading the flight-plan.
* **[Campaign Generation]** Split "full-strength start" from "squadron aircraft limits" option.
* **[Mission Generation]** General improvement w.r.t. DCS tasking, including a check for incompatible tasking.
* **[Mission Generation]** OCA-Runway flights will remain at altitude when using guided bombs.
* **[UX]** Added error message to indicate save-compatibility issues + fix to avoid total crash upon loading of last save.
* **[UI]** Improved parking space information in air wing configuration dialog.
* **[Squadrons]** Warning messages when opening up a squadron through the air wing dialog, indicating squadrons that potentially won't fit w.r.t. parking space.
* **[Squadrons Transfers]** Determine number of available parking slots more accurately w.r.t. squadron transfers, taking aircraft dimensions into account which should prevent forced air-starts.
* **[UX]** Allow usage of CTRL/SHIFT modifiers in ground unit transfer window.
* **[Campaign Design]** Ability to define "spawn-routes" for convoys, allowing them to start from the road without having to edit the mission
* **[Plugins]** Added "DCS Dismount" plugin.
* **[Plugins]** Added "EWR Jammer" plugin (only for humans, may change in the future).
* **[Campaign]** New campaign (Operation Desert Sabre) by Chimiste
* **[Plugins]** Updated CTLD to latest released version
* **[Options]** Renamed Maximum frontline length -> Maximum frontline width.
* **[Squadrons]** Add livery selector in Squadron Dialog, allowing you to change the livery during the campaign.
* **[New Game Wizard]** Automatically invert factions when 'Invert Map' is selected.
* **[Flight Plans]** Added "SEAD Sweep" flight plan, which basically reintroduces the legacy "SEAD Escort" flight plan where the flight will engage whatever it can find without actually escorting the primary flight.
* **[Flight Plans]** Added SEAD capability to F-16A MLU and SEAD Escort & SEAD to F-16A. 
* **[Mission Generation]** Spawn unused helicopters or LHA-capable aircraft at helipads at FOBs
* **[Modding]** Support for F-15I Ra'am v1.0 by IDF Mods Project

## Fixes
* **[New Game Wizard]** Settings would not persist when going back to a previous page (obsolete due to overhaul).
* **[Mission Generation]** Unused aircraft are no longer claimed, fixing a bug where these aircraft would no longer be available after aborting the mission.
* **[Mission Generation]** Fixed (potential) bug in helipad assignments at FOBs/FARPs.
* **[Mission Generation]** Fix AI immediately returning to base when forced to air-start due to insufficient parking space.
* **[Modding]** Fixed a bug where F-16Ds were not correctly removed from the faction when the F-16I/F-16D mod was not selected
* **[UI]** Fixed F-16A MLU icon and banner.

# Retribution v1.1.1  (hotfix)

## Features/Improvements
* **[Modding]** Support for IDF Mod Project F-16I Sufa & F-16D v3.6 mod
* **[Modding]** Support for JAS-39 Gripen v1.8.5-beta mod

## Fixes
* **[Plugins]** Fix bug where changes to plugin options doesn't do anything.
* **[Campaign Management]** Fix bug in procurement when no squadrons are present.
* **[Layouts]** Fix edge-case bug layout's group size.
* **[Campaign Design]** Preset groups assigned to specific TGOs not working as intended.

# Retribution v1.1.0

## Features/Improvements
* **[Mission Generation]** Given a CAS flight was planned, delay ground force attack until first CAS flight is on station
* **[Mission Generation]** Add option to switch ATFLIR to LITENING automatically for ground based F/A-18C flights
* **[Mission Generation]** Add option to configure OPFOR autoplanner aggressiveness and have the AI take risks and plan missions against defended targets
* **[Mission Generation]** Add option to configure the desired tanker on-station time in settings
* **[Mission Generation]** Reserve GUARD frequency on VHF/UHF
* **[Mission Generation]** Randomization in radio frequency allocation
* **[Mission Generation]** Configurable number of Combined Arms slots
* **[Mission Generation]** Enable spectating & F11 free camera when the "Allow external views" option is selected
* **[Cheat Menu]** Option to instantly transfer squadrons across bases.
* **[Modding]** Support for IDF Mod Project F-16I Sufa & F-16D v3.2 mod
* **[Modding]** Support for F/A-18E/F/G mod version 2.1
* **[Modding]** Support for Swedish Military Assets for DCS by Currenthill Version 1.10
* **[UI]** Add selectable units in faction overview during campaign generation.
* **[UI]** Add button to rename pilots in Air Wing's Squadron dialog.
* **[UI]** Add clone buttons for flights & packages.
* **[UI]** Editing of flight's custom name.
* **[UI]** Introduce custom names for packages (purely for organizational purposes).
* **[UI]** Configurable UHF frequency (225-400MHz) for Packages, Carriers, LHAs, FOBs & FARPs.
* **[UI]** Configurable Intra-Flight frequency for Flights.
* **[UI]** Configurable TACAN for Carriers, LHAs & Tankers.
* **[UI]** Configurable ICLS for capable Carriers & LHAs.
* **[UI]** Configurable LINK4 for Carriers.
* **[Kneeboard]** Show package information in Support page
* **[Kneeboard]** Show extra weather information on 'Mission info' page
* **[Kneeboard]** Show BRC in 'RWY' column for aircraft carriers on 'Mission info' page
* **[Campaign Design]** Ability to define designated CTLD zones for Control Points (Airbases & FOBs/FARPs)
* **[Campaign Design]** Ability to define preset groups for specific TGOs, given the preset group is accessible for the faction and the task matches.
* **[Campaign Management]** Additional options for automated budget management.
* **[Campaign Management]** New options to allow more control of randomized flight sizes (applicable for BARCAP/CAS/OCA/ANTI-SHIP).
* **[Plugins]** Updated Splash Damage script to v2.0 by RotorOps.
* **[Mission Generation]** Improvements to DEAD & STRIKE flights, allowing AI to handle a larger variety of weapons.
* **[Campaign]** New campaign (1968 Yankee Station) by Adecarcer

## Fixes
* **[UI]** Removed deprecated options
* **[UI]** Add missing icon & banner for C130 Hercules mod
* **[Mission Generation]** Avoid aircraft from being assigned to helicopter parking spots, resulting into air starts that usually crash.
* **[Mission Generation]** Use stacking algorithm to create vertical separation between flights spawning mid-mission over their departure, usually resulting into mid-air collisions.
* **[Mission Generation]** Fixed all callsigns being "Enfield 1-1" on dedicated servers.
* **[Mission Generation]** Fixed AI ferry flights for helicopters when transferring to a FOB/FARP.
* **[Mission Generation]** Fixed 'Uninitialized flight' exception when adding flights after aborted take-off.
* **[Modding]** Fixed conflicts caused by HDS units
* **[UX]** Gracefully handle corrupted preferences file.
* **[Mission Generation]** Aircraft not using decoys during SEAD.

# Retribution v1.0.1 (hotfix)
* **[Mission Generation]** Fix serialization issue when STRIKE flight has no escorts

# Retribution v1.0.0

## Features/Improvements
* **[Engine]** Support for DCS v2.8.1.34437.
* **[Briefing]** Add tanker info to mission briefing
* **[Campaign]** Add 5 new campaigns by Oscar Juliet from WRL
* **[Campaign]** Add ability to define livery overrides also for ground/naval units
* **[Data]** Added data to support C-47 Skytrain.
* **[Data]** Added data to support F-16A MLU.
* **[Data]** Added data to support KS-19 & SON-9, including support for "AAA Site" layout.
* **[Mission Generation]** Add option to configure the maximum front-line length in settings
* **[Mission Generation]** Use Escort & SEAD tasks for Escort & SEAD Escort flights
* **[Mission Generation]** Variable flight-size (2/3/4-ship) for 
BAI/ANTISHIP/DEAD/STRIKE/BARCAP/CAS/OCA/AIR-ASSAULT (main) missions
* **[Mission Generation]** Add option to only generate night missions
* **[Modding]** Support for F-15D 'Baz' mod version 1.0
* **[Modding]** Support for Su-30 mod version 2.01B
* **[Modding]** Support for A-6A Intruder version 2.7.5.01
* **[Modding]** Support for F-4B Phantom II mod version v2.7.10.02, patch 2022.10.02
* **[Modding]** Support for F-100 Super Sabre mod versions v2.7.18.01 & 2.7.18.30765 and patch 20.10.22
* **[Modding]** Support for F-105 mod version 2.7.12.23x
* **[Modding]** Support IDF Mod Project F-16I Sufa & F-16D v2.2 mod
* **[Modding]** Support for F-84G mod version 2.5.7.01
* **[Modding]** Updated F-104 mod version support to 2.7.11.222.01
* **[Modding]** Updated Community A-4E-C mod version support to 2.1.0 release.
* **[UI]** Add livery selector to Air Wing Configurator's squadrons.
* **[Performance]** Added performance option: Maximum front-line unit supply per control point.
* **[Performance]** Added performance option: Disable convoys.
* **[Performance]** Added performance option: Front-line troops prefer roads.
* **[Performance]** Added performance option: Disable idle aircraft at airfields.
* **[Squadrons]** Squadron pilot limits enabled by default.
* **[UI]** Add livery selector to Air Wing Configurator's squadrons.

## Fixes

* **[Mission Generation]** Fixed issue where aircraft carriers would return after being killed.
* **[Mission Generation]** Kneeboard STRIKE coordinates would sometimes get clipped when not fitting.
* **[UI]** Fix exception when trying to add a waypoints to a flightplan.


# Liberation:
## Features/Improvements

* **[Data]** Added support for the ARA Veinticinco de Mayo.
* **[Data]** Changed display name of the AI-only F-15E Strike Eagle for clarity.
* **[Flight Planning]** Improved IP selection for targets that are near the center of a threat zone.
* **[Flight Planning]** Moved CAS ingress point off the front line so that the AI begins their target search earlier.
* **[Flight Planning]** Loadouts and aircraft properties can now be set per-flight member. Warning: AI flights should not use mixed loadouts.
* **[Flight Planning]** Laser codes that are pre-assigned to weapons at mission start can now be chosen from a list in the loadout UI. This does not affect the aircraft's TGP, just the weapons. Currently only implemented for the F-15E S4+ and F-16C.
* **[Mission Generation]** Configured target and initial points for F-15E S4+.
* **[Modding]** Factions can now specify the ship type to be used for cargo shipping. The Handy Wind will be used by default, but WW2 factions can pick something more appropriate.
* **[Modding]** Unit variants can now set a display name separate from their ID.
* **[UI]** An error will be displayed when invalid fast-forward options are selected rather than beginning a never ending simulation.
* **[UI]** Added cheats for instantly repairing and destroying runways.
* **[UI]** Improved usability of the flight properties UI. It now shows human-readable names and uses more appropriate UI elements.
* **[UI]** The map now shows the real front line bounds.

## Fixes

* **[Campaign]** Fixed error when canceling squadron transfer if the current location would be exactly full.
* **[Data]** Fixed the class of the Samuel Chase so it can't be picked for a AAA or SHORAD site.
* **[Data]** Allow CH-47D, CH-53E and UH-60A to operate from carriers and LHAs.
* **[Data]** Added the F-15E's LANTIRN to the list of known targeting pods. Player F-15E flight with TGPs will now be assigned laser codes.
* **[Flight Planning]** Patrolling flight plans (CAS, CAP, refueling, etc) now handle TOT offsets.
* **[Mission Generation]** Restored previous AI behavior for anti-ship missions. A DCS update caused only a single aircraft in a flight to attack. The full flight will now attack like they used to.
* **[Mission Generation]** Fix generation of OCA Runway missions to allow LGBs to be used.
* **[Mission Generation]** Fixed AI flights flying far too slowly toward NAV points.
* **[Mission Generation]** Fixed "division by zero" error on mission generation when a flight has an "In-Flight" start type and starts on top of a mission waypoint.
* **[Modding]** Unit variants can now actually override base unit type properties.
* **[Plugins]** Fixed Lua errors in Skynet plugin that would occur whenever one coalition had no IADS nodes.
* **[UI]** Fixed deleting waypoints in custom flight plans deleting the wrong waypoint.
* **[UI]** Fixed flight properties UI to support F-15E S4+ laser codes.
* **[UI]** Fixed UI bug where altering an "ahead of package" TOT offset would change the offset back to a "behind pacakge" offset.
* **[UI]** Fixed bug where changing TOT offsets could result in flight startup times that are in the past.
* **[UI]** Flight plan paths are now drawn behind all other map elements, fixing rare cases where they could prevent other UI elements from being clickable.

# 8.1.0

Saves from 8.0.0 are compatible with 8.1.0

## Features/Improvements

* **[Engine]** Support for DCS 2.8.6.41363, including F-15E support.
* **[UI]** Flight loadout/properties tab is now scrollable.

## Fixes

* **[Campaign]** Fixed liveries for premade squadrons all being off-by-one.
* **[UI]** Fixed numbering of waypoints in the map and flight dialog (first waypoint is now 0 rather than 1).

# 8.0.0

Saves from 7.x are not compatible with 8.0.

## Features/Improvements

* **[Engine]** Support for DCS 2.8.6.41066, including the new Sinai map.
* **[UI]** Limited size of overfull airbase display and added scrollbar.
* **[UI]** Waypoint altitudes can be edited in Waypoints tab of Edit Flight window.
* **[UI]** Moved air wing and transfer menus to the toolbar to improve UI fit on low resolution displays.
* **[UI]** Added basic game over dialog.

## Fixes

* **[Campaign]** Fix bug introduced in 7.0 where map strike target deaths are no longer tracked.
* **[Mission Generation]** Fix crash during mission generation caused by out of date DCS data for the Gazelle.
* **[Mission Generation]** Fix crash during mission generation when DCS beacon data is inconsistent.

# 7.1.0

Saves from 7.0.0 are compatible with 7.1.0

## Features/Improvements

* **[Factions]** Replaced Patriot STRs "EWRs" with AN/FPS-117 for blue factions 1980 or newer.
* **[Mission Generation]** Added option to prevent scud and V2 sites from firing at the start of the mission.
* **[Mission Planning]** Per-flight TOT offsets can now be set in the flight details UI. This allows individual flights to be scheduled ahead of or behind the rest of the package.
* **[UI]** Waypoint altitudes can be edited in Waypoints tab of Edit Flight window.
* **[UI]** Parking capacity of each squadron's base is now shown during air wing configuration to avoid overcrowding bases when beginning the game with full squadrons.

## Fixes

* **[Mission Planning]** BAI is once again plannable against missile sites and coastal defense batteries.
* **[UI]** Fixed formatting of departure time in flight details dialog.

# 7.0.0

Saves from 6.x are not compatible with 7.0.

## Features/Improvements

* **[Engine]** Support for DCS 2.8.3.37556.
* **[Engine]** Saved games are now a zip file of save assets for easier bug reporting. The new extension is .liberation.zip. Drag and drop that file into bug reports.
* **[Campaign]** Added options to limit squadron sizes and to begin all squadrons at maximum strength. Maximum squadron size is defined during air wing configuration with default values provided by the campaign.
* **[Campaign]** Added handling for more DCS death events. This probably does not catch any deaths that weren't previously tracked, but it should record them sooner, which will improve results for game crashes or other early exits.
* **[Campaign AI]** The campaign AI now prefers fulfilling missions with squadrons which have a matching primary task. Previously distance from target held a stronger influence than task preference. Primary tasks for squadrons are set by campaign designers but are user-configurable.
* **[Flight Planning]** Package TOT and composition can be modified after advancing time in Liberation.
* **[Mission Generation]** Units on the front line are now hidden on MFDs.
* **[Mission Generation]** Preset radio channels will now be configured for both A-10C modules.
* **[Mission Generation]** The A-10C II now uses separate radios for inter- and intra-flight comms (similar to other modern aircraft).
* **[Mission Generation]** Wind speeds no longer follow a uniform distribution. Median wind speeds are now much lower and the standard deviation has been reduced considerably at altitude but increased somewhat at MSL.
* **[Mission Generation]** Improved task generation for SEAD flights carrying TALDs.
* **[Mission Generation]** Added task timeout for SEAD flights with TALDs to prevent AI from overflying the target.
* **[Modding]** Updated Community A-4E-C mod version support to 2.1.0 release.
* **[Modding]** Add support for VSN F-4B and F-4C mod.
* **[Modding]** Aircraft task capabilities and preferred aircraft for each task are now moddable in the aircraft unit yaml files. Each aircraft has a weight per task. Higher weights are given higher preference.
* **[Modding]** The `mission_types` field in squadron files has been removed. Squadron task capability is now determined by airframe, and the auto-assignable list has always been overridden by the campaign settings.
* **[Modding]** Wind speed generation inputs are now moddable. See https://dcs-liberation.rtfd.io/en/latest/modding/weather.html.
* **[New Game Wizard]** Choices for some options will be remembered for the next new game. Not all settings will be preserved, as many are campaign dependent.
* **[New Game Wizard]** Lua plugins can now be set while creating a new game.
* **[New Game Wizard]** Squadrons can be directly replaced with a preset during air wing configuration rather than needing to remove and create a new squadron.
* **[New Game Wizard]** Squadron liveries can now be selected during air wing configuration.
* **[Squadrons]** Squadron-specific mission capability lists no longer restrict players from assigning missions outside the squadron's preferences.
* **[New Game Wizard]** Squadrons can be directly replaced with a preset during air wing configuration rather than needing to remove and create a new squadron.
* **[UI]** The orientation of objects like SAMs, EWRs, garrisons, and ships can now be manually adjusted.

## Fixes

* **[Campaign]** Fixed a longstanding bug where oversized airlifts could corrupt a save with empty convoys.
* **[Campaign]** Aircraft with built-in TGPs but without an external pod will no longer degrade automatic loadouts to iron bombs.
* **[Engine]** Fixed crash in startup caused by a corrupted Liberation preferences file.
* **[Flight Planning]** AEW&C missions are now plannable over FOBs and LHAs.
* **[Flight Planning]** BAI is no longer plannable against buildings.
* **[Modding]** Fixed an issue where Falklands campaigns created or edited with new versions of DCS could not be loaded.
* **[Modding]** Fixed decoding of campaign yaml files to use UTF-8 rather than the system locale's default. It's now possible to use "Bf 109 K-4 KurfÃ¼rst" as a preferred aircraft type.
* **[Mission Generation]** Planes will no longer spawn in helipads that are not also designated for fixed wing parking.
* **[Mission Generation]** Potentially an issue where ground war planning game state could become corrupted, preventing mission generation.
* **[Mission Generation]** Refueling tasks will now only be created for flights that have a tanker in their package.
* **[Mission Generation]** Fixed missing Tanker task on recovery tanker missions.
* **[UI]** Fixed error when resetting air wing configuration during game setup.
* **[UI]** Fixed flight plan recreation when changing mission type with "Recreate as" flight options.
* **[UI]** Fixed failure to launch UI when Liberation persistent preferences file was corrupt.


# 6.1.1

## Fixes

* **[Data]** Fixed unit ID for the KS-19 AAA. KS-19 would not previously generate correctly in missions. A new game is required for this fix to take effect.
* **[Flight Planning]** Automatic flight planning will no longer accidentally plan a recovery tanker instead of a theater refueling package. This fixes a potential crash during mission generation when opfor plans a refueling task at a sunk carrier. You'll need to skip the current turn to force opfor to replan their flights to get the fix.
* **[Mission Generation]** Using heliports (airports without any runways) will no longer cause mission generation to fail.

# 6.1.0

Saves from 6.0.0 are compatible with 6.1.0

## Features/Improvements

* **[Factions]** Defaulted bluefor modern to use Georgian and Ukrainian liveries for Russian aircraft.
* **[Factions]** Added Peru.
* **[Modding]** Added support for the HMS Ariadne, Achilles, and Castle class.

## Fixes

* **[Flight Planning]** Fixes CAS flights not having landing waypoints.
* **[Squadrons]** Fixed the livery for the VF-33 F-14A squadron.
* **[UI]** Fixed an issue where manual submit of mission results did not end the mission correctly.

# 6.0.0

Saves from 5.x are not compatible with 6.0.

## Features/Improvements

* **[Engine]** Support for DCS 2.8.0.33006.
* **[Factions]** Updated the Faction file structure. Older custom faction files will not work correctly and have to be updated to the new structure.
* **[Flight Planning]** Added preset formations for different flight types at hold, join, ingress, and split waypoints. Air to Air flights will tend toward line-abreast and spread-four formations. Air to ground flights will tend towards trail formation.
* **[Flight Planning]** Added the ability to plan tankers for recovery on package flights. This mission type will not be planned automatically.
* **[Flight Planning]** Air to Ground flights now have ECM enabled on lock at the join point, and SEAD/DEAD also have ECM enabled on detection and lock at ingress.
* **[Flight Planning]** AWACS flightplan changed from orbit to a racetrack to reduce data link disconnects which were caused by blind spots as a result of the bank angle. 
* **[Flight Planning]** Added a new helo mission type: AirAssault which can be used to load and transport infantry troops from a pickup zone or a carrier to an enemy CP to capture it.
* **[Flight Planning]** Improved the Airlift mission type so that it now can be enforced within the unit transfer dialog and implemented CTLD support. This allows user to spawn sling loadable crates at the pickup location and fly transport flights.
* **[Mission Generation]** Added an option to fast-forward mission generation until the point of first contact (WIP).
* **[Mission Generation]** Added performance option to not cull IADS when culling would affect how mission is played at target area.
* **[Mission Generation]** Reworked the ground object generation which now uses a new layout system
* **[Mission Generation]** Added information about the modulation (AM/FM) of the assigned frequencies to the kneeboard and assign AM modulation instead of FM for JTAC.
* **[Mission Generation]** Added ice halos.
* **[Mission Generation]** Adjusted wind speeds. Wind speeds at high altitude are generally higher now.
* **[Mission Generation]** Added turbulence. Higher in Summer and Winter, also higher at day time than at nighttime.
* **[Modding]** Updated UH-60L mod version support to 1.3.1
* **[Modding]** Updated the High Digit SAMs implementation and added the HQ-2 as well as the upgraded SA-2 and SA-3 Launchers from the mod. Threat range circles will now also be displayed correctly.
* **[Modding]** Theater information such as climate properties is now moddable.
* **[Modding]** Allow campaign designers to define default values for the economy settings (starting budget and multiplier).
* **[Modding]** Campaigns can now optionally define their start time by including a time in the `recommended_start_date` field. There is not currently a way to override the start time in the UI.
* **[Plugins]** Allow full support of the SkynetIADS plugin with all advanced features (connection nodes, power sources, command centers) if campaign supports it.
* **[Plugins]** Added support for the CTLD script by ciribob with many possible customization options and updated the JTAC Autolase to the CTLD included script.
* **[UI]** Added options to the loadout editor for setting properties such as HMD choice.
* **[UI]** Added separate images for the different carrier types.
* **[UI]** Add Accept/Reset buttons to Air Wing Configurator screen.

## Fixes

* **[Engine]** Fixed issue that prevented some weapon types like torpedoes from being recognized.
* **[Flight Planning]** Fixed a miscalculation of waypoint TOTs that would require time travel.
* **[Loadouts]** Improved the range of the F-16 CAS loadout by adding bags.
* **[Mission Generation]** AAA ground units now spawn correctly at the frontline
* **[Mission Generation]** Fixed SA-13 incorrectly created as SA-8 Loading Unit which will not be spawned in the generated mission.
* **[Mission Generation]** Fixed adding additional mission types for a squadron causing error messages when the mission type is not supported by the aircraft type by default
* **[Mission Generation]** Fixed an issue where SEAD/DEAD/BAI flights fired all missiles / bombs against a single unit in a group instead of targeting the whole group.
* **[Mission Generation]** Fixed an issue which generated the helipads at FARPs incorrectly and placed the helicopters within each other.
* **[Mission Generation]** Fixed an issue with SEAD missions flown by the AI when using the Skynet Plugin and anti-radiation missiles (ARM). The AI now correctly engages the SAM when it comes alive instead of diving into it.
* **[Mission Generation]** Fixed generation issue that would cause AI helicopters to get stuck after taking off from a FARP.
* **[Mission Generation]** Fixed mission scripting error caused by control points with apostrophes in their names, such as Tha'lah.
* **[Modding]** Campaigns that used quad zones for scenery targets will no longer load. Only circular zones were ever supported, but an implementation quirk allowed them to load in a way that would misbehave. A "No white triggerzones found" message during campaign generation is the sign of a broken campaign.
* **[Modding]** Loadouts with invalid weapons (typically new DCS weapons not yet available in Liberation) will be ignored rather than causing an error.
* **[Squadrons]** Fixed issue in air wing configuration that would allow squadrons to be created with no home base if no base was available.
* **[Squadrons]** Helicopter squadrons can no longer be assigned to FOBs that are not FARPs.
* **[UI]** Add vanilla theme weather and time of day icons
* **[UI]** Disable player slots for non-flyable aircraft.
* **[UI]** Fixed and issue where the liberation main exe was still running after application close.

# 5.2.0

Saves from 5.1.0 are compatible with 5.2.0

## Features/Improvements

* **[Engine]** Support for DCS 2.7.11.21408, including the new Apache AH-64D and the Syria map extension
* **[Mission Generation]** Improved FARP Helipad handling and creation (now includes windsocks)
* **[Modding]** Add UH-60L mod support
* **[Modding]** Updated Community A-4E-C mod version support to 2.0.0 release. Version 1.4.2 is no longer compatible, unless the mod default loadouts are deleted/modified.
* **[Modding]** Updated JAS-39-C mod support for v1.8.0-beta
* **[Campaign]** Peace Spring, Vectron's Claw, Vegas Nerve, Scenic Route 2 campaign update
* **[Campaign]** Added Tripoint Hostility campaign by Fuzzle
* **[Campaign]** Add 3 new campaigns from Sith1144

## Fixes

* **[Mission Generation]** Fixed incorrect SA-5 and NASAMS threat range when TR destroyed. It will not count as threat anymore when the TR is dead.
* **[Mission Generation]** Fixed "Max Threat Range" error
* **[Mission Generation]** Fix unculled zones not updating when needed
* **[Mission Planner]** Now allows squadron transfers to control points where the number of free slots matches exactly the expected size of the transferring squadron next turn.
* **[Data]** Removed Fw 190 A-8 and D-9 from Germany 1940 and 1942 faction list for historical accuracy.
* **[Data]** Updated Loadouts for Tornado GR4, F-15E and F-16C
* **[Data]** Corrected some unit data
* **[UI]** Fixed various UI issues (for example Scaling and HighDPI)
* **[UI]** Typhoon GR4 and IDS images

# 5.1.0

Saves from 5.0.0 are compatible with 5.1.0

## Features/Improvements

* **[Engine]** Support for DCS 2.7.9.17830 and newer, including the HTS and ECM pod.
* **[Campaign]** Add option to manually add and remove squadrons and different aircraft type in the new game wizard / air wing configuration dialog.
* **[Mission Generation]** Add Option to enforce the Easy Communication setting for the mission
* **[Mission Generation]** Add Option to select between only night missions, day missions or any time (default).
* **[Modding]** Add F-104 mod support

## Fixes

* **[Campaign]** Fixed some minor issues in campaigns which generated error messages in the log.
* **[Campaign]** Changed the way how map object / scenery kills where tracked. This fixes issues with kill recognition after map updates from ED which change the object ids and therefore prevent correct kill recognition.
* **[Mission Generation]** Fixed incorrect radio specification for the AN/ARC-222.
* **[Mission Generation]** Fixed mission scripting error when using a dedicated server.
* **[Mission Generation]** Fixed an issue where empty convoys lead to an index error when a point capture made a pending transfer of units not completable anymore.
* **[Mission Generation]** Corrected Viggen FR22 & FR24 preset channels for the DCS 2.7.9 update
* **[Mission Generation]** Fixed the SA-5 Generator to use the P-19 FlatFace SR as a Fallback radar if the faction does not have access to the TinShield SR.
* **[UI]** Enable / Disable the settings, save and stats actions if no game is loaded to prevent an error as these functions can only be used on a valid game.
* **[UI]** Added missing icons for Tornado GR4, and Tornado IDS.

# 5.0.0

Saves from 4.x are not compatible with 5.0.

## Features/Improvements

* **[Campaign]** Weather! Theaters now experience weather that is more realistic for the region and its current season. For example, Persian Gulf will have very hot, sunny summers and Marianas will experience lots of rain during fall. These changes affect pressure, temperature, clouds and precipitation. Additionally, temperature will drop during the night, by an amount that is somewhat realistic for the region.
* **[Campaign]** Weapon data such as fallbacks and introduction years is now moddable. Due to the new architecture to support this, the old data was not automatically migrated.
* **[Campaign]** Era-restricted loadouts will now skip LGBs when no TGP is available in the loadout. This only applies to default loadouts; buddy-lasing can be coordinated with custom loadouts.
* **[Campaign]** FOBs control point can have FARP/helipad slot and host helicopters. To enable this feature on a FOB, add "Invisible FARP" statics objects near the FOB location in the campaign definition file.
* **[Campaign]** Squadrons now have a home base and will not operate out of other bases. See https://github.com/dcs-liberation/dcs_liberation/issues/1145 for status.
* **[Campaign]** Aircraft now belong to squadrons rather than bases to support squadron location transfers.
* **[Campaign]** Skipped turns are no longer counted as defeats on front lines.
* **[Campaign AI]** Overhauled campaign AI target prioritization.
* **[Campaign AI]** Player front line stances can now be automated. Improved stance selection for AI.
* **[Campaign AI]** Reworked layout of hold, join, split, and ingress points. Should result in much shorter flight plans in general while still maintaining safe join/split/hold points.
* **[Campaign AI]** Auto-planning mission range limits are now specified per-aircraft. On average this means that longer range missions will now be plannable. The limit only accounts for the direct distance to the target, not the path taken.
* **[Campaign AI]** Transport aircraft will now be bought only if necessary at control points which can produce ground units and are capable to operate transport aircraft.
* **[Campaign AI]** Aircraft will now only be automatically purchased or assigned at appropriate bases. Naval aircraft will default to only operating from carriers, Harriers will default to LHAs and shore bases, helicopters will operate from anywhere. This can be customized per-squadron.
* **[Engine]** Support for DCS 2.7.7.14727 and newer, including support for F-16 CBU-105s, SA-5s, and the Forrestal.
* **[Kneeboard]** Minimum required fuel estimates have been added to the kneeboard for aircraft with supporting data (currently only the Hornet and Viper).
* **[Kneeboard]** QNH (pressure MSL) and temperature have been added to the kneeboard.
* **[Mission Generation]** EWRs are now also headed towards the center of the conflict
* **[Mission Generation]** FACs can now use FC3 compatible laser codes. Note that this setting is global, not per FAC.
* **[Modding]** Can now install custom campaigns to <DCS saved games>/Liberation/Campaigns instead of the Liberation install directory.
* **[Modding]** Campaigns can now define a default start date.
* **[Modding]** Campaigns now specify the squadrons that are present in the campaign, their roles, and their starting bases. Players can customize this at game start but the campaign will choose the defaults.
* **[New Game Wizard]** Can now customize the player's air wing before campaign start to disable, relocate, or rename squadrons.
* **[Plugins]** Updated SkynetIADS to 2.4.0 (adds SA-5 support).
* **[UI]** Sell Button for aircraft will be disabled if there are no units available to be sold or all are already assigned to a mission
* **[UI]** Enemy aircraft inventory now viewable in the air wing menu.

## Fixes

* **[Campaign]** Naval control points will no longer claim ground objectives during campaign generation and prevent them from spawning.
* **[Campaign]** Units aboard sunk cargo ships will now have their losses tracked properly.
* **[Mission Generation]** Mission results and other files will now be opened with enforced utf-8 encoding to prevent an issue where destroyed ground units were untracked because of special characters in their names.
* **[Mission Generation]** Fixed generation of landing waypoints so that the AI obeys them.
* **[Mission Generation]** AI carrier aircraft with a start time of T+0 will now start at T+1s to avoid traffic jams.
* **[Mission Generation]** Fixed cases of unused aircraft not being spawned at airfields as soon as any airport filled up.
* **[Mission Generation]** Fixed cases with multiple client flights of the same airframe all received the same preset channels.
* **[Mission Generation]** F-14A is now generated with stored alignment.
* **[Mission Generation]** Su-33s set to cold or warm start on the Kuznetsov will always be generated as runway starts to avoid the AI getting stuck.
* **[Mission Generation]** Fixed AI not receiving anti-ship tasks against carriers and LHAs.
* **[Mods]** Fixed broken A-4 support causing no weapons to be available.
* **[UI]** Selling of Units is now visible again in the UI dialog and shows the correct amount of sold units
* **[UI]** Fixed bug where an incompatible campaign could be generated if no action is taken on the campaign selection screen.

# 4.1.1

Saves from 4.1.0 are compatible with 4.1.1.

## Fixes

* **[Campaign]** Fixed broken support for Mariana Islands map.
* **[Mission Generation]** Fix SAM sites pointing towards the center of the conflict.
* **[Flight Planning]** No longer using Su-34 for CAP missions.

# 4.1.0

Saves from 4.0.0 are compatible with 4.1.0.

## Features/Improvements

* **[Campaign]** Air defense sites now generate a fixed number of launchers per type.
* **[Campaign]** Added support for Mariana Islands map.
* **[Campaign AI]** Adjustments to aircraft selection priorities for most mission types.
* **[Engine]** Support for DCS 2.7.4.9632 and newer, including the Marianas map, F-16 JSOWs, NASAMS, and Tin Shield EWR.
* **[Flight Planning]** CAP patrol altitudes are now set per-aircraft. By default the altitude will be set based on the aircraft's maximum speed.
* **[Flight Planning]** CAP patrol speeds are now set per-aircraft to be more suitable/sensible. By default the speed will be set based on the aircraft's maximum speed.
* **[Mission Generation]** Improvements for better support of the Skynet Plugin and long range SAMs are now acting as EWR
* **[Mission Generation]** SAM sites are now headed towards the center of the conflict
* **[Mods]** Support for latest version of Gripen mod. In-progress campaigns may need to re-plan Gripen flights to pick up updated loadouts.
* **[Plugins]** Increased time JTAC Autolase messages stay visible on the UI.
* **[Plugins]** Updated SkynetIADS to 2.2.0 (adds NASAMS support).  
* **[UI]** Added ability to take notes and have those notes appear as a kneeboard page.
* **[UI]** Hovering over the weather information now dispalys the cloud base (meters and feet).
* **[UI]** Google search link added to unit information when there is no information provided.
* **[UI]** Control point name displayed with ground object group name on map.
* **[UI]** Buy or Replace will now show the correct price for generated ground objects like sams.
* **[UI]** Improved logging for frontline movement to be more descriptive about what happened and why.
* **[UI]** Brought ruler map module into source, which should fix file integrity issues with the module.

## Fixes

* **[Campaign]** Fixed the Silkworm generator to include launchers and not all radars.
* **[Data]** Fixed Introduction dates for targeting pods (ATFLIR and LITENING were both a few years too early).
* **[Data]** Removed SA-10 from Syria 2011 faction.
* **[Economy]** EWRs can now be bought and sold for the correct price and can no longer be used to generate money
* **[Flight Planning]** Helicopters are now correctly identified, and will fly ingress/CAS/BAI/egress and similar at low altitude.
* **[Flight Planning]** Fixed potential issue with angles > 360Â° or < 0Â° being generated when summing two angles.
* **[Mission Generation]** The lua data for other plugins is now generated correctly
* **[Mission Generation]** Fixed problem with opfor planning missions against sold ground objects like SAMs
* **[Mission Generation]** The legacy always-available tanker option no longer prevents mission creation.
* **[Mission Generation]** Prevent the creation of a transfer order with 0 units for a rare situtation when a point was captured.
* **[Mission Generation]** Planned transfers which will be impossible after a base capture will no longer prevent the mission result submit.
* **[Mission Generation]** Fix occasional KeyError preventing mission generation when all units of the same type in a convoy were killed.
* **[Mission Generation]** Fix for AAA Flak generator using Opel Blitz preventing the mission from being generated because duplicate unit names were used.
* **[Mission Generation]** Fixed a potential bug with laser code generation where it would generate invalid codes.  
* **[UI]** Statistics window tick marks are now always integers.
* **[UI]** Statistics window now shows the correct info for the turn
* **[UI]** Toggling custom loadout for an aircraft with no preset loadouts no longer breaks the flight.

# 4.0.0

Saves from 3.x are not compatible with 4.0.

## Features/Improvements

* **[Engine]** Support for DCS 2.7.2.7910.1 and newer, including Cyprus, F-16 JDAMs, and the Hind.
* **[Campaign]** Squadrons now (optionally, off by default) have a maximum size and killed pilots replenish at a limited rate.
* **[Campaign]** Added an option to disable levelling up of AI pilots.
* **[Campaign]** Added Russian Intervention 2015 campaign on Syria, for a small and somewhat realistic Russian COIN scenario.
* **[Campaign]** Added Operation Atilla campaign on Syria, for a reasonably large invasion of Cyprus scenario.
* **[Campaign AI]** AI will plan Tanker flights.
* **[Campaign AI]** Removed max distance for AEW&C auto planning.
* **[Economy]** Adjusted prices for aircraft to balance out some price inconsistencies.
* **[Factions]** Added more tankers to factions.
* **[Flight Planner]** Added ability to plan Tankers.
* **[Modding]** Campaign format version is now 7.0 to account for DCS map changes that made scenery strike targets incompatible with existing campaigns.
* **[Mods]** Added support for the Gripen mod.
* **[Mods]** Removes MB-339PAN support, as the mod is now deprecated and no longer works with DCS 2.7+.
* **[Mission Generation]** Added support for "Neutral Dot" label options.
* **[New Game Wizard]** Mods are now selected via checkboxes in the new game wizard, not as separate factions.
* **[UI]** Ctrl click and shift click now buy or sell 5 or 10 units respectively.
* **[UI]** Multiple waypoints can now be deleted simultaneously if multiple waypoints are selected.
* **[UI]** Carriers and LHAs now match the colour of airfields, and their destination icons are translucent.
* **[UI]** Updated intel box text for first turn.
* **[UI]** Base Capture Cheat is now usable at all bases and can also be used to transfer player-owned bases to OPFOR.
* **[UI]** Pass Turn button is relabled as "Begin Campaign" on Turn 0.  
* **[UI]** Added a ruler to the map.
* **[UI]** Liberation now saves games to `<DCS user directory>/Liberation/Saves` by default to declutter the main directory.

## Fixes

* **[Campaign AI]** Fix procurement for factions that lack some unit types.
* **[Campaign AI]** Fix auto purchase of aircraft for factions that have no transport aircraft.
* **[Campaign AI]** Fix refunding of pending aircraft purchases when a side has no factory available.  
* **[Mission Generation]** Fixed problem with mission load when control point name contained an apostrophe.
* **[Mission Generation]** Fixed EWR group names so they contribute to Skynet again.
* **[Mission Generation]** Fixed duplicate name error when generating convoys and cargo ships when creating manual transfers after loading a game.
* **[Mission Generation]** Fixed empty convoys not being disbanded when all units are killed/removed.
* **[Mission Generation]** Fixed player losing frontline progress when skipping from turn 0 to turn 1.
* **[Mission Generation]** Fixed issue where frontline would only search to the right for valid locations.
* **[UI]** Made non-interactive map elements less obstructive.
* **[UI]** Added support for Neutral Dot difficulty label
* **[UI]** Clear skies at night no longer described as "Sunny" by the weather widget.
* **[UI]** Removed ability to buy (useless) ground units at carriers and LHAs.
* **[UI]** Fixed enable/disable of buy/sell buttons.
* **[UI]** EWRs now appear in the custom waypoint list.

# 3.0.0

Saves from 2.5 are not compatible with 3.0.

## Features/Improvements

* **[Campaign]** Ground units can now be transferred by road, airlift, and cargo ship. See https://github.com/dcs-liberation/dcs_liberation/wiki/Unit-Transfers for more information.
* **[Campaign]** Ground units can no longer be sold. To move units to a new location, transfer them.
* **[Campaign]** Ground units must now be recruited at a base with a factory and transferred to their destination. When buying units in the UI, the purchase will automatically be fulfilled at the closest factory, and a transfer will be created on the next turn.
* **[Campaign]** Non-control point FOBs will no longer spawn.
* **[Campaign]** Added squadrons and pilots. See https://github.com/dcs-liberation/dcs_liberation/wiki/Squadrons-and-pilots for more information.
* **[Campaign]** Capturing a base now depopulates all of its attached objectives with units: air defenses, EWRs, ships, armor groups, etc. Buildings are captured.
* **[Campaign]** Ammunition Depots determine how many ground units can be deployed on the frontline by a control point.
* **[Campaign AI]** AI now considers Ju-88s for CAS, strike, and DEAD missions.
* **[Campaign AI]** AI planned AEW&C missions will now be scheduled ASAP.
* **[Campaign AI]** AI now considers the range to the SAM's threat zone rather than the range to the SAM itself when determining target priorities.
* **[Campaign AI]** Auto purchase of ground units will now maintain unit composition instead of buying randomly. The unit composition is predefined.
* **[Campaign AI]** Auto purchase will aim to purchase enough ground units to support the frontline, plus 30% reserve units.
* **[Campaign AI]** Auto purchase will now adjust its air/ground balance to favor whichever is under-funded.
* **[Flight Planner]** Desired mission length is now configurable (defaults to 60 minutes). A BARCAP will be planned every 30 minutes. Other packages will simply have their takeoffs spread out or compressed such that the last flight will take off around the mission end time.
* **[Flight Planner]** Flight plans now include bullseye waypoints.
* **[Flight Planner]** Differentiated SEAD and SEAD escort. SEAD is tasked with suppressing the package target, SEAD escort is tasked with protecting the package from all SAMs along its route.
* **[Flight Planner]** Planned airspeed increased to 0.85 mach for supersonic airframes and 85% of max speed for subsonic.
* **[Flight Planner]** Taxi time estimation for airfields increased from 5 minutes to 8 minutes.
* **[Flight Planner]** Reduce expected error margin for flight plans from 10% to 5%.
* **[Flight Planner]** SEAD flights are scheduled one minute ahead of the package's TOT so that they can suppress the site ahead of the strike.
* **[Flight Planner]** Automatic ATO generation for the player's coalition can now be disabled in the settings.
* **[Payloads]** AI flights for most air to ground mission types (CAS excluded) will have their guns emptied to prevent strafing fully armed and operational battle stations. Gun-reliant airframes like A-10s and warbirds will keep their bullets.
* **[Kneeboard]** ATC table overflow alleviated by wrapping long airfield names and splitting ATC frequency and channel into separate rows.
* **[UI]** Overhauled the map implementation. Now uses satellite imagery instead of low res map images. Display options have moved from the toolbar to panels in the map.
* **[UI]** Campaigns generated for an older or newer version of the game will now be marked as incompatible. They can still be played, but bugs may be present.
* **[UI]** DCS loadouts are now selectable in the loadout setup menu.
* **[UI]** Added global aircraft inventory view under Air Wing dialog.
* **[UI]** Base menu now shows information about ground unit deployment limits.
* **[Modding]** Campaigns now choose locations for factories to spawn.
* **[Modding]** Campaigns now choose locations for ammunition depots to spawn.
* **[Modding]** Campaigns now use map structures as strike targets.
* **[Modding]** Campaigns may now set *any* objective type to be a required spawn rather than random chance. Support for random objective generation was removed.
* **[Modding]** Campaigns may now place AAA objectives.
* **[Modding]** Can now install custom factions to <DCS saved games>/Liberation/Factions instead of the Liberation install directory.
* **[Performance Settings]** Added a settings to lower the number of smoke effects generated on frontlines. Lowered default settings for frontline smoke generators, so less smoke should be generated by default.
* **[Configuration]** Liberation preferences (DCS install and save game location) are now saved to `%LOCALAPPDATA%/DCSLiberation` to prevent needing to reconfigure each new install.
* **[Skynet]** Updated to 2.1.0.

## Fixes

* **[Campaign AI]** Fix purchase of aircraft by priority (the faction's list was being used as the priority list rather than the game's).
* **[Campaign AI]** Fixed bug causing AI to over-purchase cheap aircraft.
* **[Campaign AI]** Auto planner will no longer attempt to plan missions for which the faction has no compatible aircraft.
* **[Campaign AI]** Stop purchasing aircraft after the first unaffordable package to attempt to complete more packages rather than filling airfields with cheap escorts that will never be used.
* **[Campaign]** Fixed bug where offshore strike locations were being used to spawn ship objectives.
* **[Campaign]** EWR sites are now purchasable.
* **[Flight Planner]** AI strike flight plans now include the correct target actions for building groups.
* **[Flight Planner]** AI BAI/DEAD/SEAD flights now have tasks to attack all groups at the target location, not just the primary group (for multi-group SAM sites).
* **[Flight Planner]** Fixed some contexts where damaged runways would be used. Destroying a carrier will no longer break the game.

# 2.5.1

## Features/Improvements

* **[UI]** Engagement ranges are now displayed by default.
* **[UI]** Engagement range display generalized to work for all patrolling flight plans (BARCAP, TARCAP, and CAS).
* **[Flight Planner]** Front lines no longer project threat zones to avoid pushing BARCAPs back so much. TARCAPs will be forcibly planned but strike packages will not route around front lines even if it is reasonable to do so.

## Fixes

* **[Campaigns]** EWRs associated with a base will now only be generated near the base.
* **[Flight Planner]** Fixed error when generating AEW&C flight plans in campaigns with no front lines.

# 2.5.0

Saves from 2.4 are not compatible with 2.5.

## Features/Improvements

* **[Engine]** DCS 2.7 Support
* **[UI]** Improved FOB menu, added a custom banner, and do not display aircraft recruitment menu
* **[Flight Planner]** Added AEW&C missions. (by siKruger)
* **[Kneeboard]** Added dark kneeboard option (by GvonH)
* **[Campaigns]** Multiple EWR sites may now be generated, and EWR sites may be generated outside bases (by SnappyComebacks)
* **[Mission Generation]** Cloudy and rainy (but not thunderstorm) weather will use the cloud presets from DCS 2.7.
* **[Plugins]** Added LotATC export plugin (by drsoran)
* **[Plugins]** Added Splash Damage Plugin (by Wheelijoe)
* **[Loadouts]** Replaced Litening with ATFLIR for all default F/A-18C loadouts.

## Fixes

* **[Flight Planner]** Front lines now project threat zones, so TARCAP/escorts will not be pruned for flights near the front. Packages may also route around the front line when practical.
* **[Flight Planner]** Fixed error when planning BAI at SAMs with dead subgroups.
* **[Flight Planner]** Mig-19 was not allowed for CAS roles fixed
* **[Flight Planner]** Increased size of navigation planning area to avoid plannign failures with distant waypoints.
* **[Flight Planner]** Fixed UI refresh when unchecking the "default loadout" box in the loadout editor.
* **[Objective names]** Fixed typos in objective name : ARMADILLLO -> ARMADILLO (by SnappyComebacks)
* **[Payloads]** F-86 Sabre was missing a custom payload
* **[Payloads]** Added GAR-8 period restrictions (by Mustang-25)
* **[Campaign]** Date now progresses.
* **[Campaign]** Added game over message when a coalition runs out of functioning airbases.
* **[Mission Generation]** Fixed "invalid face handle" error in kneeboard generation that occurred on some machines.

## Regressions

* **[Mod Support]** Stopped support for 2.5.5 Rafale Mode, and removed factions that were using it
* **[Mod Support]** Su-57 mod support might be out of date

# 2.4.3

## Features/Improvements

* **[New Game Wizard]** Added the possibility to setup custom start date

## Fixes

* **[Mods]** Updated C-130J mod data to version 6.4
* **[Mods]** Updated F-22A mod to latest version

# 2.4.2

## Features/Improvements

* **[Factions]** Introduction dates and fallback weapons added for US, Russian, UK, and French weapons. Huge thanks to @TheCandianVendingMachine for the massive amount of data entry!
* **[Campaigns]** Added 1995 start dates.

## Fixes

* **[Economy]** Pending ground unit purchases will also be transferred when a connected base is captured.
* **[UI]** Fixed rounding of budget in recruitment menu.

# 2.4.1

## Fixes

* **[Units]** Fixed syntax error with the SH-60B payload file.
* **[Culling]** Missile sites generate reasonably sized non-cull zones rather than 100km ones.
* **[UI]** Budget display is also now rounded to 2 decimal places.
* **[UI]** Fixed some areas where the old, non-pretty name was displayed to users.

# 2.4.0

Saves from 2.3 are not compatible with 2.4.

## Highlights

* Improved flight plan generation to avoid loitering in or traveling through threatened areas when practical.
* Improved AI aircraft purchasing behavior.
* Era-restricted weapons (work in progress).
* Tons of UI polish.
* Rebalanced economy to keep opfor competitive over the course of the game.

## Features/Improvements

* **[Flight Planner]** Air-to-air and SEAD escorts will no longer be automatically planned for packages that are not in range of threats.
* **[Flight Planner]** Non-custom flight plans will now navigate around threat areas en route to the target area when practical.
* **[Flight Planner]** Flight plans along front lines now ensure that the race track start is closer to the departure airfield than the race track end.
* **[Campaign AI]** Auto-purchase now prefers airfields that are not within range of the enemy.
* **[Campaign AI]** Auto-purchase now prefers the best aircraft for the task, but will attempt to maintain some variety.
* **[Campaign AI]** Opfor now sells off odd aircraft since they're unlikely to be used.
* **[Campaign AI]** Multiple rounds of CAP will be planned (roughly 90 minutes of coverage). Default starting budget has increased to account for the increased need for aircraft.
* **[Mission Generator]** Multiple groups are created for complex SAM sites (SAMs with additional point defense or SHORADS), improving Skynet behavior.
* **[Mission Generator]** Default start type can now be chosen in the settings. This replaces the non-functional "AI Parking Start" option. **Selecting any type other than cold will break OCA/Aircraft missions.**
* **[Cheat Menu]** Added ability to toggle base capture and frontline advance/retreat cheats.
* **[Skynet]** Updated to 2.0.1.
* **[Skynet]** Point defenses are now configured to remain on to protect the site they accompany.
* **[Hercules]** Updated the Hercules Cargo list file.
* **[Balance]** Opfor now gains income using the same rules as the player, significantly increasing their income relative to the player for most campaigns.
* **[Balance]** Units now retreat from captured bases when able. Units with no retreat path will be captured and sold.
* **[Economy]** FOBs generate only $10M per turn (previously $20M like airbases).
* **[Economy]** Carriers and off-map spawns generate no income (previously $20M like airbases).
* **[Economy]** Sales of aircraft and ground vehicles can now be cancelled before the next turn begins.
* **[UI]** Multi-SAM objectives now show threat and detection rings per group.
* **[UI]** New icon for AA sites with no active threat.
* **[UI]** Unit names are now prettier and more accurate, and can now be set per-country for added historical flavour.
* **[UI]** Default loadout is now shown for flights with no custom loadout selected.
* **[UI]** Aircraft for a new flight are now only selectable if they match the task type for that flight.
* **[UI]** WIP - There is now a unit info button for each unit in the recruitment list, that should help newer players learn what each unit does.
* **[UI]** Docs for time-on-target and creating new theaters/factions/loadouts are now linked in the UI at the appropriate places.
* **[UI]** ASAP is now a checkbox rather than a button. Enabling this will disable the TOT selector but changes to the package structure will automatically re-ASAP the package.
* **[UI]** Arrival airfield is now shown in the flight list if it differs from the departure airfield.
* **[UI]** Start type can now be selected when creating a flight.
* **[UI]** Arrival and divert airfields can be edited after the flight is created.
* **[Factions]** Added option for date-based loadout restriction. Active radar homing missiles are handled, patches welcome for the other thousand weapons.
* **[Factions]** Added Poland 2010 faction.
* **[Factions]** Added Greece 2005 faction.
* **[Factions]** Added Iran 1988 faction.
* **[Units]** Support for E-2 Hawkeye, SH-60B Seahawk, S-3B Viking (thanks to awinterquest) and SpGH Dana - these are now being used by appropriate factions.
* **[Culling]** Missile sites are no longer culled.
* **[Campaigns]** Added campaign "Black Sea Lite" by Starfire
* **[Campaigns]** Added campaign "Exercise Vegas Nerve" by Starfire 
* **[New game Wizard]** The theater page is now the first page of the campaign wizard, recommended factions will be selected automatically on the faction selection page
* **[New game Wizard]** Added information text about the selected campaign performance.
* **[Mod Support]** Added support for High Digit SAMs mod 1.4.0
* **[Mod Support]** Added SAMs sites generator : KS19Generator, SA10BGenerator, SA12Generator, SA17Generator, SA20Generator, SA20BGenerator, SA23Generator    

## Fixes

* **[Hercules]** Updated the default Hercules radio frequency.
* **[Economy]** Pending unit orders at captured bases will be refunded.
* **[UI]** Carrier group SAM threat rings now move with the carrier.
* **[UI]** Base intel menu no longer compresses text, and is now scrollable.
* **[UI]** Edit Flight window is now dynamically sized to adapt to the width of waypoint names, so they no longer get truncated.
* **[UI]** Budget income display is now rounded to 2 decimal places.
* **[UI]** Fixed incorrect income per turn displayed for strike target tooltip.
* **[Factions]** USA with C-130 faction now links to the required mod.
* **[Campaign]** Fixed issue where destroyed buildings would sometimes not count as destroyed and thus respawn.
* **[Campaign]** Fixed issue where destroyed runways were not registered.
* **[Units]** J-11A is no longer spawned with empty loadout.
* **[Units]** F-14B is no longer spawned with empty loadout for fighter sweep tasks.
* **[Units]** Pyotr Velikiy cruiser has been removed for now as it's nearly unkillable.
* **[Units]** Submarines have been removed for now as they aren't wholly functional.
* **[Units]** Fixed "FACTION ERROR : Unable to find OliverHazardPerryGroupGenerator in pydcs" error at startup.
* **[Mission Generator]** Fixed a bug where units set to Aggressive stance sometimes did not move.
* **[Mission Generator]** Flyover points for OCA/Aircraft missions are now generated correctly.
* **[Flight Planner]** Fixed not being able to create custom waypoints for buildings.
* **[Flight Planner]** Strike missions will no longer be automatically planned against SAMs.
* **[Flight Planner]** Strike missions will no longer be automatically planned against FOB structures.

# 2.3.4

## Fixes:
[Mission Generator] Mission generator would crash when generating fire missions for destroyed SCUD sites - fixed

# 2.3.3

## Features/Improvements
* **[Campaigns]** Reworked Golan Heights campaign on Syria, (Added FOB and preset locations for SAMS)
* **[Campaigns]** Added a lite version of the Golan Heights campaign
* **[Campaigns]** Reworked Syrian Civil War campaign (Added FOB and preset locations for SAMS)
* **[Campaigns]** Reworked Emirates campaign
* **[Campaigns]** AA units added to frontlines and updated all factions to include some frontline AA units.
* **[Mission Generator]** Infantry will only be generated for APC and IFV groups
* **[Mission Generator]** Infantry squads size is not randomized anymore
* **[Mission Generator]** Infantry squads can have a mortar. 
* **[Mission Generator]** SCUD missiles sites will now fire on enemy controls points in range when possible
* **[Factions]** Updated Nato Desert Storm to include F-14A
* **[Factions]** Updated Iraq 1991 factions to include Zsu-57 and Mig-29A
* **[Factions]** Germany 1944, added Stug III and Stug IV
* **[Factions]** Added factions Insurgents (Hard) with better and more weapons
* **[Plugins]** [The EWRS plugin](https://github.com/Bob7heBuilder/EWRS) is now included.
* **[UI]** Added enemy intelligence summary and details window.

## Fixes:
* **[Factions]** AI would never buy artillery units for the frontline - fixed
* **[Factions]** Removed the F-111 unit from the NATO desert storm faction. (Recruiting it would cause crashes in DCS, since it is not a valid unit)
* **[Campaign]** Automatic redeployment of ground units would sometimes fail - fixed
* **[Mission Generator]** Artillery groups would retreat in the wrong direction - fixed
* **[Units]** Fixed SPG_Stryker_M1128_MGS not being in db
* **[UI]** Fixed and added many missing ground units icons
* **[UI]** Ship groups could be replaced by SAM sites in the UI, which would lead to broken mission being generated - fixed 
* **[New Game Wizard]** Removed the "mid game" campaign generator option which is currently broken
* **[Mission Generator]** Empty navy groups will no longer be generated
* **[Mission Generator]** Fixed BAI, SEAD, and DEAD flights ocassionally being assigned the wrong targets.
* **[Flight Planner]** Fixed not being able to plan packages against opfor carriers
* **[UI]** Repaired SAMs no longer show as dead.
* **[UI]** Fixed not being able to manage a disbanded site after disbanding and closing the base menu.

# 2.3.2

## Features/Improvements
* **[Units]** Support for newly added BTR-82A, T-72B3
* **[Units]** Added ZSU-57 AAA sites
* **[Culling]** BARCAP missions no longer create culling exclusion zones.
* **[Flight Planner]** Improved TOT planning. Negative start times no longer occur with TARCAPs and hold times no longer affect planning for flight plans without hold points.
* **[Factions]** Added Iraq 1991 faction (thanks again to Hawkmoon!)

## Fixes:
* **[Mission Generator]** Fix mission generation error when there are too many radio frequency to setup for the Mig-21
* **[Mission Generator]** Fix ground units not moving forward
* **[Mission Generator]** Fixed assigned radio channels overlapping with beacons.
* **[Flight Planner]** Fix creation of custom waypoints.
* **[Campaigns]** Fixed many cases of SAMs spawning on the runways/taxiways in Syria Full.

# 2.3.1

## Features/Improvements
* **[UX]** Added a warning message when the player is attempting to buy more planes at an already full airbase. 
* **[Campaigns]** Migrated Syria full map to new format. (Thanks to Hawkmoon)
* **[Faction]** Added NATO desert Storm faction (Thanks to Hawkmoon)

## Fixes:
* **[AI]** CAP flights will engage enemies again.
* **[Campaigns]** Fixed a missing path on the Caucasus Full Map campaign

# 2.3.0

## Features/Improvements
* **[Campaign Map]** Overhauled the campaign model
* **[Campaign Map]** Possible to add FOB as control points
* **[Campaign Map]** Added off-map spawn locations
* **[Campaign AI]** Overhauled AI recruiting behaviour
* **[Campaign AI]** Added AI procurement for Blue
* **[Campaign]** New Campaign: "Black Sea"
* **[Mission Planner]** Possible to move carrier and tarawa on the campaign map
* **[Mission Generator]** Infantry squads on frontline can have manpads
* **[Mission Generator]** Unused aircraft now spawned to allow for OCA strikes
* **[Mission Generator]** Opfor now obeys parking limits
* **[Mission Generator]** Support for Anubis C-130 Hercules mod
* **[Flight Planner]** Added fighter sweep missions.
* **[Flight Planner]** Added BAI missions.
* **[Flight Planner]** Added anti-ship missions.
* **[Flight Planner]** Differentiated BARCAP and TARCAP. TARCAP is now for hostile areas and will arrive before the package.
* **[Flight Planner]** Added OCA missions
* **[Flight Planner]** Added Alternate/divert airfields
* **[Culling]** Added possibility to include/exclude carriers from culling zones
* **[QOL]** On liberation startup, your latest save game is loaded automatically
* **[Units]** Reduced starting fuel load for C101
* **[UI]** Inform the user of the weather
* **[UI]** Added toolbar buttons to change map display settings
* **[Game]** Added new Economy options for adjusting income multipliers and starting budgets.

## Fixes :
* **[Map]** Missiles sites now have a proper icon and will not re-use the SAM sites icon
* **[Mission Generator]** Ground unit waypoints improperly set to "On Road" - fixed
* **[Mission Generator]** Target waypoints not at ground level - fixed
* **[Mission Generator]** Selected skill not applied to Helicopters - fixed
* **[Mission Generator]** Ground units do not always spawn - fixed
* **[Kneeboard]** Briefing waypoints off by one - fixed
* **[Game]** Destroyed buildings still granting budget - fixed

# 2.2.1

## Features/Improvements
* **[Factions]** Added factions : Georgia 2008, USN 1985, France 2005 Frenchpack by HerrTom
* **[Factions]** Added map Persian Gulf full by Plob
* **[Flight Planner]** Player flights with start delays under ten minutes will spawn immediately.
* **[UI]** Mission start screen now informs players about delayed flights.
* **[Units]** Added support for F-14A-135-GR
* **[Modding]** Possible to setup liveries overrides in factions definition files

## Fixes :
* **[Flight Planner]** Hold, join, and split points are planned cautiously near enemy airfields. Ascend/descend points are no longer planned.
* **[Flight Planner]** Custom waypoints are usable again. Not that in most cases custom flight plans will revert to the 2.1 flight planning behavior.
* **[Flight Planner]** Fixed UI bug that made it possible to create empty flights which would throw an error.
* **[Flight Planner]** Player flights from carriers will now be delayed correctly according to the player's settings.
* **[Misc]** Spitfire variant with clipped wings was not seen as flyable by DCS Liberation (hence could not be setup as client/player slot)
* **[Misc]** Updated Syria terrain parking slots database, the out-of-date database could end up generating aircraft in wrong slots (We are still experiencing issues with somes airbases, such as Khalkhalah though)

# 2.2.0

## Features/Improvements :
* **[Campaign Generator]** Added early warning radar generation
* **[Campaign Generator]** Added scud launcher sites
* **[Cheat Menu]** Added ability to capture base from mission planner
* **[Cheat Menu]** Added ability to show red ATO
* **[Factions]** Added WW2 factions that do not depend on WW2 asset pack
* **[Factions]** Cold War / Middle eastern factions will use Flak sites
* **[Flight Planner]** Flight planner overhaul, with package and TOT system
* **[Flight Planner]** Pick runways and ascent/descent based on headwind
* **[Map]** Added polygon debug mode display
* **[Map]** Highlight the selected flight path on the map
* **[Map]** Improved SAM display settings
* **[Map]** Improved flight plan display settings
* **[Map]** Caucasus and The Channel map use a new system to generate SAM and strike target location to reduce probability of targets generated in the middle of a forests
* **[Misc]** Flexible Dedicated Hosting Options for Mission Files via environment variables
* **[Moddability]** Custom campaigns can be designed through json files
* **[Moddability]** LUA plugins can now be injected into Liberation missions.
* **[Moddability]** Optional Skynet IADS lua plugin now included
* **[New Game]** Starting budget can be freely selected
* **[New Game]** Exanded information for faction and campaign selection in the new game wizard
* **[UI]** Add double and right click actions to many UI elements.
* **[UI]** Add polygon drawing mode for map background
* **[UI]** Added a warning if you press takeoff with no player enabled flights
* **[UI]** Packages and flights now visible in the main window sidebar
* **[Units/Factions]** Added bombers to some coalitions
* **[Units/Factions]** Added support for SU-57 mod by Cubanace
* **[Units]** Added Freya EWR sites to german WW2 factions
* **[Units]** Added support for many bombers (B-52H, B-1B, Tu-22, Tu-142)
* **[Units]** Added support for new P-47 variants

## Fixes :
* **[Campaign Generator]** Big airbases could end up without any airbase defense.
* **[Campaign generator]** Ship group and offshore buildings should not be generated on land anymore
* **[Flight Planner]** Fix waypoint alitudes for helicopters
* **[Flight Planner]** Fixed CAS aircraft wandering away from frontline
* **[Maps]** Incirlik airbase was missing exclusions zones, so SAMS could end up being generated on the runway
* **[Mission Generator]** Fixed player/client confusion when a flight had only one player slot.
* **[Radios]** Fix A-10C radio
* **[UI]** Many missing unit icons were added
* **[UI]** Missing TER weapons in custom payload now selectable.

# 2.1.5

## Features/Improvements :
* **[Units/Factions]** Enabled EPLRS for ground units that supports it (so they appear on A-10C II TAD and Helmet)

## Fixes :
* **[UI]** Fixed an issue that prevent saving after aborting a mission
* **[Mission Generator]** Fixed aircraft landing point type being wrong

# 2.1.4

## Fixes :
* **[UI]** Fixed an issue that prevented generating the mission (take off button no working) on old savegames.

## Features/Improvements :
* **[Units/Factions]** Added A-10C_2 to USA 2005 and Bluefor modern factions
* **[UI]** Limit number of aircraft that can be bought to the number of available parking slots.
* **[Mission Generator]** Use inline loading of the JSON.lua library, and save to either %LIBERATION_EXPORT_DIR%, or to DCS working directory

## Changes :
* **[Units/Factions]** Bluefor generic factions will now use the new "Combined Joint Task Forces Blue" country in the generated mission instead of "USA"

## Fixes :
* **[UI]** Fixed icon for Viggen
* **[UI]** Added icons for some ground units
* **[Misc]** Fixed issue with Chinese characters in pydcs preventing generating the mission. (Take Off button not working) (thanks to spark135246)
* **[Misc]** Fixed an error causing with ATC frequency preventing generating the mission. (Take Off button not working) (thanks to danalbert)

# 2.1.2

## Fixes :
* **[Mission Generator]** Fix mission generation issues with radio frequencies (Thanks to contributors davidp57 and danalbert)
* **[Mission Generator]** AI should now properly plan flights for Tornados

# 2.1.1

## Features/Improvements :
* **[Other]** Added an installer option (thanks to contributor parithon)
* **[Kneeboards]** Generate mission kneeboards for player flights. Kneeboards include
  airfield/carrier information (ATC frequencies, ILS, TACAN, and runway
  assignments), assigned radio channels, waypoint lists, and AWACS/JTAC/tanker
  information. (Thanks to contributor danalbert)
* **[Radios]** Allocate separate intra-flight channels for most aircraft to reduce global
  chatter. (Thanks to contributor danalbert)
* **[Radios]** Configure radio channel presets for most aircraft. Currently supported are:
  * AJS37
  * AV-8B
  * F-14B
  * F-16C
  * F/A-18C
  * JF-17
  * M-2000C (Thanks to contributor danalbert)
* **[Base Menu]** Added possibility to repair destroyed SAM and base defenses units for the player (Click on a SAM site to fix it)
* **[Base Menu]** Added possibility to buy/sell/replace SAM units
* **[Map]** Added recon images for buildings on strike targets, click on a Strike target to get detailled informations
* **[Units/Factions]** Added F-16C to USA 1990
* **[Units/Factions]** Added MQ-9 Reaper as CAS unit for USA 2005
* **[Units/Factions]** Added Mig-21, Mig-23, SA-342L to Syria 2011
* **[Cheat Menu]** Added buttons to remove money

## Fixed issues :
* **[UI/UX]** Spelling issues (Thanks to contributor steveveepee)
* **[Campaign Generator]** LHA was placed on land in Syrian Civil War campaign
* **[Campaign Generator]** Fixed inverted configuration for Syria full map
* **[Campaign Generator]** Syria "Inherent Resolve" campaign, added Incirlik Air Base
* **[Mission Generator]** AH-1W was not used by AI to generate CAS mission by default
* **[Mission Generator]** Fixed F-16C targeting pod not being added to payload
* **[Mission Generator]** AH-64A and AH-64D payloads fix. 
* **[Units/Factions]** China will use KJ-2000 as awacs instead of A-50

# 2.1.0

## Features/Improvements :

* **[Campaign Generator]** Added Syria map
* **[Campaign Generator]** Added 5 campaigns for the Syria map
* **[Campaign Generator]** Added 2 small scale campaign for Persian Gulf map
* **[Units/Factions]** Added factions for Syria map : Syria 2011, Arab Armies 1982, 1973, 1968, 1948, Israel 1982, 1973, 1948
* **[Base Menu]** Budget is visible in recruitment menu. (Thanks to Github contributor root0fall)
* **[Misc]** Added error message in mission when the state file can not be written
* **[Units/Factions]** China, Pakistan, UAE will now use the new WingLoong drone as JTAC instead of the MQ-9 Reaper
* **[Units/Factions]** Minor changes to Syria 2011 and Turkey 2005 factions
* **[UI]** Version number is shown in about dialog

## Fixed issues :

* **[Mission Generator]** Caucasus terrain improvement on exclusions zone (added forests between Vaziani and Beslan to exclusion zones)
* **[Mission Generator]** The first unit of every base defenses group could not be controlled with Combined Arms.
* **[Mission Generator]** Reduced generated helicopter altitude for CAS missions
* **[Mission Generator]** F-16C default CAS payload was asymmetric, fixed.
* **[Mission Generator]** AH-1W couldn't be bought, and added default payloads.
* **[UI/UX]** Fixed Mi-28N missing thumbnail
* **[UI/UX]** Fixed list of flights not refreshing when changing the mission departure (T+).

# 2.0.11

## Features/Improvements :

* **[Units/Factions]** Added Mig-31, Su-30, Mi-24V, Mi-28N to Russia 2010 faction.
* **[Units/Factions]** Added F-15E to USA 2005 and USA 1990 factions.
* **[Mission Generator]** Added a parameter to choose whether the JTACs should use smoke markers or not

## Fixed issues : 

* **[Units/Factions]** Fixed big performance issue in new release UI that occurred only when running the .exe
* **[Units/Factions]** Fixed mission generation not working with Libya faction
* **[Units/Factions]** Fixed OH-58D not being used by AI
* **[Units/Factions]** Typo in UK 1990 name (fixed by bwRavencl)
* **[Units/Factions]** Fixed Tanker Tacan channel not being the same as the briefing one. (Sorry)
* **[Mission Generator]** Neutral airbases services will now be disabled. (Not possible to refuel or re-arm there)
* **[Mission Generator]** AI will be configured to limit afterburner usage
* **[Mission Generator]** JTAC will not use laser codes above 1688 anymore
* **[Mission Generator]** JTAC units were misconfigured and would not be invisible/immortal. 
* **[Mission Generator]** Increased JTAC status message duration to 25s, so you have more time to enter coordinates;
* **[Mission Generator]** Destroyed units carcass will not appear on airfields to avoid having a destroyed vehicle blocking a runway or taxiway.


# 2.0.10

## Features/Improvements :
* **[Misc]** Now possible to save game in a different file, and to open DCS Liberation savegame files. (You are not restricted to a single save file anymore)
* **[UI/UX]** New dark UI Theme and default theme improvement by Deus
* **[UI/UX]** New "satellite" map backgrounds
* **[UX]** Base menu is opened with a single mouse click
* **[Units/Factions/Mods]** Added Community A-4E-C support for faction Bluefor Cold War
* **[Units/Factions/Mods]** Added MB-339PAN support for faction Bluefor Cold War  
* **[Units/Factions/Mods]** Added Rafale AI mod support
* **[Units/Factions/Mods]** Added faction "France Modded" with units from frenchpack v3.5 mod
* **[Units/Factions/Mods]** Added faction "Insurgent modded" with Insurgent units from frenchpack v3.5 mod (Toyota truck)
* **[Units/Factions/Mods]** Added factions Canada 2005, Australia 2005, Japan 2005, USA Aggressors, PMC
* **[New Game Wizard]** Added the list of required mods for modded factions.
* **[New Game Wizard]** No more RED vs BLUE opposing faction restrictions.
* **[New Game Wizard]** New campaign generation settings added : No aircraft carrier, no lha, no navy, invert map starting positions.
* **[Mission Generator]** Artillery units will start firing mission after a random delay. It should reduces lag spikes induced by artillery strikes by spreading them out.
* **[Mission Generator]** Ground units will retreat after taking too much casualties. Artillery units will retreat if engaged.
* **[Mission Generator]** The briefing will now contain the carrier ATC frequency
* **[Mission Generator]** The briefing contains a small situation update.
* **[Mission Generator]** Previously destroyed units are visible in the mission. (And added a performance settings to disable this behaviour)
* **[Mission Generator]*c* Basic JTAC on Frontlines
* **[Campaign Generator]** Added Tarawa in caucasus campaigns
* **[Campaign Generator]** Tuned the various existing campaign parameters
* **[Campaign Generator]** Added small campaign : "Russia" on Caucasus Theater 

## Fixed issues :
* **[Mission Generator]** Carrier will sail into the wind, not in the same direction
* **[Mission Generator]** Carrier cold start was not working (flight was starting warm even when cold was selected)
* **[Mission Generator]** Carrier group ships are more spread out
* **[Mission Generator]** Fixed wrong radio frequency for german WW2 warbirds
* **[Mission Generator]** Fixed FW-190A8 spawning with bomb rack for CAP missions
* **[Mission Generator]** Fixed A-20G spawning with no payload
* **[Mission Generator]** Fixed Su-33 spawning too heavy to take off from carrier
* **[Mission Generator]** Fixed Harrier AV-8B spawning too heavy to take off from tarawa
* **[Mission Generator]** Base defense units were not controllable with Combined Arms
* **[Mission Generator]** Tanker speed was too low
* **[Mission Generator]** Tanker TACAN settings were wrong
* **[Mission Generator]** AI aircraft should start datalink ON (EPLRS)
* **[Mission Generator]** Base defense units should not spawn on runway and or taxyway. (The chance for this to happen should now be really really low)
* **[Mission Generator]** Fixed all flights starting "In flight" after playing a few missions (parking slot reset issue)
* **[Mission Script/Performance]** Mission lua script will not listen to weapons fired event anymore and register every fired weapons. This should improve performance especially in WW2 scenarios or when rocket artillery is firing. 
* **[Campaign Generator]** Carrier name will now not appear for faction who do not have carriers
* **[Campaign Generator]** SA-10 sites will now have a tracking radar.
* **[Units/Factions]** Remove JF-17 from USA 2005 faction
* **[Units/Factions]** Remove AJS-37 from Russia 2010
* **[Units/Factions]** Removed Oliver Hazard Perry from cold war factions (too powerful sam system for the era)
* **[Bug]** On the persian gulf full map campaign, the two carriers were sharing the same id, this was causing a lot of bugs
* **[Performance]** Tuned the culling setting so that you cannot run into situation where no friendly or enemy AI flights are generated
* **[Other]** Application doesn't gracefully exit.
* **[Other]** Other minor fixes, and multiples factions small changes

# 2.0 RC 9

## Features/Improvements :
* **[UI/UX]** New icons from contributor Deus

## Fixed issues :
* **[Mission Generator]** Carrier TACAN was wrongfully set up as an A/A TACAN
* **[Campaign Generator]** Fixed issue with Russian navy group generator causing a random crash on campaign creation.

# 2.0 RC 8

## Fixed issues :
* **[Mission Generator]** Frequency for P-47D-30 changed to 124Mhz (Generated mission with 251Mhz would not work)
* **[Mission Generator]** Reduced the maximum number of uboat per generated group
* **[Mission Generator]** Fixed an issue with the WW2 LST groups (superposed units).
* **[UI]** Fixed issue with the zoom

# 2.0 RC 7

## Features/Improvements :

* **[Units/Factions]** Added P-47D-30 for factions allies_1944
* **[Units/Factions]** Added factions : Bluefor Coldwar, Germany 1944 Easy

* **[Campaign/Map]** Added a campaign in the Channel map
* **[Campaign/Map]** Changed the Normandy campaign map
* **[Campaign/Map]** Added new campaign Normandy Small

* **[Mission Generator]** AI Flight generator has been reworked
* **[Mission Generator]** Add PP points for JF-17 on STRIKE missions
* **[Mission Generator]** Add ST point for F-14B on STRIKE missions
* **[Mission Generator]** Flights with client slots will never be delayed
* **[Mission Generator]** AI units can start from parking (With a new setting in Settings Window to disable it)
* **[Mission Generator]** Tacan for carrier will only be in Mode X from now
* **[Mission Generator]** RTB waypoints for autogenerated flights

* **[Flight Planner]** Added CAS mission generator
* **[Flight Planner]** Added CAP mission generator
* **[Flight Planner]** Added SEAD mission generator
* **[Flight Planner]** Added STRIKE mission generator
* **[Flight Planner]** Added buttons to add autogenerated waypoints (ASCEND, DESCEND, RTB)
* **[Flight Planner]** Improved waypoint list
* **[Flight Planner]** WW2 factions uses different parameters for flight planning.

* **[Settings]** Added settings to disallow external views
* **[Settings]** Added settings to choose F10 Map mode (All, Allies only, Player only, Fog of War, Map Only)
* **[Settings]** Added settings to choose whether to auto-generate objective marks on the F10 map

* **[Info Panel]** Added information about destroyed buildings in info panel
* **[Info Panel]** Added information about destroyed units at SAM site in info panel
* **[Debriefing]** Added information about units destroyed outside the frontline in the debriefing window
* **[Debriefing]** Added destroyed buildings in the debriefing window

* **[Map]** Tooltip now contains the list of building for Strike targets on the map
* **[Map]** Added "Oil derrick" building
* **[Map]** Added "ww2 bunker" building (WW2)
* **[Map]** Added "ally camp" building (WW2)
* **[Map]** Added "V1 Site" (WW2)

* **[Misc]** Made it possible to setup DCS Saved Games directory and DCS installation directory manually at first start
* **[Misc]** Added culling performance settings 

## Fixed issues :

* **[Units/Factions]** Replaced S3-B Tanker by KC130 for most factions (More fuel)
* **[Units/Factions]** WW2 factions will not have offshore oil station and other modern buildings generated. No more third-reich operated offshore stations will spawn on normandy's coast. 
* **[Units/Factions]** Aircraft carrier will try to move in the wind direction
* **[Units/Factions]** Missing icons added for some aircraft

* **[Mission Generator]** When playing as RED the activation trigger would not be properly generated
* **[Mission Generator]** FW-190A8 is now properly considered as a flyable aircraft
* **[Mission Generator]** Changed "strike" payload for Su-24M that was ineffective
* **[Mission Generator]** Changed "strike" payload for JF-17 to use LS-6 bombs instead of GBU
* **[Mission Generator]** Change power station template. (Buildings could end up superposed).

* **[Maps/Campaign]** Now using Vasiani airbase instead of Soganlung airport in Caucasus campaigns (more parking slot)
* **[Info Panel]** Message displayed on base capture event stated that the enemy captured an airbase, while it was the player who captured it.
* **[Map View]** Graphical glitch on map when one building of an objective was destroyed, but not the others 
* **[Mission Planner]** The list of flights was not updated on departure time change. 


# 2.0 RC 6

Saves file from RC5 are not compatible with the new version. 
Sorry :(

## Features/Improvements :
* **[Units/Factions]** Supercarrier support (You have to go to settings to enable it, if you have the supercarrier module)
* **[Units/Factions]** Added 'Modern Bluefor' factions, containing all most popular DCS flyable units
* **[Units/Factions]** Factions US 2005 / 1990 will now sometimes have Arleigh Burke class ships instead of Perry as carrier escorts 
* **[Units/Factions]** Added support for newest WW2 Units
* **[Campaign logic]** When a base is captured, refill the "base defenses" group with units for the new owner.
* **[Mission Generator]** Carrier ICLS channel will now be configured (check your briefing)
* **[Mission Generator]** SAM units will spawn on RED Alarm state
* **[Mission Generator]** AI Flight planner now creates its own STRIKE flights
* **[Mission Generator]** AI units assigned to Strike flight will now actually engage the buildings they have been assigned.
* **[Mission Generator]** Added performance settings to allow disabling : smoke, artillery strike, moving units, infantry, SAM Red alert mode.
* **[Mission Generator]** Using Late Activation & Trigger in attempt to improve performance & reduce stutter (Previously they were spawned through 'ETA' feature)
* **[UX]** : Improved flight selection behaviour in the Mission Planning Window
 
## Fixed issues :
* **[Mission Generator]** Payloads were not correctly assigned in the release version. 
* **[Mission Generator]** Game generation does not work when "no night mission" settings was selected and the current time was "day"
* **[Mission Generator]** Game generation does not work when the player selected faction has no AWACS
* **[Mission Generator]** Planned flights will spawn even if their home base has been captured or is being contested by enemy ground units. 
* **[Campaign Generator]** Base defenses would not be generated on Normandy map and in some rare cases on others maps as well
* **[Mission Planning]** CAS waypoints created from the "Predefined waypoint selector" would not be at the exact location of the frontline
* **[Naming]** CAP mission flown from airbase are not named BARCAP anymore (CAP from carrier is still named BARCAP)

