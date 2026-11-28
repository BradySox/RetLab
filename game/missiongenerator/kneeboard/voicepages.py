"""Cards for the voice controllers (§116-§118): the ABCCC, SkyEye's AWACS and Vacuum.

Each card is the frequency, then the common calls the bot recognizes, each with its answer.
No prose on what a call does (user call, 2026-10-22).
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

from game.radio.radios import RadioFrequency
from ..kneeboard_page import KneeboardPage
from .writer import KneeboardPageWriter


def _freq(frequency: RadioFrequency) -> str:
    return f"{frequency.mhz:.3f} {frequency.modulation.name}"


def _lines(writer: KneeboardPageWriter, lines: list[str]) -> None:
    for line in lines:
        writer.text(line, wrap=True)


class AbcccPage(KneeboardPage):
    """The ABCCC's calls on STRIKE (§117)."""

    def __init__(
        self,
        controller: str,
        strike: RadioFrequency,
        callsign: str,
        dark_kneeboard: bool,
        fmt: Callable[[RadioFrequency], str] = _freq,
        push_time: Optional[str] = None,
        hold_angels: Optional[int] = None,
    ) -> None:
        #: How a frequency prints: with its preset channel when the generator knows it.
        self.fmt = fmt
        self.controller = controller
        self.strike = strike
        self.callsign = callsign
        self.dark_kneeboard = dark_kneeboard
        #: The package's planned push ("1432") and this flight's hold angels, when known.
        self.push_time = push_time
        self.hold_angels = hold_angels

    def write(self, path: Path) -> None:
        w = KneeboardPageWriter(dark_theme=self.dark_kneeboard)
        c, me = self.controller, self.callsign
        # The mission's own numbers; one not known is left out, never made up.
        push = f" Push time {self.push_time}." if self.push_time else ""
        hold = (
            f" Cleared direct hold, angels {self.hold_angels}."
            if self.hold_angels is not None
            else ""
        )
        w.title(f"Talking to {c} (ABCCC)")
        w.text(f"STRIKE: {self.fmt(self.strike)}", fill=w.col_nav)
        w.rule()
        w.heading("Calls")
        _lines(
            w,
            [
                f'"{c}, {me}, checking in."',
                f'  {c}: "Radar contact.{hold}{push}"',
                f'"{c}, {me}, ready."',
                f'  {c}: "Copy ready.{push}"',
                f'"{c}, {me}, ready to push."',
                f'  {c}: "Push to join."  (or "Negative ...{push}")',
                f'"{c}, {me}, say push time."',
                f'  {c}: "Push time {self.push_time or "<time>"}."',
                f'At the join point, {c}: "Execute."',
                f'"{c}, {me}, off target."',
                f'  {c}: "Copy off, cleared egress."',
            ],
        )
        w.write(path)


class SkyEyeAwacsPage(KneeboardPage):
    """SkyEye's AWACS calls (§116)."""

    def __init__(
        self,
        awacs: str,
        frequency: RadioFrequency,
        strike: Optional[RadioFrequency],
        callsign: str,
        dark_kneeboard: bool,
        fmt: Callable[[RadioFrequency], str] = _freq,
        tanker: Optional[str] = None,
    ) -> None:
        #: How a frequency prints: with its preset channel when the generator knows it.
        self.fmt = fmt
        #: The callsign of the tanker that can refuel this jet, when one flies.
        self.tanker = tanker
        self.awacs = awacs
        self.frequency = frequency
        self.strike = strike
        self.callsign = callsign
        self.dark_kneeboard = dark_kneeboard

    def write(self, path: Path) -> None:
        w = KneeboardPageWriter(dark_theme=self.dark_kneeboard)
        a, me = self.awacs, self.callsign
        w.title(f"Talking to {a} (AWACS)")
        w.text(f"{a}: {self.fmt(self.frequency)}", fill=w.col_nav)
        if self.strike is not None:
            w.text(f"Also on STRIKE: {self.fmt(self.strike)}", fill=w.col_nav)
        w.rule()
        w.heading("Calls")
        # No "checking in": SkyEye answers it by asking radio check or alpha check.
        # Live numbers are placeholders: fixed figures read as mission data.
        tanker = f" {self.tanker}," if self.tanker else ""
        _lines(
            w,
            [
                f'"{a}, {me}, radio check."',
                f'  {a}: "5 by 5."',
                f'"{a}, {me}, picture."',
                f'  {a}: "<n> groups. Group bullseye <brg>/<rng>, <alt> thousand, hostile ..."',
                f'"{a}, {me}, bogey dope."',
                f'  {a}: "Group BRAA <brg>/<rng>, <alt> thousand, hot, hostile."  (or "Clean")',
                f'"{a}, {me}, declare <brg> <rng> <alt> thousand."',
                f'  {a}: "Hostile."  (or "Friendly", "Bogey", "Clean")',
                f'"{a}, {me}, spiked <brg>."',
                f'  {a}: "Spike range <rng>, <alt> thousand, hot, hostile."  (or "Clean <brg>")',
                f'"{a}, {me}, alpha check."',
                f'  {a}: "Contact, alpha check bullseye <brg>/<rng>."',
                f'"{a}, {me}, vector to tanker."',
                f'  {a}: "Nearest tanker,{tanker} BRA <brg>/<rng>."',
            ],
        )
        w.write(path)


#: The player tasks that get the Vacuum card (user call, 2026-10-21).
class VacuumPage(KneeboardPage):
    """Vacuum's calls (§118): for every player flight when one flies."""

    def __init__(
        self,
        frequency: RadioFrequency,
        strike: Optional[RadioFrequency],
        callsign: str,
        dark_kneeboard: bool,
        fmt: Callable[[RadioFrequency], str] = _freq,
    ) -> None:
        #: How a frequency prints: with its preset channel when the generator knows it.
        self.fmt = fmt
        self.frequency = frequency
        self.strike = strike
        self.callsign = callsign
        self.dark_kneeboard = dark_kneeboard

    def write(self, path: Path) -> None:
        w = KneeboardPageWriter(dark_theme=self.dark_kneeboard)
        me = self.callsign
        w.title("Talking to Vacuum (ELINT)")
        w.text(f"Vacuum: {self.fmt(self.frequency)}", fill=w.col_nav)
        if self.strike is not None:
            w.text(f"Also on STRIKE: {self.fmt(self.strike)}", fill=w.col_nav)
        w.rule()
        w.heading("Calls")
        _lines(
            w,
            [
                f'"Vacuum, {me}, checking in."',
                '  Vacuum: "Two awake, one asleep, nearest SA-6 awake, bullseye '
                '090/25, tight."',
                f'"Vacuum, {me}, say emitters."',
                '  Vacuum: "SA-6 awake 270, 35, tight; SA-11 asleep 245, 50, loose."',
                f'"Vacuum, {me}, request target status."',
                '  Vacuum: "Target area, SA-6 awake, bullseye 095/22, loose."',
                f'"Vacuum, {me}, mud 270."',
                '  Vacuum: "Mud 270 is SA-6 awake, bullseye 090/25, tight."',
                f'"Vacuum, {me}, say again."',
                "  Vacuum: its last call to you, again.",
            ],
        )
        w.rule()
        # Vacuum hears only radiating radars; "blank" must never read as "safe" (§118).
        w.text(
            "A SAM that keeps its radar off is invisible to Vacuum. "
            '"Blank" does not mean safe.',
            fill=w.col_caution,
            wrap=True,
        )
        w.write(path)
