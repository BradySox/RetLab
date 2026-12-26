"""DCS's own F-104G payload file must load.

It tags its fits with ``GAI``, a task pydcs does not define. The parser raised, and any
turn that planned an F-104G stopped there (found 2026-12-26 building Hatay 1975).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from dcs.payloads import PayloadDirectories
from dcs.planes import F_104G
from dcs.unittype import FlyingType

from game.dcs.payloadpatch import patch_pydcs_payload_loader

FIT = """local unitPayloads = {
\t["name"] = "F-104G",
\t["payloads"] = {
\t\t[1] = {
\t\t\t["name"] = "Tip 2*AIM-9B",
\t\t\t["pylons"] = {
\t\t\t\t[1] = { ["CLSID"] = "{AIM-9B}", ["num"] = 1 },
\t\t\t},
\t\t\t["tasks"] = { [1] = Intercept, [2] = GAI },
\t\t},
\t},
\t["unitType"] = "F-104G",
}
return unitPayloads
"""


def test_the_gai_task_name_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    patch_pydcs_payload_loader()
    (tmp_path / "F-104G.lua").write_text(FIT, encoding="utf-8")
    monkeypatch.setattr(PayloadDirectories, "_user", None)
    monkeypatch.setattr(PayloadDirectories, "_dcs", [])
    monkeypatch.setattr(PayloadDirectories, "_mod", [])
    monkeypatch.setattr(PayloadDirectories, "preferred", None)
    monkeypatch.setattr(PayloadDirectories, "fallback", tmp_path)
    monkeypatch.setattr(FlyingType, "_payload_cache", {})
    monkeypatch.setattr(FlyingType, "_UnitPayloadGlobals", None)
    monkeypatch.setattr(F_104G, "payloads", None)
    assert "Tip 2*AIM-9B" in F_104G.load_payloads()
