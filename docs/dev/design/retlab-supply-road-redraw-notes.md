# Supply roads on DCS's own roads

`tools/redraw_supply_roads.py` moves a campaign's drawn supply roads onto the roads DCS
really has. `tools/dcs_roads.py` reads DCS's road graph. Both are build-time tools and need a
DCS install. Central Front 1989 is the first campaign redrawn (2026-12-28).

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
- The index goes to `tmp/dcs_roads/`. **Never commit it**: it is DCS map data.

## Rules

- The first and last waypoint never move. They bind the road to its two bases.
- Every bend point moves to the nearest road, main roads first. A point is added about every
  2.75 miles, and wherever the road bends more than half a mile from the line.
- An out-and-back spur into a town is cut, so a road can pass a town it used to touch.
- The road starts 1 mile from a base's reference point, which is its runway. That first mile
  is off road, as before.
- **Every redrawn point is Off Road.** The Mission Editor paths each On Road leg itself. The
  first redraw had 997 of them and the editor froze on opening it, twice (2026-12-28). The
  log stops after the terrain loads and names no cause. Scenic Merge (1,754) and Allied
  Sword (983) ship their dense roads Off Road. RetLab reads only the positions.
- Two roads that join keep a waypoint on the same spot. Ground movement (§131) treats roads
  as joined only at a shared point.
- A leg stays as drawn when DCS has no link, when the road is over 1.8 times the leg plus 3
  miles, when it passes within 2.5 miles of a third base, or when it enters a country the old
  line did not.

## Side effects

- **Front lines turn with the road.** `FrontLine.blue_forward_heading` is the heading of the
  one leg the front stands on. With short legs a front can sit at an angle to the general
  direction of the road. See the Central Front numbers below.
- **Convoys off full distance.** With both *Ground movement* and *Convoys drive the full
  distance between control points* off, a convoy drives only to the first waypoint, now
  about a mile. Both are on by default.

## Central Front 1989

| | Before | After |
|---|---|---|
| Road miles more than 1 mile from the line | 40% | 0% |
| Bend points more than 500 ft off a road | 18 of 83 | 0 of 997 |
| Total road length | 2,018 mi | 2,195 mi |
| Roads that take two turns at 120 miles a turn | 4 of 28 | 5 of 28 |

- No leg was rejected. Cologne to Gutersloh is the road that went from one turn to two.
- The measurement used a separate reader, not `dcs_roads.py`. The first and last mile at each
  base are left out of the "after" column: they are off road on purpose.
- Fronts start within 3 miles of where they did. Over the whole road, a front stands more
  than 45 degrees off the general direction on 3-4% of the northern two roads and 14% of the
  Fulda and Schweinfurt roads. Before, it was 0%.

## Not confirmed

- Whether DCS convoys drive exactly these roads. No mission has been run.
- Whether a waypoint on one side of a divided autobahn makes a convoy detour. The reader
  does not use the one-way flags.
