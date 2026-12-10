# Recon and KICAS search boxes (§135)

Ported from upstream [dcs-retribution#1004](https://github.com/dcs-retribution/dcs-retribution/pull/1004)
by Geoff Franks (opened 2026-12-08, a draft). RetLab takes a cut of it on the DM's calls of
2026-12-10.

## What RetLab took, and what it left

| Part of #1004 | RetLab |
|---|---|
| Recon (100 NM) and KICAS (50 NM) player-only flight types, flown around a square box | Taken. Hand-planned only: right-click bare map, or the package dialog. |
| F10 sighting reports | Taken (PR 2). A report reveals the site for good under §3's rule. |
| KICAS SAFE/UNSAFE call and AI wingmen attacking on the player's order | Taken (PR 2). |
| Collateral penalty: a KICAS flight that destroys a civilian building costs the turn's income | Taken (PR 2), DM call. |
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

## Where it lives

| Area | Path |
|---|---|
| Flight types | `game/ato/flighttype.py` (`RECON`, `KICAS`, `requires_client`) |
| The box | `game/theater/searcharea.py` |
| Flight plan | `game/ato/flightplans/searcharea.py` (flies the edge, closes the loop) |
| Map menu | `client/src/components/searchareas/SearchAreaCreationMenu.tsx`, `game/server/qt/routes.py` |
| Kneeboard | `game/missiongenerator/kneeboard/taskpages.py` (`SearchAreaTaskPage`) |
| Tests | `tests/theater/test_searcharea.py`, `tests/ato/flightplans/test_searcharea_plan.py` |
| In-game pass | B363 |
