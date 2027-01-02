"""Who an AI helicopter's landing pickup rescues, per upstream #929's own checks."""

from __future__ import annotations

from pathlib import Path

import lupa.lua51

HARNESS = Path(__file__).with_name("opscsar_landing_credit_harness.lua")


def test_everyone_seen_aboard_is_rescued_and_nobody_else() -> None:
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=True)
    printed: list[str] = []
    lua.globals().print = lambda *values: printed.append(" ".join(map(str, values)))
    lua.execute(HARNESS.read_text(encoding="utf-8"))
    assert printed == ["opscsar_abandoned_client_test: 33 checks passed"]
