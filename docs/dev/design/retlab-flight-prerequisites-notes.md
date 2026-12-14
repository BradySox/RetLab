# Flight prerequisites (§137)

A package can wait in the air for SEAD, DEAD or Fighter Sweep flights of other packages.
It circles at a WAIT point until every one has succeeded, and goes home if one fails.
Ported 2026-12-13 from juanjux/dcs-escalation #767, #768, #769, #771, #774, #777 and #802
(LGPL-3.0). It replaced Coordinated TOT (§114), as Juan's #767 did.

## Brady's picks (2026-12-13)

| Choice | Picked |
|---|---|
| Who can be waited for | SEAD, DEAD and Fighter Sweep flights of another package (Juan's set). |
| Where it waits | WAIT, halfway from the departure to the first leg (Juan's). |
| A failed prerequisite | The waiting package is told to go home; AI flights skip to landing. |
| Who sets links | The player, in the package window. The auto-planner never does. Red never. |
| Timing | The waiting package's TOT must be later than each prerequisite's; adding a link offers to move TOTs, **Fix TOT** does it later, a typed TOT that breaks a link asks to drop it. |
| Messages | Always on, plain words (Juan's are prefixed IMAC). |
| Coordinated TOT | Removed. A new map package is ASAP again, as upstream. |
| Juan's #800 (outside-AI API for red) | Not ported. |

## How a result is decided

| Flight | Success | Failure |
|---|---|---|
| SEAD, DEAD | Every tracking radar at its target is dead (a mission trigger, so any killer counts). Radar classes: `TRACKING_RADAR_CLASSES` (track, search-track, TELAR). | The flight has finished (landed, lost, aborted, past its egress/split, or out of ground weapons) with no weapon still in the air, and the radars live. |
| Fighter Sweep | It reached Sweep End (or a player passed within 3 NM of it), or returned after starting the sweep, with a survivor, and no live enemy fighter, interceptor or multirole fighter airborne within 50 NM of the sweep leg. | All lost; aborted before the sweep; enemy fighters left in the box. |

A chained flight (one that itself waits) succeeds only after its own wait released.

## Files

- `game/ato/prerequisites.py`: links, validation (missing, wrong type, own package, no radar,
  cycles, timing), `TimingConflict` with its fix, `conflicting_links` for TOT edits.
- `game/ato/package.py`: `prerequisite_flights`; a deleted flight drops its links;
  `__setstate__` drops `auto_coordinated`. `game/migrator.py` drops dead and own links.
- `game/ato/flightplans/flightplan.py`: `FlightPlan.iter_waypoints` inserts the WAIT point
  (`FlightWaypointType.PREREQUISITE_WAIT = 40`; Juan uses 36, taken here).
- `game/missiongenerator/prerequisites.py`: the orbit and the go-home switch on WAIT, the
  return markers, the radar triggers, the release and cancel triggers and messages.
- `resources/plugins/base/prerequisite-outcomes.lua`: failure and sweep scoring, standalone
  (Juan's leaned on his IMAC and Realistic CAS scripts).
- `qt_ui/windows/mission/QPackageDialog.py` (Waits for, Add, Remove, Fix TOT, the TOT guard),
  `qt_ui/widgets/ato.py` ("Depends on" on a waiting flight), `qt_ui/widgets/QTopPanel.py`
  (Take Off refuses a broken link). Generation drops a broken coalition's links rather than
  leave a package circling with no release trigger.
- Tests: `tests/ato/test_flight_prerequisites.py` (Juan's, adapted; runs the Lua on lupa).

## Not done

- Juan's card widgets and his "open the prerequisite's package" double-click: ours is a plain list.
- The wait has no time limit: a prerequisite that never ends keeps the package circling.
- Not flown. Row B376.
