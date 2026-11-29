# Server campaign export (§133)

A RetLab campaign laydown run as a persistent multiplayer server war, the way the
community's zone-capture missions run, with RetLab's bases, SAM sites, fronts and squadrons.

## Decisions (Brady, 2026-11-29)

- **MOOSE only.** The war runs on MOOSE's Ops classes, already in the shipped `Moose.lua`:
  a `CHIEF` per side, an `OPSZONE` per base, an `AIRWING` per airfield and `AUFTRAG`
  missions. No third-party zone-capture framework: its setup format changes between
  versions, and its AI is a hand-written menu of single flights with no package planning.
- **Capture:** AI ground columns and player CTLD troops both take bases.
- **AI packages for both sides.** Players join on blue.
- **First test:** a small Starfire campaign.

## Why a one-way export, not a plugin inside the turns

Retribution owns the war between missions; a server war script owns it during a session.
Both cannot own it: anything the script spawns or captures is unknown to the debrief,
which breaks the phantom-unit rule. So Retribution builds the laydown once, the export
writes it into a mission, and from then on the server's script and its save file own the
war. Nothing comes back into the `.retribution` save.

## Steps

1. **Laydown export: built.** `ServerCampaignGenerator` reuses the mission generator's
   ground-object generation and nothing else: no flights, no convoys, no plugins, no turn
   scripts, no Retribution capture triggers (they report to `dcs_retribution.lua`, which is
   not loaded). Airbase owners and ground skill come from `TriggerGenerator`. Each airfield
   and FOB gets a trigger zone `Zone: <base>` of 3,000 m (`TRIGGER_RADIUS_CAPTURE`).
   The mission carries `RETLAB_SERVER_LAYDOWN`: bases (kind, side, position, zone,
   airbase name, DCS group names with their TGO category), links, fronts and squadrons
   (type, count, base, auto-assignable tasks). Behind *Developer tools* until step 2 lands.
2. **War script: not started.** Reads `RETLAB_SERVER_LAYDOWN`; builds the chiefs, zones
   and air wings from it, with payloads from RetLab's loadouts.
3. **Capture and restart: not started.** A captured airfield gets an air wing for its new
   owner. MOOSE keeps nothing across a restart, so owners, surviving groups and aircraft
   counts go to a save file in Saved Games and are rebuilt on start.
4. **Test and docs: not started.** The menu item moves to File, with a wiki page.

## Known limits

- An island campaign (Noisy Cricket) exports with few links and no land fronts, so AI
  ground capture has little to do there. Pick a campaign with land fronts for the test.
- MOOSE's planning is simpler than Retribution's: no target-value ranking, no routing
  around known SAM rings, no SEAD time-on-target stagger.
