# Recon and KICAS search boxes (§135)

Ported from upstream [dcs-retribution#1004](https://github.com/dcs-retribution/dcs-retribution/pull/1004)
by Geoff Franks (opened 2026-12-08, a draft). RetLab takes a cut of it on the DM's calls of
2026-12-10.

## What RetLab took, and what it left

| Part of #1004 | RetLab |
|---|---|
| Recon (100 NM) and KICAS (50 NM) player-only flight types, flown around a square box | Taken. Hand-planned only: right-click bare map, or the package dialog. |
| F10 sighting reports | Taken. A report reveals the site for good under §3's rule. |
| KICAS SAFE/UNSAFE call and AI wingmen attacking on the player's order | Taken. |
| Collateral penalty: a KICAS flight that destroys a civilian building costs the turn's income | Taken, DM call. Attribution policy kept as written. |
| Campaign fog setting, dated intel store, reports that expire after 4 turns | **Left out.** §3 keeps "hidden until struck, then known for good" (DM call 2026-08-18). A report is one more way to strike-reveal a site. |
| Auto-planner frags Recon/KICAS and puts a player pilot in the seat | **Left out.** DM call: hand-planned only. |
| 11 recorded voice clips and the Overlord frequency | **Left out.** Text messages only, in line with the 2026-12-06 voice-bot cut. |
| MIST calls in the Lua | Rewritten for the DCS API; RetLab ships no MIST. |

## Rules a change must keep

- **A box is geometry only.** It is never placed from enemy positions, so planning one tells
  the player nothing.
- **A box takes one role.** `SearchArea.mission_types` yields only its own role, so a Recon
  box is never flown as a KICAS box.
- **Player only.** `FlightType.requires_client`. The flight creator refuses one with no
  player pilot, Take Off refuses one that lost its player, and §113's AI fill skips both.
- **Never auto-planned.** No HTN task proposes either role. Do not add one without a DM call.
- **A report is a reveal key, not a second fog.** `reveal_reported_sites` sets
  `discovered_by_player` exactly as a strike does; nothing expires. A report counts only when
  one of its units resolves through the unit map to the site it names.
- **Spotting has three paths and no fallback:** a player jet within 10 NM with terrain line of
  sight, an enemy SAM tracking the flight, or the flight's AI wingmen detecting it themselves
  (no RWR, no datalink). Do not add a threat-radius shortcut.
- **Collateral is never guessed.** Only a KICAS kill, or a KICAS jet's last hit inside two
  minutes, is charged. Ties and conflicts are uncharged. The penalty lands on the next
  turn-end's income, once.
- **Names reach the Lua unchanged.** A box's name holds a double quote (`32°53'13"N`) and its
  flights carry it, so the mission data is written with `lua_string_literal`, never
  `escape_string_for_lua`, which swaps the quote for an apostrophe (#1004, 2027-01-01).
- **The map edge is `terrain.bounds` stretched to 100 NM past the airfields**, never the bounds
  alone: they run upside down on five maps and refused every box there (2027-01-01).
- **No MIST.** Messages go per player unit with `trigger.action.outTextForUnit`, timers with
  `timer.scheduleFunction`.
- **Left in the Lua, unused:** #1004's targeted-sortie bookkeeping and the audio callback
  hook. RetLab sends no targeted flights and registers no audio, so both stay idle; they are
  kept so a resync with Geoff's files stays a plain diff.

## Where it lives

| Area | Path |
|---|---|
| Flight types | `game/ato/flighttype.py` (`RECON`, `KICAS`, `requires_client`) |
| The box | `game/theater/searcharea.py` |
| Flight plan | `game/ato/flightplans/searcharea.py` (flies the edge, closes the loop) |
| Map menu | `client/src/components/searchareas/SearchAreaCreationMenu.tsx`, `game/server/qt/routes.py` |
| Kneeboard | `game/missiongenerator/kneeboard/taskpages.py` (`SearchAreaTaskPage`) |
| F10 reports, SAFE call, collateral (Lua) | `resources/plugins/reconkicas/` (data-gated on `ReconReporting`) |
| Mission data to the Lua | `game/missiongenerator/reconkicasmetadata.py` |
| Reveal and penalty | `game/debriefing.py`, `game/collateral.py`, `game/sim/missionresultsprocessor.py`, `game/coalition.py` |
| Tests | `tests/theater/test_searcharea.py`, `tests/ato/flightplans/test_searcharea_plan.py`, `tests/test_recon_kicas_reports.py`, `tests/lua/reconkicas/` (Geoff's harnesses, MIST taken out) |
| In-game pass | B363, B364 |
