"""§137 flight prerequisites, from juanjux/dcs-escalation tests/test_mission_prerequisites.py.

Adapted (LGPL-3.0): RetLab names, no off-map exits, no IMAC report switch.
"""

from datetime import datetime, timedelta
from typing import Any
from types import SimpleNamespace
from uuid import uuid4

import pytest

from game.ato.flighttype import FlightType
from game.ato.package import Package
from game.ato.prerequisites import (
    add,
    depends_on_text,
    required_by,
    validate,
)
from game.db import Database


def package(name: str, hour: int) -> Any:
    target: Any = SimpleNamespace(name=name)
    result = Package(target, Database())
    result.time_over_target = datetime(2000, 1, 1, hour)
    return result


def flight(package: Any, role: FlightType = FlightType.SEAD) -> Any:
    result = SimpleNamespace(
        package=package,
        id=uuid4(),
        flight_type=role,
        custom_name="Test",
        arrival=SimpleNamespace(is_offmap=False),
        flight_plan=SimpleNamespace(tot=package.time_over_target),
    )
    package.flights.append(result)
    package._db.add(result.id, result)
    return result


def test_multiple_external_links_and_cycles() -> None:
    a, b, c = packages = [package(n, h) for h, n in enumerate("ABC", 1)]
    external = flight(a)
    sweep, dead = flight(b, FlightType.SWEEP), flight(b, FlightType.DEAD)
    member = flight(b, FlightType.STRIKE)
    dependent = flight(c)
    add(b, external, packages)
    add(c, sweep, packages)
    add(c, dead, packages)
    add(c, external, packages)
    assert (
        required_by(member) == required_by(sweep) == required_by(dead) == [external.id]
    )
    assert required_by(dependent) == [sweep.id, dead.id, external.id]
    with pytest.raises(ValueError, match="wait for each other"):
        add(a, dependent, packages)
    assert not a.prerequisite_flights
    with pytest.raises(ValueError, match="already"):
        add(b, external, packages)


def test_package_cannot_require_its_own_sweep_even_with_an_escort() -> None:
    from game.ato.prerequisites import TimingConflict

    current, other = packages = [package("Boulder City", 20) for _ in range(2)]
    other.target = current.target
    current.time_over_target = other.time_over_target = datetime(2000, 1, 1, 20, 50, 15)
    sweep = flight(current, FlightType.SWEEP)
    escort = flight(current, FlightType.ESCORT)
    with pytest.raises(ValueError, match="its own flights"):
        add(current, sweep, packages)
    assert not current.prerequisite_flights
    # The same target in another package is eligible, but a tied TOT needs repair.
    with pytest.raises(TimingConflict) as error:
        add(other, sweep, packages)
    assert error.value.adjustments == {other: datetime(2000, 1, 1, 20, 56)}
    current.prerequisite_flights.append(sweep.id)
    assert not required_by(sweep) and not required_by(escort)
    with pytest.raises(ValueError, match="its own flights"):
        validate(packages)


def test_checks_later_edits_and_ato_membership() -> None:
    a, b = packages = [package("Source", 1), package("Follow", 2)]
    provider = flight(a)
    member = flight(b, FlightType.STRIKE)
    with pytest.raises(ValueError, match="no longer a SEAD"):
        add(b, member, packages)
    with pytest.raises(ValueError, match="missing"):
        add(b, flight(package("Other coalition", 1)), packages)
    add(b, provider, packages)
    provider.flight_plan.tot += timedelta(hours=1)
    with pytest.raises(ValueError, match="later"):
        validate(packages)
    a.flights.remove(provider)
    with pytest.raises(ValueError, match="missing"):
        validate(packages)
    assert not depends_on_text(member)


def test_delete_flight_then_package_unlinks_only_their_dependents() -> None:
    from game.ato.airtaaskingorder import AirTaskingOrder

    source, other, follow, last = packages = [
        package(name, hour) for hour, name in enumerate("ABCD", 1)
    ]
    ato = AirTaskingOrder(packages)
    db: Database[Any] = Database()
    for item in packages:
        item._db = db
    first, second = flight(source), flight(source, FlightType.SWEEP)
    for provider in (first, second):
        provider.coalition = SimpleNamespace(ato=ato)
        provider.return_pilots_and_aircraft = lambda: None
        provider.label_formation_waypoints = lambda: None
        provider.cargo = None
    keep, member, tail = flight(other), flight(follow), flight(last)
    add(follow, first, packages)
    add(follow, keep, packages)
    add(follow, second, packages)
    add(last, first, packages)
    add(last, member, packages)
    before = follow.time_over_target

    assert source.remove_flight(first) == {follow, last}
    assert required_by(member) == [keep.id, second.id]
    assert required_by(tail) == [member.id]
    assert "Fighter Sweep #1" in depends_on_text(member)
    assert ato.remove_package(source) == {follow}
    assert required_by(member) == [keep.id]
    assert required_by(tail) == [member.id]
    assert follow.time_over_target == before
    validate(ato.packages)


def test_repair_previews_offsets_and_dependents_across_midnight() -> None:
    from game.ato.prerequisites import TimingConflict
    from game.ato.flightplans.flightplan import FlightPlan

    a, b, c, independent = packages = [package(n, 23) for n in "ABCD"]
    a.time_over_target = a.time_over_target.replace(minute=59, second=15)
    c.time_over_target = c.time_over_target.replace(minute=59)

    def make_flight(p: Any, offset: int) -> Any:
        f = flight(p, FlightType.SWEEP)

        class Plan:
            package = p
            tot_offset = timedelta(minutes=offset)
            tot = FlightPlan.tot

        f.flight_plan = Plan()
        f.state = SimpleNamespace(is_waiting_for_start=True)
        return f

    provider = make_flight(a, 0)
    early = make_flight(b, -5)
    later = make_flight(b, 2)
    make_flight(c, -1)
    add(c, later, packages)
    b.auto_asap = True
    originals = [p.time_over_target for p in packages]
    with pytest.raises(TimingConflict) as error:
        add(b, provider, packages)
    plan = error.value.adjustments
    assert plan == {b: datetime(2000, 1, 2, 0, 10), c: datetime(2000, 1, 2, 0, 18)}
    assert [p.time_over_target for p in packages] == originals
    assert b.auto_asap and not b.prerequisite_flights
    early.state.is_waiting_for_start = False
    with pytest.raises(ValueError, match="locked"):
        add(b, provider, packages, approved_times=plan)
    assert [p.time_over_target for p in packages] == originals
    early.state.is_waiting_for_start = True
    add(b, provider, packages, approved_times=plan)
    validate(packages)
    assert (b.auto_asap, b.prerequisite_flights) == (False, [provider.id])
    assert early.flight_plan.tot > provider.flight_plan.tot
    assert (
        a.time_over_target == originals[0]
        and independent.time_over_target == originals[3]
    )


def test_sweep_package_at_2050_keeps_the_following_tarcap_after_2050() -> None:
    from game.ato.prerequisites import TimingConflict
    from game.ato.flightplans.sweep import SweepFlightPlan
    from game.ato.flightplans.tarcap import TarCapFlightPlan

    source, follow = packages = [
        package(name, 20) for name in ("Boulder City", "Follow")
    ]
    source.time_over_target = source.time_over_target.replace(minute=50, second=15)
    sweep = flight(source, FlightType.SWEEP)
    tarcap = flight(follow, FlightType.TARCAP)
    # Use the real plans' TOT properties and default offsets without building routes.
    for member, plan_type in ((sweep, SweepFlightPlan), (tarcap, TarCapFlightPlan)):
        plan = object.__new__(plan_type)
        plan.flight = member
        plan.tot_offset = plan.default_tot_offset()
        member.flight_plan = plan
        member.state = SimpleNamespace(is_waiting_for_start=True)
    assert sweep.flight_plan.tot == source.time_over_target.replace(minute=45)
    with pytest.raises(TimingConflict, match="20:57:15 or later") as error:
        add(follow, sweep, packages)
    add(follow, sweep, packages, approved_times=error.value.adjustments)
    assert follow.time_over_target == datetime(2000, 1, 1, 20, 58)
    assert tarcap.flight_plan.tot > source.time_over_target
    validate(packages)


def test_old_coordinated_save_keeps_its_scheduled_time() -> None:
    original = package("Demo", 10)
    state = vars(original).copy()
    state.pop("prerequisite_flights")
    state["auto_coordinated"] = True
    loaded = Package.__new__(Package)
    loaded.__setstate__(state)
    assert loaded.time_over_target == original.time_over_target
    assert not loaded.auto_asap
    assert loaded.prerequisite_flights == []


def test_save_migration_removes_own_and_missing_flights_and_preserves_tot() -> None:
    import pickle
    from game.migrator import Migrator

    db: Database[Any] = Database()
    target: Any = SimpleNamespace(name="Boulder City")
    source, follow = Package(target, db), Package(target, db)
    source.time_over_target = datetime(2000, 1, 1, 20, 45)
    follow.time_over_target = datetime(2000, 1, 1, 20, 50, 15)
    earlier = flight(source, FlightType.SWEEP)
    own = flight(follow, FlightType.SWEEP)
    flight(follow, FlightType.ESCORT)
    follow.prerequisite_flights = [own.id, uuid4(), earlier.id]
    coalition = SimpleNamespace(ato=SimpleNamespace(packages=[source, follow]))
    migrator = object.__new__(Migrator)
    migrator.game = pickle.loads(pickle.dumps(SimpleNamespace(coalitions=[coalition])))
    migrator._update_package_attributes()
    loaded_source, loaded_follow = next(iter(migrator.game.coalitions)).ato.packages
    assert loaded_follow.prerequisite_flights == [earlier.id]
    assert loaded_follow.time_over_target == follow.time_over_target
    validate([loaded_source, loaded_follow])


def test_duplicate_excludes_legacy_internal_links_and_keeps_external_ones(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from game.ato.flight import Flight

    a, b = packages = [package("First", 1), package("Second", 2)]
    source = flight(a)
    same_package = flight(b)
    flight(b, FlightType.STRIKE)
    add(b, source, packages)
    b.prerequisite_flights.append(same_package.id)
    for original in b.flights:
        original.flight_plan.layout = SimpleNamespace()

    def copy(original: Any) -> Any:
        return SimpleNamespace(
            id=uuid4(),
            flight_type=original.flight_type,
            flight_plan=SimpleNamespace(),
            label_formation_waypoints=lambda: None,
        )

    monkeypatch.setattr(Flight, "clone_flight", staticmethod(copy))
    clone = Package.clone_package(b)
    assert clone.prerequisite_flights == [source.id]
    assert all(required_by(f) == [source.id] for f in clone.flights)
    assert b.prerequisite_flights == [source.id, same_package.id]


@pytest.mark.parametrize("gap, moved", [(4, True), (5, False)])
def test_a_link_keeps_five_minutes_after_the_flight_waited_for(
    gap: int, moved: bool
) -> None:
    from game.ato.prerequisites import TimingConflict, conflicting_links

    a, b = packages = [package("Source", 1), package("Follow", 1)]
    b._db = a._db
    provider = flight(a, FlightType.DEAD)
    b.time_over_target += timedelta(minutes=gap)
    flight(b, FlightType.STRIKE)
    if moved:
        with pytest.raises(TimingConflict) as error:
            add(b, provider, packages)
        assert error.value.adjustments == {b: datetime(2000, 1, 1, 1, 5)}
        return
    add(b, provider, packages)
    validate(packages)
    earlier = b.time_over_target - timedelta(seconds=1)
    assert conflicting_links(packages, b, earlier) == [(b, provider)]


def test_a_linked_flight_flies_its_own_route() -> None:
    """A link moves planned times only: no WAIT point is put in the route."""
    from game.ato.flightplans.custom import CustomFlightPlan, CustomLayout

    a, b = packages = [package("Source", 1), package("Follow", 2)]
    member = flight(b, FlightType.ESCORT)
    route: Any = [SimpleNamespace(name=name) for name in ("TAKEOFF", "HOLD", "JOIN")]
    add(b, flight(a), packages)
    plan = CustomFlightPlan(member, CustomLayout(route[0], route[1:]))
    assert plan.waypoints == route
