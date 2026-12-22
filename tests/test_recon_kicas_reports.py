"""§135: Recon/KICAS F10 reports reveal sites; KICAS collateral forfeits income.

The Lua side is covered under ``tests/lua/reconkicas/``. These pin the Python
half: what the state file's records turn into after the mission.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

from game.collateral import parse_collateral_records
from game.debriefing import Debriefing, parse_recon_reports
from game.missiongenerator.reconkicasmetadata import CollateralMetadataGenerator
from game.sim.gameupdateevents import GameUpdateEvents
from game.sim.missionresultsprocessor import MissionResultsProcessor
from game.theater import Player


class FakeSite:
    def __init__(self, *, friendly: bool = False, discovered: bool = False) -> None:
        self.id = uuid4()
        self.name = "SA-6 site"
        self.discovered_by_player = discovered
        self.control_point = SimpleNamespace(name="Enemy field")
        self._friendly = friendly

    def is_friendly(self, to_player: Player) -> bool:
        return self._friendly


class FakeUnitMap:
    def __init__(self, units: dict[str, FakeSite]) -> None:
        self._units = units

    def theater_units(self, name: str) -> Any:
        site = self._units.get(name)
        if site is None:
            return None
        return SimpleNamespace(theater_unit=SimpleNamespace(ground_object=site))


def _debrief(
    reports: list[Any],
    units: dict[str, FakeSite],
    collateral: list[Any] | None = None,
) -> Debriefing:
    debriefing = Debriefing.__new__(Debriefing)
    debriefing.state_data = SimpleNamespace(  # type: ignore[assignment]
        recon_reports=parse_recon_reports({"reports": reports}),
        collateral=parse_collateral_records(collateral or []),
    )
    debriefing.unit_map = FakeUnitMap(units)  # type: ignore[assignment]
    return debriefing


def _game(*sites: FakeSite) -> Any:
    messages: list[tuple[str, str]] = []
    return SimpleNamespace(
        db=SimpleNamespace(tgos=SimpleNamespace(objects={s.id: s for s in sites})),
        blue=SimpleNamespace(collateral_forfeiture_turn=None),
        turn=4,
        messages=messages,
        message=lambda title, text: messages.append((title, text)),
    )


def _report(site: FakeSite | UUID | str, *names: str) -> dict[str, Any]:
    site_id = site.id if isinstance(site, FakeSite) else site
    return {"site": str(site_id), "units": [{"name": n} for n in names]}


def test_a_report_reveals_the_site_for_good() -> None:
    site = FakeSite()
    game = _game(site)
    debriefing = _debrief([_report(site, "sam-1")], {"sam-1": site})
    MissionResultsProcessor(game).reveal_reported_sites(debriefing, GameUpdateEvents())
    assert site.discovered_by_player
    assert game.messages[0][0] == "Recon report"


def test_a_report_whose_units_belong_elsewhere_reveals_nothing() -> None:
    reported, other = FakeSite(), FakeSite()
    debriefing = _debrief([_report(reported, "sam-1")], {"sam-1": other})
    assert debriefing.recon_reported_sites() == []


def test_odd_payloads_reveal_nothing() -> None:
    site = FakeSite()
    debriefing = _debrief(
        [_report("not-a-uuid", "sam-1"), {"site": str(site.id)}, "junk"],
        {"sam-1": site},
    )
    assert debriefing.recon_reported_sites() == []
    assert parse_recon_reports(None) == ()
    assert parse_recon_reports({"reports": "x"}) == ()


def test_two_reports_on_one_site_count_once() -> None:
    site = FakeSite()
    debriefing = _debrief(
        [_report(site, "sam-1"), _report(site, "sam-2")],
        {"sam-1": site, "sam-2": site},
    )
    assert debriefing.recon_reported_sites() == [site.id]


def test_a_known_or_friendly_site_gets_no_message() -> None:
    known, friendly = FakeSite(discovered=True), FakeSite(friendly=True)
    game = _game(known, friendly)
    debriefing = _debrief(
        [_report(known, "a"), _report(friendly, "b")], {"a": known, "b": friendly}
    )
    MissionResultsProcessor(game).reveal_reported_sites(debriefing, GameUpdateEvents())
    assert not friendly.discovered_by_player
    assert game.messages == []


def _kill(role: str | None, *, conflict: bool = False) -> dict[str, Any]:
    return {
        "victim_id": "scenery-1",
        "victim_kind": "scenery",
        "killed_at": 600.0,
        "direct_killer": "Viper 1-1" if role else None,
        "direct_killer_role": role,
        "direct_killer_conflict": conflict,
    }


def test_a_kicas_kill_on_a_building_marks_the_turn() -> None:
    game = _game()
    MissionResultsProcessor(game).commit_collateral(_debrief([], {}, [_kill("KICAS")]))
    assert game.blue.collateral_forfeiture_turn == 4
    assert game.messages[0][0] == "Collateral damage"


def test_other_kills_cost_nothing() -> None:
    for kill in (_kill("CAS"), _kill(None), _kill("KICAS", conflict=True)):
        game = _game()
        MissionResultsProcessor(game).commit_collateral(_debrief([], {}, [kill]))
        assert game.blue.collateral_forfeiture_turn is None, kill


def test_a_late_hit_is_inferred_but_a_stale_one_is_not() -> None:
    def kill_with_hit(hit_at: float) -> dict[str, Any]:
        record = _kill(None)
        record["hits"] = [
            {"actor": "Viper 1-1", "flight_role": "KICAS", "occurred_at": hit_at}
        ]
        return record

    (recent,) = parse_collateral_records([kill_with_hit(550.0)])
    (stale,) = parse_collateral_records([kill_with_hit(100.0)])
    assert recent.qualifies
    assert not stale.qualifies


def test_only_the_marked_turn_loses_its_income() -> None:
    from game.coalition import Coalition

    coalition = Coalition.__new__(Coalition)
    assert not coalition.income_forfeited(4)  # an old save has no field
    coalition.collateral_forfeiture_turn = 4
    assert coalition.income_forfeited(4)
    assert not coalition.income_forfeited(5)


def test_red_buildings_are_never_collateral() -> None:
    def owned(owner: Player) -> Any:
        return SimpleNamespace(
            ground_object=SimpleNamespace(control_point=SimpleNamespace(captured=owner))
        )

    unit_map: Any = SimpleNamespace(
        aircraft={},
        theater_objects={
            "Red factory": SimpleNamespace(theater_unit=owned(Player.RED)),
            "Blue factory": SimpleNamespace(theater_unit=owned(Player.BLUE)),
            "Neutral depot": SimpleNamespace(theater_unit=owned(Player.NEUTRAL)),
        },
        scenery_objects={"Red bridge": SimpleNamespace(ground_unit=owned(Player.RED))},
    )
    metadata = CollateralMetadataGenerator(unit_map).generate()
    assert metadata.opposing_asset_names == ("Red bridge", "Red factory")
    assert metadata.neutral_asset_names == ("Neutral depot",)
