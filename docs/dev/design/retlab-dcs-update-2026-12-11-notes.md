# DCS update 2026-12-11 (2.9.33.31054) - what it does to the fork

Upstream took this patch in dcs-retribution #1007 (Druss99) and dcs-retribution/pydcs #47,
merged 2026-12-11. RetLab took the same change from upstream instead of running its own
export. Format follows `retlab-dcs-update-2026-11-26-notes.md`.

## 1. Taken

The pin moved to `BradySox/pydcs@aacd9f3` (branch `claude/project-thread-splqru`):
upstream pydcs `922277f` cherry-picked onto the old pin `791c3e8`.

| Change | Source |
|---|---|
| Stock F-104G (`dcs.planes.F_104G`, type id `F-104G`), in every country | upstream pydcs export |
| F-104G tip and underwing tanks, RS-B 202 rocket | same |
| `F104 ZELL Platform` static (heliport category) | same |
| A plane's laser-code property labels renamed ("Laser code 2nd dgt GBU, 1x11" etc.) | same |
| An unknown name in a payload `.lua` loads as nil with a warning, instead of failing every payload | upstream pydcs `unittype.py` |

In this tree, copied from upstream #1007:

- `resources/units/aircraft/F-104G.yaml`, `resources/customized_payloads/F-104G.lua`, icon
  and banner.
- Radios `ARC-552` (UHF, 50 kHz steps, guard 243) and `TR-3` (242 and 244 MHz only).
- The VSN mod's F-104G is renamed `[VSN] F-104G Starfighter`. The plain name
  `F-104G Starfighter` now means the stock jet, in factions, campaigns and saves.

## 2. Findings

- **Cherry-pick conflicts.** Three, all `F4U_CW_number_*` defaults on the F4U-1D. They change
  between exports for no patch reason; the pin's values were kept.
- **Factions that switch to the stock jet**: `netherlands_1990` and the four `wrl_taskforce*`
  factions. They used to need the VSN mod for this airframe; now they do not (Brady's call,
  2026-12-11). A save with a VSN F-104G squadron loads it as the stock jet.
- **Upstream bug fixed here**: upstream's `F-104G.lua` names its sweep fit
  `Retribution Fighter Sweep`; the loader looks up `Retribution Fighter sweep`, so upstream's
  sweep flights get a fallback fit. `tests/data/test_weapons.py` caught it; renamed here.
- `game/data/cleanpylons.py` regenerated (`tools/clean_pylons.py --write`) for the F-104G.
- **Not taken**: upstream's livery edit in `USA 1970/1971 Vietnam War.json`. RetLab's copies
  of those factions carry no F-104G livery overrides.
- **No triage of the rest of the patch.** Only what upstream's export carried was taken. A
  RetLab mod-tolerant export of 2.9.33 was not run.
- Vietnam: the USAF flew the F-104C there (VSN mod only). The stock jet is the NATO F-104G.
