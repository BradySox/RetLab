# Flight prerequisites (§137)

A package can be timed behind SEAD, DEAD or Fighter Sweep flights of other packages. Its TOT
must be at least 5 minutes after theirs. Nothing in the mission waits on a link.
Ported 2026-12-13 from juanjux/dcs-escalation #767, #768, #769, #771, #774, #777 and #802
(LGPL-3.0). It replaced Coordinated TOT (§114), as Juan's #767 did.

## The in-air wait, removed 2026-12-20

As ported, a linked package circled at a WAIT point, halfway to its first leg, until every
flight it waited for had succeeded, and went home if one failed.

- Flown 2026-12-20 (Fulda Gap turn, `Tacview-20261220-191531`): BASS waited for LYNX's DEAD.
- LYNX's TOT was 17:51 and BASS's 17:52, so the link was valid, but BASS's JOIN was at 17:38.
- The F-15C and Tornado escorts circled at WAIT while the player F-4Es, which nothing holds,
  flew on without them.
- A TOT check cannot fix that: a release after the other flight's TOT is always later than
  this package's JOIN unless the TOTs are about 20 minutes apart.

| Choice | Picked 2026-12-20 |
|---|---|
| What a link does | Moves planned times only. |
| Gap between the TOTs | At least 5 minutes (was any later time). |
| The other flight fails | The package continues, with no message. |

A SEAD or DEAD with no tracking radar at its target can now be picked: that rule existed only
so the mission could tell when the flight had succeeded.

## Brady's picks (2026-12-13)

The rows on where it waits, a failure and messages were reversed on 2026-12-20.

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

## Files

- `game/ato/prerequisites.py`: links, validation (missing, wrong type, own package, cycles,
  timing), `MINIMUM_GAP`, `TimingConflict` with its fix, `conflicting_links` for TOT edits.
- `game/ato/package.py`: `prerequisite_flights`; a deleted flight drops its links;
  `__setstate__` drops `auto_coordinated`. `game/migrator.py` drops dead and own links.
- `qt_ui/windows/mission/QPackageDialog.py` (Waits for, Add, Remove, Fix TOT, the TOT guard),
  `qt_ui/widgets/ato.py` ("Depends on" on a waiting flight), `qt_ui/widgets/QTopPanel.py`
  (Take Off refuses a broken link).
- Tests: `tests/ato/test_flight_prerequisites.py` (Juan's, adapted).

## Not done

- Juan's card widgets and his "open the prerequisite's package" double-click: ours is a plain list.
- Row B376 waits for a flown pass.
