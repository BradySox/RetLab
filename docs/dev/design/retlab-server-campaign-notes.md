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
2. **War script: built.** Picks (Brady, 2026-11-29): endless faction armor for ground
   capture, not the campaign's base armor; CAP, CAS and strike, SEAD and escorts, tanker
   and AWACS; at most 6 attack flights per side at once.
   - `forces.py` places what MOOSE cannot make at run time. A LEGION is a WAREHOUSE and
     needs a static or unit; MOOSE binds it to the nearest airbase within 5 km. The air
     wing's static uses the QRA anchor search (`qra_anchor_position`); the brigade's uses
     the same rings and `clear_of_field`, so neither sits in a runway band or on a stand.
   - Payload templates: one late-activation group per squadron task, armed by
     `arm_template` (the QRA template arming), air-started over the base so no
     template takes a parking spot. MOOSE copies only the type, fit and livery.
   - The war script is a CHIEF per side in TOTALWAR (attack whatever its agents see;
     the other strategies need border and conflict zone sets). Agents are every ground
     and airplane group of the side.
   - A CHIEF's target missions go straight to the legions and skip COMMANDER's escort
     recruiting, so the script asks for escorts in `OnAfterMissionAssign`.
   - MOOSE's mission limit "Total" counts every mission, CAP and ground pushes
     included, so the attack-flight cap is the script's own `_CheckMissionLimit`.
   - Every strategic zone gets occupied resource CASENHANCED + ONGUARD, empty resource
     ONGUARD; front bases have priority 10, rear 50.
3. **Capture and restart: built.** Picks (Brady, 2026-11-29): the capturing side's
   nearest squadron moves in; save every 5 minutes; remember owners, dead ground units
   and aircraft left.
   - A captured field needs a warehouse for the new owner. The export pre-clears a depot
     spot per airfield, and the script spawns a container there with
     `coalition.addStaticObject`. A warehouse is a building, not a fighting unit, so
     this does not break the phantom-unit rule.
   - Payloads belong to an air wing, not a squadron, so a moving squadron's payload
     templates are added to its new wing.
   - The save file is named after the campaign and the export time, so two exports of
     one campaign never read each other's war.
   - Restore order matters: dead units first, then owners (OPSZONE start owner and the
     DCS airbase), then chiefs, then squadrons at their saved bases, then brigades only
     where their side still holds the base.
   - Not saved: ground platoons in the field, and in-flight aircraft (they count as
     assets left).
4. **Test and docs: not started.** The menu item moves to File, with a wiki page.

## Known limits

- An island campaign (Noisy Cricket) exports with few links and no land fronts, so AI
  ground capture has little to do there. Pick a campaign with land fronts for the test.
- MOOSE's planning is simpler than Retribution's: no target-value ranking, no routing
  around known SAM rings, no SEAD time-on-target stagger.
