# Server campaign export (§133)

A RetLab campaign laydown run as a persistent multiplayer zone-capture server: our bases,
SAM sites, factions and fronts, run by Leka's Foothold engine.

## Decisions (Brady, 2026-11-29)

- **Adapt our maps to Foothold; do not rebuild Foothold.** The export writes a Foothold
  mission that Leka's own scripts run. Brady first picked a MOOSE-only server war; it was
  built (#1558, #1559) and removed the same day once the goal was clear.
- **Engine source:** https://github.com/leka1986/Lekas-Foothold. It is GPL-3.0 and this
  tree is LGPL-3, so no file of his is ever committed here. The export reads the host's
  local copy of his repository and packs his scripts into the mission at export time.
- **First map:** Brady's pick, pending.

## Why a one-way export, not a plugin inside the turns

Retribution owns the war between missions; a server war script owns it during a session.
Both cannot own it: anything the script spawns or captures is unknown to the debrief,
which breaks the phantom-unit rule. So Retribution builds the laydown once, the export
writes it into a mission, and from then on the server's scripts and save files own the
war. Nothing comes back into the `.retribution` save.

## Built

- `ServerCampaignGenerator` reuses the mission generator's ground-object generation and
  nothing else: no flights, convoys, plugins, turn scripts or Retribution capture
  triggers (they report to `dcs_retribution.lua`, which is not loaded). Airbase owners
  and ground skill come from `TriggerGenerator`.
- Each airfield and FOB gets a trigger zone `Zone: <base>` of 3,000 m.
- `RETLAB_SERVER_LAYDOWN`: bases (kind, side, position, zone, airbase name, DCS group and
  unit names with their TGO category), links, fronts and squadrons.
- Dynamic slots are on at every airfield, FARP and ship whatever the campaign's setting:
  a server mission has no fragged flights, and the first flown test had no way in.

## Leka's mission format (read 2026-11-29, his Caucasus mission and setup)

- A map is his mission file plus one setup file (`Setup files/*.lua`, ~10,000 lines for
  Caucasus): `upgrades` per zone (red and blue template lists), `flavor`, `WaypointList`,
  `zones = { x = ZoneCommander:new{...} }`, `bc:addConnection(a, b)`, AI mission groups.
- Each zone needs trigger zones: the zone itself, numbered spawn spots (`Name-1`..),
  helicopter landing spots (`Name-land-N`), a warehouse spot (`Name-wh`), and supply-route
  zones between linked zones (`A-B-Supply-N`).
- Upgrade templates are late-activated groups. A name containing `Fixed` (or `(p)`) spawns
  where it stands in the editor; others drop onto the spawn spots, and unpinned ones are
  swapped from a random pool. This is how our exact SAM sites carry over.
- About 400 named templates (CAP, CAS, SEAD, runway strike, supply helos, convoys, ships)
  must exist in the mission; his config names them.
- Dynamic slots: one `dynSpawnTemplate` client group per aircraft type (38 in Syria
  Extended, 72 waypoints each, one per zone), linked from every base's warehouse entry for
  that type (2,535 links), so every dynamic jet at any base gets the full route.

## Proposed export design (posted to Brady 2026-11-29)

1. Start from Leka's mission for the same terrain (from the host's copy). Keep his scripts,
   triggers, options and named air and support templates.
2. Remove his zones, per-zone ground templates and statics.
3. Add ours: each base as a zone with spawn, landing, warehouse and supply-route zones
   placed clear of runways; every SAM site and ground group as a `Fixed` template; a mirror
   `Fixed` set in the other side's faction so a captured base gets the new owner's version.
4. Generate the setup file: zones, links from our supply routes, upgrades, flavor and
   waypoint numbers, plus the parts of his setup that do not name his zones.
5. Maps he has no mission for (Marianas, Nevada, the Channel) do not export.

## Lessons from the removed MOOSE war (kept for any MOOSE work)

- `dcs.lua.dumps` writes a Python tuple as `('a', 'b')`, which is not Lua. Convert to lists
  before dumping (`_plain`); a test runs the laydown script under Lua 5.1.
- MOOSE `OPSZONE` puts a debug F10 marker on every zone by default (`SetMarkZone(false)`).
- A LEGION is a WAREHOUSE and needs a static or unit within 5 km of its airbase.
- A CHIEF's target missions skip COMMANDER's escort recruiting.
- MOOSE's mission limit "Total" counts every mission, CAP and ground pushes included.
- A stock DCS install sanitizes `io` and `lfs`; Retribution lifts that only while it runs.
  Any server-side save needs the host to de-sanitize.
- Starfire campaigns' front bases can sit 130 miles apart; ground captures take hours.
  Vectron's Claw has the closest (42 miles).
