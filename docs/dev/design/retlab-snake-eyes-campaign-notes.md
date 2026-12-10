# Nevada — Exercise Snake Eyes

**Status: BUILT 2026-12-08; headless-verified (a fresh turn 0 stocks 54 blue and 238 red
aircraft and plans 9 blue and 19 red packages). Not flown. New game required.**

Owner: this note. CI lock: `tests/retlab/test_exercise_snake_eyes.py`.

| | |
|---|---|
| Files | `resources/campaigns/exercise_snake_eyes.yaml` + `.miz` |
| `.miz` | Built by `tools/build_snake_eyes_miz.py` from `exercise_vegas_nerve.miz`. Once the DM saves it in the Mission Editor, his save is the record and the tool is deleted |
| Factions | `USA 2005` against `Iraq 2000`, both stock DCS |
| Checklist row | B362 |

## Why it exists

The DM asked (2026-12-08) for a new Nevada campaign in the style of Starfire's Exercise
Vegas Nerve, with a fictional scenario. Nevada already had three: Vegas Nerve (blue at the
Tonopah fields pushing south), Red Flag 81-2 (blue at Nellis pushing north) and Battle for
Area 51 (Creech and Nellis against Groom). Snake Eyes takes the one axis none of them use.

## The DM's calls (2026-12-08)

- **In from the edges.** First pick: south up the valley from Boulder City, Henderson
  Executive, Laughlin and Jean. On the review map he called blue too close to the front
  (Henderson is 7 miles from McCarran), asked for everything at Laughlin or fields near it,
  and, told Laughlin is the only field in the south (16 stands), first chose Laughlin, Mesquite
  and Echo Bay, then dropped Mesquite and Echo Bay: "it'll just be a very small
  campaign." Then: "move the large aircraft to off map spawns, and move the helos to a
  heliport/airport close to vegas". The E-3A and KC-135 spawn off the south edge near Lake
  Havasu (Colorado River); the Apaches went to Jean, the field nearest Vegas he picked over
  a new FARP. Boulder City and Henderson are red's forward fields. They
  started empty; then "spread out red so that red airfields are not empty" (2026-12-09)
  moved North Las Vegas's Su-25s and Mi-24s to Boulder City and TTR's L-39s to Henderson,
  with 8 new MiG-21s there. The war opens up US-95 to Boulder City and up I-15 to Henderson,
  then goes north up US-95 to Tonopah.
- **Red is Iraq 2000** (he asked for "early 00s"; there is no Russia 2000 faction).
- **Blue is USA 2005, set in 2011**, Vegas Nerve's own era.
- **Red is richer**, as in Vegas Nerve: $3,000 to $2,000 and 1.25 income, about 238 aircraft to 54 (he added 36 off-map fighters, 12 each of F-15C, F-16CM and F-15E: "add more blue fighters so that it's fair"). Blue has Laughlin's 12 fixed-wing stands and Jean's 4 until it takes a field.
- **Stock jets only**: none of Vegas Nerve's F-22 or Super Hornet mods.
- **Red holds all seven fields**: McCarran, North Las Vegas, Nellis, Creech, Groom Lake,
  Tonopah Test Range and Tonopah. Pahute Mesa and Beatty stay neutral.
- **Two SCUD-B sites** in the northern ranges (Yucca Flat, Gold Flat).

## What came from Vegas Nerve

- Its `.miz` as the base: the weather, its scenery strike-target zones (the Hoover Dam
  substations, the Red Horse HQ, the McCarran fuel farm, the Goldfield oil field and the
  rest) and its helipads at Tonopah Test Range. Scenery targets bind to the nearest base.
- The exercise framing, the lopsided money and the full squadrons from turn 0.
- Not its two off-map bomber spawns: RetLab campaigns have no off-map bases.

## Parking for big jets

A KC-135, E-3, B-1 or B-52 fits only at Laughlin (2 stands), McCarran (5), Nellis (6) and
Tonopah Test Range (2); every other Nevada field takes fighters and helicopters only (pydcs
stand sizes). Medium jets are tight too: McCarran's 15 stands take 7 MiG-21s and Groom's 52
only 5 Su-24s, so every Su-24 flies from Nellis. Laughlin has 12 fixed-wing stands (2 big):
4 F-15Cs, 4 F-16s and 4 A-10s fill it. Jean's 4 stands take the 4 Apaches. The E-3A, the
KC-135 and the 36 extra fighters fly from the off-map spawn. The KC-135 is the boom tanker because every blue
fixed-wing jet but the A-10 takes the boom; there are no Hornets.

## The laydown

- **Vegas Nerve's targets** (DM call, 2026-12-08: reuse them for the static map objects):
  its scenery target zones are every strike target and every IADS node, and its six motor
  pools stay where it put them. Each binds to its nearest base, and every one is red's
  now. Vegas Nerve's IADS zones are 7 power (Hoover Dam, Boulder City, the water plant,
  Nellis, the Desert Shores solar plant and two more around the valley) and 4 comms (the
  North Las Vegas tower, two in the city, TTR). It has no command-center zone, so red's
  Skynet net has no HQ node.
- **Hand-picked places** (lat/lon in the tool, none taken from another campaign): 13 red
  medium SAM markers (a five-site Las Vegas ring, Indian Springs and Mercury on US-95, three
  around Groom, three at Tonopah), a Hawk-class site at
  Laughlin for blue, 7 EWRs and two SCUD sites. Iraq 2000's air-defense presets are all
  MERAD (SA-2, SA-3, SA-6, HQ-2); the marker type is only what the editor shows.
- **Placed by job** (`tools/campaign_placement.py`): each base's AAA and SHORAD under the
  approaches, front bases' garrison armor, every base's convoy spawn.
- Nevada had no ground readings before this campaign. The DM ran the check mission
  2026-12-08 and `Saved Games\DCS\RetLab placement\Nevada.json` now holds them; the
  placement report flags 0 of the 85 units (the 14 unread are Vegas Nerve's own motor
  pools and helipads).
- New Game's airfield clearance warns about three Vegas Nerve scenery zones on airfield
  buildings (Creech, North Las Vegas, Tonopah). They are map buildings, not spawned units.

## Roads and fronts

Twelve M-113 routes trace NV-163 and US-95 through Searchlight, Nipton Road, I-15, I-11, Craig Road, US-95 north through Indian
Springs, Mercury, Beatty and Goldfield, and US-93 and NV-375 to Groom. Two join opposite
sides and are the fronts: US-95 from Laughlin to Boulder City, and I-15 from Jean to
Henderson Executive. Every route leaves its bases off road.

## Deferred

- The DM's Mission Editor pass, after which the tool goes.
- A flown pass (B362).
