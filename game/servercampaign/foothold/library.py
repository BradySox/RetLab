"""RetLab's own copy of Leka's Foothold missions, one per map (Brady, 2026-11-30).

The export reads only this copy. It is filled from the host's Downloads and DCS
Missions folders when the host asks (Update Foothold Missions), never on its own. It
lives in the user's Saved Games, not in this tree: his code is GPL-3.0.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from game import persistency
from game.servercampaign.foothold.export import FootholdSource, find_leka_missions

INDEX = "missions.json"


def library_dir() -> Path:
    path = persistency.base_path() / "Retribution" / "Foothold"
    path.mkdir(parents=True, exist_ok=True)
    return path


def search_folders() -> list[tuple[Path, bool]]:
    return [
        (persistency.mission_path_for(""), True),
        (Path.home() / "Downloads", False),
    ]


@dataclass(frozen=True)
class Imported:
    theatre: str
    file: str
    source: str


def _index(folder: Path) -> dict[str, dict[str, str]]:
    try:
        data = json.loads((folder / INDEX).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def import_missions(
    folders: list[tuple[Path, bool]], folder: Path | None = None
) -> list[Imported]:
    """Copies the newest of his missions for each map into the library."""
    folder = folder or library_dir()
    index = _index(folder)
    done: list[Imported] = []
    # His "extended" mission wins over a smaller one for the same map (Sinai: Brady).
    found = sorted(
        find_leka_missions(folders),
        key=lambda t: "extended" not in t[1].label.lower(),
    )
    for theatre, source in found:
        if any(i.theatre == theatre for i in done):
            continue
        name = source.label
        old = index.get(theatre, {}).get("file")
        if old and old != name:
            (folder / old).unlink(missing_ok=True)
        (folder / name).write_bytes(source.read())
        label = (
            f"{source.path.name} > {source.member}"
            if source.member
            else str(source.path)
        )
        index[theatre] = {"file": name, "source": label}
        done.append(Imported(theatre, name, label))
    (folder / INDEX).write_text(json.dumps(index, indent=2), encoding="utf-8")
    return done


def stored_mission(theatre: str, folder: Path | None = None) -> FootholdSource | None:
    folder = folder or library_dir()
    entry = _index(folder).get(theatre)
    if not entry:
        return None
    path = folder / entry["file"]
    return FootholdSource(path) if path.is_file() else None
