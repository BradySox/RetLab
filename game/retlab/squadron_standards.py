"""Squadron standards: one set of comm-card values for every campaign (§138).

The player fills in support callsigns, support frequencies, tanker TACANs, a
preferred supercarrier hull, a first laser code and a modex pattern once, and every
campaign generated afterwards uses them. Blue only; red keeps the random picks.

* Stored in RetLab's own file under Saved Games (``squadron_standards_path``),
  never the settings ``Default.zip`` (upstream reads that file too) and never a save.
* A blank field means "as before": the random pick that ran before this feature.
* A campaign's own hand-set value wins (a squadron's ``callsign:``, a campaign
  carrier's preferred name), and a value set by hand on a flight wins over both.
* Design note: ``docs/dev/design/retlab-squadron-standards-notes.md``.
"""

from __future__ import annotations

import json
import logging
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional, TYPE_CHECKING

from game.radio.radios import ChannelInUseError, RadioFrequency, RadioRegistry
from game.radio.tacan import TacanChannel, TacanRegistry

if TYPE_CHECKING:
    from game import Game
    from game.ato import Flight
    from game.ato.flighttype import FlightType
    from game.squadrons import Squadron

#: How many fill-in boxes the window offers per role.
AWACS_SLOTS = 2
TANKER_SLOTS = 4
JTAC_SLOTS = 2
STRIKE_SLOTS = 8
TANKER_TACAN_SLOTS = 4

#: The supercarrier hulls the preferred-carrier box offers, by boat name. A
#: supercarrier game sails a Stennis hull as the hull its name maps to (§65).
CARRIER_HULLS: tuple[str, ...] = (
    "CVN-71 Theodore Roosevelt",
    "CVN-72 Abraham Lincoln",
    "CVN-73 George Washington",
    "CVN-74 John C. Stennis",
    "CVN-75 Harry S. Truman",
)

#: DCS's own JTAC names. The FAC task takes an index into this list, so a JTAC
#: can only be one of these (it is what the JTAC says on the radio).
JTAC_CALLSIGNS: tuple[str, ...] = (
    "Axeman",
    "Darknight",
    "Warrior",
    "Pointer",
    "Eyeball",
    "Moonbeam",
    "Whiplash",
    "Finger",
    "Pinpoint",
    "Ferret",
    "Shaba",
    "Playboy",
    "Hammer",
    "Jaguar",
    "Deathstar",
    "Anvil",
    "Firefly",
    "Mantis",
    "Badger",
)

#: DCS's voiced names, offered first in the window. Any other name is allowed;
#: the AI cannot say it, as with Sandy and Toxic.
STOCK_AWACS_CALLSIGNS: tuple[str, ...] = (
    "Overlord",
    "Magic",
    "Wizard",
    "Focus",
    "Darkstar",
)
STOCK_TANKER_CALLSIGNS: tuple[str, ...] = ("Texaco", "Arco", "Shell")

MIN_MHZ = 30.0
MAX_MHZ = 400.0


def _clean_name(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or not text.replace(" ", "").isalnum():
        return None
    # DCS callsigns are one word, capitalized.
    return text.split()[0].capitalize()


def parse_frequency(value: Any) -> Optional[RadioFrequency]:
    """A typed MHz value ("251", "251.0", "133.000") or None when blank or invalid."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        mhz = float(text)
    except ValueError:
        return None
    if not MIN_MHZ <= mhz < MAX_MHZ:
        return None
    # A RadioFrequency is whole hertz; round to 1 kHz as a comm card reads.
    return RadioFrequency(int(round(mhz * 1000)) * 1000)


def parse_tacan(value: Any) -> Optional[TacanChannel]:
    if value is None:
        return None
    text = str(value).strip().upper().replace(" ", "")
    if not text:
        return None
    try:
        return TacanChannel.parse(text)
    except ValueError:
        return None


def is_valid_laser_code(code: int) -> bool:
    """1st digit 1, 2nd 5-7, 3rd and 4th 1-8: the codes DCS weapons accept."""
    digits = str(code)
    return (
        len(digits) == 4
        and digits[0] == "1"
        and digits[1] in "567"
        and digits[2] in "12345678"
        and digits[3] in "12345678"
    )


def _frequencies(values: Any, slots: int) -> list[RadioFrequency]:
    result: list[RadioFrequency] = []
    for value in list(values or [])[:slots]:
        if (freq := parse_frequency(value)) is not None and freq not in result:
            result.append(freq)
    return result


def _format_mhz(freq: RadioFrequency) -> str:
    return f"{freq.hertz / 1_000_000:.3f}"


@dataclass
class SquadronStandards:
    awacs_callsign: Optional[str] = None
    tanker_boom_callsign: Optional[str] = None
    tanker_basket_callsign: Optional[str] = None
    jtac_callsign: Optional[str] = None
    awacs_frequencies: list[RadioFrequency] = field(default_factory=list)
    tanker_frequencies: list[RadioFrequency] = field(default_factory=list)
    jtac_frequencies: list[RadioFrequency] = field(default_factory=list)
    strike_frequencies: list[RadioFrequency] = field(default_factory=list)
    tanker_tacans: list[TacanChannel] = field(default_factory=list)
    carrier_hull: Optional[str] = None
    first_laser_code: Optional[int] = None
    #: 1-9: the first Hornet/Tomcat squadron's modex block is this x 100.
    first_modex_block: Optional[int] = None
    #: Give every blue squadron a modex block, not only Hornets and Tomcats.
    modex_every_squadron: bool = False

    @property
    def is_empty(self) -> bool:
        return self == SquadronStandards()

    @classmethod
    def from_dict(cls, data: Any) -> SquadronStandards:
        if not isinstance(data, dict):
            return cls()
        jtac = _clean_name(data.get("jtac_callsign"))
        hull = data.get("carrier_hull")
        laser = data.get("first_laser_code")
        block = data.get("first_modex_block")
        tacans: list[TacanChannel] = []
        for value in list(data.get("tanker_tacans") or [])[:TANKER_TACAN_SLOTS]:
            if (channel := parse_tacan(value)) is not None and channel not in tacans:
                tacans.append(channel)
        return cls(
            awacs_callsign=_clean_name(data.get("awacs_callsign")),
            tanker_boom_callsign=_clean_name(data.get("tanker_boom_callsign")),
            tanker_basket_callsign=_clean_name(data.get("tanker_basket_callsign")),
            jtac_callsign=jtac if jtac in JTAC_CALLSIGNS else None,
            awacs_frequencies=_frequencies(data.get("awacs_frequencies"), AWACS_SLOTS),
            tanker_frequencies=_frequencies(
                data.get("tanker_frequencies"), TANKER_SLOTS
            ),
            jtac_frequencies=_frequencies(data.get("jtac_frequencies"), JTAC_SLOTS),
            strike_frequencies=_frequencies(
                data.get("strike_frequencies"), STRIKE_SLOTS
            ),
            tanker_tacans=tacans,
            carrier_hull=hull if hull in CARRIER_HULLS else None,
            first_laser_code=(
                laser if isinstance(laser, int) and is_valid_laser_code(laser) else None
            ),
            first_modex_block=(
                block if isinstance(block, int) and 1 <= block <= 9 else None
            ),
            modex_every_squadron=bool(data.get("modex_every_squadron", False)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "awacs_callsign": self.awacs_callsign,
            "tanker_boom_callsign": self.tanker_boom_callsign,
            "tanker_basket_callsign": self.tanker_basket_callsign,
            "jtac_callsign": self.jtac_callsign,
            "awacs_frequencies": [_format_mhz(f) for f in self.awacs_frequencies],
            "tanker_frequencies": [_format_mhz(f) for f in self.tanker_frequencies],
            "jtac_frequencies": [_format_mhz(f) for f in self.jtac_frequencies],
            "strike_frequencies": [_format_mhz(f) for f in self.strike_frequencies],
            "tanker_tacans": [str(c) for c in self.tanker_tacans],
            "carrier_hull": self.carrier_hull,
            "first_laser_code": self.first_laser_code,
            "first_modex_block": self.first_modex_block,
            "modex_every_squadron": self.modex_every_squadron,
        }


def _store_path() -> Path:
    from game.persistency import squadron_standards_path

    return squadron_standards_path()


def read_file(path: Path) -> SquadronStandards:
    """Raises on an unreadable file; the import button reports it."""
    return SquadronStandards.from_dict(json.loads(path.read_text(encoding="utf-8")))


def write_file(path: Path, standards: SquadronStandards) -> None:
    path.write_text(
        json.dumps(standards.to_dict(), indent=2), encoding="utf-8", newline="\n"
    )


#: The last file read, keyed by its modified time: every fresh flight asks.
_cache: Optional[tuple[float, SquadronStandards]] = None


def load() -> SquadronStandards:
    """The saved standards, or empty ones (no Saved Games folder, no file, bad file)."""
    global _cache
    try:
        path = _store_path()
        if not path.exists():
            return SquadronStandards()
        mtime = path.stat().st_mtime
        if _cache is not None and _cache[0] == mtime:
            return _cache[1]
        standards = read_file(path)
        _cache = (mtime, standards)
        return standards
    except Exception:
        logging.debug("Could not read the squadron standards file", exc_info=True)
    return SquadronStandards()


def save(standards: SquadronStandards) -> None:
    global _cache
    write_file(_store_path(), standards)
    _cache = None


# --- Callsigns -----------------------------------------------------------------


def _is_boom_tanker(squadron: Squadron) -> bool:
    from game.dcs.aircrafttype import AirRefuelType

    kinds: frozenset[AirRefuelType] = getattr(
        squadron.aircraft, "tanker_refuel_types", frozenset()
    )
    return AirRefuelType.BOOM in kinds


def support_callsign(
    standards: SquadronStandards, flight_type: FlightType, squadron: Squadron
) -> Optional[str]:
    """The standard callsign for a fresh blue flight of this type, if one is set."""
    from game.ato.flighttype import FlightType

    if flight_type is FlightType.AEWC:
        return standards.awacs_callsign
    if flight_type is FlightType.REFUELING:
        if _is_boom_tanker(squadron):
            return standards.tanker_boom_callsign
        return standards.tanker_basket_callsign
    return None


def standard_callsign_for(flight: Flight) -> Optional[str]:
    """Best-effort: None for red, for other roles, or when nothing is saved."""
    from game.ato.flighttype import FlightType

    if flight.flight_type not in (FlightType.AEWC, FlightType.REFUELING):
        return None
    try:
        if not flight.coalition.player.is_blue:
            return None
        return support_callsign(load(), flight.flight_type, flight.squadron)
    except Exception:
        logging.debug("Squadron standards callsign lookup failed", exc_info=True)
        return None


# --- Mission generation --------------------------------------------------------


class StandardsRadioPlan:
    """Hands out the standard frequencies and TACANs for one mission.

    Every standard number is reserved before anything else allocates, so no
    random pick lands on one. A number the map already uses (a tower, guard) is
    skipped with a warning. When a role's numbers run out the next station gets a
    random one, as before.
    """

    def __init__(
        self,
        standards: SquadronStandards,
        radio_registry: RadioRegistry,
        tacan_registry: TacanRegistry,
        in_use: Iterable[RadioFrequency] = (),
    ) -> None:
        self.standards = standards
        already = set(in_use)
        self._queues: dict[str, deque[RadioFrequency]] = {}
        for role, values in (
            ("awacs", standards.awacs_frequencies),
            ("tanker", standards.tanker_frequencies),
            ("jtac", standards.jtac_frequencies),
            ("strike", standards.strike_frequencies),
        ):
            queue: deque[RadioFrequency] = deque()
            for freq in values:
                if freq in already:
                    # A package kept from an earlier generation already flies it.
                    continue
                try:
                    radio_registry.reserve(freq)
                except ChannelInUseError:
                    logging.warning(
                        "Squadron standards: %s %s is already in use on this map; "
                        "skipped",
                        role,
                        freq,
                    )
                    continue
                queue.append(freq)
            self._queues[role] = queue
        self._tacans: deque[TacanChannel] = deque()
        for channel in standards.tanker_tacans:
            if channel in tacan_registry.allocated_channels:
                logging.warning(
                    "Squadron standards: tanker TACAN %s is already in use; skipped",
                    channel,
                )
                continue
            tacan_registry.mark_unavailable(channel)
            self._tacans.append(channel)

    def next_frequency(self, role: str) -> Optional[RadioFrequency]:
        queue = self._queues.get(role)
        return queue.popleft() if queue else None

    def next_tanker_tacan(self) -> Optional[TacanChannel]:
        return self._tacans.popleft() if self._tacans else None


def blue_ato_frequencies(game: Game) -> set[RadioFrequency]:
    frequencies: set[RadioFrequency] = set()
    for package in game.blue.ato.packages:
        for freq in (package.frequency, *(f.frequency for f in package.flights)):
            if freq is not None:
                frequencies.add(freq)
    return frequencies


def build_radio_plan(
    game: Game, radio_registry: RadioRegistry, tacan_registry: TacanRegistry
) -> Optional[StandardsRadioPlan]:
    standards = load()
    if standards.is_empty:
        return None
    return StandardsRadioPlan(
        standards, radio_registry, tacan_registry, blue_ato_frequencies(game)
    )
