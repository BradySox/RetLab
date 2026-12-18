"""IFF codes Heatblur's F-4E reads from a unit's name (F-4E manual, Mission Editor).

Brady's picks (2026-12-17): blue aircraft only; Mode 1 by task, Mode 3 one code per
flight, Mode 2 from the board number. One LotATC-style tag carries all three:
``#IFF:(m1)[m2]m3FR``. The F-4E's own Mode 2 is its IffMode2Digit options.
"""

from __future__ import annotations

from typing import Iterator, Mapping, Union

from dcs.unitpropertydescription import UnitPropertyDescription

from game.ato.flighttype import FlightType

FIGHTER = "10"
STRIKE = "20"
ATTACK = "21"
SUPPRESSION = "22"
SUPPORT = "30"
RECON = "31"
UNASSIGNED = "00"

MODE1_BY_TASK: dict[FlightType, str] = {
    FlightType.BARCAP: FIGHTER,
    FlightType.TARCAP: FIGHTER,
    FlightType.INTERCEPTION: FIGHTER,
    FlightType.SWEEP: FIGHTER,
    FlightType.ESCORT: FIGHTER,
    FlightType.STRIKE: STRIKE,
    FlightType.OCA_RUNWAY: STRIKE,
    FlightType.OCA_AIRCRAFT: STRIKE,
    FlightType.ANTISHIP: STRIKE,
    FlightType.CAS: ATTACK,
    FlightType.BAI: ATTACK,
    FlightType.ARMED_RECON: ATTACK,
    FlightType.SANDY: ATTACK,
    FlightType.KICAS: ATTACK,
    FlightType.SEAD: SUPPRESSION,
    FlightType.DEAD: SUPPRESSION,
    FlightType.SEAD_ESCORT: SUPPRESSION,
    FlightType.SEAD_SWEEP: SUPPRESSION,
    FlightType.AEWC: SUPPORT,
    FlightType.REFUELING: SUPPORT,
    FlightType.JAMMING: SUPPORT,
    FlightType.TRANSPORT: SUPPORT,
    FlightType.AIR_ASSAULT: SUPPORT,
    FlightType.FERRY: SUPPORT,
    FlightType.RECOVERY: SUPPORT,
    FlightType.CSAR: SUPPORT,
    FlightType.TARPS: RECON,
    FlightType.RECON: RECON,
}

#: First Mode 3 code handed out, in octal; 7500, 7600 and 7700 are never reached.
MODE3_FIRST = 0o4001
MODE3_LAST = 0o4777

MODE2_PROPERTIES = (
    "IffMode2Digit1",
    "IffMode2Digit2",
    "IffMode2Digit3",
    "IffMode2Digit4",
)


def mode1_for(task: FlightType) -> str:
    return MODE1_BY_TASK.get(task, UNASSIGNED)


def mode3_for(index: int) -> str:
    """The ``index``-th flight's Mode 3 code (0-based), four octal digits."""
    span = MODE3_LAST - MODE3_FIRST + 1
    return format(MODE3_FIRST + index % span, "04o")


def mode2_for(board_number: str) -> str:
    """Four octal digits from the board number: right-aligned, 8 and 9 read as 7."""
    digits = [c for c in board_number if c.isdigit()][-4:]
    return "".join(min(d, "7") for d in digits).rjust(4, "0")


def iff_tag(mode1: str, mode2: str, mode3: str) -> str:
    return f"#IFF:({mode1})[{mode2}]{mode3}FR"


def mode2_properties(
    properties: Mapping[str, UnitPropertyDescription],
    overrides: Mapping[str, Union[bool, float, int, str]],
    mode2: str,
) -> Iterator[tuple[str, int]]:
    """The F-4E's own Mode 2 option digits, unless the flight set any of them."""
    if not all(p in properties for p in MODE2_PROPERTIES):
        return
    if any(p in overrides for p in MODE2_PROPERTIES):
        return
    for prop_id, digit in zip(MODE2_PROPERTIES, mode2):
        yield prop_id, int(digit)
