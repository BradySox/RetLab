"""Runs upstream #1004's stand-alone Lua harnesses under lupa's Lua 5.1.

The harnesses were written for a ``lua`` binary (``arg`` table, ``print``);
this gives them both, so they run inside pytest on every CI machine.
"""

from __future__ import annotations

from pathlib import Path

import lupa.lua51

REPO_ROOT = Path(__file__).resolve().parents[3]
HARNESS_DIR = Path(__file__).resolve().parent
PLUGIN_DIR = REPO_ROOT / "resources" / "plugins" / "reconkicas"
JSON_LIB = REPO_ROOT / "resources" / "plugins" / "base" / "json.lua"


def run_harness(name: str, *args: Path | str) -> list[str]:
    """Execute ``<name>.lua`` with ``args`` as ``arg``; returns printed lines."""
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    printed: list[str] = []
    lua.globals().print = lambda *values: printed.append(
        "\t".join(str(v) for v in values)
    )
    lua.globals().arg = lua.table_from([str(a) for a in args])
    lua.execute((HARNESS_DIR / f"{name}.lua").read_text(encoding="utf-8"))
    return printed
