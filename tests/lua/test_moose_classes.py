"""Every MOOSE class a plugin calls is still in the bundled Moose.lua.

MOOSE develop deleted its AI/ and Tasking/ folders on 2026-02-06. The 2026-11-12
bundle bump (#1501) pulled that build, so AI_A2A_DISPATCHER and
DETECTION_MANAGER vanished and the QRA plugin died on its first line in every
mission. The plugin harness missed it because its fakes define the classes
themselves. This scan reads the real bundle instead.

A name counts as used when a plugin calls ``NAME:method`` or reads ``NAME.field``
outside a comment, and as defined when Moose.lua or any plugin assigns it.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.lua.harness import REPO_ROOT

PLUGINS = REPO_ROOT / "resources" / "plugins"
MOOSE = PLUGINS / "base" / "Moose.lua"

_ASSIGNED = re.compile(r"^\s*(?:local\s+)?([A-Z][A-Z0-9_]{2,})\s*=(?!=)", re.MULTILINE)
_USED = re.compile(r"(?<![\w.])([A-Z][A-Z0-9_]{2,})\s*[:.]\s*[A-Za-z_]")
_BLOCK_COMMENT = re.compile(r"--\[(=*)\[.*?\]\1\]", re.DOTALL)
_LINE_COMMENT = re.compile(r"--[^\n]*")
_STRING = re.compile(r"\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'")


def _code(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="ignore")
    text = _BLOCK_COMMENT.sub("", text)
    text = _STRING.sub('""', text)
    return _LINE_COMMENT.sub("", text)


def _plugin_files() -> list[Path]:
    return [p for p in sorted(PLUGINS.rglob("*.lua")) if p != MOOSE]


def test_every_moose_class_a_plugin_uses_is_defined() -> None:
    defined = set(_ASSIGNED.findall(_code(MOOSE)))
    sources = {path: _code(path) for path in _plugin_files()}
    for code in sources.values():
        defined.update(_ASSIGNED.findall(code))

    missing: dict[str, list[str]] = {}
    for path, code in sources.items():
        for name in set(_USED.findall(code)) - defined:
            missing.setdefault(name, []).append(str(path.relative_to(REPO_ROOT)))

    assert not missing, (
        "plugins use MOOSE names the bundle no longer defines (a bundle bump "
        f"dropped them?): {missing}"
    )


def test_the_scan_sees_the_classes_qra_needs() -> None:
    """Guard the scan itself: if these stop matching, the test above is inert."""
    defined = set(_ASSIGNED.findall(_code(MOOSE)))
    for name in ("EASYGCICAP", "SQUADRON", "AIRWING", "AUFTRAG", "STATIC"):
        assert name in defined, f"{name} not found in Moose.lua"
    qra = _code(PLUGINS / "intercept" / "intercept-config.lua")
    assert "EASYGCICAP" in set(_USED.findall(qra))


# A method is defined when any file declares ``function X:Name`` or ``X.Name =
# function``, or an FSM adds it as a transition (MOOSE then also makes ``__Name``).
_METHOD_DEF = re.compile(r"function\s+[A-Za-z_][\w.]*[:.]([A-Za-z_]\w*)\s*\(")
_FIELD_DEF = re.compile(r"\.([A-Za-z_]\w*)\s*=\s*function\b")
_TRANSITION = re.compile(r"AddTransition\(\s*\"[^\"]*\"\s*,\s*\"([A-Za-z_]\w*)\"")
_CLASS_CALL = re.compile(r"(?<![\w.])([A-Z][A-Z0-9_]{2,})\s*:\s*([A-Za-z_]\w*)\s*\(")
_OVERRIDE = re.compile(r"function\s+[a-z_]\w*\s*:\s*(_[A-Za-z]\w*)\s*\(")


def _methods(code: str) -> set[str]:
    names = set(_METHOD_DEF.findall(code)) | set(_FIELD_DEF.findall(code))
    events = set(_TRANSITION.findall(code))
    return names | events | {f"__{e}" for e in events}


def test_every_moose_method_a_plugin_calls_on_a_class_is_defined() -> None:
    """``EASYGCICAP:New(...)`` style calls: a bundle bump can drop a method too."""
    moose = _code(MOOSE)
    classes = set(_ASSIGNED.findall(moose))
    defined = _methods(moose)
    missing: dict[str, list[str]] = {}
    for path in _plugin_files():
        code = _code(path)
        own = _methods(code)
        for cls, method in _CLASS_CALL.findall(code):
            if cls in classes and method not in defined and method not in own:
                missing.setdefault(f"{cls}:{method}", []).append(path.name)
    assert not missing, f"plugins call MOOSE methods the bundle lacks: {missing}"


def test_every_private_moose_override_still_has_a_target() -> None:
    """The QRA plugin replaces EASYGCICAP's ``_AddSquadron`` and friends on its
    instance. If a bundle renames one, the override silently stops applying."""
    defined = set(_METHOD_DEF.findall(_code(MOOSE)))
    orphans: dict[str, list[str]] = {}
    for path in _plugin_files():
        for name in _OVERRIDE.findall(_code(path)):
            if name not in defined:
                orphans.setdefault(name, []).append(path.name)
    assert (
        not orphans
    ), f"overrides of MOOSE methods the bundle no longer has: {orphans}"
    qra = _code(PLUGINS / "intercept" / "intercept-config.lua")
    assert "_AssignIntercept" in _OVERRIDE.findall(qra), "the override scan is inert"


def test_the_bundle_has_what_the_warsaw_pact_gci_drives() -> None:
    """``intercept-redgci.lua`` drives REDGCI2v2 (the scans above skip its lower-case
    name) and calls Ops methods on objects, not classes."""
    moose = _code(MOOSE)
    assert "REDGCI" in set(_ASSIGNED.findall(moose))
    assert re.search(r"^\s*REDGCI2v2\s*=", moose, re.MULTILINE)
    defined = _methods(moose)
    for method in (
        "New",
        "SetAIMode",
        "Start",
        "Stop",
        "Is",
        "GetObjective",
        "GetGroupStatus",
        "IsReturning",
        "IsAlive",
        "_InitSRS",
        "_Transmit",
        "_TransmitPilot",
        "_ReturnChannelCall",
        "_SetupF10Menu",
    ):
        assert method in defined, f"Moose.lua no longer defines {method}"
    assert "_gci1" in moose and "_gci2" in moose
    raw = MOOSE.read_text(encoding="utf-8", errors="ignore")
    for event in ("MissionCancel", "FlightOnMission"):
        assert re.search(rf'AddTransition\(\s*"[^"]*"\s*,\s*"{event}"', raw), event
