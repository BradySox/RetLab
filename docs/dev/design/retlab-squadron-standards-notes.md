# Squadron standards (§138)

**Status:** built 2026-12-16 (user call, thread "Add squadron standards for every campaign").
Not flown: row B378.

## What it is

One window, **File > Squadron standards**, that holds a squadron's comm-card values and applies
them to every campaign generated afterwards:

- Support callsigns: AWACS, boom tanker, basket tanker, JTAC.
- Support frequencies: AWACS (2 boxes), tankers (4), JTAC (2), Strike (8, one per package).
- Tanker TACANs (4).
- A preferred supercarrier hull.
- The first player laser code.
- The first modex block, and whether every squadron gets a block.
- Export and Import, so a squadron shares one file.

## Brady's calls (2026-12-16)

- A file of its own under `Saved Games\DCS\Retribution`, never the settings `Default.zip`:
  upstream reads that file too, and a RetLab key in it crashed upstream's New Game.
- Fixed numbers typed into boxes ("fill in the blank"), not blocks. A blank box keeps the
  random pick that ran before. A station past the last filled box gets a random number.
- A campaign's own value wins where it sets one: a squadron's `callsign:` and a campaign
  carrier's preferred name or type. A value set by hand on a flight wins over both.
- All three extras in the first build: laser codes, modex pattern, export/import.
- Blue only. Red keeps the random picks.

## How each part works

- **Callsigns.** `Flight.__init__` defaults a fresh blue AEW&C or tanker flight to the
  standard name, after role callsigns and the squadron's own callsign, so it stays a soft
  default editable in the picker. A non-stock name (Chainsaw) goes through the custom-callsign
  pool injection in `FlightGroupSpawner`, as Toxic and Sandy do. The AI cannot say such a name.
- **Boom or basket** comes from the tanker airframe's `tanker_refuel_types`; a type that
  offers a boom counts as boom.
- **JTAC.** The FAC task's callsign is an index into the country's JTAC name list, not the
  drone's own aircraft callsign. The kneeboard used to print the drone's name (Enfield) while
  the JTAC answered as Axeman; it now prints the name the FAC task uses. Only DCS's own JTAC
  names can be picked.
- **Frequencies and TACANs.** `StandardsRadioPlan` is built right after the ATO frequencies
  are reserved, reserves every standard number, and hands them out in box order. A number the
  map already uses (a tower, guard) is skipped with a log warning. A package that already
  holds a standard number from an earlier generation keeps it.
- **Which net a package takes.** A package of only support flights takes its role's net;
  anything else takes Strike. A buddy tanker or E-2 inside a strike package takes its own
  role's net instead of the Strike frequency.
- **Carrier.** Applied at New Game in `GenericCarrierGroundObjectGenerator`, so a running
  campaign keeps its boat. The boat name picks the hull: a supercarrier game sails a Stennis
  named for a Super Carrier hull as that hull, and the §65 comms follow the name. CVN-71, 72,
  73 and 75 need the *Use supercarrier module* setting on; CVN-74 needs it off (a supercarrier
  game always upgrades a Stennis). A second blue carrier keeps its own name.
- **Laser codes.** With *Allocate own* on, player seats take codes counting up from the first
  code (1511, 1512, ...), skipping taken ones and wrapping.
- **Modex.** The first block moves the §62 sequence (blocks wrap after 900). The checkbox gives
  every blue squadron a block; board-number pins stay Hornet and Tomcat only.

## Files

- `game/retlab/squadron_standards.py`: the file, the parsers, `StandardsRadioPlan`.
- `game/persistency.py`: `squadron_standards_path`.
- `qt_ui/windows/SquadronStandardsDialog.py`, `qt_ui/windows/QLiberationWindow.py`.
- Consumers: `game/ato/flight.py`, `game/ato/flightmember.py`,
  `game/lasercodes/lasercoderegistry.py`, `game/missiongenerator/missiongenerator.py`,
  `game/missiongenerator/aircraft/flightgroupconfigurator.py`,
  `game/missiongenerator/flotgenerator.py`, `game/missiongenerator/aircraft/modex.py`,
  `game/theater/start_generator.py`.
- `tests/retlab/test_squadron_standards.py`.

## Left out

- Flights' own (intra-flight) frequencies: each airframe's radio tunes a different band, so a
  typed number could be untunable. The comm card layout itself was already fixed (2026-10-21).
