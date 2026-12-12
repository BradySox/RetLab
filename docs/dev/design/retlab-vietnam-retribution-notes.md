# RetLab — "Vietnam Retribution" mode — design notes

> Test paths shown ~~struck through~~ were deleted along with the feature they covered. They are left visible because the citation is part of the record; do not go looking for the file. Audited 2026-08-17.

> **Campaign-set consolidation (2026-07-03):** the three standalone Caucasus Vietnam
> campaigns (`1968_Yankee_Station`, `khe_sanh_niagara`, `steel_tiger`) were merged into the
> one **`1968_Yankee_Station`** — the Steel Tiger trail-interdiction OOB tilt and the Khe
> Sanh Operation-Niagara siege are folded into Yankee Station's features/scenario, and the
> other two campaign files are removed. Wherever this note lists "the 4/5 Vietnam campaigns"
> below, the live Caucasus set is now **`1968_Yankee_Station` + `operation_velvet_thunder`**
> (plus `red_flag_81_2` on Nevada) — the historical development counts are left intact as
> the record of what happened at the time.

**Status:** **P0 + P1 (doctrine model) + P1b (display read-path) + P1c (period planner numbers) landed**;
P2 (shell/preset) + P3 (behaviour taskings) outstanding.
**Decided direction:**
- Tasking redesign = **doctrine-gated + rename** (one `FlightType` enum, no new enum values).
- New-game entry = **dedicated shell over the shared engine** (a Vietnam card on the New Game
  screen that pre-seeds a profile + filters lists; reuses the existing metadata-driven wizard).
- This is **fork identity** (like the Iran pack / Red Tide) — **not upstreamable**.

> **Relationship to the Vietnam Ops suite** ([`retlab-vietnam-ops-notes.md`](retlab-vietnam-ops-notes.md)):
> the suite's runtime mechanics (§32 Arc Light, §33 AAA flak gauntlet, §34 naval gunfire) **are**
> this design's "Layer-3 flavor / P4" content, already built. This note is the *framing* layer
> (doctrine profile + content filter + shell) those mechanics live inside.

---

## Implementation progress

- **2026-11-13 — Yankee Station re-laid at about 1.5x scale (DM call).** Measured against
  the real places, the old layout was about 3x shrunk overall and 6-11x south of the DMZ:
  Da Nang (Sochi) sat 14 NM behind the front and Khe Sanh 7 NM. The coast has no airfield
  between Sochi and Gelendzhik, so Da Nang could not slide back; the DMZ moved up the coast
  instead. Layout, all DM picks:
  - North Vietnam: Hanoi Kutaisi, Kep Senaki, Haiphong Kobuleti (the coastal port), Thanh Hoa
    Sukhumi, Vinh Gudauta, Dong Hoi Sochi-Adler, the DMZ at FOB Vinh Linh (Tuapse). China is
    Tbilisi, Thailand Maykop and Mineralnye Vody, all unchanged.
  - South Vietnam: FOB Dong Ha (Novomikhaylovsky), Phu Bai/Chu Lai Gelendzhik (the Super
    Gaggle launch), Da Nang Novorossiysk, Cam Ranh Krymsk, Anapa the rear. Saigon is dropped:
    it does not fit on the map at this scale.
  - **Red holds Tuapse because of the roads.** The Tuapse-Shaumyan pass road is the only road
    over the range on this coast; with Tuapse blue the Trail had no way back to the North.
  - **Route 9 is a second front.** The M4 from Dzhubga over the pass to Goryachy Klyuch plays
    Route 9: Khe Sanh at its foot by Dzhubga, Tchepone at the far end. Khe Sanh starts at
    0.35 strength, so the siege front sits near the wire. Retribution's landmap excludes the
    whole M4 hill country, so Khe Sanh could not go up the pass, and the Route 9 front's
    tanks fight on the nearest open ground, at Khe Sanh (DM call 2026-11-14). The Trail (Mu Gia at the pass, Ban
    Karai at Khadyzhensk, Ban Laboy, Tchepone) feeds that front, on the north slope.
  - A pinned `Gun Line` group (New Jersey + Laffey, `resources/groups/Vietnam-Gun-Line.yaml`)
    sits inside 10 NM of the DMZ coast: the carrier escorts sat 16-38 NM out, past the
    naval gunfire reach, so it never fired. The carriers are pinned as CV-61 Ranger
    (Forrestal hull) and CVAN-65 Enterprise.
  - Built by `tools/build_yankee_station_miz.py` from the pre-rework `.miz` at `0c28ad4c2`,
    which keeps the 280 scenery strike targets (all inside North Vietnam). Roads are real
    highway points from OpenStreetMap routing. The old Abkhaz-interior Trail FOBs and their
    markers are gone. A re-run discards any Mission Editor change made since.
  - Strike legs into the North barely change; in-country CAS legs grow from 14 to about
    40 NM and the Super Gaggle run to about 30 NM.
- **2026-09-16 — §36 airbase harassment REMOVED (DM call, "drop the feature").** Test 34
  showed the barrage holding every AI fixed-wing launch at Maykop and Da Nang for the rest of
  the mission (DCS's under-attack state, never clearing under a four-minute cadence); tests 24,
  31 and 33 carried the same signature. The generic artillery mode went with it. The suite is
  seven mechanics now; the design note was deleted and the constraint lifted into CLAUDE.md.
- **2026-09-16 — Yankee Station blue laydown halved, and helicopters off Armed Recon (DM
  calls, from a headless read of the DM's turn-1 save).** 116 blue airframes produced 31 blue
  packages against a 60-minute mission, 15 of 36 timed past its end; the DM called it
  unplayable. `1968_Yankee_Station.yaml` blue is now **61**: Forrestal carries the one E-2 and
  the one tanker for both decks, the 43d SW Arc Light cell is gone (the 307th is the whole
  arm), the Takhli Alpha Strike squadron is 4 not 8, the photo birds are singletons, Saigon
  lost its F-5E squadron and Ubon its KC-130, and every attack squadron sits at a pair or two.
  Red is untouched. The same read showed transport Hueys and a Cobra fragged on Armed Recon
  against FOBs two hours away at 200 ft, and red Mi-8s sweeping a blue airfield: the
  CAS/BAI → Armed Recon derivation in `AircraftType` now skips helicopters (both derivation
  sites), so a helo sweeps only if its yaml authors `Armed Recon:` itself. The earlier line
  below saying red helo squadrons "legitimately fly CAS/Armed Recon at the front" is
  superseded: CAS and BAI at the front, yes; Armed Recon, no. Guard:
  `tests/test_aircraft_tasking_roles.py::test_armed_recon_excludes_strategic_bombers` (now
  also the three helicopters).
- **P0 — content tags — DONE.** The 3 Vietnam campaigns (`khe_sanh_niagara`, `1968_Yankee_Station`,
  `operation_velvet_thunder`) carry `era: vietnam`; `Campaign.era` reads it
  (`game/campaignloader/campaign.py`). Guard: `tests/test_vietnam_content.py::test_vietnam_campaigns_tagged_era_vietnam`.
- **P1 — doctrine model — DONE.** `VIETNAM_DOCTRINE` (`game/data/doctrine.py`) is a COLDWAR clone
  + a `task_display_names` rename map (MiGCAP / Iron Hand / Alpha Strike / Sandy / College Eye /
  Interdiction / Photo Recon / …) and an (open, `None`) `tasking_whitelist`. Two additive frozen-
  dataclass fields with defaults (so MODERN/COLDWAR/WWII are untouched) + `display_name_for()` /
  `allows()` helpers; `from_settings` carries them. Faction loader maps `"vietnam"`; the **10**
  Vietnam factions are repointed from `coldwar`. Tests: `tests/test_vietnam_doctrine.py`,
  `tests/test_vietnam_content.py::test_vietnam_factions_load_vietnam_doctrine`.
  - **P1c — period-authentic planner *numbers* (2026-07-01).** The doctrine is no longer a *pure*
    COLDWAR clone: on top of the display/whitelist/P3 layers it now overrides the planner values that
    make the era play differently, not just read differently — **A2A engagement ranges** shortened to
    the early-missile/gun era (`cap_engagement_range` 35→22 NM, `escort_engagement_range` 20→10 NM, so
    MiGCAP/escort fight close instead of BVR standoff), **`rtb_speed`** 450→400 kt (subsonic period
    cruise), and a **period ground OOB** (`VIETNAM_GROUND_PROCUREMENT`: infantry-dominant + artillery +
    mobile-AAA/SHORAD, light armour, and **no ATGM/IFV** — the ATGM-decisive war was Yom Kippur, not
    Vietnam). The rebadge-equality test now resets these four fields too (so it still proves nothing
    *else* drifted), plus dedicated tests lock the shorter ranges / subsonic RTB / infantry-heavy,
    ATGM-free ground ratio.
    - **P1c addendum — the low-level attack profile (2026-07-02, the queued HIGH-PRIORITY build).**
      `Doctrine.low_level_attack_altitude` (Vietnam doctrines = **500 ft**, both sides): caps the
      combat-altitude legs of **CAS/BAI/Armed Recon** plans in `WaypointBuilder.get_combat_altitude`
      (+ bypasses the CAS 1,000 m track floor), pressing era attack runs onto the deck at RADIO/AGL
      waypoints so AI flights can trip the §39 snake-and-nape release gate (500 ft = the
      `napeCeilingFt` default) and fly inside the §33 flak envelope. Strike (Alpha Strike dive
      profiles, B-52 Arc Light), helos, and heavies (`HEAVY_BOMBER_DCS_IDS`, now in
      `game/data/units.py`) are exempt via `low_level_attack_altitude_for`. Tests:
      `tests/ato/flightplans/test_low_level_attack_profile.py` + the rebadge test resets the field.
      Flown confirmation of the AI's actual release altitude rides checklist L11; NEW game required.
  - **Borderline repoints to confirm:** `usa_1965.json` / `usa_1970.json` are *generic* 1965/1970
    US factions (not Vietnam-War-named). They're Vietnam-*era*, so the renames fit, but they could
    be used in other Cold-War-SEA scenarios. Repointed per the design's faction list; flag if undesired.
- **P1b — display read-path — DONE.** The renames now **surface**. `Flight.task_display_name` +
  `FlightData.task_display_name` (→ `coalition.doctrine.display_name_for(flight_type)`) are the
  accessors; routed through the **kneeboard** (7 label sites + `_brief_mission` now takes the label;
  logic comparisons untouched) and the **qt_ui** flight/task surfaces: the **manual flight task picker**
  (`QFlightTypeComboBox`, doctrine passed from `QFlightCreator`; item *data* stays the `FlightType`),
  the **squadron primary-task picker** (`PrimaryTaskSelector`), the flight-creation summary, the
  flight list (`AirWingDialog`), flight task label (`QFlightTypeTaskInfo`), plan label
  (`QFlightWaypointTab`), the squadron auto-assign rows/checkboxes (`AirWingConfigurationDialog`,
  `SquadronDialog`), and the squadron-selector tooltip. Tests:
  `tests/test_vietnam_doctrine.py` (the two properties), ~~`tests/missiongenerator/test_brief_sheet.py`~~
  (the `_brief_mission` label). **Deferred (graceful canonical fallback):** the "Add new Squadron" task
  picker only — a not-yet-attached new squadron has no coalition, so `PrimaryTaskSelector` is built with no
  doctrine and falls back to `FlightType.value` (`primarytaskselector.py`). (The old note also listed a
  `SeadTaskPage` header — no such class exists; dropped.)
- **P1b follow-up — package/flight planning labels — DONE.** The earlier-deferred *planning table* labels
  now rename too (the user saw the old labels in the ATO/package list under Vietnam). `Package` exposes no
  coalition, but every flight in a package shares one, so `Package.package_description` reads the doctrine
  off `self.flights[0].coalition` (renames the primary task; keeps the combined "OCA Strike" tag for
  un-renamed doctrines). `Flight.__str__` (the per-flight rows in the ATO/package lists, `[task] N x type`)
  now uses `task_display_name` with a `try/except` fallback so `__str__` can never raise on a partially
  restored flight. The **map** flight label is covered too: `game/server/flights/models.py` serializes
  `flight_type=flight.task_display_name` (the client uses it display-only — `FlightPlan.tsx`). All three are
  byte-identical to canonical under every non-Vietnam doctrine (`str(FlightType)==.value`). Headless: real
  Vietnam packages read **College Eye / MiGCAP / Interdiction / Alpha Strike**. Test:
  `test_vietnam_doctrine.py::test_package_description_uses_doctrine_rename`. The package *editor* dialog's
  "Primary task:" summary (`QPackageDialog`) was the last of these and now renames too via the same
  `flights[0].coalition.doctrine` read.
- **P2 (era pre-seed) — DONE.** The 3 Vietnam campaigns' `settings:` blocks turn the Vietnam Ops
  mechanics + `restrict_weapons_by_date` on (per-campaign: Khe Sanh/Velvet Thunder inland → no naval
  gunfire; Yankee Station coastal → naval gunfire on). Applied on campaign-select via the existing
  `QNewGameSettings._load_campaign_settings`. Test: `tests/test_vietnam_content.py::test_vietnam_campaign_era_preseed_applies`.
- **P2 (New-Game "Vietnam" card) — DONE.** A third radio in the Intro page's "Campaign type" group
  (`IntroPage`, alongside "included" + blank-canvas), registering a `vietnamMode` field. When set,
  `TheaterConfiguration.initializePage` filters the campaign list to `era: vietnam` via the new
  `Campaign.matches_era(era)` predicate. **Re-plumbed 2026-07-26 onto upstream's filter framework**
  (upstream [#908](https://github.com/dcs-retribution/dcs-retribution/pull/908) added
  version/map/performance filters + sort to the same page, so the fork's bespoke era plumbing was
  dropped in favour of theirs): the era is now just **one more filter criterion** —
  `QCampaignList.current_era_filter`, set through `set_filters(version, map, era)` and checked in
  `_filter_campaign` alongside the version/map tests — rather than the old
  `setup_content(..., era=...)` argument threaded past the other filters. `_set_mode` sets
  `self._era_filter` and then calls `on_filter_changed()`, the one repopulate path every control
  shares, so the "show incompatible" toggle, the version/map combos and the era shell can no longer
  clobber each other's criteria (the old `_era_filter` re-application lambda is gone with them).
  Blank-canvas mode additionally hides the whole filter group, since a terrain picker has nothing to
  filter. Upstream also **dropped the `selectedCampaign` wizard field** in the same PR (a filtered
  list can leave the field pointing at a hidden campaign) and reads
  `theater_page.campaignList.selected_campaign` directly in `accept()`; the fork follows.
  `accept()` is otherwise **unchanged**
  — a Vietnam card game is a normal included-campaign game; the card *only* filters the list, and the
  settings/faction pre-seed already rides on per-campaign select (P2 era pre-seed above). Mirrors the proven
  blank-canvas field+initializePage pattern. The filter predicate is game-side + unit-tested
  (`test_vietnam_content.py::test_matches_era_drives_the_vietnam_card_filter`); the radio/field wiring is
  qt_ui (not in CI mypy) and needs an **in-app pass** (checklist L5): the visual render + the
  vietnamMode→filter path can't be exercised headless (the campaign-list item build needs the DCS install dir).
  The same pre-seed blocks also pin a tighter **AEW&C/tanker standoff** (`aewc_threat_buffer_min_distance: 25`
  / `tanker_threat_buffer_min_distance: 20`, vs the 80/70 NM defaults) so support orbits hug the compressed
  Vietnam fronts instead of sprawling to the map edge — diagnosed from a "support flies round the north edge"
  playtest (the cause was the support standoff, **not** threat routing; a SAM wall would worsen it). Per-campaign
  so large maps keep the wide defaults; PR #314, guard `tests/test_vietnam_content.py::test_vietnam_campaign_tightens_support_orbits`.
- **P3 (behaviour) — strike-deadlock fix DONE (the urgent one).** Root-caused 2026-06-28 from a live
  Khe Sanh save reporting "no BAI/Strike": **0/28 strike + 0/13 BAI targets were plannable** because
  retribution refuses to strike a target still covered by an air defense (`target_area_preconditions_met`),
  and Vietnam has no reliable SEAD to clear it (66 DEAD attempts, all scrubbed) → total deadlock of a
  15-squadron / 77-target offensive fleet. **Not** a fork regression: the gate, the escort logic, and the
  offensive task tree are all upstream-identical (the fork only *added* the beneficial CAS-decoupling), so
  upstream deadlocks here too — it's a retribution-vs-no-SEAD-era mismatch. Fix = two additive `Doctrine`
  flags (default False; VIETNAM True): `strike_through_air_defense_threat` (plan Strike/BAI into threatened
  areas; threats still recorded for DEAD targeting — `game/commander/tasks/packageplanningtask.py`) +
  `plan_strikes_without_full_escort` (a missing A2A/SEAD escort prunes instead of scrubbing the package —
  `game/commander/packagefulfiller.py`). Headless-verified on the reported save: BLUE **7 → 19 packages**,
  now planning CAS/BAI/Strike/Armed-Recon. **Existing saves don't benefit** (the old doctrine is pickled
  flags-off) — needs a NEW game.
- **P3 (behaviour) — tasking whitelist DONE.** The `tasking_whitelist`/`Doctrine.allows()` mechanism
  (built unused in P1) is now wired at the planner edge. `VIETNAM_DOCTRINE` drops
  **SEAD + SEAD_ESCORT + SEAD_SWEEP + DEAD + ANTISHIP** (`VIETNAM_DROPPED_TASKINGS`; the allowed set is
  the whole enum minus those, so new FlightTypes fail-open). The gate lives in
  `PackagePlanningTask.fulfill_mission`: the package primary is always proposed first, so a disallowed
  primary (DEAD/ANTISHIP) scrubs the whole mission, while a disallowed *escort* (the SEAD trio) is just
  dropped and the package flies on (pairs with `plan_strikes_without_full_escort`). Motivated by a playtest
  "A-1 on SEAD Sweep" — a squadron's auto-assignable tasks are `aircraft caps − secondary` (`squadrondef.py`),
  and the A-1H's DCS task list includes SEAD, so the planner's SEAD-escort proposals grabbed it. Headless on
  the live save: SEAD/DEAD/anti-ship **13 → 0**, and freeing those airframes *raised* offensive output
  (STRIKE 1→5, BAI 6→13, packages 19→31). Drops all SEAD per the "no reliable SEAD" premise (no current
  Vietnam campaign fields a Wild Weasel); revisit per-faction if one ever does. Tests:
  `test_vietnam_doctrine.py::test_vietnam_whitelist_drops_sead_dead_antiship` + the `fulfill_mission` scrub
  in `test_dead_planning.py::test_vietnam_doctrine_scrubs_the_whole_dead_package`.
- **P3 (behaviour) — Alpha Strike: the surge deck-load + forced escort + EARNED label
  (RESTORED and deepened after the fighter-economy fixes).**
  `Doctrine.strike_flight_count` (default 1) fans up to N coordinated, shared-TOT STRIKE sections onto
  one target in `PlanStrike.propose_flights` — Vietnam = **4**, and only the **first section is
  required**: the rest are **surge sections** (`ProposedFlight.optional`, honored in
  `PackageFulfiller.plan_mission`) that plan when a squadron has the jets and drop silently when not —
  never scrubbing the package, never placing a purchase order. Emergent behaviour: the top-priority
  strike target absorbs the strike fleet (the deck-load) and later strike targets shrink toward single
  sections as the pool drains — no per-turn "one alpha" state needed, the inventory does it. History:
  first fanned **2** sections, **reverted to 1** when the playtest showed the sections flying
  **unescorted** — but the starvation was never the fan's fault: support orbits + BARCAP consumed the
  fighter pool first. The fighter-economy levers (`escort_support_aircraft=False` +
  `strike_escort_reserve=4` + the `escort_reserve_withholds` fence) hold escorts for the bombers, so
  BAI never gets one; since 2026-12-12 `bai_avoids_sam_rings` keeps that lone BAI out of radar SAM
  rings (Rolling Thunder turn 1: six 2-ship BAIs inside SA-2 cover). The doctrine's `__setstate__` fills
  a field an old save lacks from the named doctrine, so old Vietnam saves get it too. And
  the massed sections fly covered (`always_escort_strikes` forces the A2A escort "needed" in
  `PackageFulfiller.check_needed_escorts` even with no detected air threat; still pruned by
  `can_plan_escort` + flown unescorted under `plan_strikes_without_full_escort` only in a true famine).
  **The label is earned, not flat:** a user playtest caught four separate 2-ship strikes each named
  "Alpha Strike" — a real alpha strike is a massed deck-load on ONE target, so
  `Package.is_massed_strike` (**>= 2 STRIKE sections totalling >= 4 bombers**) gates the rename at all
  three display sites (`Package.package_description`, `Flight.task_display_name`,
  `FlightData.task_display_name`); a lone section — or a pair of single-ships on a trivial target —
  reads plain "Strike". Replay proof (live turn-11 Linebacker save): `[Alpha Strike] WOLVERINE: STRIKE
  x2 ×4 + ESCORT x2 + TARPS` (11 aircraft, one target) while `NEWT` flies the leftover single section
  as `[Strike]`. **No solo strikers** (playtest catch): section size is floored at 2 for every
  doctrine — 1-unit targets were producing single A-4s flying strikes alone; the minimum fighting
  element is a 2-ship section, so a tiny target now draws a real section or (under inventory
  pressure) nothing. **Gotcha:** the strike target is *enemy*-owned, so `PlanStrike` reads the *planner's*
  doctrine via `self.target.coalition.opponent.doctrine`. All flags are save-safe class-attr defaults.
  Tests: `test_strike_planning.py` (1 required + 3 surge sections; stock = single required;
  `test_no_solo_strike_sections`) +
  `test_vietnam_doctrine.py::test_vietnam_strike_is_massed_and_force_escorted` + the massing-gate
  display tests. **Still TODO in P3:**
  Iron Hand = Shrike-vs-live-emitter (**moot** now SEAD is dropped from Vietnam — revisit only if a
  weasel-fielding Vietnam campaign appears).
- **P4** — see §9.

---

## 1. The idea

Vietnam shouldn't be "pick a 1970 faction inside the modern flow and hope the planner behaves."
It should be its own front door — a **"only the stuff that matters to Vietnam" mode** — where the
campaign/faction/theater lists are pre-filtered to Vietnam content, the difficulty/era knobs are
pre-seeded, and the auto-planner produces **era-correct taskings with era-correct names** (MiGCAP,
Iron Hand, Alpha Strike, Sandy/Jolly Green) instead of modern doctrine (HARM DEAD, PGM precision
strike, anti-ship packages).

The key architectural insight: **one engine underneath.** The "mode" is three thin layers over
machinery that already exists.

## 2. What already exists (verified 2026-06-28)

- **Factions:** `USA 1970/1971 Vietnam War`, `USSR 1971 Vietnam War`, `usa_1965/1970` fly
  `doctrine: vietnam` (P1); **the red split (2026-07-01)** moved Hanoi's factions —
  `vietnam_1965/1970`, `nva_1970`, `vietcong_1965/1970` — to `doctrine: vietnam_air_defense`
  (`VIETNAM_AIR_DEFENSE_DOCTRINE`): same era identity (renames/knife-fight ranges/`gci_ambush`)
  minus BLUE's offensive levers — no Alpha Strike fan, no forced strike escorts, **no
  strike-escort reserve** (it was trimming the defensive BARCAP that IS the NVAF's whole job to
  bank MiGs for strikes Hanoi never flew). The what-if USSR faction keeps the offensive doctrine
  (fielding Badgers = wanting massed raids). **2026-07-02 whitelist narrowing**: a played 1968
  Yankee Station turn 1 showed red Air Assaulting `Maykop-Khanskaya` (the Ubon/"Thailand" rear
  base) purely because it had no garrison TGO — the generic, side-agnostic `PlanAirAssault` task
  has no front-proximity/sanctuary awareness, and nothing in the doctrine stopped red from
  proposing it. `VIETNAM_AIR_DEFENSE_DOCTRINE.tasking_whitelist` now additionally drops
  `AIR_ASSAULT` (`VIETNAM_AIR_DEFENSE_DROPPED_TASKINGS`/`VIETNAM_AIR_DEFENSE_TASKING_WHITELIST`) —
  a mass/insertion mission a GCI-only ambush force never flew. BAI/CAS/Strike/Armed Recon stay
  whitelisted (red *helo* squadrons legitimately fly CAS at the front -- Armed Recon no longer derives for helicopters as of 2026-09-16, see the top of this list -- and
  Armed-Recon-vs-CP is generic engine behaviour shared by every doctrine, not unique to this
  split). Tests: `test_air_defense_doctrine_differs_only_in_the_offensive_levers` (now also
  resets `tasking_whitelist` in the rebadge and asserts `AIR_ASSAULT` is red-disallowed/
  blue-allowed) + `test_faction_loader_resolves_air_defense_doctrine` (the loader elif falls back
  to MODERN on an unknown string, so the round-trip is test-locked).
- **Red MiG posture is a campaign-content decision, not just the doctrine (2026-07-02).** The
  whitelist above stops red from *proposing* AIR_ASSAULT, but the bulk of the "red aggression"
  in the Yankee Station playtest came from **squadron role authoring**: several red MiG-17F/21
  fast-mover squadrons carried a `primary: BAI` (or an `air-to-ground` secondary), which
  auto-assigned them to Interdiction/Strike/Armed Recon/CAS. The QRA reserve can't touch those —
  it only governs BARCAP-auto-assignable squadrons. Fixed at the campaign layer across **all five
  Vietnam campaigns** (`1968_Yankee_Station`, `steel_tiger`, `khe_sanh_niagara` [already clean],
  `red_flag_81_2`, `operation_velvet_thunder`): every red MiG/aggressor fighter squadron is now
  `primary: BARCAP` + `secondary: air-to-air` (defensive auto-set only — MiGCAP/Escort/Sweep/
  Intercept/TARCAP), so Hanoi's fast movers intercept instead of interdict (red helos still fly
  CAS/Armed Recon at the front). **And** each campaign now seeds `opfor_default_qra_reserve: 4`
  (was the global default 2) so more MiGs sit on reactive hot-alert instead of standing forward
  BARCAP orbits — the genuine GCI-ambush posture, and it *activates* the re-roled fast movers'
  previously-dead reserve (seeding keys off airframe BARCAP capability, so a BAI-tasked MiG-17F
  was already carrying a reserve it could never scramble). OWNFOR is left on the default (red-only
  posture). Tests: `test_vietnam_red_fighters_are_defensively_tasked` (no red fighter squadron is
  auto-assignable to an offensive task, per red control point) +
  `test_vietnam_campaign_seeds_opfor_qra_reserve` (all five carry reserve 4). NEW game required
  (squadron roles + the QRA seed are applied at generation).
- **Campaigns:** `1968_Yankee_Station`, `khe_sanh_niagara`, `operation_velvet_thunder` (now
  `era: vietnam`). All on Caucasus/Marianas overlays; **no native DCS Vietnam map**.
- **~18 era mod packs** in `pydcs_extensions/` (a4ec, a6a, a7e, f4, f100/104/105/106, f9f, f111c,
  mirage3, ea6b, su15, oh6*, ov10a, vietnamwarvessels, coldwarassets).
- **Era gating functional:** `start_date` any year; `Weapon.available_on` + `restrict_weapons_by_date`
  + `weapons_introduction_year_overrides`; date-gated aircraft properties (§24).
- **Doctrine** (`game/data/doctrine.py`): frozen `Doctrine` with capability flags + planning
  geometry; MODERN/COLDWAR/WWII/**VIETNAM** in `ALL_DOCTRINES`; faction load/serialize via the
  `"doctrine"` string.

## 3. Architecture — three layers over one engine

```
LAYER 1  Shell         "Vietnam" card on New Game; pre-seeds profile + filters lists   (qt_ui)
LAYER 2  Content filter Vietnam campaigns/factions/maps shown; rest hidden             (qt_ui + tag)
LAYER 3  Doctrine       which taskings the planner produces + display names + sizing    (game/data) ← substance
            ▼ everything below is the existing, unchanged engine ▼
     commander/tasks · flightplan · aircraftgenerator · Lua plugins (incl. the Vietnam Ops suite)
```

The whole "mode" is: **select a doctrine profile + an era preset, filter the pickers, brand the
front door.** No parallel wizard, no planner fork.

## 4. Layer 3 — doctrine-gated taskings (the substance)

`VIETNAM_DOCTRINE` in `game/data/doctrine.py`, registered in `ALL_DOCTRINES`, `"vietnam"` in the
faction loader; Vietnam factions repointed. The frozen `Doctrine` gained two additive fields
(defaults, so the other three instances are untouched):

1. **A tasking whitelist** (`tasking_whitelist`) — the `FlightType`s the auto-planner may produce.
   `None` = no restriction. Used to drop `DEAD`/`ANTISHIP` (P3).
2. **A display-name override map** (`task_display_names`) — `{BARCAP: "MiGCAP"}` etc. **Does NOT
   touch the persisted enum value**, so saves stay compatible; UI/kneeboard read the override, else
   fall back to `FlightType.value`.
3. **Composition tweaks** (P3) — Alpha Strike sizing, Iron Hand = Shrike-vs-live-emitter.

**Gating bites** at the planner task edge (`game/commander/tasks/`): a disallowed task simply never
gets proposed. (P1 keeps the whitelist `None`; the gate + drop is P3.)

### The tasking map (modern → Vietnam) — implemented renames marked ✓

| Modern `FlightType` | Vietnam display | Status |
|---|---|---|
| `BARCAP` | **MiGCAP** | ✓ rename |
| `INTERCEPTION` | **GCI Intercept** | ✓ rename |
| `SEAD` / `SEAD_ESCORT` / `SEAD_SWEEP` | **Iron Hand / Iron Hand Escort / Weasel Sweep** | ✓ rename (Shrike-vs-emitter = P3) |
| `STRIKE` | **Alpha Strike** | ✓ rename (bigger sizing = P3) |
| `BAI` | **Interdiction** | ✓ rename |
| `OCA_RUNWAY` / `OCA_AIRCRAFT` | **Airfield Strike** | ✓ rename |
| `TARPS` | **Photo Recon** | ✓ rename |
| `SCAR` | **Sandy** | ✓ rename (already RESCAP §15) |
| `JAMMING` | **Standoff Jamming** | ✓ rename (C-130 EW §2) |
| `AEWC` | **College Eye** | ✓ rename |
| `TRANSPORT` | **Airlift** | ✓ rename |
| `TARCAP`/`ESCORT`/`CAS`/`SWEEP`/`ARMED_RECON`/`COMBAT_SAR`/`CSAR`/`SOF`/`REFUELING`/`RECOVERY`/`AIR_ASSAULT` | (canonical) | allow, no rename |
| `DEAD` | — | **drop** (no HARM) — P3 |
| `ANTISHIP` | — | **drop** (no fleet) — P3 |
| — | **Arc Light** (B-52 cell) | ✅ built (Ops suite §32) |

Honest split: **~70% whitelist + display-name override** (cheap, no behaviour change); **~30% real
behaviour** — Alpha Strike sizing, Iron Hand semantics, FAC(A). Start with the cheap 70%.

## 5. Layer 2 — content filter

Tag Vietnam **campaigns** (`era: vietnam`, done) and **factions** (`doctrine == "vietnam"`, done).
The shell's pickers filter to the tagged set; outside the shell nothing changes. Maps: offer the
maps the Vietnam campaigns use (Caucasus/Marianas today); a future native Indochina map drops in as
just another allowed theater.

## 6. Layer 1 — the shell

A **"Vietnam" card** on the New Game screen launching the existing `QNewGameWizard` with: the content
filter active, a **Vietnam era preset** applied (mirror `difficultypreset.py`:
`restrict_weapons_by_date=True`, era labels/realism, mod toggles `vietnamwarvessels`/`coldwarassets`/
`ov10a` on, modern-only off), and the doctrine implied by the chosen faction. A new entry point + a
preset + list filtering — **not** a second wizard.

## 7. Save-compat & constraints

- **Never rename `FlightType` enum values** — renames are a doctrine **display layer**; a true retire
  goes through `_LEGACY_FLIGHT_TYPE_VALUES` (`game/ato/flighttype.py`).
- `Doctrine` is `@dataclass(frozen=True)` — new fields have **defaults** (done); `from_settings`
  carries them (done).
- A campaign-mode/era flag stored on the game needs a `__setstate__` default. (`Campaign.era` has a
  default and `Campaign` is constructed fresh per new game, so no save migration is needed for it.)
- Reuse the `coldwarassets` mod gate (`faction.py`) for the era preset.

## 8. Open questions

1. **Manual tasking under Vietnam doctrine** — filter the in-UI "create flight" list to the whitelist,
   or stay full? (Lean: filter, with a "show all" escape hatch — decide at P2.)
2. **`VIETNAM_DOCTRINE` vs extending `COLDWAR`** — **DECIDED: distinct instance** (done).
3. **Display-override home** — **DECIDED: on `Doctrine`** (done); promote to `EraProfile` only if a
   second mode needs it.
4. **Alpha Strike sizing** — concrete package size/escort ratios; needs an SME pass (P3).
5. **Iron Hand semantics** — exact "Shrike vs live emitter" rule; reuse the SEAD planner with a flag (P3).
6. **FAC(A)** — v2. (**Arc Light is already done** via the Ops suite.)

## 9. Phased plan

- **P0 — content tags + verification.** ✅ DONE.
- **P1 — doctrine model.** ✅ DONE (model + faction repoint + tests). **P1b — display read-path** ✅ DONE
  (kneeboard + manual task picker + flight/squadron UI labels route through `*.task_display_name` /
  the picker doctrine).
- **P2 — era preset + shell.** Mirror `difficultypreset.py`; New Game "Vietnam" card + list filtering.
- **P3 — behaviour taskings.** Alpha Strike sizing; Iron Hand = Shrike-vs-emitter; set the Vietnam
  whitelist (drop DEAD/ANTISHIP) + gate the planner edge + verify clean degradation (in-game-pass row).
- **P4 — flavor.** Arc Light ✅ (Ops §32), flak ✅ (§33), naval gunfire ✅ (§34); FAC(A) + branding TODO.

Each phase is independently shippable + CI-gated. Runtime tasking-behaviour changes (P3+) get an
in-game-pass checklist row.

## 10. Integration-point index (verified paths)

| Concern | Path |
|---|---|
| Doctrine dataclass + instances | `game/data/doctrine.py` (`Doctrine`, `*_DOCTRINE`, `ALL_DOCTRINES`, `VIETNAM_TASK_DISPLAY_NAMES`) |
| Faction doctrine load/save | `game/factions/faction.py` (~360 load map, ~431 serialize) |
| Campaign era tag | `game/campaignloader/campaign.py` (`Campaign.era`) |
| FlightType enum + legacy remap | `game/ato/flighttype.py` (`FlightType`, `_LEGACY_FLIGHT_TYPE_VALUES`) |
| Planner taskings (P3 gate) | `game/commander/tasks/` (`primitive/*`, `packageplanningtask.py`, `theatercommandertask.py`) |
| New-game wizard (P2) | `qt_ui/windows/newgame/QNewGameWizard.py` + `WizardPages/*` |
| Preset pattern to mirror (P2) | `game/settings/difficultypreset.py` |
| Display read-path (P1b) | `game/missiongenerator/kneeboard/` + the 9 `qt_ui` flight-type sites |

## 11. Map reality

No native DCS Vietnam map exists. Baseline = Caucasus/Marianas overlay (current campaigns) optionally
paired with Starway's "Green Thunder" retexture. Razbam "Wings Over Vietnam" has no firm release —
do not plan around it. Architecture keeps the map swappable.

Scale on Caucasus: the coast is about 280 NM end to end against about 700 NM from Hanoi to
Saigon, so no layout reaches true scale; 1.5-2x is the floor. The 2026-11-13 Yankee Station
re-lay (Implementation progress, top) is at about 1.5x north of the DMZ.
