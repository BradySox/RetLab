"""The ABCCC, SkyEye AWACS and Vacuum kneeboard pages (§116-§118) render."""

from __future__ import annotations

from pathlib import Path

from game.missiongenerator.kneeboard.voicepages import (
    AbcccPage,
    SkyEyeAwacsPage,
    VacuumPage,
)
from game.radio.radios import MHz


def test_abccc_page_writes_with_the_mission_names(tmp_path: Path) -> None:
    out = tmp_path / "abccc.png"
    page = AbcccPage("Anvil", MHz(264, 500), "Colt 1-1", False)
    page.write(out)
    assert out.stat().st_size > 0


def test_abccc_page_dark(tmp_path: Path) -> None:
    out = tmp_path / "abccc.png"
    AbcccPage("Anvil", MHz(264, 500), "Colt 1-1", True).write(out)
    assert out.stat().st_size > 0


def test_awacs_page_writes_with_and_without_strike(tmp_path: Path) -> None:
    for strike in (MHz(264, 500), None):
        out = tmp_path / f"awacs-{strike is None}.png"
        SkyEyeAwacsPage("Chainsaw", MHz(251), strike, "Colt 1-1", False).write(out)
        assert out.stat().st_size > 0


def test_vacuum_card_is_the_calls_and_the_dark_sam(tmp_path: Path) -> None:
    out = tmp_path / "vacuum.png"
    VacuumPage(MHz(262), MHz(264, 500), "Ford 9-1", False).write(out)
    assert out.stat().st_size > 0
    text = out.with_suffix(".txt").read_text("utf8")
    for expected in (
        "Vacuum: 262.000 AM",
        "Also on STRIKE: 264.500 AM",
        '"Vacuum, Ford 9-1, checking in."',
        '"Vacuum, Ford 9-1, say emitters."',
        '"Vacuum, Ford 9-1, request target status."',
        '"Vacuum, Ford 9-1, mud 270."',
        '"Vacuum, Ford 9-1, say again."',
        '  Vacuum: "SA-6 awake 270, 35, tight; SA-11 asleep 245, 50, loose."',
        "A SAM that keeps its radar off is invisible to Vacuum.",
        '"Blank" does not mean safe.',
    ):
        assert expected in text, expected
    # Calls only (user call, 2026-10-22): no radar table, no explanations.
    for gone in ("early warning radar", "Radar names", "listening plane", "silent"):
        assert gone not in text, gone


def test_vacuum_card_without_strike(tmp_path: Path) -> None:
    out = tmp_path / "vacuum.png"
    VacuumPage(MHz(262), None, "Ford 9-1", True).write(out)
    text = out.with_suffix(".txt").read_text("utf8")
    assert "STRIKE" not in text
