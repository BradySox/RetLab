"""A .miz read and written as plain tables.

pydcs cannot load a Foothold mission (its routes carry tasks pydcs does not know,
such as ActivateGCI), so the mission table is parsed with Lua 5.1 and written back
with pydcs's serializer. Every other archive entry is carried over byte for byte.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Any

import lupa.lua51
from dcs.lua import dumps


def _to_python(value: Any) -> Any:
    if lupa.lua51.lua_type(value) == "table":
        return {k: _to_python(v) for k, v in value.items()}
    return value


def parse_lua_table(text: str, name: str) -> dict[Any, Any]:
    lua = lupa.lua51.LuaRuntime(unpack_returned_tuples=False)
    lua.execute(text)
    table = _to_python(lua.globals()[name])
    if not isinstance(table, dict):
        raise ValueError(f"{name} is not a table")
    return table


class MizArchive:
    def __init__(self, entries: dict[str, bytes]) -> None:
        self.entries = entries
        self.mission = parse_lua_table(self.text("mission"), "mission")
        self.warehouses = parse_lua_table(self.text("warehouses"), "warehouses")

    @classmethod
    def load(cls, path: Path) -> MizArchive:
        with zipfile.ZipFile(path) as miz:
            return cls({info.filename: miz.read(info) for info in miz.infolist()})

    @classmethod
    def from_bytes(cls, data: bytes) -> MizArchive:
        with zipfile.ZipFile(io.BytesIO(data)) as miz:
            return cls({info.filename: miz.read(info) for info in miz.infolist()})

    def text(self, name: str) -> str:
        return self.entries[name].decode("utf-8")

    def set_text(self, name: str, text: str) -> None:
        self.entries[name] = text.encode("utf-8")

    def save(self, path: Path) -> None:
        self.set_text("mission", "mission = " + dumps(self.mission))
        self.set_text("warehouses", "warehouses = " + dumps(self.warehouses))
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as miz:
            for name, data in self.entries.items():
                miz.writestr(name, data)
