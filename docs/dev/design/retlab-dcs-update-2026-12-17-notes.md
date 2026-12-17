# DCS update 2026-12-17 (2.9.34.31370) - what it does to the fork

Triage of the 2026-12-17 DCS patch against this tree (`main` at #1614, pydcs pin
`aacd9f3`), read from the install after it updated, then a RetLab mod-tolerant export. The
format follows `retlab-dcs-update-2026-11-26-notes.md`.

## 1. Taken

The pin moved to `BradySox/pydcs@db435a6` (branch `dcs-2.9.34-surgical`), cut from the old
pin `aacd9f3`, so the fork gets exactly pin + this delta. Nothing in this tree uses the new
data yet; this change is the pin only.

| Change | pydcs |
|---|---|
| A-10C II: "Probe Refueling Adapter (PRA)" checkbox, 45 weight when on | `A_10C_2.Properties.AirRefuelingProbeAdapter` |
| A-10C II: "Pilot Gender", Male 0 / Female 1 | `A_10C_2.Properties.PilotGender` |
| F-16C and F/A-18C: "Allow JHMCS" checkbox, player only, default on | `F_16C_50` / `FA_18C_hornet` `.Properties.AllowJHMCS` |
| F-104G: BL755 on pylons 2, 4 and 6 | `F_104G.Pylon2/4/6` |
| F-104G: LAU-10 `{F3EFE0AB-E91A-42D8-9CA2-B63C91ED570A}` off pylons 2 and 6 (`{LAU_10R}` stays) | same |
| Su-25: SEAD task, SPS-141 pod on pylon 3 instead of 8, max speed 975.6 | `Su_25` |
| AV-8B: the three laser-code property labels read "Laser code for GBUs, ..." | `AV8BNA` |
| New weapons AM39 Exocet `{AM39_Exocet}` and RB-15F `{Rb_15}` (`AircraftWeaponPack/cruise_missiles.lua`) | `weapons_data` |
| DIS LD-10 and its two dual racks 30 lighter | same |
| Static cargo `l118_unfolded` ("L118 Firing Pos", South Atlantic assets) | `statics.Cargo` |

## 2. Findings

- **The stock delta is the 2.9.33 export diffed against this one.** Both ran with the same
  Saved Games mods, so a class that changed between them changed in the patch, or a mod
  changed. Mod changes left out: the AH-6J / MH-6J / OH-6A helicopters and their weapons,
  `type23frigate`, `UH-60L`, `KC130J`, `AH6_cargo`, `delta_cargo`.
- **Not taken:** the F4U-1D(CW) `F4U_CW_number_*` defaults moved again (5/6/2); they drift
  between exports with no patch reason, as on 2026-12-11.
- **Allow JHMCS (F-16C, F/A-18C).** With it off, the Mission Editor's Helmet Mounted Device
  list loses the JHMCS choice (`condition = {"AllowJHMCS", true}`), so the rearm crew can't
  refit it. The `HelmetMountedDevice` property is unchanged. The A-10C II has no such switch.
- **No female crew for the F-4E or F-14.** `CoreMods/aircraft/F-4E` was not touched by the
  patch; the F-14B entry changed weapons only. The only "female" option is the old F-14
  special option for a female Jester voice, not a per-unit property.
- **Su-25 pylons 2 to 9 now list `<CLEAN>`.** `game/data/cleanpylons.py` regenerated
  (`tools/clean_pylons.py --write`); `tests/data/test_clean_pylons.py` caught it.
- **F-104G.** RetLab's `F-104G.lua` names neither LAU-10, so no fit lost a weapon.
- **Su-25 liveries.** Every livery a `resources/squadrons/Su-25` file names is still in the
  install; two new ones were added.
- **`check_export.py`**: no removed units, no renamed or removed weapons, no reference to a
  removed name. FAIL only on the expected mod leak and the truncated `countries.py`.
- **Mod sweep** (`tools/verify_mod_export.py`): 454 match, 21 mismatch, against 20 on the
  2.9.33 export. The new one is the OH-6A mod's size and speed (a mod update, not the
  patch). The Super Hornet trainers' `networked_datalink` stays False on purpose
  (`tests/retlab/test_super_hornet_datalink.py`).

## 3. Export, as run

Hook `pydcs_export.lua` at the end of `me_mission.lua` (backup
`dcs-export\me_mission.lua.bak-20261217`), launch `bin-mt\DCS.exe`, wait for `ships.py`,
kill DCS, restore the file and `cmp` it. **On 2.9.34 `bin-mt\DCS.exe` stopped at the DCS
Launcher** too; Brady started the game from it and the export ran. Expect a click from now on. Output in `C:\Users\brady\dcs-export\dcs\`; the
2.9.33 run moved to `dcs-20261212\`. The countries pass crashed after `ships.py`, as it
does with mods in place.
