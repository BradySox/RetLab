"""The F-4E is boom; a stock Kurnass "(Refuel Probe)" livery makes it probe-only
(DCS swaps the refuel type by livery, draw arg 4010). Brady's call, 2026-12-17."""

from pathlib import Path
from types import SimpleNamespace

import yaml

from game import persistency
from game.ato.flight import Flight
from game.dcs.aircrafttype import AircraftType, AirRefuelType

BOOM = SimpleNamespace(
    tanker_refuel_types=frozenset({AirRefuelType.BOOM}),
    tanker_refuels_helicopters=False,
)
DROGUE = SimpleNamespace(
    tanker_refuel_types=frozenset({AirRefuelType.PROBE}),
    tanker_refuels_helicopters=False,
)
PROBE_LIVERIES = frozenset({"iaf-kurnass-114-119sqn_mod", "iaf-kurnass-175-69sqn_mod"})


def _f4e() -> SimpleNamespace:
    return SimpleNamespace(
        air_refuel_type=AirRefuelType.BOOM,
        helicopter=False,
        cannot_air_refuel=False,
        probe_liveries=PROBE_LIVERIES,
    )


def _can(receiver: object, tanker: object, probe: bool) -> bool:
    return AircraftType.can_refuel_from(receiver, tanker, probe)  # type: ignore[arg-type]


def test_boom_without_a_probe_livery() -> None:
    assert _can(_f4e(), BOOM, False)
    assert not _can(_f4e(), DROGUE, False)


def test_probe_livery_is_drogue_only() -> None:
    assert _can(_f4e(), DROGUE, True)
    assert not _can(_f4e(), BOOM, True)


def _flight(
    member_livery: str | None,
    squadron_livery: str | None,
    livery_set: list[str],
) -> SimpleNamespace:
    member = SimpleNamespace(properties={}, livery=member_livery, use_livery_set=True)
    flight = SimpleNamespace(
        iter_members=lambda: iter([member]),
        unit_type=SimpleNamespace(probe_liveries=PROBE_LIVERIES),
        squadron=SimpleNamespace(
            livery=squadron_livery, livery_set=livery_set, use_livery_set=False
        ),
    )
    flight._planned_livery = lambda m: Flight._planned_livery(flight, m)  # type: ignore[arg-type]
    return flight


def _probe(flight: SimpleNamespace) -> bool:
    return Flight.probe_adapter.fget(flight)  # type: ignore[attr-defined]


def test_a_member_pick_or_the_squadron_livery_sets_the_probe() -> None:
    assert _probe(_flight("IAF-Kurnass-175-69SQN_mod", None, []))
    assert _probe(_flight(None, "IAF-Kurnass-114-119SQN_mod", []))
    assert not _probe(_flight(None, "IAF-Kurnass-114-119SQN", []))


def test_a_livery_set_draw_is_not_known_before_generation() -> None:
    flight = _flight(None, "IAF-Kurnass-175-69SQN_mod", ["IAF-Kurnass-175-69SQN"])
    assert not _probe(flight)


def test_the_f4e_yaml(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=16884)
    f4e = next(a for a in AircraftType.iter_all() if a.dcs_id == "F-4E-45MC")
    assert f4e.air_refuel_type is AirRefuelType.BOOM
    assert f4e.probe_liveries == PROBE_LIVERIES


def test_no_shipped_squadron_draws_a_probe_livery_at_random() -> None:
    root = Path("resources/squadrons")
    for path in root.rglob("*.yaml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        drawn = {str(x).lower() for x in data.get("livery_set") or []}
        assert not drawn & PROBE_LIVERIES, path
