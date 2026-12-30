# Supply roads on DCS's own roads

`tools/redraw_supply_roads.py` moves a campaign's drawn supply roads onto the roads DCS
really has. `tools/dcs_roads.py` reads DCS's road graph. Both are build-time tools and need a
DCS install. Central Front 1989 was the first campaign redrawn (2026-12-28);
21 more followed.

## Why

Measured 2026-12-28 on 82 shipped campaigns. Middle values:

| | RetLab-made (20) | Others (62) |
|---|---|---|
| Road miles more than 1 mile from the drawn line | 40% | 22% |
| Bend points more than 500 ft off a road | 31% | 8% |
| Miles between points | 8.4 | 5.4 |

Long legs are the main cause: under 3 miles between points, 8% of the road is off the line.

## The road graph

- File: `<DCS>\Mods\terrains\<map>\roads\<map>.rn4`.
- The format, index and A* come from `rn4.py` in Magman102's
  [RetroCampaign](https://github.com/Magman102/RetroCampaign) (LGPL-3.0), used with
  Magman102's agreement.
- **Shared junction id.** One id per map sits on hundreds of road ends that are miles apart
  (14672 on Germany, 5004 on Syria). Routing through it jumped up to 77 miles. Any id whose
  ends are more than 800 m apart is ignored, so the number is never hardcoded. What the id
  means in the file is not known.
- **Overrun.** A road piece runs past the junction where the next one starts, about 155 ft in
  the middle case. Left in, it made routes about 21% too long. `drop_overrun` removes it.
- **Bad joins.** Some ids join pieces that do not touch, up to 580 ft apart on the roads
  drawn here. The search goes round a gap over 200 ft when that costs under 1.5 miles
  (`BAD_JOIN_COST`). Pieces that cross partway along are joined where they cross (`join`).
- The index goes to `tmp/dcs_roads/`. **Never commit it**: it is DCS map data.

## Rules

- The first and last waypoint never move. They bind the road to its two bases.
- Every bend point moves to the nearest road, main roads first. A point is added wherever the
  road bends more than 500 ft from the line (`MAX_OFF`, DM call 2026-12-29). It was 100 ft
  for a day: the 22 campaigns had 37,014 waypoints, up to 919 on one road, which is too many
  to work with in the editor. At 500 ft they have 15,166, at most 274 on one road.
- Two front roads are drawn finer, because the sector war (features doc §111) gives a whole
  sector to one side and at 500 ft each road tipped one. Fulda Gap 1985's Fulda–Erfurt is at
  300 ft; at 500 ft the front starts 9 miles farther east. Rolling Thunder's Ban Karai–Lang Vei
  is at 150 ft; at 200 ft and over it loses its one border battle. After any change to a front
  road, compare where the front starts in a new game.
- Spacing the points out further needs On Road legs to look right, and RetLab does not follow
  those: its map and front lines run straight from waypoint to waypoint.
- The way is the direct one: main roads are only slightly preferred (up to 1.25 times).
- Junction loops and slip-road zigzags are trimmed (`trim_zigzags`).
- Two roads on the same pavement get exactly the same line (`follow`).
- An out-and-back spur into a town is cut, so a road can pass a town it used to touch.
- The road starts 1 mile from an airfield's reference point, which is its runway. That first
  mile is off road, as before. At a FOB it starts 1,000 ft out. A long road piece is cut at
  that mile, not dropped whole.
- Only M-113 groups of Combined Joint Task Forces Blue are roads. Anatolian Reach has two USA
  armor groups with M-113s and long routes.
- **Every redrawn point is Off Road.** The Mission Editor paths each On Road leg itself. The
  first redraw had 997 of them and the editor froze on opening it, twice (2026-12-28). The
  log stops after the terrain loads and names no cause. Scenic Merge (1,754) and Allied
  Sword (983) ship their dense roads Off Road. RetLab reads only the positions.
- Two roads that join keep a waypoint on the same spot. Ground movement (§131) treats roads
  as joined only at a shared point.
- A leg stays as drawn when DCS has no link, when the road is over 1.8 times the leg plus 3
  miles, when it passes within 2.5 miles of a third base, or when it enters a country the old
  line did not.

## Hand-drawn lines (`--loose`)

Older campaigns were drawn by hand with 3 to 8 bends a road, often miles from any road. Going
through each bend made spurs and zigzags. With `--loose` the drawn line only shows the way:

- The road goes from base to base. A road costs more the farther it is from the drawn line,
  and a little less where another supply road already runs.
- If that has no good result, it goes through the bends and skips the ones no road reaches.
- Cross-country miles past the first cost 12 times a road mile. At 3 times, Orote (Guam) and
  Kagman (Saipan) got a 1.9-mile straight leg over water instead of the road round the bay.
- `--cut <names>` removes roads. `--keep <names>` leaves roads as drawn.
- `--thin` only drops waypoints from the roads as drawn. Every point left is one that was
  there, and a point where two roads join stays. It needs no DCS install.
- `--draw` writes the `.miz` and changes nothing in it but the roads.

**Check the ground under a front-line road.** The front needs ground the landmap allows, and
DCS's roads leave it in the mountains. Share of the road on allowed ground:

| Road | As drawn | On DCS roads | |
|---|---|---|---|
| Iron Gate, Kutaisi–Khashuri | 98% | 81% | kept as drawn |
| Northern Flank, Bardufoss–Alta | 20% | 7% | kept as drawn; the redraw lost its border battles |

The other 21 front-line roads came out the same, better, or within 5 points.

**Check where the fronts start.** With the sector war on (§111) a new game places each front
where its road first enters red's sectors, so a new road moves the front even with equal
forces. Measured 2026-12-28 at turn 0, same seed. Fronts that move more than 3 miles:

| Front | Moves | Share of the road from blue's base |
|---|---|---|
| Red Flag 81-2, Camp Mercury–Tolicha | 11.5 mi | 47% to 15% |
| Mount Pleasant 2032, Mount Pleasant–Goose Green | 10.5 mi | 30% to 74% |
| Fulda Gap, Fulda–Bindersleben | 8.4 mi | 53% to 42% |
| Desert Storm, H-3–H-2 | 8.0 mi | 58% to 53% |
| Red Bear, Herat–Qala i Naw | 5.5 mi | 56% to 55% |
| Red Tide, Fulda–Haina | 4.5 mi | 49% to 52% |
| Red Bear, Herat–Chaghcharan | 4.4 mi | 52% to 47% |
| Corporate, San Carlos–Goose Green | 4.1 mi | 14% to 38% |
| Desert Aladeen, H-3–Wadi Hauran | 3.2 mi | 56% to 55% |

Leaving a front's own road as drawn puts it back where it was (tried on the first two).

## Side effects

- **Front lines turn with the road.** `FrontLine.blue_forward_heading` is the heading of the
  one leg the front stands on. With legs this short a front can sit at an angle to the general
  direction of the road. Averaging the heading over about 5 miles would fix it; not built.
- **Convoys off full distance.** With both *Ground movement* and *Convoys drive the full
  distance between control points* off, a convoy drives only to the first waypoint, now
  about a mile. Both are on by default.
- **Convoys get fewer points than the road has.** `thin_road_points` gives a convoy one about
  every 3 miles and at sharp bends (features doc §131): 12 to 49 on these roads in a test
  mission, where every drawn point would be 51 to 225.

## Central Front 1989

20 roads (the DM drew which ones stay, 2026-12-28), down from 28.

| | |
|---|---|
| Total road length | 1,478 mi |
| Waypoints | 1,593; at most 207 on one road |
| Distance from DCS's road, middle case | 71 ft |
| 95% of the line | within 319 ft |
| Worst | 495 ft |
| Roads that take two turns at 120 miles a turn | 3 of 20 |

- DCS's data has a gap in two roads: Brandis–Holzdorf and Merseburg–Brandis.
- Frankfurt–Fulda makes a hook about 5 miles long about 40 miles from Frankfurt, here and in Fulda
  Gap 1985. DCS has no road straight on: the way round is 1.3 miles longer, leaves the approved
  road by up to 4.3 miles and has detours of its own (checked 2026-12-29).
- Larz–Stendal goes through Pritzwalk, as the DM drew it.
- Bitburg–Spangdahlem (14 mi for 6) and Spangdahlem–Hahn (36 for 26) have no shorter way in
  DCS's data, whatever the road type. The second dips south to a Mosel bridge.
- The first and last mile at each base are left out: they are off road on purpose.
- Two fronts, Schweinfurt–Allstedt and Ahlhorn–Stendal, start on ground the landmap excludes.
  They did with the original roads too; both are now slightly wider.

## Not confirmed

- Whether DCS convoys drive exactly these roads. No mission has been run.
- Whether a waypoint on one side of a divided autobahn makes a convoy detour. The reader
  does not use the one-way flags.
