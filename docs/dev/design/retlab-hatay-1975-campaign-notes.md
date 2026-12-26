# Syria — Hatay 1975

**Status: BUILT 2026-12-26; headless-verified (turn 0 builds, both sides plan, the mission
generates). Not flown. New game required.**

Owner: this note. CI lock: `tests/retlab/test_hatay_1975.py`.

| | |
|---|---|
| Files | `resources/campaigns/hatay_1975.yaml` + `.miz` |
| `.miz` | The DM's Mission Editor save of 2026-12-26 is the record. The script that built the first draft is deleted; edit the `.miz` |
| Factions | `Turkey 1975` (new), `Syria 1973` (existing) |
| Squadrons | 66 Turkish fighters, 70 Syrian; new presets named `* 1975.yaml` |
| Checklist row | B393 |

## Why it exists

The DM asked (2026-12-26) for a campaign built on the F-4, F-104 and F-100 that is not on the
Caucasus map and not a Vietnam campaign.

## The DM's calls (2026-12-26)

- Turkey against Syria, 1975, over the other options offered.
- Syria attacks Hatay on day 1. Two ground fronts.
- About 65 Turkish aircraft against 70.
- Turkey fights alone: no US squadrons, tankers or AWACS.
- Turkish airfields like Anatolian Reach.
- Short-legged jets forward, F-4Es at the rear.
- The front starts on the real border (`front_on_border: true`). The default line gave Syria a
  pocket in Turkey west of Gaziantep and Turkey the land around Afrin.

## Bases

| Base | Aircraft | NM to Aleppo |
|---|---|---|
| Hatay | 8 F-5E | 47 |
| Gaziantep | 8 F-100D (132 Filo) | 48 |
| Incirlik | 12 F-100D (111), 8 F-100D (181), 12 F-104G (191) | 100 |
| Sanliurfa | 6 F-104G (141) | 111 |
| Diyarbakir | 12 F-4E (113) | 176 |
| Konya | 4 C-47 | 249 |
| Adana Sakirpasa | 8 UH-1H | 106 |
| Kahramanmaras | none, supply link | 82 |

- The F-4Es are not at Konya: it is past the 200 NM `max_range` in the F-4E's unit file and
  there are no tankers.
- Gaziantep and Hatay have 10 fighter stands each, Sanliurfa 11.
- Adana Sakirpasa replaces Anatolian Reach's Chukurova, which opened in 2024. Gulechoba is
  left out: it is far from the fight.
- The basing is not historical. The F-100 squadrons were at Eskisehir and Konya.

Syria: Abu al-Duhur 16 MiG-21bis, Kuweires 12 MiG-21bis and 8 MiG-15bis, Tabqa 10 MiG-21bis,
Hama 12 MiG-19P, Bassel Al-Assad 12 MiG-15bis, Mi-8s at Aleppo and Taftanaz. The Su-17M4 in
the faction is not used: it is a 1981 jet.

## Stand-ins

| In game | For |
|---|---|
| F-5E | F-5A |
| M60A3 | M48 |
| MiG-15bis | MiG-17F |
| `TuAF FW-245` livery on 132 and 181 Filo | those units' own markings; not verified to either |

## Laydown

- The first draft used spots harvested from shipped Syria campaigns. The DM moved 47 of its
  122 groups in the Mission Editor; every site kept its owning base.
- The Gaziantep motor pool was moved about 1.3 miles further out after that save. It stood
  inside the capture zone, where its parked vehicles block a capture.
- The `ground_forces` block pins 14 Syrian SAM sites by their `.miz` group name.
- The Ataturk and Birecik dams are not targets: neither stood in 1975.
- Syria's opening attack is extra armor behind Minakh and Atarib plus a larger budget. It is
  not scripted.

## Sources

- F-100 units in 1974 (111, 132, 181 Filo) and F-104G units (141, 191): ACIG's Cyprus listing.
- First F-4Es to 113 Filo, 30 August 1974: Key.aero. ACIG gives 112 Filo for training.
- Embargo from 5 February 1975, and the base closures that July: the Ford Library papers and
  Karagöz, "US Arms Embargo against Turkey after 30 Years". Congress partly lifted it in
  October 1975, the month the campaign starts.

## DCS's F-104G payload file

DCS's `F-104G.lua` tags fits with `GAI`, which pydcs does not define. The parser raised and
stopped the planning pass. `game/dcs/payloadpatch.py` now defines it;
`tests/retlab/test_stock_f104_payloads.py` guards it.
