# The Retribution UI

Where to click. Retribution is a desktop app that runs outside DCS: a live theater **map** in the
centre, planning controls around it, and dialogs for inspecting the enemy, building packages and
reading the debrief. Most planning starts by clicking something on the map.

New here? Read [Getting Started](Getting-Started) first.

![The RetLab main window: the campaign control strip across the top, the ATO/packages and flights panels down the left, the live theater map in the center, the unified map layers panel at right, and the info panel along the bottom](https://raw.githubusercontent.com/BradySox/RetLab/main/docs/wiki/img/ui-overview.jpg)

*Turn planning: top control strip, ATO and flights columns on the left, the map (a clicked SAM
site's intel popup showing), and the layers panel on the right.*

---

## The map

Shows the theater, both sides' bases, the front line, known ground objects and air defences, and
planned flight routes.

- **Click a base, ground target or front-line sector** to select it — usually the first step in
  fragging a package.
- **Click an air-defence site or known ground object** to open its intel dialog.
- **Right-click an enemy supply route** to frag an interdiction package: the dialog opens at the
  route's enemy end with **Armed Recon** pre-selected.
- **Right-click a front line** to plan CAS.

Short-range mobile defences are kept off player datalinks; SEAD-sized sites stay visible.

### The campaign-status ribbon

A slim ribbon over the map carries the campaign name, turn and date, the **LAST TURN** SITREP
digest, and — on a campaign authoring a `victory:` block — a green **VICTORY** chip that expands
into the live win/lose checklist.

---

## The toolbar

- **Save / load / New Game.**
- **Settings** — organised into focused pages (Difficulty & Realism · Air Doctrine · Campaign
  Management · Mission Generation · Kneeboards · Vietnam Ops · Performance · RetLab Features)
  with one-click difficulty presets (Casual / Normal / Veteran / Ace) and a search box.
- **Generate the mission / take off.**
- **Advance the turn / fast-forward.**
- **Air Wing** and the finance/intel summaries.

---

## The ATO and packages panel

The **Air Tasking Order** lists every package planned for the turn, and each package its flights.

- A **package** groups flights with a shared objective and timing — a strike with its escort and
  SEAD.
- Selecting a package or flight shows task, time-on-target, player slots, departure base, squadron
  fit, available aircraft and target distance.
- Add flights, set tasks (including the fork's **JAMMING**, **TARPS** and **CSAR**), choose
  loadouts, edit waypoints and altitudes.

The pickers above the Packages list sort it by TOT, start time, name or type, and filter it by type or
player flights. They change the view only, never the mission.

Picking a flight opens the **flight panel** right of the map. It holds the planes, loadout, pilots,
package TOT and waypoint times, and the buttons that reorder or delete NAV points. **Full editor...**
opens the Edit flight window for pylons, DTC, comms and squadron. **Hide** closes the panel, and
**Panel** under the Flights list brings it back.

Full workflow: [Mission Planning](Mission-planning).

### The Timeline tab

The strip under the map has two tabs: **Timeline** and **Info**. The Timeline shows each blue
package as a bar from startup to landing. Dots are waypoints, the diamond is the TOT, and the lighter
part is time on station.

- Click a bar to select the package. Double-click it to open the package window.
- A red span marks a package that enters a known SAM ring before the SEAD or DEAD flight on that site.
- **Move TOT** moves that package later, until it enters the ring at or after that flight's TOT.
- Drag a bar sideways to change its TOT. It stops at the earliest TOT the package can make. Escape cancels
  the drag, and **Undo move** puts back the last change.

---

## The map layers panel

Upstream splits map display across two stock Leaflet controls. The fork replaces both with one
dark-themed grouped panel.

![The unified map layers panel: Default/SEAD/Recon/Clean preset buttons and a Clarity/Firefly/Topographic basemap row across the top, then collapsible groups — Friendly & shared, Air defenses, Enemy intel (with the Reveal fog of war overview toggle), Allied & flight plans, Threat zones, Navmesh & terrain — and a Hide all overlays button](https://raw.githubusercontent.com/BradySox/RetLab/main/docs/wiki/img/map-layers-panel.png)

- **Grouped, collapsible sections** — Friendly & shared, Logistics, Air defenses, Enemy intel,
  Allied & flight plans, Threat zones, Navmesh & terrain, Display options. Advanced groups start
  collapsed.
- **Preset views** — **Default**, **SEAD**, **Recon**, **Clean**. Presets change layers only;
  display options and the fog overview stay as you set them. Neutral airspace and downed
  pilots stay on in every preset.
- **Hide all overlays** turns every layer off.
- **Choices persist** with the campaign and are restored between sessions.

### Reveal fog of war

A transient checkbox in the Enemy intel group. It forces every player-facing fog rule to ground
truth, so the map and the intel dialogs un-fog together — full enemy composition, threat rings, and
otherwise-hidden command posts.

**View toggle only.** It never changes the campaign and is deliberately never persisted, so a saved
game can never carry a god-view. See
[Fog of War and Reconnaissance](Fog-of-War-and-Reconnaissance).

---

## What the DCS F10 map shows

Planning information is painted into every generated mission, so it survives into the cockpit with
no DTC and no screenshots:

- **Front lines** — solid red arrowed lines.
- **Supply routes** — convoy corridors coloured by ownership. On campaigns authored to the
  [corridor standard](Custom-Campaigns#supply-routes-follow-the-driveable-corridor) these follow
  the real driveable roads.
- **Control points** — a coloured capture-radius circle per airbase and FARP.
- **Tanker and AWACS orbits** — each orbit as an outline, tankers green and AWACS amber, labelled with callsign,
  type, frequency and TACAN (`Texaco 1-1 KC-135 · UHF 251.000 TCN 31Y`). *(Pending its first
  in-cockpit check, checklist R1.)*

---

## Intel and planning dialogs

Clicking a ground object opens its **intel dialog**: known strength, valid mission types, weapon
and detection ranges, IADS membership, the hide-on-MFD flag, and capture/purchase state.

**Intelligence is deliberately incomplete.** A site can be known to exist while its composition,
strength, damage and threat rings read `Unknown (not engaged)`. Engage it — ordnance on it, or any
ground-attack sortie that reaches it — and you know all of it permanently, damage included. There
is no separate confirmation pass.

Three other dialogs surface planner reasoning rather than raw numbers:

- **Package context bar** — primary task, flight count, player slots, actual TOT and departure
  bases on one line.
- **Flight creation** — a live summary of what the selected task, aircraft and squadron mean;
  squadron hover text gives primary role, auto-assignability, spare aircraft, base and distance to
  target.
- **Debrief** — leads with **Mission Impact**: end-state, bases captured and lost, runway damage
  and loss counts, above the full casualty tables. Each side's lost units are listed side by
  side.

---

## See also

- [Mission Planning](Mission-planning)
- [Fog of War and Reconnaissance](Fog-of-War-and-Reconnaissance)
- [RetLab Fork Overview](RetLab-Fork-Overview)
