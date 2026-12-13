# Skynet is the IADS engine again — the MANTIS detour, closed

**Date:** 2026-09-12 (DM call)
**Replaces:** `414th-mantis-iads-HANDOFF.md`, `414th-mantis-migration-notes.md`,
`414th-mantis-vs-skynet-iads-parity.md`, `414th-mist-moose-shim-notes.md` — all four deleted
in the same change. `git show <this commit>^:docs/dev/design/<name>` recovers them.
**In-game pass:** checklist row G42.

## 1. The decision

The fork runs upstream's Skynet-IADS again, on upstream's MIST. The MOOSE MANTIS bridge
(`mantisiads`, 2026-06-24 to 2026-09-12) and the MIST-to-MOOSE shim (`mist_moose_shim.lua`,
2026-07-10 to 2026-09-12) are removed. Every other MOOSE plugin stays: upstream bundles
`Moose.lua` itself, and QRA, TIC, CSAR, Vietnam Ops, and cruise missiles run on it.

Scope was put to the DM as a choice and the answer was "Skynet + MIST only".

**2026-11-12:** MIST no longer loads. Skynet is unchanged and gets the MIST functions it calls
from `skynetiads/skynet-mist-compat.lua` (`retlab-mist-removal-notes.md` §4).

## 2. Why — the evidence

- **Skynet was never shown broken.** The parity note that made the 2026-06 decision recorded
  zero Skynet defects. Its reasons were a squadron member's opinion, "dormant" maintenance
  (last release 2023-12-29) and the MIST retirement. Its own verdict said "Skynet is actively
  broken right now is NOT established."
- **Every IADS bug since June was MANTIS or our bridge.** The prefix bug that left MANTIS
  controlling 0 SAMs for weeks (06-26); the SA-10 typed as a 6 km POINT site (06-27); the
  ground-start AWACS dropped from the net (06-27); the blind-network problem; the C2 layer dying
  after one mission (08-19, Python-side, found by juanjux #97 against Skynet).
- **The EWR corrections were forced by MANTIS's model, not by Skynet.** A Skynet SAM with no
  EWR coverage defaults to autonomous DCS AI and still fights (`AUTONOMOUS_STATE_DCS_AI` is the
  SAM-site default). A MANTIS SAM never self-detects, so the same laydown produced a blind net.
  Every EWR fix (the blind-network warning 06-27, the P-14/1L13 sites 07-04, the
  `fallback_classes` restore 07-27, the backstop removal 08-06) landed after the switch.
- **The diff-from-upstream argument was measured.** Against upstream's tip the fork's diff is
  334k lines. Skynet, MIST, the shim and the MANTIS bridge together are 16k of it (5 %).
  Restoring them is real and cheap; the fork's diff is the planner, the features, the tests and
  the campaigns.
- **HDSUC ships no Skynet profiles.** The installed mod folder has none. The S-400 / S-300V4 /
  SAMP/T / Pantsir-SM profiles are ours, from #851, carried in juanjux's open upstream #956.

## 3. What was restored, and from where

| File | Source | Delta from upstream |
|---|---|---|
| `resources/plugins/base/mist_4_5_126.lua` | upstream `dev` | byte-identical (same blob as the copy deleted 2026-07-10) |
| `resources/plugins/base/plugin.json` | upstream `dev` | plus the fork's `sortie_recorder.lua` work order |
| `resources/plugins/skynetiads/plugin.json`, `LICENSE.md` | upstream `dev` | byte-identical |
| `resources/plugins/skynetiads/skynet-iads-compiled.lua` | upstream #956 head (`juanjux/hds_2_1_0_and_ultimate`) | see §4 |
| `resources/plugins/skynetiads/skynetiads-config.lua` | upstream `dev` | see §5 |

Upstream's compiled Skynet has not changed since our removal (last real edit 2025-01, #443).

## 4. The compiled build — three layers

1. **Upstream's vendored Skynet** (baron-branch, build 2023-05-16), with Retribution's own
   hand-added units (P-37 in the S-200 profile, which sat outside its `searchRadar` block
   until 2026-10-16, the HDS SA-10B block). Adding `samTypesDB`
   entries here is the accepted pattern.
2. **The HDSUC profiles from #956**: S-400, S-300V4, SAMP/T, Pantsir-SM, and the renamed
   SA-10B radars. This is our #851 work as upstream will ship it, so the fork converges on
   upstream's file when #956 merges. **Drift-watch #956.**
3. **CurrentHill SAM profiles from `HFXLegion/Skynet-IADS`** (Apache-2.0, the same licence
   as Skynet): the Russia, US, UK, Germany and China packs — Buk-M3, S-350, Pantsir-S1/S2,
   Tor-M2, Patriot (CH), NASAMS 3, THAAD, HQ-22, Sky Sabre and the rest. That fork is walder's
   Skynet plus these data files and nothing else (2 commits ahead, 0 behind, 2025-07). Its
   `sampack_s300` file is **not** taken: it overlaps the #956 profiles and would override the
   SA-10 block. 14 of its 64 unit ids matched nothing because they lacked the mod's `CH_`
   prefix (12 US Patriot units, Pantsir-S2, Tor M2K). This note said those were unfielded;
   they were fielded, and fixed 2026-10-16 (below).

Plus two fork lines. **`isExist()` in `getDetectedTargets` (2026-09-22):** upstream skips a nil `target.object`, but a crashed aircraft's wreck stays a radar target that is non-nil and gone. Its `getTypeName` raised `Static doesn't exist` and aborted `evaluateContacts` every cycle, 174 times on test 38. Upstream Skynet has the same line; `tests/lua/test_skynet_engine.py` pins the guard, row G43 owns the fly. And `P14_SR` in the S-200 search-radar block, because the two SA-5 Legacy
Site layouts pair the S-200 with a Tall King. The coverage audit of 2026-09-12 read the
anti-air layouts and preset groups only and missed every radar a faction fields by class.
`tests/lua/test_skynet_unit_coverage.py` now checks every fielded radar against the database.

### Fixes from Juan's fork (2026-10-16)

Compared with `juanjux/Skynet-IADS` (Apache-2.0): stock Skynet 3.3.0 with baron-branch's
ActMobile and HDS profiles put back, plus a day of fixes (2026-09-07). Taken here as edits to
our file, each with a `RetLab:` comment. Harness: `test_skynet_engine.py`. Row B235.

| Fix | From |
|---|---|
| `CH_` prefix on 12 US Patriot ids, Pantsir-S2, Tor M2K | Juan |
| FPS-117 and FPS-117 Dome EWRs | Skynet 3.3.0 |
| P-37 moved into the S-200 `searchRadar` block; 1L119 Nebo-SVU and 55G6U Nebo-U EWRs | ours (found by the coverage test) |
| Fire Can (`SON_9`, HDS `Fire Can radar`) as an EWR, 2026-11-02: a KS-19 site reached Skynet as an EWR named after its Fire Can, which reported nothing. **Reversed 2026-11-28 (DM call):** a gun-laying radar tracks one target for its own guns and fed no SAM regiment, so `is_gun_radar_group` keeps a KS-19 site out of the network (node, connection, map and outside-AI view, old saves included) and the database entry is gone. Row B303 retired | ours (seen in a shipped F-4E mission's Skynet table) |
| Every flak group out of the network, 2026-12-12: a Shilka 0.8 NM from WHALE's SA-2 (Rolling Thunder 1967) was its Skynet parent, so the SA-2 stayed dark all mission while a player flew over it and Shrike shooters passed. **DM call:** `is_gun_radar_group` now matches any EWR-role group holding an AAA or AAA_RADAR unit (Shilka, Gepard, radarless guns). An SA-2 with only flak nearby is autonomous: plain DCS AI, radiating from mission start. Row B373 | ours |
| LvS-103, RBS 70, RBS 98, IRIS-T SLM under `CHAP_` ids | Juan; RBS 90 ours |
| HARM detection rolls for every radar that sees the HARM (the evaluated list aliased the contact's own) | Skynet 3.3.0 |
| A zero-speed contact skips only itself in the HARM scan, instead of `return` | Juan |
| A site going dark for a HARM turns its AI off; `goLive` turns it on (DCS multiplayer) | Skynet 3.3.0 |
| `relocateNow` turns the AI on before the route push | ours: with the line above, a mobile site hiding from a HARM never drove |
| `getTypeName` reads the category through `pcall(Object.getCategory, ...)` | walder PR #105, via Juan |
| `isAirborneContact`: a bomb is no longer read as a ship (C-RAM) | walder #107, via Juan |

Not taken:

- **The F10 menu scoped to its own coalition** (#88). Our menu is a testing tool for every
  player; scoped, a blue tester could not read RED's network.
- **His performance pass** (event dispatch, contact index, ammo and position snapshots). Our
  freeze profile measured Skynet at 2.2 s of Lua against MOOSE's 16.6 s, and he lists the
  event dispatch as untested in DCS.
- **SA-20 with a Tin Shield** (#94): no layout of ours pairs them.
- **His whole build:** it lacks our wreck guard, `P14_SR` and the Iran pack.
- **Iron Dome and David's Sling** (`israel_2017`) have no Skynet profile in either build; the
  coverage test lists the ELM-2084 as a known gap.

### Cover needs line of sight (2026-10-21, test 63)

Skynet makes a SAM the child of any radar whose nominal range reaches it, ignoring terrain. A
child SAM keeps its own radar off until a parent hands it a target. In test 63 the MUDSKIPPER
SA-11 (Turkish south coast) had one parent: a Box Spring 82 NM away, north of the Taurus. The
Box Spring's runtime range is about 108 NM (pydcs 300 km / 5^¼). It never tracked the package,
so the SA-11 stayed dark with jets inside 16 NM at 10,000 to 23,000 ft for over a minute and
never fired. Tests 59, 60 and 62 on the same build had normal SAM shots, so it is not a
regression.

Fix (Brady's call, line of sight over a distance cap): `buildRadarAssociation` links a ground
parent (EWR, or a SAM acting as one) only if `land.isVisible` holds from the parent radar plus a
10 m mast to a point 10,000 ft above the child's radar. Any parent radar to any child radar
counts. An AWACS keeps range-only cover. A SAM left with no parent goes autonomous, which is
plain DCS AI radiating from mission start (`AUTONOMOUS_STATE_DCS_AI`). In test 63's laydown that
flips two red sites (MUDSKIPPER and the FAWN Rapier, both about 80 NM from a Box Spring); every
other red SAM has a radar within 45 NM. Harness: `test_skynet_engine.py`. Row B270.

### One airborne check per cycle (2026-11-26)

`evaluateContacts` filtered the contact list through `isAirborneContact` (a `getDesc()`
call each) once for every SAM site it cued. It now filters once per cycle and hands the
same list to every site. Taken from Drexyl's `Retribution-Moose` branch (his upstream
MIST removal, not yet a PR). Harness: `test_each_contact_is_checked_once_however_many_sites_it_cues`.

## 5. The config bridge — upstream's plus three additions

Upstream's `skynetiads-config.lua` is kept whole. Three blocks are added, all harness-tested
in `tests/lua/test_skynet_bridge.py`:

- **Point defence must be able to engage a HARM (2026-09-22).** Skynet's
  `shallIgnoreHARMShutdown()` keeps a SAM emitting under a HARM when its point defences have
  enough missiles and launchers for the HARMs inbound. It checks `getCanEngageHARM()` for the site
  itself but not for the point defences. The layouts' PD slot takes any faction unit of class
  `SHORAD` (`fill` draws from the whole faction), and that class includes the IR-only Strela-1
  and Strela-10. Test 37's red point defences: SPARROW got a Tor; MAVERICK (SA-11) and QUAGGA got
  two Strela-1s; THRUSH and MOLE got guns only. MAVERICK's Strelas could hold the Buk live into
  four HARMs with nothing able to shoot them. The bridge now pairs a PD only when Skynet's own
  type database rates it HARM-capable (Tor, S-300, Patriot, NASAMS, C-RAM in this build — not
  the Tunguska or Osa), and logs the rest, which still join the network as ordinary SAM sites.
  Upstream carries the same wiring. Row G30 owns the fly.

- **DeadC2.** The campaign emits, per coalition, the C2 nodes it already knows are destroyed
  (`IadsNetwork.dead_c2_names`, kept from the 08-19 fix). Skynet reads a SAM with no comms or
  power object as fully connected (`genericCheckOneObjectIsAlive` returns true on an empty
  list), and a node killed on an earlier turn may have no DCS object left (destructible scenery
  never has one). The bridge registers each named node as a stand-in that answers
  `isExist() == false`; a command centre stand-in also answers its coalition and type. Skynet
  asks nothing else of a node object. Without this, the SAMs behind a bombed power station come
  back fully operational on the next turn, and losing every command centre hands the coalition
  perfect command (`isCommandCenterUsable` is true on an empty list).
- **AWACS fold.** A ground-starting AWACS is not a spawned group when the bridge runs, and
  upstream's bridge skips it for the whole mission. Ours keeps looking every 60 s for 90 min,
  reading the coalition from the campaign's `AWACs` entry (emitted by `luagenerator`), and
  adds the aircraft once it exists. Skynet accepts a new EWR after activation.

## 6. Constraints carried over from the MANTIS period

These cost missions to learn and still hold, or hold in a changed form:

- **`enableEmission` is what Skynet uses to go live and dark** (three calls in the compiled
  file). The hard constraint that `enableEmission(false)` crashed DCS came from the C-130 line,
  where the script toggled it on player-driven events; upstream has flown Skynet on it for years
  and this fork did until June without a recorded crash. Row G42 watches for it.
- **The "never call `enableEmission`" hard constraint was LIFTED 2026-09-28 (DM call).** Skynet
  has called it in every mission since 2026-09-12, and tests 30, 32 and 33 (25 min to 2 h 14 min)
  ran with no fault. The one recorded crash was the C-130 script's. The C-130, growler and
  cruise-missile plugins still hold sites with ROE `WEAPON_HOLD` and do not touch emissions;
  that is now their design, not a rule, and moving any of them to emissions is its own change
  with its own flown test. Skynet re-asserts ROE itself, so the plugins' ROE writes are
  self-healing under it; Skynet also sets emissions itself, so a plugin that darkens a radar
  would be competing with the engine.
- **A campaign still needs early warning.** Under Skynet an uncovered SAM fights autonomously
  rather than staying blind, so the failure is softer, but a network with no EWR and no AWACS is
  a set of isolated sites, not an IADS. The `fallback_classes` on the EWR layout stays
  load-bearing.
- **The dead-C2 graph fix is Python-side and stays.** `iads_nodes` keeps dead C2 nodes and
  edges; `DeadC2` names them. This is the juanjux #97 hole, which was live against Skynet too.
- **Skynet has no name-prefix matching**, so the `escape_prefix` lesson does not apply to it.
  It still applies to every MOOSE `SET_*` filter the fork uses (intercept, cruise missiles).
- **Never spawn a backstop EWR** (§1) is engine-independent and unchanged.
- **Point defence** is explicit under Skynet (`addPointDefence`, from the emitted `PD`
  arrays), so the SEAD-triggered SHORAD link that the MANTIS bridge built has a native
  equivalent. Row G30 is re-pointed at it.

## 7. What was removed with the bridge

- The MANTIS plugin options: emissions control, the SEAD scoot radius (B81), the MEZ band
  override, the per-band active-SAM caps, the SHORAD link timings, the C2 poll. Skynet's own
  options (`actMobile*`, `adjustGoLiveRange*`, the radio menu) are back in their place.
- The generation-time blind-network warning in `luagenerator`. Under Skynet an uncovered site
  goes autonomous, so the warning's premise ("its SAMs will never engage") is false.
- `MANTIS_MANAGED_ROLES` in the AI-sleep emitter is `IADS_MANAGED_ROLES`: the same three roles,
  because Skynet drives the same groups.
- The `engine` marker in the emitted IADS table. Nothing reads it.
- The Lua harness tests for the bridge and the shim.

## 8. Not done, and why

- **No engine selector.** Upstream has none; the `IadsEngine` enum stub stays only so
  2026-06 to 2026-09 saves unpickle, and `_migrate_legacy_settings` drops the value.
- **The HDS fallback_classes / faction EWR content** is untouched. It was right for MANTIS and
  is still right.
- **The MOOSE plugins are untouched.** Rolling back MOOSE was put to the DM and declined; it is
  not a diff reducer.

## Flown 2026-09-15 (test 32) — AI DEAD against a netted site

Two identical DEAD four-ships met two SA-11 sites on one AI-only Persian Gulf turn.

- WEKA's target had already lit up on the SEAD escort Hornets ahead of it. The Vipers fired
  eight HARMs, killed two launchers, and came home. The two Hornets died lighting it.
- KIWI's target stayed dark until the Vipers were inside 30 km, then fired ten. All four
  Vipers and the Mirage escort died. Not one shot was fired back.

The mechanism, read from the compiled Skynet: a netted site's default is
`GO_LIVE_WHEN_IN_KILL_ZONE` (line 3040), and DCS AI fires a HARM only at an emitter. A site is
live from T0 only when it is autonomous (`setToCorrectAutonomousState`): no covering EWR or
SAM-as-EWR in detection range with power and comms, no usable command centre, or no active
connection node. The sites-dark half of G42 works exactly as designed and it costs every AI
DEAD flight its shot.

The planner-side answer is recorded as row 8 of
[retlab-planner-doctrine-mining-notes.md](retlab-planner-doctrine-mining-notes.md): AI DEAD in
net order. The DM took the minimal shape the same day: `DegradeIads` offers detectors before
opportunistic SAMs, the reactive tier is unchanged, and the full coverage-query rule stays
recorded and unbuilt. Do not tune `adjustGoLiveRange` for this without a fresh call, and do
not plan the escort as bait. In-game row: B126.

Checked on the CSAR save the same evening: inert there. Every blue DEAD comes from the reactive
tier, and each red site has 2–6 covering EWRs at 162–216 nm plus 1–4 SAM-as-EWR parents, so no
EWR-first ordering cuts the net. What does cut it is the command-centre pair: with both dead
`isCommandCenterUsable` is false and every site goes autonomous, which for vanilla units means
live from T0. That is the lever a future rule would use, and it is not built.

Also seen: `0002 | OKAPI (SAM)`, an SA-11 site regenerated as four launchers after losing its
search radar and command post on turn 1, is rejected by `setupElements` (no search radar) and
fights as plain DCS AI, radiating from T0. Its eight launches killed three BARCAP Tomcats. Any
radar SAM that loses its search radar comes back this way; it is outside the net and HARM-able.

## Sites the config never named (2026-09-21)

A campaign with an `iads_config:` block got its nodes from the block's keys and nothing
else. A site the author did not name -- an anonymous Ground-N slot the faction filled
later, a SAM the author did not foresee -- was never exported to Skynet at all: not
cued, not directed, and the power station beside it meant nothing to it. Range-built
networks never had the hole. Found in juanjux/dcs-escalation#336, verified in
`initialize_network_from_config`.

- `IadsNetwork._enrol_sites_the_config_does_not_name` runs after the config and wires
  by range only the sites the block does not name. Named sites keep exactly their
  authored connections.
- `enrol_sites_that_arrived_late` repairs a save on load (`Migrator`): any site with no
  comms or power link is wired by range, once. Basic-mode networks are untouched.
- `tests/theater/test_iads_unnamed_sites.py`. Checklist row B133 is the in-game half.

### Rebuilds and ships (2026-10-06, juanjux/dcs-escalation#452, #453)

- `update_tgo` rebuilt every node of a config campaign from the config, so a site the
  config never named came back with no grid. It now uses the config only for the sites
  it names and range-wires the rest. It no longer removes from `nodes` while iterating.
- `_add_connections_from_config` reads with `.get`: the defaultdict read inserted an
  empty entry, which made the late-enrol repair treat the site as named. The migrator
  drops empty entries the campaign yaml does not write; if the campaign cannot be
  found it drops nothing, because an authored bare entry looks the same.
- Ships make their own power and carry their own radios: range wiring skips them, the
  late-enrol repair skips them, and the migrator removes their range-built grid links.
  Config-named ships keep what the config writes.
- `tests/theater/test_iads_config_and_ships.py`.

### Self-powered sites (2026-10-29, from juanjux/dcs-escalation, LGPL-3.0)

Range wiring gave every land SAM a power-station link, so bombing the nearest station
switched off a Patriot that deploys with its own EPP-III. DM call 2026-10-29: any site
with a live `UnitClass.POWER` unit is off the grid, the §85 5I57A diesels included.

- `brings_its_own_power(tgo)` reads every unit of the site, not only the IADS group
  (Juan's reads the one group), so a generator in a support group counts.
- `is_bypassed_power_link` drops the power link when the mission is written
  (`iads_nodes`): Skynet reads an empty power list as powered, so no Lua change. The link
  stays in the network, so a dead generator puts the site back on the station next turn.
- The map's IADS layer, the outside-AI IADS view and HQ requests' "wired into the IADS"
  test skip the same link. Comms links are untouched.
- `SAMPT_MGE` was classed `Logistics` (so never a generator here); it is `Power` now.
- `tests/theater/test_iads_self_powered.py`. Checklist row B298 is the in-game half.
## The flag defaults from the miz (2026-09-21)

`advanced_iads` only chooses the network mode. What range mode consumes is the command
centre, comms tower and power station statics the author placed, and with none of them
the flag changes nothing: every site is a node with no connections, which is basic mode
by another name. Measured across the 54 campaigns without the flag (50 omit it, 4 write
`false`): 51 place no buildings at all, and 3 placed them without the flag — Desert Sabre
(12 comms towers, 12 power stations, and `advanced_iads: false` written over them), Allied
Sword (a command centre, 2 power stations), Retake the Falklands (2 command centres, a
comms tower). Their SAMs were never wired to the buildings standing beside them.

- `Campaign.from_file` now sets the flag whenever the miz places any of the three statics
  (`miz_carries_iads_infrastructure`, a text scan of the zip's mission entry, under a
  second for the whole catalogue). An explicit `false` does not override the buildings —
  Desert Sabre is the case that decided it — and the wizard's Advanced IADS box, which is
  enabled for any campaign the flag is on for, is the per-game opt-out.
- **Nothing is placed** (DM call 2026-09-21). A campaign with no buildings stays basic.
  Synthesising infrastructure for the 51 was proposed and declined.
- `tests/retlab/test_iads_promotion.py`. The in-game half is row B133's pass on one of
  the three: a Desert Sabre SAM goes down with the power station beside it.
