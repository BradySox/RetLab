# Native DCS DTC cartridges (§74) — format reference + design

**Status:** LANDED 2026-07-19. This note is the source of truth for the cartridge
JSON shapes; read it before touching `game/missiongenerator/dtc/`.

## Where the format came from

Two authoritative sources, cross-checked:

1. **A working mission** — `Operation Broken Chain M1 v.2-personalized.miz`
   (hand-built, flown MP 2026-07-18): 12 client FA-18C + 8 client F-16C, every
   unit carrying the `DTC.Cartridges`/`AutoLoad` block, two `DTC/*.dtc` files
   ("Package Data FA-18C/F-16C"). The user's own Hornet pre-loaded everything with
   zero pilot action — the proof the mechanism works end-to-end in multiplayer.
2. **The DCS ME's own DTC editor** — `E:\DCS World\CoreMods\aircraft\FA-18C\DTC\`
   and `...\F-16C\DTC\` (per-jet descriptors: data model, element constructors,
   defaults, limits, import filters) plus
   `MissionEditor\modules\me_managerDTC.lua` (the miz read/write + unit binding).
   **"DTC-capable" is the unit DB flag, not the descriptor folder** (checked
   2026-08-22): `fillTypes()` lists a type when `DB.unit_by_type[t].DTC` is
   true, and `loadDescriptors()` then loads `<module>/DTC/<type>_DTC.lua`. Both
   halves must be present. Install-wide on 2.9.28 the flag is declared six
   times, and only three of them are usable:

   | Declaration | Verdict |
   |---|---|
   | `FA-18C/FA-18C_hornet.lua` = `true` | capable |
   | `F-16C/F-16C.lua` = `true` | capable |
   | `F14/Entry/F-14B.lua` = `rewrite_settings.Name == "F-14BU"` | capable, **F-14B(U) only** — the plain F-14B reads no cartridge |
   | `FA-18C/FA-18C.lua` = `true` (the AI Hornet) | no `FA-18C_DTC.lua` exists |
   | `MiG-29-Fulcrum/MiG-29-Fulcrum.lua` = `true` | capable, but only with ED's full-fidelity **MiG-29A** module (early access since 2025-09-19). This PC has only the AI model, which ships the `DTC/` descriptor. Not built: nobody here can fly it |
   | `CH-47F/CH-47F_bl1.lua` = **`false`** | descriptor folder ships, flag does not — **not capable** |

   The CJS Super Hornet mod sets its own flag in
   `Entry/FA-18EFG_AIRCRAFT_DATA.lua` and ships `DTC/{FA-18E,FA-18F,EA-18G}_DTC.lua`.
   **Do not read the capable set off the `CoreMods/aircraft/*/DTC` folders** —
   that is how CH-47F got wrongly listed here until 2026-08-22. The Fulcrum went
   the other way: it was called AI-only from 2026-08-22 to 2026-12-22, because
   the full module is not installed on this PC. Its early access manual (p80)
   says the DTC manager programs its 3 waypoints, 3 airfields and 3 RSBN beacons.

The retired §11 export predated all of this: it wrote cartridges to the local
Saved Games library (no MP distribution) against a DCS build whose pre-load didn't
fire. The in-miz + `AutoLoad` shape is what fixed both.

## The contract

- `DTC/<name>.dtc` at the miz **zip root**, pretty-printed JSON:
  `{"data": {…}, "name": <name>, "type": <unit type id>}`. The descriptor's own
  `data` table carries `name`/`type`/`terrain` members again — mirror that.
- Per-unit mission block:

  ```lua
  ["DTC"] = {
      ["Cartridges"] = { [1] = { ["default"] = true, ["name"] = "<name>" } },
      ["AutoLoad"] = true,
  },
  ```

- The cartridge **name is the file name** (manager: `ExportToJSON(tempMissionPath
  .. "DTC/" .. name .. ".dtc")`) — keep it filesystem-safe; units reference it by
  string. Multiple cartridges per unit are legal (one `default`); we emit one.
- No mission-level registry exists — the unit refs + files are the whole contract.
- **Terrain gating:** the ME import drops WYPT/TCN sections whose `terrain` ≠
  `getCurrentTerrainID()`. Emit `game.theater.terrain.name` (the same string
  pydcs writes to the miz `theatre` entry).

## Units & conventions (empirically confirmed)

| Thing | Value |
| --- | --- |
| ETA / TOS | seconds since **Zulu** midnight of the mission day — NOT the local mission clock. See the ETA correction below; the original reading of this row was wrong and shipped wrong for a year. |
| Altitudes | meters (4572.000000018288 = exactly 15,000 ft) |
| Speeds | **km/h** (the ME's unknown-leg default is 463.0 = 250 kt) |
| Coordinates | mission-internal terrain XY (x = north, y = east) |
| Hornet MEZ ring radius | **NM** (`detectionRange / 1852` in the editor) |
| Viper THREAT_PTS radius | **meters** |
| Comm channel names (Hornet) | ≤5 chars, uppercase alphanumeric (the ME import filter `custom_input_filter_*`); Viper channels have **no** name field, and use `freq` not `frequency` |
| Modulation enums | Hornet defaults 0 except CUE/MAR (1); Viper defaults 1 throughout — mirror the per-jet defaults files, don't reason about AM/FM |
| Empty sections | serialize as `[]` (Lua empty table), not `{}` |

## Editor-mined limits

Hornet: 59 waypoints (`MAX_WAYPOINT_NUM`), 3 route sequences, 9 CAP points, 7
corridors × 14 points, 3 FAOR + 3 FLOT lines × 7 points, 40 MEZ threats, COMM
channels 1–20 + `Channel_G/M/C/S` + `Guard` bool. Viper: **25** steerpoints (the
DTC editor's cap, not the jet's 699), 4 GEO line sets (L1–L4 flags on each
point), 15 THREAT_PTS, 20+20 COMM channels.

## Element shapes (constructor-exact)

- **`alt` on a point is the GROUND under it, not the height you fly it at.** Both
  jets, and it is the single easiest field to get wrong. ED's own editors fill it
  from terrain — `alt = getAltitude(mapX, mapY)` in the Viper's
  `CoreMods/aircraft/F-16C/DTC/MPD/NAV_PTS.lua` and the Hornet's
  `FA-18C/DTC/WYPT/WYPT_NAV.lua` — and the Viper's loader defaults a missing one to
  **2000 m** (`F-16C_50_DTC.lua:791`), so it must be written and it must be an
  elevation. The height to fly is a separate field: `routeAltitude` on the Viper's
  point, `NAV_ROUTE[].alt` on the Hornet's. `altitudeType` (1 = MSL, 2 = AGL)
  qualifies **that** one — its combo box lives on NAV_Routes
  (`NAV_Routes.lua:508`), and the Hornet resolves AGL as
  `tmpAlt + getAltitude(x, y)` (`ROUTE_SEQ.lua:50-54`).
- **Hornet NAV_PTS**: `{wypt_num, id "STPT<n>", text_note, note, x, y, alt,
  altitudeType (1 MSL / 2 AGL), velocityType 3, R1/R2/R3, R<n>_order, +
  offset-aimpoint boilerplate (isOA false, idOA "OA<n>"…)}`; route data lives in
  `NAV_ROUTE = [ {"STPT<n>": {route_num, wypt_num, alt, altitudeType, speed, ETA,
  FIX_Time, TGT}}, [], [] ]`.
- **Viper NAV_PTS**: route timing inline on the point (`TOS`, `isTOSEnabled`,
  `speed`, `FIX_Time`, `routeAltitude`); the name rides `note`; OAP_1/OAP_2
  boilerplate.
- **NAV_SETTINGS** (Hornet): `TACAN {Mode (1=T/R, 2=RCV, 3=A/A), Channel,
  ChannelMode (1=X, 2=Y), OnOff}`, `ICLS {Channel 1–20, OnOff}`, `ACLS
  {Frequency 225–399.975, OnOff}`, `AA_Waypoint`, `Home_Waypoint {FPAS_HOME_WP}`,
  `Altitude_Warning {Warn_Alt_Rdr, Warn_Alt_Baro}` (feet).
- **CAP_PTS**: `{id "CAP_PTS_<n>", num, x, y, course (deg, 0=N), length (m,
  default 10 NM), diameter (m, default 5 NM), turn_direction "Left"/"Right",
  note}` — a real racetrack drawn on the SA page. We use it for CAP stations
  *and* tanker/AEW&C orbits (note = short callsign).
- **CORRIDORS**: `{id "CORR_<n>", num, note, points [{id "CORR_<n>_PT_<i>", x,
  y}]}` — 10 NM lane; unused in v1.
- **FAOR_FLOT**: `{FAOR: [...], FLOT: [...]}`, each line `{id "FLOT_<n>", num,
  note, points [{id "FLOT_<n>_PT_<i>", x, y}]}`. **The `Default_*` style indices
  are load-bearing**: the editor inits them to the NONE index (CAP 10, CORR 8,
  FAOR/FLOT 4, MEZ 4) and elements render with that class style — emit **1** for
  every class we populate or the elements may not draw.
- **MEZ_THRTS**: `{id "MEZ_THRTS_<n>", num, x, y, text (≤3 chars), threat_type
  (a name from `MEZ_THRTS_defs` — or **"Custom"**, the only type with a free
  radius), threat_ring_radius (NM), threat_level 1}`.
- **Viper GEO_LINES**: flat point list `{number (global 1..N), id
  "GEO_LINES<30+n>", x, y, alt, L1..L4 bools (set membership), note}` —
  consecutive numbers in one set connect as a polyline.
- **Viper THREAT_PTS**: `{number, id "THREAT_PTS<55+n>", x, y, threatName
  ("Custom"), radius (m), alt, elev, text, ring true, def_num 1}`.
- **Viper DEST**: `{number, id "DEST<80+n>", x, y, alt (m MSL, the field
  elevation), text (<=3 alphanumerics, the HSD label), note}` — editor cap 19,
  so ids run DEST81..DEST99.

## Design decisions

- **Per-flight cartridges** (vs the reference mission's per-type): each flight
  flies its own route; the comm plan + SA picture repeat across a package's
  cartridges. Names: `Retribution <callsign> <type id>` (+ ` 2` on collision).
- **Mirror, never re-plan, the comm channels**: the DTC's channel numbers must
  match the unit `Radio` table the allocator wrote (the kneeboard prints those) —
  the DTC only *names* them. Unassigned channels keep module defaults.
- **STPT n == kneeboard waypoint n** (flown 2026-07-19: the jet read Takeoff as
  WP 1, shifting every briefed number by one): the kneeboard numbers the plan
  from 0, so the cartridge does **not** emit row 0 (takeoff/spawn — the jet's
  native WYPT 0 is where it spawns anyway) and numbers from 1. Both jets.
- **Recon-fog discipline**: threat rings filter through
  `tgo.known_for(flight.friendly)` (the threat-intel kneeboard's own leaf) +
  (and, until the §50 ambush was removed on 2026-10-11, never `map_hidden`). Verified: Red Tide turn 1 → 0 rings; the flown turn-2 save
  → exactly the 5 TARPS-confirmed sites of 34. Generation runs inside
  `fogofwar.fog_intact()` (flown 2026-07-19 leak: the §18 reveal overview shorts
  `known_for` to truth for ANY viewer, and a DM generating with it ticked baked
  40 exact rings into a cartridge on an unscouted turn — the same latent leak
  existed for the threat-intel kneeboard). Any future generation-time consumer
  of fog-gated intel is covered by that wrapper; never read the fog leaves for
  a shared artifact outside it. That is data discipline, not what the pilot
  sees — the Hornet draws MERAD rings natively; see the manual cross-check.
- **The Hornet SA budget is priority-then-completeness**: support orbits →
  one racetrack per station (`dedupe_stations`) → leftover §6 wave tracks fill
  the remaining slots up to the hard nine. Never leave slots empty while real
  orbits were dropped — and never let wave duplicates squeeze the tankers out.
  (The Viper has no orbit element; its anchors stay one steerpoint per
  station.)
- **The jet DISPLAYS one CAP point — the selected one** (flown 2026-07-19: a
  7-entry cartridge drew exactly the `Default_CAP_Point` orbit). The CAP_PTS
  list is a flip-through library, so the pre-selected default is per flight
  (own station for a CAP flight, first tanker otherwise), and the
  see-everything-at-once picture lives on the §45 F10 drawings, which now
  paint the deduped CAP stations too.
- **Blue client flights only** — AI don't read cartridges; red clients don't
  exist in this squadron's use.
- **Best-effort everywhere**: per-flight failures skip the flight; pass-level
  failures leave the pre-feature miz. The feature must never block Take off.
- **Planner controls are per-flight, not more settings** (the "planners need
  more control" ask): `Flight.dtc_options` (`game/ato/dtcoptions.py`, pickled,
  setstate-defaulted) carries a tri-state enable + six section switches, edited
  on the Edit Flight **DTC tab** and threaded `Flight → FlightData →
  DtcGenerator`. An off section is **omitted** (never emitted empty) so the
  jet's own defaults stand — comms off must leave a pilot's hand-set presets
  alone, which emitting a defaults table would clobber.
- **TCN stations list deferred**: needs TACAN channel→paired-frequency data; the
  boat already auto-tunes via NAV_SETTINGS, which is the payoff.
- **Hornet ALR-67 CMDS/RWR + Viper CMDS/ELINT deferred**: the jets' own defaults
  are sane. A curated program table no longer needs hand-authoring — ED ships
  one (see the manual cross-check).

## Orbits and destinations — the 2026-08-22 rule

**Only the flight's own orbit is drawn, then the tankers and AWACS.** The Hornet SA
page displays one CAP point at a time (the selected one), so the list is a library
to flip through, and other flights' BARCAP stations were clutter the pilot never
asked for. Entry 1 is now the flight's own racetrack when it flies one (BARCAP,
TARCAP, tanker, AEW&C) — or, for a flight with no true orbit, a stand-in at its
**hold point** (the `LOITER` waypoint, else `JOIN`), so every jet gets a track
rather than none. The tanker and AEW&C orbits follow. `own_orbit_track()` in
`common.py` is the one implementation; the Viper's anchor steerpoints and the
Tomcat's reference points take the same list. `Default_CAP_Point` is always 1.

**The Viper's DEST page carries the enemy field the flight is working over.** The
HSD is where the crew wants the field they are attacking or fighting above, and
only the DEST partition draws an airfield. A red, non-naval control point within
10 NM of the target earns the slot right after the briefed divert, so the 19-slot
cap can never squeeze it out. Not a recovery option — it is kept out of the divert
slot on purpose.

## pydcs seams — DELETED 2026-09-13 (the fork reflects upstream)

The fork's pydcs pin is `BradySox/pydcs@0e871c2`: the 2.9.29 surgical branch with
[dcs-retribution/pydcs#39](https://github.com/dcs-retribution/pydcs/pull/39)
cherry-picked on top, so `Mission.add_dtc_cartridge` / `FlyingUnit.add_dtc_cartridge`
exist here exactly as in the upstream carve. `cartridge.py` is the model only;
`generator.py` calls the pydcs API; the post-`Mission.save` zip append is gone, and
because pydcs writes `DTC/*.dtc` inside `save` the §66 archive copy carries the
cartridges by construction. The `FlyingUnit.dict` wrap and the append lived here
from 2026-07-19 to 2026-09-13 (`git show 78085dfd7:game/missiongenerator/dtc/cartridge.py`).
**When #39 merges upstream, re-pin to upstream's SHA and drop the cherry-pick.**

**The Retribution-side carve is open: [dcs-retribution#966](https://github.com/dcs-retribution/dcs-retribution/pull/966)
(draft, 2026-09-12, DM exception to the PR freeze).** Hornet and Viper only, the
B28-verified content only, and **only what the miz cannot already deliver** (DM
rule 2026-09-13): the Hornet COMM presets and an airfield-elevation table were
built and then cut on that rule, so upstream steerpoints read 0 — stated in the
PR as the known gap. **Synced 2026-09-22 (DM: "add it to the upstream PR along
with anything else we are missing"), head `b085da04`:** the Viper's anchors stop
at STPT 24 so 25 stays the bullseye, the Hornet flags one TGT per sequence, the
fronts chain into one continuous boundary (the B115 gate lifted by that call;
upstream's fronts are straight, so the carve chains straight bars), and the tanker
boxes ride Hornet FAOR and Viper GEO L2-L4 (**sized 2026-09-29** to the F10 marker's
half-width from the tanker's orbit speed; the four-corner drawing added with it went
when the tanker box route was removed 2026-10-09). **Upstream's boxes are the nearest
tankers of any type** (DM call, same day): upstream has no boom/probe model (the
fork's is the held #243 answer, inventory item 28), so a Hornet's one visible box
can be a boom tanker, the 2026-09-13 defect; the PR states it. **Not carried:**
§102 saved points, ported from juanjux's fork; he said on #966 the same day that
he carries them, and the reply there points him at the free route sequence 2. The
Tomcat, the ROE table and CMDS still wait on B91/B104. It uses pydcs #39's seams (pin
at the PR-branch SHA, which pip resolves through GitHub's PR refs). Work in the
isolated worktree `..\retribution-pr-dtc`, which has its own venv on the #39 pin.
**Synced 2026-09-30, head `55b8d4e3` (DM OK in the thread):** the Hornet COMM names
are back in the carve (a mirror of the unit's `Radio` table, so no frequency
changes); tanker boxes take their half-width from the tanker's orbit speed (20-degree
turn plus 3 NM, 2 NM floor; `FlightData.patrol_speed` added upstream); and the
campaign setting is `DTC data cartridges`: Off / Pilot loads it (default) / Load at
spawn, since upstream has no per-flight tab to choose. **Still not carried:** the
terrain height grids (a data file upstream would own), the §98 borders and their
tags, and the DTC tab (a follow-up PR once #966 merges).

## Open items

- **B28 in-game pass** — the one genuine unknown is AutoLoad on the §64 spawn
  paths (uncontrolled-at-t=0 carrier clients, late-activated delayed flights);
  the reference mission's jets were plain ramp starts. Also eyeball: SA-page
  FLOT/CAP/MEZ rendering, COMM names on the DDI/UFC, Viper DED steerpoint notes.
- **B91 in-game pass** — the F-14B(U), whose first step is an ME import and needs
  no sortie.
- ~~CH-47F builder~~ — **dead, 2026-08-22.** The Chinook sets `DTC = false`.
- **MiG-29A builder** — not built (DM call, 2026-12-22). The full module reads a
  cartridge (`Program_1`-`3` of points, route, airfields, RSBN, target point,
  weapon settings, CMDS, radio, ADF), but only its owners can check one.
- **`ELINT` on the Viper** — the authored F-16C cartridge in the same package
  carries a top-level `ELINT.RWR` table: per-emitter `PRI` (priority), `search`,
  `display` and `unknown` flags, three bands. We emit none of it. A campaign-aware
  version would rank the emitters the mission actually fields, which is real data
  rather than invented values — the first honest v2 candidate. Nothing built.
- v2 candidates: TCN stations, ALR-67/CMDS program tables, corridors for transit
  lanes.

---

## Cross-check against the ED flight manuals (2026-08-18)

Sources: the F-16C and FA-18C Early Access Guides in `references/manuals/`, read
against the live descriptors in `E:\DCS World\CoreMods\aircraft\*\DTC`. Page
numbers are physical PDF pages.

### The Hornet draws enemy SAM rings without the cartridge

FA-18C guide p205: an air defence unit "placed in the mission, and not to be
hidden" appears on the SA page at its true position, ringed at its engagement
range. No detection required; the cartridge is not involved.
`Game._reveal_merad_groups` forces `hide_on_mfd = False` on every MERAD, so
those rings are always on for a Hornet client.

What this means for §74: the `MEZ_THRTS` fog gating is right as data discipline
but does not control what the pilot sees. An unscouted MERAD site is on the SA
page anyway. §74's rings add the SHORAD/LORAD picture the jet omits, plus a
redundant copy of the MERAD ones. Do not cite §74 as what keeps unscouted sites
off the display — §7's `hide_on_mfd` is, and it exempts MERAD on purpose.

### Viper: auto-sequencing stops at STPT 20

F-16C guide p223: with sequencing set to AUTO, "automatic sequencing will only
be performed from steerpoints 1-20". The nav partition itself runs to 25.
`MAX_ROUTE_STEERPOINTS = 20` now caps the flown route; support anchors fill
21-24. A longer route loses its tail rather than shipping steerpoints the jet
will not advance to. The kneeboard route table prints "-" on the rows past 20
(`route_numbers`, 2026-09-23); until then it went on numbering them, so "21
LANDING" on the card was an anchor in the jet.

### Apache: target points sit at field elevation

Until 2026-09-23 every T-point was written at 0 m. The Apache manual has the
TADS slave to an acquisition point "3-dimensional location", so a site on high
ground cued below itself. T-points now take `nearest_field_elevation`, as the
Viper's threat points already did.

**STPT 25 is the bullseye and must stay empty.** Guide p325: "The steerpoint
normally used for Bullseye is steerpoint 25 and is automatically configured as
such when a mission is loaded." `MAX_STEERPOINTS` was 25 until test 36, where the
DED's STPT 25 read the mission's AWACS orbit anchor to the metre while the
kneeboard's bullseye read Aleppo. The miz's own bullseye was correct -- §95 pins
it -- and the cartridge was overwriting it. Now 24.

### Viper: the MPD upload can write CMDS

F-16C guide p126, on the MPD partition: "The CMDS MODE knob must be set to the
STBY position on the CMDS control panel prior to uploading the MPD file
partition to prevent erroneous data entry into the CMDS settings." The
descriptor confirms `data.MPD.CMDS` is a real section.

§74 emits steerpoints, which live in MPD, and `AutoLoad = true` fires with no
pilot action — nothing can set STBY first. We emit no CMDS content, so there
may be nothing to write, but that is an assumption. The DTE format's advisory
messages are the observable. Checklist **B28** carries the check.

### Viper: partition boundaries, confirmed exactly

| Partition | Steerpoints | §74 |
| --- | --- | --- |
| Navigation | 1–25 | `STPT<n>`; route capped at 20, anchors 21–24, **25 left to the jet's bullseye** |
| Ownship markpoints | 26–30 | not emitted |
| Geographic lines | 31–55 | `GEO_LINES{30+n}`, capped at 25 |
| Pre-planned threats | 56–70 | `THREAT_PTS{55+n}`, capped at 15 |
| Destinations | 81–99 | not emitted |
| Datalink markpoints | 500+ | not emitted |

The id arithmetic already matched. The missing piece was a **total** GEO_LINES
cap: 4 sets × 8 points allowed 32, whose ids reach `GEO_LINES62` — inside the
threat partition. `flot_segments` yields 2 points per front, so 8 was the real
maximum and nothing shipped wrong; the guard protects the corridor work in Open
items. The editor's own refusal is `#data.MPD.GEO_LINES > 24`.

### Viper: steerpoints have sub-types

F-16C guide p202: a navigation steerpoint draws as a circle, an IP as a square,
a target as a triangle. `NAV_PTS_Types` accepts `STPT` / `IP` / `TGT` and keeps
the `STPT<n>` id prefix regardless of sub-type. §74 emitted `STPT` for
everything; it now marks target waypoints `TGT` and ingress waypoints `IP`. The
old "the Viper marks targets via the route, not a point flag" comment was wrong.

### ETA / TOS were local; the cartridge clock is Zulu (2026-08-19)

**The bug §74 shipped with, reported from the cockpit and confirmed three ways.**

The ME's own DTC manager states the base outright
(`MissionEditor/modules/me_managerDTC.lua`):

```lua
function getTime()
    return Mission.mission.start_time - (Terrain.GetTerrainConfig('SummerTimeDelta') * 3600)
end
```

Mission time is theater-local; the cartridge's clock is that minus the map's
UTC offset. Both jets agree:

- **Hornet** — "Based on a Time on Target, or TOT, using **Zulu time**" and
  "enter the hour:minute:second for the TOT based on Zulu time" (guide p123).
- **Viper** — the CRUS TOS page shows the desired TOS beside **System Time**
  (p107), and System Time "displays the internal system time in a 24-hour time
  format based on **Zulu time (UTC)**" (p103, p115). The required-ground-speed
  readout is TOS minus System Time, so TOS is Zulu.

`seconds_of_day` emitted raw local seconds-of-day, so **every ETA and TOS in
every cartridge was out by the map's offset** — 4 hours on Caucasus, Syria +3,
Marianas +10, Nevada −8. It now converts through `game.theater.timezone`, whose
per-theater values mirror DCS's `SummerTimeDelta`.

The base stays the mission day's Zulu midnight rather than the wall clock's, so
a sortie crossing 00:00Z hands the jet increasing times. The editor's TOS field
carries a days component for exactly that case.

**Why the original reading looked confirmed.** The evidence was a hand-built
mission where a human typed 07:19:13 into the ME's ETA boxes for an 07:00 local
start. That confirms the *encoding* (seconds since midnight) and says nothing
about the reference — the human typed local into a field the jet reads as Zulu,
which is the same mistake in a different chair.

### The Viper kneeboard now reads Zulu too (2026-08-19)

Fixing the cartridge exposed a second half of the same problem. The Hornet
family carried `utc_kneeboard: true` (FA-18C/E/F and EA-18G yamls) and the **Viper
had no flag**, so its card printed local while its avionics ran Zulu — card and
DED an offset apart. (The flag was later found to drive almost nothing, and is now
on the Viper alone — see the two sections below.)

`F-16C_50.yaml` now sets `utc_kneeboard: true`, sourced to the guide's System
Time definition (p103).

### Scoped to the Viper alone (DM call, 2026-08-21)

`utc_kneeboard` was on **twelve** airframes: the FA-18C since 2022-01-09 (upstream's
own "Add aircraft property for Zulu time preference"), the Super Hornets and EA-18G
since 2023, the six VSN F-35s since 2026-01, and the F-16C added 2026-08-18. It had
never reached the flight-plan table on any of them, so making it work lit up every
one at once.

**It is now on `F-16C_50.yaml` and nowhere else.** The reported defect was the
Viper's card disagreeing with its DED; the DM's read is that every other airframe
was already correct and none of them cares what the Viper shows. The eleven other
yamls had the line removed.

One line does not return to its exact pre-2026-08-20 state: those cards' BLUF TOT
used to print **Zulu only** (`TOT 14:36:29Z`), because the old path converted it and
nothing else on the card followed. They now print local, like the rest of that card.
That is a change toward local-only consistency, not away from it.

**Do not re-add the flag to the Hornets or the F-35s** without a fresh call. The
FA-18C guide does say its TOT is entered "based on Zulu time" (p123) and its
cartridge push times are Zulu regardless of this flag — `seconds_of_day` converts
unconditionally — so the argument for putting it back exists and was heard and
declined. Upstream keeps its twelve: the carve in
[#949](https://github.com/dcs-retribution/dcs-retribution/pull/949) is code-identical
and diverges only in which yamls set the flag.

### "The flag already drives every kneeboard time" was wrong (fixed 2026-08-20)

That sentence shipped in the 08-19 change and in the features doc. The flag drove
the BLUF's TOT and the friendly-packages page. It did **not** drive the
flight-plan table, the Support Info package TOT, or the AWACS/tanker station
times, so one Viper card carried two clocks four hours apart. Flown 2026-08-20 on
the Persian Gulf (+4): the DED read 10:38:37 under a BLUF of `TOT 11:12:14Z` over
a flight-plan row reading 15:12:14 for that same TOT.

The conversion looked plumbed because it was: `KneeboardGenerator` converted the
mission start time and passed it to `BriefingPage`/`SupportPage` as `start_time`.
Both stored it and neither used it — `FlightPlanBuilder` takes `start_time` and
prints `waypoint.tot` / `waypoint.departure_time` raw, and `SupportPage.start_time`
was read by nothing at all. A dead parameter that looks load-bearing is what made
the claim believable. The parameter is now deleted from all three.

### Both clocks, not one (the shape, and why)

The first fix converted the card to Zulu outright. That is the wrong shape for
this squadron, and upstream said so first: on #949 Starfire13 pointed out that a
squadron flying multiple types coordinates off the **standard kneeboard time**,
not Zulu, so a Zulu-only Viper card stops matching its A-10 and F-15E wingmen.

So a Zulu airframe's card now carries **both**:

- **The flight plan's Time column** carries the pair on one line, both figures
  labelled and **Zulu leading**: `14:28Z 17:28L`. Zulu leads because it is the
  figure the DED shows, so it is the one being cross-checked in the cockpit; local
  follows for the wingman who is not (DM call 2026-08-21). Three constraints produced that shape.
  Stacking was tried first and flown 2026-08-21 — doubling nine waypoint rows
  pushed the Laser Code table off the bottom of the page. **Thirteen characters is
  the budget**, measured against `KneeboardPageWriter._fit_col_widths`: the fitter
  rebalances columns to the page width, so adding characters moves the wrap rather
  than removing it, and `17:28:52L 1428Z` at 15 brings the second line straight
  back. Both figures carry a suffix; marking only one made it read as the
  authoritative time on its own.
- **The Departure column carries Zulu only, labelled.** The pair here takes the
  Time column's last character back and wraps both. It holds one row on a typical
  plan, so it shows the half being checked against the DED and leaves the offset to
  the Time cell beside it.
- **Seconds live in prose.** The BLUF's TOT and the Support Info line read
  `14:53:16Z (17:53:16L)`; they are not under width pressure. An airframe that does
  not ask for Zulu keeps its seconds in the table too, and gets no `L`.
- **Colour separates the pair, the suffixes only confirm it.** The local figure is
  drawn in `col_nav`; Zulu keeps the page's own foreground, because it is the
  figure the DED shows and the darkest ink on the page should be the one being
  checked against the cockpit. `tabulate`
  renders a table as one block in one fill, so `KneeboardPageWriter.table` gained a
  `highlight` regex + fill: matched runs are drawn as separate segments, advanced
  by measured width so the columns land exactly where the single-call path puts
  them, and the cursor is left where `text()` would leave it so nothing below the
  flight plan moves. `LOCAL_CELL_TOKEN` matches the cell form (`17:28L`) and
  deliberately not the prose form, where a naive pattern would colour the
  `53:16L` tail of `17:53:16L`. Pinned by
  `tests/missiongenerator/test_kneeboard_zulu_colour.py`, including the
  cursor-position invariant.
- **The friendly-packages timing cell** still stacks: its cell holds a patrol
  window as often as a single TOT, and `a - b (aZ - bZ)` is 31 characters.
- **Prose** — the BLUF's TOT and the Support Info package FREQ/TOT line —
  parenthesises it: `15:12:14 (11:12:14Z)`.
- **The AWACS/tanker `TOT:`/`TOS:` cells** stack it *indented under the time*.
  That column is the narrowest place a time appears; parenthesised, the tanker
  cell wrapped to `TOT: 14:12:09` / `(10:12:09Z) TOS:` / `1:00:00` and lost the
  pairing. The indent is what keeps the Zulu figure reading as the TOT rather
  than as the TOS below it. Caught by rendering the page, not in a sortie.

`format_kneeboard_time` (stacked) and `format_kneeboard_time_inline` share one
`_zulu_text` helper, and every page takes a `zulu_tz` that is the theater
timezone for a Zulu airframe and None for every other. Elapsed time still
subtracts the naive values, so GSPD and on-station dwell are unchanged. Pinned by
`tests/missiongenerator/test_kneeboard_zulu_times.py`.

The **cartridge stays Zulu-only** — it is typed into avionics, not read by a
wingman, so there is nothing for a second figure to serve.

**Still untouched:** the other client airframes were not audited. Each needs its
own manual check before its flag is set.

### `alt` and the leg altitude were the same number (fixed 2026-08-20)

Reported from the cockpit: the DEAD steerpoint does not sit at 0 AGL, it sits at
**0 MSL**.

`client_altitude()` returned one number and both jets wrote it into the point's `alt`
*and* into the route entry. Two consequences, and the second is the wider one:

- A **target** got `alt = 0`, so its ground read as sea level. On high terrain the
  steerpoint ends up under the map, with nothing there to slave a pod to.
- **Every ordinary waypoint** got `alt = ` its cruise altitude, so the jet was told
  the ground under an 18,000 ft nav point is at 18,000 ft. That was on every card
  since §74 shipped.

Split into `steerpoint_elevation()` (the point's ground) and `leg_altitude()` (what
to fly, with `altitudeType`) on 2026-08-20, and **folded back into one number on
2026-09-13** once the cockpit read arrived — see "The DED reads `alt`" below. What
survives of this section is the ground estimate itself, used for ground-marked
points. Only takeoff and landing know their own ground — B79 plans the field's
elevation onto them.

**Everything else takes the nearest airfield's elevation (2026-08-22, DM call).**
A generated Viper cartridge showed every steerpoint but the landing at 0, and the
only height data the campaign carries is the per-airfield OSM/DEM elevation the
kneeboard already uses for QFE (`field_elevation_for_airport`). So
`nearest_field_elevation()` picks the closest airfield *with a record* — boats and
FOBs have none and never answer, so a coastal target is not pulled to sea level
by the carrier — and returns 0 only when no field on the map has one. Exact on a
flat map, within the field's valley elsewhere, closer than 0 everywhere.

**Upstream does not get the estimate (2026-09-13).** A compact table
(airport id → metres AMSL per terrain, extracted from
`resources/airport_imagery/*.json` and filtered to the 692 airports the pinned
pydcs knows; seven terrains `land.getHeight`, the rest OSM/DEM) was built for
the carve (#966) and then **cut on the DM's minimal-carve rule** — ship only
what the miz cannot already deliver, and a data file upstream would have to
own is not that. The carve writes 0 and says so. The F-16C manual's DTC chapter
(read the same day) confirms the fork's reading: the DTC *Manager* defaults a
new point's elevation to the terrain at ADD time and stores it; nothing
re-derives it on upload, so a generator must write one. The extraction script
lives in the 2026-09-12 session scratchpad; rebuild it from this paragraph if
upstream ever wants the table.

**Terrain height grids (2026-09-29, DM call).** The nearest-field number is off by
hundreds of metres in hills, and that is the one way the cartridge is worse than
upstream: upstream has no cartridge, so the jet loads the .miz route and DCS turns
its 0 AGL into the exact ground. The fix is DCS's own heights, not SRTM (built and
reverted 2026-08-20):

- `scripts/dcs_terrain_heights.py generate --terrain <Name>` builds a probe mission.
  Its `dcs_terrain_height_probe.lua` samples `land.getHeight` every 1 km over the
  terrain's airfields plus 150 km, and writes one text row per step to
  `Saved Games\DCS\Logs`. It needs the de-sanitized `MissionScripting.lua`.
- `apply <file>` writes `resources/terrain_heights/<terrain>.npz`: int16 metres in
  256-point square tiles, each stored as differences along y (about 30% smaller),
  decoded on first use, so a mission loads only the tiles its points touch.
  `--every N` keeps every Nth point, for a coarser grid from one fine dump.
- `ground_elevation()` in `dtc/common.py` reads the grid, bilinear, and falls back
  to the nearest field where no grid ships or the point is off the grid. It feeds
  ground-marked points, AGL legs and threat points.
- Spacing is per terrain (DM 2026-09-29): 100 m on Syria and the Persian Gulf,
  333 m on Caucasus, 1 km on Afghanistan, Iraq, Falklands, Germany Cold War, Kola,
  Marianas, Nevada and Sinai; 67 MB in all, Syria 31 MB, Persian Gulf 28 MB. Normandy, The Channel and
  Marianas WWII have no grid yet (not installed on the DM's machine / no probe
  terrain class). Measured on Syria, predicting 333 m points from a 666 m
  grid: land above 1,000 m median 4 m off, 90th percentile 33 m, 99th 98 m. A
  grid point next to a cliff is the worst case at any spacing. Syria at 100 m:
  224 airfields and helipads median 0.1 m from the June airfield table.
- Left raw: 12 Syria and 17 Persian Gulf points sit over 100 m below all eight
  neighbours (a gorge or tunnel line in DCS's own terrain). A steerpoint beside
  one reads low. Persian Gulf at 100 m: 29 airfields median 0.3 m from the table;
  Fujairah reads 13 m above it at both spacings.
- The airfield table (`resources/airport_imagery`) disagrees with the grids by
  5-70 m at some Iraq, Afghanistan and Germany fields where the grid is flat
  around the field (Balad, Herat, Spangdahlem); probably a stale table after
  terrain updates, not verified.

Checklist B159.

### The DED reads `alt`, and the point carries what the miz would have (2026-09-13)

**Flown evidence, Caucasus, Flight 105 F-16C, 2026-09-13.** The cartridge the
jet loaded (`DTC/Retribution Flight 105 F-16C_50.dtc` in the generated miz)
carried STPT 1 (the hold) as `alt` 131 ft, `routeAltitude` 22,000 ft. The DED
STPT page read **ELEV 131 FT**. So the cockpit's steerpoint elevation is the
point's `alt`; `routeAltitude` is the DTC Manager's planning number (the NAV RTE
tab's leg Altitude, which feeds its Mach and ETA maths — F-16C guide p314) and is
shown nowhere in the jet.

**This falsifies the 2026-08-22 reading** that stood here ("the jet's steerpoint
ELEV is `routeAltitude`"). That flight read ELEV 0 on a DEAD target with `alt`
carrying the estimate and `routeAltitude` written as 0 AGL — both fields were
changed the same day and the read was never repeated, so the two explanations
were never separated. The 08-22 conclusion was inferred, not observed; today's
was observed with the two fields different. Two consequences of the wrong
reading were shipped for three weeks: every en-route steerpoint carried the
nearest field's elevation in `alt` (the ELEV 131 above, on a 22,000 ft leg), and
the checklist's B90 pass criterion described the wrong field.

**The rule now.** The point's `alt` is what the .miz route would have given the
jet, which is what the DED showed before the cartridge existed: the planned
altitude on an en-route point, the ground under a ground-marked one (targets,
CAS boundaries, flyovers — the miz puts those at 0 AGL for a client flight).
`routeAltitude` (Viper) and `NAV_ROUTE[].alt` (Hornet) carry the same number.
One function, `steerpoint_altitude()`; `leg_altitude()` is that plus the
`altitudeType`, always 1. The Tomcat's one field and the Apache's take the same
rule, so `_waypoint_elevation()` lost its special case.

**ED's DTC Manager would not do this**, and that is a UI default, not the jet's
convention: it fills a *clicked* point's Elevation from the terrain because it
knows nothing else about the point (guide p302, p307, p309). The jet's own route
load, which every pre-DTC mission used, fills ELEV from the waypoint altitude.
The mirror follows the route, not the click.

**Nothing honours the AGL tag** (unchanged from 08-22). In `MPD/NAV_Routes.lua`
the editor's `transformAltitude()` is `return val_3`, and its Mach calculation
tests `route.alt_type`, a key that does not exist. So every altitude is written
MSL with `altitudeType = 1`: a ground-marked point's altitude is the ground
estimate itself, and an AGL-planned leg (low-level and helicopter profiles) is
converted with the same estimate. The .miz route keeps its own 0 AGL, which DCS
does resolve.

**The Hornet clamps.** `WYPT_NAV.lua` limits a waypoint elevation to
-2,000..25,000 ft while `ROUTE_SEQ.lua` allows the route entry 80,000 ft, so a
leg above 25,000 ft writes 25,000 into the point and its real number into the
route. Whether the jet itself would take a higher point elevation is unknown;
the editor's own range is the only spec.

**Also fixed alongside:** the Viper's orbit anchors (STPT 21-24) carried
`alt = 0` and read ELEV 0; they now carry the orbit's planned altitude
(`SupportTrack.altitude_m`). Threat points' `elev` was 0; it is the ground
estimate.

**The .miz was never wrong.** Read out of a flown mission:
`DEAD on KATYDID` is `alt = 0, alt_type = "RADIO"`, which is DCS's own encoding for
0 AGL. Upstream has no DTC at all, so this whole class of defect is fork-only
until #966 merges — the carve takes the same rule (planned altitude on en-route
points; 0 on ground-marked and AGL points, stated as its known gap).

### The Hornet half: the guide has no DTC chapter

Term census over all 424 pages: **FLOT, FAOR, corridor, MEZ, CAP point and DTC
all return zero hits.** Unlike the Viper, whose guide documents the DTE format on
p126-127, the Hornet guide never mentions the cartridge. It cannot validate the
SA half of the Hornet cartridge at all — the descriptor is the only source there.
What it does validate is the cockpit behaviour behind each section.

**One change came out of it.** p158: "The A/A waypoint must coincide with a
waypoint within the waypoint database", and designating it costs the pilot three
presses (HSI -> DATA -> A/A WP) every sortie. §74 hardcoded
`AA_WP_Number: 59, AA_WP_Enabled: False` — the jet's stock bullseye slot, which
our routes never reach, switched off. It now points at the bullseye we already
emit (the kneeboard's `REFERENCE_WAYPOINT_TYPES` puts divert and bullseye after
landing, so both faces agree on its number) and enables it. No bullseye in the
plan leaves the stock 59/off rather than designating empty space. Descriptor
range is 1-59 (`NAV_SETTINGS_defs.lua`), so any emitted number is legal.

**Confirmed against the guide and `NAV_SETTINGS_defs.lua`, no change:** the 59
waypoint cap (`WAYPOINT_MAX`) · three route sequences (p119, "The F/A-18C can
store three sequences") · the TGT flag living on the route entry rather than the
point (p119, WPDSG) · ICLS 1-20, ACLS 225.000-399.975, TACAN 1-126 X/Y · the
500/2000 ft altitude warnings inside the 5000/25000 ft caps · 20 comm presets per
radio plus G/M/C/S (p153-155).

**Two things worth knowing, neither actionable:** comm channel **C (cue) is
marked "(N/I)"** in the guide — we emit it mirroring the module defaults, and it
will never do anything. And **ACLS is documented in the Supercarrier guide, not
the Hornet guide**, which is why a search of the airframe manual comes back
empty.

**Checked, already covered:** the yardstick section (p138) warns off TACAN
channels 68 and 69 for datalink conflict. `UNAVAILABLE[TacanUsage.AirToAir]`
already excludes 64-99 on both bands.

### Confirmed correct — no change

- **STPT numbering.** F-16C guide p224: ME waypoint 0 is the group's initial
  position, and each waypoint after it becomes STPT 1, 2, 3 in Nav Route 1. The
  flown 2026-07-19 off-by-one fix puts the cartridge on the jet's own native
  numbering, so a failed AutoLoad degrades to the same numbers, not different
  ones.
- **Ground-marked steerpoint altitude.** p224 advises ground level for any
  steerpoint used to mark a location or cue sensors. `client_altitude` already
  returns 0 AGL for `GROUND_MARKED_WAYPOINTS`.

### New v2 material

- **`MPD.DEST` (steerpoints 81–99) — BUILT 2026-08-18.** Friendly recovery
  fields as Destination steerpoints: red-held and non-operational fields drop
  out, the briefed divert leads, and the rest sort by distance from the target
  so the nearest alternates take the 19 slots. Labels are three uppercase
  alphanumerics with a collision suffix that stays inside three. Own section
  switch (`destinations`) on the Edit Flight DTC tab, default on. Viper only —
  the Hornet descriptor has no equivalent section.
- **`MPD.CMDS` — INVESTIGATED, NOT BUILT (2026-08-18).** See the decision below.
- **`MPD.VIPVRP`** exists; nothing in the planner produces VIP/VRP offsets.
- The Hornet's `DTC/` folder now carries `DL/` and `IFF/` directories, but
  `MAIN_panels` is still the same eight and `data` has no key for either.
  Dormant, not usable. Re-check after a DCS patch.

---
### Decision: no CMDS section (2026-08-18) — PARTLY REVERSED 2026-09-10

Read the 2026-09-10 section at the end of this note first: a paid F-16C campaign's own
cartridge settles counts 1 and 3 below. Count 2 and the STBY warning stand, which is why
the section ships default OFF.



`CMDS_defs.lua` looked like a shipped threat->countermeasure-program table worth
mining. It is not usable as one, on three counts:

1. **It is a defaults file, not intelligence.** The `CMDSPrograms.Air/Ground/
   Naval/Other` tables are what every Viper already has. Emitting them
   reproduces the jet's own state. Making them campaign-aware means inventing
   program and threshold values, which is the unsourced-number failure mode.
2. **Emitting it clobbers the pilot.** `CMDSProgramSettings` carries the burst
   and salvo counts for MAN1-6 / AUTO1-3. An AutoLoaded cartridge would write
   them over anything the pilot hand-set — exactly what the "an off section is
   omitted, never emitted empty" rule above exists to prevent for comms.
3. **The two sources disagree on the shape.** The live descriptor declares
   `data.MPD.CMDS`; ED's own three shipped example cartridges
   (`F-16C/DTC/defaults/test*.json`) are CMDS-only with the section at
   **`data.CMDS`**, carrying `CMDSBingoSettings` + a `MAN1`-only
   `CMDSProgramSettings` and no threat table at all. §74's method is to mine a
   shape from a working artifact and cross-check it against the editor; here the
   two disagree, so there is no confirmed shape to emit.

On top of all three, the guide's STBY warning (above) makes an AutoLoaded CMDS
write the one thing already flagged as risky and unverified in the cockpit.

If CMDS is wanted later, the honest first step is a flown check of what an
AutoLoaded MPD partition already does to the CMDS page — checklist **B28** — not
more mining.

---

## CJS Super Hornets — REMOVED 2026-08-22

FA-18E/F and EA-18G took a cartridge from 2026-08-02 to 2026-08-22. The mod's
descriptors (`<mod>/Core Module/DTC/{FA-18E,FA-18F,EA-18G}_DTC.lua`) are thin
wrappers that `dofile` ED's FA-18C `COMM`, `WYPT`, `ALR67` and `TCN`
implementations and declare **no `SA` table** — no FLOT, no racetracks, no threat
rings. So the cartridge could only carry the comm presets and the route, and the
audit below shows both already reach every jet through the miz. Double work for
no cockpit gain; removed on the DM's call.

The builder and its tests are in git history
(`git show c67783176:game/missiongenerator/dtc/superhornet.py`). **A re-add must
re-mine the mod's descriptor first** — CJS can change it between releases, and
it already carried one stale `dofile` (`TCN/TACAN_defs.lua`, gone from current
DCS). The `FA-18ET`/`FA-18FT` tanker variants never had a descriptor at all.

---

## What the miz already delivers — the double-work audit (2026-08-22)

Asked by the DM: how much of a cartridge duplicates what Retribution already
writes into the miz for every aircraft, and what is lost if the DTC layer is
ever switched off. Checked against the code that writes the miz, not against
the descriptors.

| Data | Reaches the jet without a cartridge? | What the cartridge adds |
|---|---|---|
| Radio presets on channels | **Yes** — upstream's channel allocator writes every client unit's `Radio` table (`FlightData.assign_channel` → `unit.set_radio_channel_preset`, driven by `game/radio/channels.py`) | The Hornet's ≤5-char channel names (restored 2026-09-29; in #966 since 2026-09-30). The Viper's schema has no name field |
| The route as steerpoints | **Yes** — the miz flight plan | Hornet: names, per-leg ETA/speed, the target flag. Viper: TOS and leg speed inline, TGT/IP sub-types. Tomcat: nothing (plan 1 is the ME route; plan 2 repeats it with TOTs) |
| Recovery TACAN / ICLS / ACLS | No | Hornet `NAV_SETTINGS` |
| A/A waypoint on the bullseye, FPAS home | No | Hornet `NAV_SETTINGS` |
| Own orbit, tanker/AWACS orbits | No (the F10 map has them; the cockpit does not) | Hornet `CAP_PTS`, Viper anchors 21–24, Tomcat references |
| Front line | No | Hornet `FAOR_FLOT`, Viper `GEO_LINES`, Tomcat plot lines |
| Confirmed SAM rings | Partly — the Hornet SA page draws MERAD sites natively (§7) | SHORAD/LORAD rings, and every ring on the Viper and Tomcat |
| Recovery fields + the target's field | No | Viper `DEST` |
| Pre-planned JDAM aimpoints | No | Tomcat `JDAM` |
| TIS send-to list | No | Tomcat `TIS` |
| Radio channel names | No (the `Radio` table carries frequencies only) | Hornet `COMM` |

**Consequences.**

- **The cartridge is an overlay, never load-bearing.** With `dtc_data_cartridges`
  off — or the cartridge rejected by the jet — radios and route are exactly
  upstream's. That is the revert path, and it costs nothing to exercise.
- **The mirrors must stay mirrors.** A route section overwrites the whole route,
  so it has to carry the miz's route to add its ETAs and sub-types; emitting the
  additions alone would blank it. (The Hornet `COMM` section worked the same way
  while it existed.) A disagreement between the miz and the cartridge is a bug in
  the cartridge.
- **The Viper `COMM` section was the one genuinely redundant piece** — identical
  to the unit's `Radio` table, key for key. **Dropped 2026-08-22 on the DM's call.**
  The Viper's presets come from the miz; `viper.py` emits no `COMM` at all, and the
  tab's comms switch is documented as Hornet-only (on the Tomcat it carries TIS).
  If a future Viper schema ever adds channel names, re-add the section as a mirror
  plus names, the way the Hornet's worked.
- **The Hornet `COMM` section followed 2026-09-13, and came back 2026-09-29.** Its
  names are the only add, and the 9/13 cut read that as "nothing the miz lacks". The
  names are exactly what the miz lacks, and once the DM found where the jet shows
  them (the missing names had been a cockpit user error) he asked for them back.
  Restored as it was: a mirror of the allocator's channels plus names. #966 took
  it back 2026-09-30, mirroring the unit's `Radio` table. Row B177.
- This is also why the Super Hornets lost their cartridge: with no `SA`, the
  whole file was the first two rows of this table.

---

## F-14B(U) — the Tomcat schema (2026-08-22)

Mined from `CoreMods/aircraft/F14/DTC/F-14BU_DTC.lua` (138 KB) and its `.dlg`,
cross-read against the ME's DTC panel. Builder: `game/missiongenerator/dtc/tomcat.py`.

**Only the F-14B(U) reads a cartridge.** `F14/Entry/F-14B.lua` sets
`DTC = rewrite_settings.Name == "F-14BU"`, and the descriptor's `setData` refuses
anything whose `type` is not `"F-14BU"`. The plain F-14B and every F-14A have no
DTC at all. (This is also the mistake that reached the pydcs PR thread; see the
capability table at the top of this note.)

The `data` table is **not** the Hornet's shape:

```lua
data = {
    type = "F-14BU", name = "F-14BU DTC", cartridge_name = "DEFAULT",
    CMDS = {}, NAV = {}, JDAM = { stations = { {targets={}} x4 } }, TIS = {},
}
```

Two differences from every other jet §74 writes: there is **no `terrain` member**
(it carries `cartridge_name`, the label the CDNU shows, instead), and `setData`
only imports keys that already exist in that table — an extra key is dropped
silently rather than erroring.

### Plan 1 is the ME route — do not write waypoints into it

`data.NAV` is twelve flight plans, each
`{name, waypoints, lines, additional_points, route_as_line}`. **Plan 1 is the
mission's own route**: the editor prints "Plan 1 waypoints are defined by the ME
route planner" and `updateNAVPlanEditability()` greys out every waypoint field
there. Since Retribution's flight plan *is* that route, the cartridge writes no
waypoints at all — it fills the two things plan 1 accepts and a route cannot
express:

- `lines` — the front line, one line per active front (`flot_segments`).
- `additional_points` — bullseye, divert, the tanker/AEW&C and CAP anchors, and
  the recon-confirmed SAM sites.

Plan 1's `name` is left empty on purpose: the editor labels it "1: ME Route"
while it is, and naming it would hide that.

**Plan 2 is the flown route**, with `route_as_line = true`. That is not a guess:
the ED-authored cartridge checked against (below) does exactly this, and its
waypoints carry TOTs with `spd = 0` and names ending in the jet's codes. The
reference layer is repeated on plan 2 so selecting it loses nothing.

**Confirmed by the squadron, 2026-08-23** — "Route 1 should be the mission editor
route. Route 2 is the first one we can mess with." Three independent sources now
agree on the split: the descriptor (`updateNAVPlanEditability` greys plan 1's
waypoint fields), the authored cartridge (plan 1 empty-named with zero waypoints,
the route on plan 2), and the crews. Do not revisit it.

### Units and exclusivity — the two traps

| Field | Unit | Source |
|---|---|---|
| NAV waypoint / line point / additional point `elev` | **feet** | `wp.elev = metersToFeet(getAltitude(...))` |
| — and it is the point's **only** altitude field | | there is no `routeAltitude` twin here |
| JDAM target `elev` | **metres** | `tgt.elev = getAltitude(...)`, converted only for display |
| NAV waypoint `spd` | knots ground speed, 0 = unset | dlg tooltip, range 0-999 |
| NAV waypoint `tot` | `"HH:MM:SS"` text | dlg tooltip, "e.g. 08:30:00" |
| JDAM `drop_alt` / `drop_spd` | feet / knots | dlg spinboxes, 20000 / 450 default |

`spd` and `tot` are **mutually exclusive**: `updateSpdTOTEnabled()` disables each
when the other is set, so a waypoint carries one or neither.

**The single altitude field is why this jet breaks B90's rule.** The Hornet and
Viper each carry two numbers — the ground under the point and the height to fly
the leg — and §74 keeps them apart. The Tomcat has one, so it cannot. The editor
auto-fills terrain height, but the authored cartridge shows a human overwriting
that with the planned altitude on the two waypoints where it mattered (`20000` on
both IPs) and leaving the auto-filled terrain at the ends (`142`, `167`).
`_waypoint_elevation()` reproduces that: the field's own elevation where we know
it, the planned MSL leg altitude in between, and 0 on a ground-marked point
because that is where the miz puts it for a client. **Which one the CDNU actually
wants is the open question** — read it in the cockpit, checklist B91.

### Name codes — the jet types a point by its name

The NAV tab documents a suffix grammar, and it is the reason our reference points
are named the way they are:

```
X##  special point: FP, IP, HB, DP, HA, ST
XB / X##B  bullseye ref      XD / X##D  destination
XL / X##L  LANTIRN (max 20)
X#1-X#3  priority 1-3        X#4-X#7  generic
Example: OCEANAXHB = 'OCEANA' as Home Base
```

Names cap at **8 characters** (`NAV_WP_NAME_MAXLEN`, enforced on both waypoints
and additional points), so the base name is what gives way, never the code:
`_suffixed()` trims the base. The authored cartridge below uses the grammar in
anger — `IPORCXIP`, `IPBLUXFP`, `BULLSXB` — so it is real, not documentation of
an intention. We emit `XB` (bullseye), `XD` (divert), `XHB` (the recovery field),
`XIP` (every ingress waypoint type) and **`XST` on the first target waypoint in
route order**. A squadron tip (2026-08-22) supplied the two meanings the help text
never states: **`XST` is the surface target, which the HUD highlights with a
pentagon**, and `XB` on the bullseye puts its bearing and range on the HUD in A2A.
The bullseye is an additional point rather than a route waypoint — that is how the
authored cartridge carries it (`BULLSXB`), so the code is assumed to work there.
**The jet holds one point per type.** The F-14 manual's navigation summary lists
the set — three waypoints, a fixed point (FP), an initial point (IP), a surface
target (ST), a home base (HB), a defended point (DP) and a hostile area (HA) — and
defines them in its symbology table: DP is "waypoint used to show area to
protect", HA "waypoint indicating a hostile area", FP "generic fixed-point
waypoint". It also states the rule that makes `HA` matter: on spawn **the threat
axis is set from the bullseye to the first valid point in the order HA, DP, ST,
FP, 3, 2, 1, HB**. So each code goes on exactly one point:

| Code | On | Why |
|---|---|---|
| `XST` | the **only** target in the route (also STA 3's PP1) | the HUD pentagon; the threat axis's third choice |
| `XHA` | the top-ranked known SAM site (longest range, first in the list) | one hostile area; it sets the threat axis |
| `XDP` | a BARCAP/TARCAP flight's package target — the asset it covers | "area to protect"; strike flights get none |
| `XB` / `XD` / `XHB` / `XIP` | bullseye, divert, recovery field, every ingress | as before |

### One target in the route, the rest on the JDAM page (2026-08-23)

A strike plans a waypoint per building, so an eight-building objective put eight
target points in the route. **DM call: drop them, paint them as JDAM points
instead.** The route now carries exactly one — the surface target, `XST`.

**The reason is display priority, not a capacity limit.** The word going round was
that the jet holds seven waypoints in a route; the manual says otherwise, and the
real constraint is worth recording because it is easy to mis-fix:

- The CDNU stores **twelve flight plans of fifty preset waypoints** each (51+ are
  impromptu). A fifteen-point route fits.
- The **PTID displays eighteen waypoints at a time**, and because of that a
  prioritisation scheme decides which survive: *always* `FP, IP, HB, DP, HA, ST,
  Priority WP 1-3`, then `Generic Priority 4-7`, the destination steering waypoint
  and the EGI fly-to. **That is where "seven" comes from** — priority 1-3 plus
  generic 4-7 — and it is a display ranking, not a route cap.
- "Only one waypoint can have a specific designation at a time", so there is one
  ST slot. A second target waypoint could only be a plain point, which is exactly
  what gets crowded out.

So the eight target points were not overflowing the route; they were filling the
display with plain points and pushing the coded ones down. One `XST` costs no
priority slot and always displays.

### The priority slots are assigned, and the literal is a reading (2026-08-23)

Since the constraint is a display ranking, the fix is to rank: **every route point
without a code of its own takes the next priority slot**, `X1`…`X7`, in route
order. A hold, a push and a refuel become `HOLDX1`, `JOINX2`, `SPLITX3`; points
that already carry `XIP`, `XST`, `XHB` or `XD` keep theirs; past seven the rest
stay plain rather than borrowing a slot.

**Route order rather than a tactical ranking.** Nothing sources which of a hold, a
push and a refuel matters most to a RIO, and forward order is at least predictable
in the cockpit. If the crews want the egress points ranked first, that is a
one-line change in `_build_nav`.

**The literal `X1` is a reading, not a source.** The NAV tab writes the forms as
`X#1`–`X#3` and `X#4`–`X#7` while writing the others as `XB / X##B`, so `#` is a
wildcard for the optional special code and the bare form is `X1`. No authored
cartridge in hand uses a priority code, so this is the one emitted code with no
artifact behind it. It fails safe — a wrong literal is simply a name the jet does
not parse — which is why it ships flagged rather than blocked. **Checklist B91
carries the check.**

`FP` stays unused: it is the generic fixed point, and every point we write already
has a better-fitting code or a priority slot.

**Names are unique within a list, and the fields carry their own names**
(2026-08-22, from a generated mission). A strike on an eight-building objective
produced eight `STRIKEXL` route points and eight `STRIKEJO` JDAM entries nobody
could tell apart, three tankers were all `ARCO`, and the recovery and divert
points read `LANDXHB` / `DIVERTXD`. Two passes fix it, both giving way on the base and keeping the
code on the end. `_number_targets()` numbers a cluster's targets **by their
position in the cluster** on both the route and the JDAM page — `STRI1XST`,
`STRIK2XL`, `STRIKEJ1`, `STRIKEJ2` — so the digit is the same building on both,
which numbering by name collision would not guarantee (the codes eat a different
number of characters per page, and a mixed cluster would number differently on
each). `_number_duplicates()` then catches everything else: three `ARCO`, a
racetrack's two `RACETRAC` ends. A lone target keeps its plain name. The recovery
and divert points are named after the field (`CVN71XHB`, `BATUMIXD`). All of the HUD/TID effects are unverified until a Tomcat sortie —
checklist B91.

### Editor-mined limits

12 plans · 50 waypoints · 4 lines of 9 points (8 if closed, the closing repeat
takes a slot) · plan names 16 chars · point names 8 chars ·
`NAV_MAX_TOTAL_REFS = 20`. That last one is **declared and never enforced** in
the descriptor (the import path allows 50); we honour the smaller number as the
authored intent.

### JDAM — four stations of eight, and the cached LAR

`data.JDAM.stations` is exactly 4 (`STA 3`-`STA 6`), each with 8 pre-planned
targets. An empty slot is `createJDAMTarget()`'s defaults with no coordinate keys
at all; the cartridge omits `x`/`y`/`lat`/`lon`/`launch_x`/`launch_y` rather than
writing zeroes.

The three `lar_*` scalars are the launch-acceptability numbers, **persisted so the
CDNU can read them without the C++ table**. `JDAM_LAR_TABLE` (6 altitudes x 9
Mach x 3 values) and its bilinear lookup are ported into `tomcat.py` as
`lookup_jdam_lar`, including the ISA speed-of-sound the descriptor uses to turn
knots into Mach. The ME's *import* recomputes them and ignores what the file
says; the jet does not, so they are written correctly.

**Each station that carries a JDAM gets its own target as PP1** (2026-08-22, on
a squadron question). The mission generator has already written every pylon into
the miz, so `jdam_stations()` reads the lead client's `unit.pylons` and matches the
CLSIDs against everything pydcs names a JDAM (racks included). The pylon-to-station
mapping is DCS's own: `F-14B.lua` defines the pylons in the order 1A, 1B, 2, 3, 4,
5, 6, 7, 8B, 8A, so **pydcs pylons 4–7 are the tunnel stations the jet labels 3–6**
— the descriptor's STA 3–6. Targets are handed out in route order across the
loaded stations, wrapping when there are more bombs than targets. **STA 3, 4, 5, 6
is the jet's drop order** (DM-confirmed 2026-08-22 — the page's display order
happens to match), so releasing at PP1 each time takes the targets in route order
with no cockpit selection. If a loadout ever releases in a different order, the
assignment order in `_build_jdam` is the one thing to change. Every target stays
on every station behind it (PP2 onward, in order) and a station carrying anything
else gets the plain list, so the crew can always re-pick.

**Every target in a cluster runs in from the IP.** A strike plan gives each
building its own target waypoint a few hundred metres apart; measuring the second
bomb's run-in from the first target gave it a heading set by a 300 m hop, a
two-second leg for its speed and the ground as its release altitude. The reference
is the last non-target route waypoint before the cluster.

`attack_heading` is the run-in: the bearing from the IP to the target. `drop_alt`
is the IP leg's planned altitude (a target waypoint plans on the deck for players,
which is not a release altitude), falling back to the module's 20000 ft when
nothing usable is planned. **`drop_spd` is the slower of the plan's IP-to-target
leg speed and the module's 450 kt default** (DM call, 2026-08-22): the TOT-derived
number came out at 496 and 642 kt on a real save, and the LAR computed from it is
honest only if the crew flies that fast. Capped, the LAR the CDNU draws is the
conservative one — fly the run-in faster and the real envelope is only bigger.

### TIS

`use_mission_callsign` and `add_wingmen_to_list` stay true — the module already
unions the flight's own wingmen. `send_to_callsigns` gets the **package's other
flights**, each sanitized to 6 blank-padded characters exactly like
`sanitizeTISCallsign`. Anything shorter than 6 is padded; the import drops an
all-blank entry.

### CMDS is always written — the descriptor cannot take a partial cartridge

The first cut omitted `CMDS` on the Viper's reasoning. **The ME import of
2026-08-22 proved that wrong for this descriptor**, from `dcs.log`:

```
F-14BU_DTC.lua:455: attempt to index field 'CMDSProgramSettings' (a nil value)
  in function 'init_CMDS'  ←  in function 'setData' (3607)  ←  me_managerDTC.lua:442
```

`setData` resets `data.CMDS` to `{}`, overlays only the sections the file
carries, then ends with `init_CMDS(); init_JDAM(); refreshNAV(); refreshTIS()`.
`init_CMDS` reads `data.CMDS.CMDSProgramSettings.PROG_1` unconditionally, so a
missing `CMDS` kills the whole tail: the NAV grid still drew (the tab's own
`onShow` redraws it), but the JDAM grid stayed blank until a tab switch rebuilt
it and the cartridge-name box never left `DEFAULT`. The *data* had imported —
TARGETAR was on every station once the grid refreshed — only the refresh died.

So the Tomcat writes **all four sections, always**. A section the planner turned
off carries the editor's reset state (twelve empty plans; four stations of eight
default slots; the TIS defaults), and `CMDS` is **ED's stock table verbatim** —
`_CMDS_DEFAULTS` in `tomcat.py`, byte-equal to what the authored reference
cartridge carries, because that is what the editor saves for an untouched one.
Not a place for campaign values: `CMDSAutoOverrides` is a per-DCS-type table and
filling it from known threats would mean inventing program/threshold pairs.
The "omit when off" rule stays right for the Hornet and Viper, whose importers
tolerate a missing section; it is a per-descriptor fact, not a §74 principle.

### x/y is what the ME reads; lat/lon is derived

The DM loaded the Iraq-built test cartridge into a mission on another map and
the ME showed E 066° — Afghanistan — for every point: it recomputed lat/lon from
our `x`/`y` in the open mission's projection and ignored the `lat`/`lon` we
wrote. So the cartridge is **terrain-bound through `x`/`y`**, and unlike the
Hornet and Viper the Tomcat schema has no `terrain` field to say which. Load a
generated cartridge only into a mission on its own map. Whether the *jet* reads
`x`/`y` or `lat`/`lon` is still the B91 question.

### Checked against an authored cartridge (2026-08-22)

The F14 descriptor ships **no `defaults/` example** the way the Viper does
(`F-16C/DTC/defaults/test*.json`), so the shape was first mined from `setData`,
the element constructors and the editor panels. It was then **diffed against a
real hand-authored F-14B(U) cartridge** — the squadron's training-night package,
`DTC/F-14BU/02_29th_Demon-1_29th_Demon-1_OB.dtc`, 42 KB, built in the ME by a
person rather than by us.

Every section's key set matches:

| Compared | Result |
|---|---|
| top level, `data`, plan, route waypoint, line, line point, additional point, `JDAM`, station, target, `TIS` | key sets identical |
| an unused JDAM slot | **byte-identical**, including all three `lar_*` floats |
| `data.CMDS` | present in the reference; absent in ours, deliberately |

Two things that diff told us, and both changed the builder:

1. **The route belongs on plan 2.** The reference leaves plan 1 empty-named with
   zero waypoints — confirming the ME-route rule — and puts a five-waypoint
   `ROUTE 1` on plan 2 with `route_as_line = true`. That turned a deferred idea
   into the shipped behaviour.
2. **The name codes are in live use**, which is what promoted them from "the
   dialog documents a grammar" to "emit them".

The `lar_*` match is the strongest single result: our ported `JDAM_LAR_TABLE`
reproduces ED's cached defaults to the last digit
(`1.5712031862492397 / 7.250980621174471 / 44.98373439541641`), so the
interpolation and the ISA speed-of-sound came across correctly.

**The same package validated the other two builders for free.** It carries
authored cartridges for the F-16C and the FA-18C as well, and against those our
Viper's `NAV_PTS` + `COMM` and our Hornet's `WYPT` + `SA` + `COMM` key sets match
exactly. Each reference carries one section we deliberately skip — `MPD.CMDS` and
`ELINT` on the Viper, `ALR67` on the Hornet — and nothing else differs.

**And it corroborates the capability table.** Eight aircraft have kneeboards in
that package; exactly three have cartridges — `F-14BU`, `F-16C_50`,
`FA-18C_hornet`. The F-14B has kneeboards and no cartridge, which is the same
answer the DB flag gives.

**The reference's `CMDS` is stock defaults, field for field** — bingo 10/10/0/0,
the same five auto-program pairs, `PROG_1` Priority 2 with 2/0.2/8/1.0 chaff.
The author never touched the tab; the editor saved it anyway. That is the case
for omitting it: emitting the section writes ED's own numbers back and clobbers
anything the pilot set.

### What generating one from a real save caught (2026-08-22)

A cartridge built from the turn-2 Iraq autosave — a real route, real package,
real threats — showed two things no unit test would have:

1. **Names reached the file as Retribution writes them**: `Join - Point`,
   `Target area`, `Landing`. Every name in the authored cartridge is bare
   uppercase alphanumerics and the CDNU has no lower case, so `_point_name()`
   now runs them through `sanitize_short_name` — `JOINPUSH`, `TARGETAR`,
   `LANDXHB`.
2. **The ingress waypoint was being pre-planned as a JDAM aimpoint.**
   `is_target_waypoint()` is true for it, because Retribution hangs the target
   list on the ingress point so the task can be built. `_build_jdam` now filters
   on the waypoint *type* (`TARGET_POINT`, `TARGET_GROUP_LOC`, `TARGET_SHIP`)
   instead, which halved the planned points on a SEAD escort.

Generate one the same way when this changes: load the save, man a lead, point
`CARTRIDGE_BUILDERS` at the builder under test, `MissionSimulation.begin_simulation()`
then `MissionGenerator(...).generate_miz()`. The flight states have to be
initialized first or generation raises on an uninitialized flight.

**ME import, 2026-08-22 (B91 step 1):** NAV passed outright — plan 2 `ROUTE 1`
with eight waypoints and their TOTs, the front line as plot line 2 behind the
route, seven references with their `XB` names, elevations in feet. JDAM's data
imported. The only defect was the missing `CMDS`, above, fixed the same day.
**Re-import verified the same day**: cartridge name, JDAM grid on load, Iraq
coordinates on an Iraq mission, a clean `dcs.log` — ED's importer accepts our JSON
end to end. The cockpit is what remains.

In-game pass: checklist **B91**.

---

## Campaign G's cartridge — what a paid campaign actually does (2026-09-10)

Two cartridges out of one F-16C mission (`DTC/AT03.dtc`, `DTC/AT0224.dtc`, Kola), read
directly. They settle three open questions and found two defects in our own output.

### What it uses, and what it leaves empty

| Section | Campaign G | Us |
|---|---|---|
| `GEO_LINES` | one continuous 19-point line, 384 nm, on L1; a closed 5-point box on L2 | was 2 points per front, one front per line set |
| `NAV_PTS` | empty — the route stays in the miz | route 1-20 plus support anchors 21-24 |
| `THREAT_PTS` | empty | up to 15 fogged rings |
| `DEST` | 9 diverts with 3-character idents | same shape, same 81-99 partition |
| `CMDS` | two authored manual programs | default OFF, same two programs |
| `COMM` | 20 channels x 2 radios | none — and his miz `Radio` table carries the same frequencies, so the 2026-08-22 drop was right |
| `ELINT` | 1.1 MB of RWR table | none |
| `AutoLoad` | **absent** — the pilot loads by hand | `AutoLoad = true` |

### Two things that look like levers and are not

- **`ELINT.RWR` is a verbatim dump of the module default.** Diffed against
  `CoreMods/aircraft/F-16C/DTC/ELINT/RWR/RWR_defs.lua`: the LOW table matches on all 93
  emitters, field for field, zero differences. The DTC tool writes the whole default table
  whenever the tab is touched. There is no authored RWR intelligence here to mine, and a
  93-emitter table would be a DCS-version-pinned literal in our tree for no gain.
- **`CMDSPrograms` sets every one of 93 threats to `program = 3` (AUTO 2)** at each
  threat's own default threshold — a single blanket decision, not per-threat work. Taking
  it would mean embedding the same 93-entry table. Left at the module default of NONE.

### What it does author: two manual CMDS programs

Diffed against `MPD/CMDS_defs.lua`, exactly two of the ten programs differ from stock:
`MAN1` becomes flares only (5-flare burst, 0.5 s, one salvo) and `MAN5` chaff only
(2-chaff burst, 5 salvos). AUTO1-3, BYP, MAN2-4 and MAN6 are the module's own values, as
are the bingo counts. The design is one button per missile kind, which is worth copying
and is what §74 now emits.

### The defects it found in our front line

`flot_segments` rebuilt the line from `left_position` + heading + length — the straight
chord — while `FrontLineBounds.polyline` carries §90 rung E's bowed trace and is what the
F10 drawing and the web map read. The cockpit disagreed with the map. And each front went
on its own line set, so several fronts drew as disconnected 80 km stubs. Campaign G's line
is the counter-example: one continuous trace, which is the only shape that tells a pilot
which side is hostile.

`red_land_boundary` is the fix. The gaps between front bars are joined straight, which is
the one approximation that cannot invent a salient the campaign model does not claim.

### The per-set cap was invented

`MAX_GEO_POINTS_PER_SET = 8` had no source. `GEO_LINES.lua:586` refuses a 26th point and
imposes **no per-set cap**, which campaign G's 19-point L1 confirms. The boundary now takes
L1 whole; L2-L4 are free.

### Still open

- **The zone half.** `flot_and_zones` writes no zones on any airframe: the Hornet ships
  `"FAOR": []` every time, and `_decimate_closed` / `_circle_outline` in `common.py` are
  dead code. Campaign G used L2 for a closed 55x30 km working-area box, which is the
  obvious first consumer of the three free line sets.
- **`AutoLoad` versus the STBY warning.** Campaign G has no `AutoLoad`, so its pilot
  chooses when to ingest and can set the CMDS knob first. Ours fires at spawn. That is the
  whole of the surviving objection to a CMDS section and it needs checklist **B28**.

## One FAOR line draws, so it is the tanker (2026-09-13)

The DM's first look at the boxes on the Hornet SA page (B115): **one** box, and it was
the AWACS. So the FAOR partition behaves like `CAP_PTS` — only the selected line
(`Default_FAOR_Line = 1`) is drawn — and "a line set is always drawn" was the 09-10
section's guess, now falsified for the Hornet. Since one box is what the pilot gets,
`usable_tanker_tracks` makes it the right one: `REFUELING` orbits only, filtered by
`AircraftType.can_refuel_from` (a Hornet sees probe tankers, a Viper boom tankers),
ordered by distance from the flight's target, and the AWACS gets no box on any
airframe. Every builder passes its flight to `support_boxes`; without one (the
geometry tests) it still boxes every support orbit.

## The Hornet SA page draws one of each (2026-10-08)

**Evidence.** `Mods/aircraft/FA-18C/Cockpit/Scripts/Multipurpose_Display_Group/Common/indicator/Pages/MPD/SA/SA.lua`
builds the page's elements up front: one CAP racetrack, one corridor of 14 segments
(drawn as a lane, left and right), one FAOR line of 7 segments (dashed), one FLOT line
of 7 segments (solid), and 40 MEZ rings with labels. Whatever the cartridge holds, only
the selected CAP point, corridor, FAOR line and FLOT line can draw. This settles the
two flown observations above (one CAP, one FAOR box) and extends them to FLOT and the
corridor.

**What four paid Hornet campaigns do with the same slots** (campaigns A, F, I and J;
two more ship no cartridge). 65 cartridges, all on the Syria map:

- None put the route in the cartridge (`NAV_PTS` empty); the miz route is the route.
- The lines carry borders and airspace: restricted areas, no-fly boxes, a named border,
  a fire-support or battlefield coordination line, a target area, an area of
  responsibility. Campaign I loads two FLOT lines and up to three FAOR boxes per
  cartridge, though only one of each can draw.
- Corridors are named ingress and egress lanes, and once a cruise-missile lane.
- The CAP list is the tanker, a marshal stack, a rendezvous or an EW orbit; campaign I
  lists every theater orbit with an `AAR`/`AEW`/`CAP` prefix and selects the tanker.
- MEZ rings use the module's typed threats (`SAM SA-6 'Gainful'`) with the type's own
  radius, plus a few `Custom` rings named `AAA`, `SHRD` or `SR`.
- `TCN` lists the boat and one or two fields (carrier `TRU`/`P6S`, `AKR`, `DAN`).
- `ALR67` and `SA.SETTINGS` are the module defaults in all but a handful.

**The call (DM, 2026-10-08):** each slot gets one job. FAOR is the nearest land border
within 40 NM of the route (`land_border_runs`, thinned to 7 points), falling back to the
usable tanker box when no border is near. FLOT is the next border; the front line takes
it only on CAS, because a front line is noise to anyone not working it (same call, made
for both jets). The corridor is the package's lane: the flight's waypoints from the
first `INGRESS_*` through the `SPLIT`, thinned to 14; a flight with no `SPLIT` after its
IP (CAS, Sweep) gets no corridor, because that lane ran on to landing and divert
(fixed 2026-10-11). `TCN` carries the boats of the
flight's side, the departure, arrival and divert fields' ground TACANs, then every other
ground TACAN on the map nearest the route first (DM follow-up: there are few per map),
to the editor's 10 (`TACAN.lua` refuses an 11th). Caucasus has 6, Syria 11, Sinai 16,
Nevada 21, Germany 28.

**TCN keys.** A ship station is matched to its `ActivateBeacon` task by `unitId` and
`unitPointNum`, with `display_name` `<unit name>_P<point>` (`TCN/TACAN.lua`
`add_TACAN_Group`); a ground station by `display_name`, the beacon's own name. Both carry
`x`/`y`/`elevation`. The fields' positions come from each terrain's `beacons.lua`,
backfilled into `resources/dcs/beacons/*.json` and written by `import_beacons.py` from
now on. Tankers cannot be listed: `isNavyTacan` admits ships only.

**Open:** whether the jet uses the TCN list for anything beyond the DTC page (row B192
checks the symbol); whether the pilot can step the selected FAOR/FLOT/corridor in the
cockpit, which would make the lists past entry 1 useful.

## Per-airframe tab and player content (2026-09-22, §102)

The DTC tab now offers only the sections each jet carries, and adds load timing, a
waypoint-type skip list and a near-the-route SAM filter. Player points and drawings ride
every cartridge. Everything is in
[retlab-my-aircraft-notes.md](retlab-my-aircraft-notes.md); its §5a lists four schema
defects in the builders above, with DCS file:line sources. **All four were fixed
the same day** (Apache lines and ETA, Hornet one TGT, Tomcat plan limits).

## Viper HSD: what gets a line when the budget runs out (2026-09-29, B175)

The Viper has **4 line sets sharing 25 points** (steerpoints 31-55; `GEO_LINES.lua`
refuses a 26th). The F-16C guide (p. 328) draws every geographic line gray and dashed,
whatever it is, so priority is the only thing that decides what the pilot sees. The DM
would rather have national borders than the front line. Order, highest first:

| Rank | What | Sets | Points |
|---|---|---|---|
| 1 | The player's drawings and orbits (§102) | up to 3 | whole, or skipped |
| 2 | Land borders within 40 NM of the route, nearest first | up to 2 | at most 12, thinned |
| 3 | The nearest usable tanker box | 1 beside borders, else what is left | 5 each, whole |
| 4 | The boundary with red land (the front line) | what is left | 4 beside borders, else the rest |

The caps are the DM's split (2026-09-29). Measured over 200 routes of 100-250 NM on each
of 7 maps, the borders near a route want 16-41 points (median per map), so uncapped they
took everything and left the front line a 2-point stick.

Borders beat the tanker box because the tanker anchor is already a steerpoint (21-24),
and a border can start a fight (§98). Borders come from the §98 zones and keep only
edges two countries share: an edge one country has alone is coast or the map's clip.
The purple circles on the HSD are the jet's own range rings (p. 326), not ours.

**One line per border.** The first build drew only the pieces of a border inside
the 40 NM strip. Flown 2026-09-29: the Georgia-Turkey border near Kobuleti left the
strip and came back, so it drew as a 10-point piece and a 2-point straight stick, and
the second pair of tags came out GR2 and TU2. Each country pair is now one line from
its first to its last edge near the route, through the gap, and the border points
split evenly across the borders drawn.

**Tags.** The HSD cannot write text on a line, so each line gets a Destination
steerpoint (81-99, up to three alphanumerics, p. 328) beside it: a country code on
each side of a border, `FLT` on the front line, the tanker's callsign in its box, the
first three letters of a player drawing's name. At most 8 slots go to tags; the
recovery fields keep the other 11. A tag is a real steerpoint, so the pilot can select
it, but it never joins the route.

## Four F-16C campaigns' cartridges (2026-10-08, row B193)

103 cartridges from campaigns C, D, G and I (I is new: an F-16C training campaign on
Nevada), each section diffed against `CoreMods/aircraft/F-16C/DTC`.

| Section | What they do | Us |
|---|---|---|
| `CMDSPrograms` | all four: AUTO 2 per threat; C and D exactly `CMDS_defs.lua` (NONE on search radars and AWACS) | **was an empty table; now the module's own, in full** |
| `CMDSProgramSettings` | one flares-only and one chaff-only manual program (I: MAN 1 and MAN 6) | same idea, MAN 1 and MAN 5 |
| `GEO_LINES` | closed working areas and airspace boxes (C, D, I), one long boundary (G) | **adds a CAS/SEAD working box** |
| `THREAT_PTS` | C and D: named SAM types, up to 12 | Custom type, same 3-character labels |
| `DEST` | 3-character labels, airfields and named fixes | same |
| `NAV_PTS` | only I loads the route (R2/R3 on 11 points) | route on R1 |
| `ROE` | I only | yes |
| `COMM` | G and I set all 40 channels | none: the miz Radio table carries them |
| `ELINT`, `COLR` | module defaults plus DCS-version drift | none |
| `VIPVRP`, offset aimpoints | unused everywhere | none |

**The module default is not NONE.** The 2026-09-10 section read campaign G's blanket
AUTO 2 as a choice against a NONE default. `CMDS_defs.lua` ships 72 threats on AUTO 2
and 24 on NONE; the threats `threat_base.lua` lists that `CMDS_defs` does not get NONE
from the editor's own fallback (`CMDS.lua` `makeCMDSTable`).

**The empty table.** The editor compiles `CMDS_Avionics_Threat_Table` from
`threat_base.lua` (wsType codes) plus the category grids, and every campaign ships it
compiled. Ours shipped `{}`. Whether the jet recompiles from the grids is not known
outside a cockpit, so we write both, exactly as the editor would. Row B193 flies it.

**Front line on CAS only (DM call, 2026-10-08).** Off a CAS flight it is noise. The
DTC tab's starting ticks carry that (#1158); the builder follows the tick, and an
unticked front line's points go to the borders. The working box ranks after borders and before the tanker
box; beside both the front line keeps 3 points. Two borders, the working box and a
tanker box would fill all four sets, so the tanker box is left off there and the front
line keeps its set (fixed 2026-10-11; the tanker anchor is still a steerpoint).

## Ticks by task, and the saved default (2026-10-08)

Until now every flight started with the same ticks, and the only task-based content
was a CAP flight's own orbit. The DM's calls:

- **Automatic by task, editable.** `DtcOptions.for_task` sets a new flight's starting
  ticks, and the tab shows them, so any flight can still be changed by hand.
- **Front line on CAS only.** Every other flight starts with it unticked.
- **SAM rings by task.** SEAD/DEAD-type flights: every known site. CAP-type: rings of
  15 NM or wider, the systems that reach a fighter at altitude. Strike, CAS and
  escort: within 40 NM of the route. The 15 NM cut is ours (DM picked "long-range";
  the number was not specified).
- **Escorts split by job.** A SEAD escort is a SEAD flight (every site); a fighter
  escort gets the route rule like the package it covers.
- **Save as my default.** Per airframe and task, global, outside the save, like §43.
  It replaces the task ticks wholesale (everything but the on/off override), so a
  saved default made before a new section exists falls back to that section's task
  tick for the missing key.

