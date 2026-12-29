"""Which aircraft jam (section 141), with what pods, and when an AI crew may."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Optional
from unittest.mock import MagicMock

import pytest

from game.ato.flightstate import InFlight
from game.ato.flightwaypointtype import FlightWaypointType as Wpt
from game.data.weapons import Weapon
from game.missiongenerator.aeajammingluadata import (
    JAMMER_AIRCRAFT,
    jammers_in_group,
    loadout_key,
    populate_aea_jamming_lua,
    window_action,
)
from game.missiongenerator.luagenerator import LuaData
from pydcs_extensions.ea6b.ea6b import EA_6B
from pydcs_extensions.fa18efg.fa18efg import EA_18G

ALQ99 = "{SUPERHORNET_PYLON_03_MB_ALQ_99_HI_BAND}"
ALQ249 = "{SUPERHORNET_PYLON_09_MB_ALQ_249_MID_BAND}"
PROWLER_POD = "{EA6B_ANALQ992}"
ROUTE = [Wpt.TAKEOFF, Wpt.JOIN, Wpt.INGRESS_SEAD, Wpt.SPLIT, Wpt.LANDING_POINT]


def _unit(name: str, *pods: str, type_: str = "EA-18G", human: bool = False) -> Any:
    return SimpleNamespace(
        name=name,
        type=type_,
        pylons={i: {"CLSID": pod} for i, pod in enumerate(pods, start=1)},
        is_human=lambda: human,
    )


def _flight(
    *,
    blue: bool = True,
    clients: int = 0,
    route: Optional[list[Wpt]] = None,
    airborne_at: Optional[int] = None,
    plugins: Optional[dict[str, Any]] = None,
) -> Any:
    state: Any = None
    if airborne_at is not None:
        state = MagicMock(spec=InFlight)
        state.waypoint_index = airborne_at
    settings = SimpleNamespace(plugins=plugins or {})
    return SimpleNamespace(
        blue=SimpleNamespace(is_blue=blue),
        client_count=clients,
        state=state,
        squadron=SimpleNamespace(
            coalition=SimpleNamespace(game=SimpleNamespace(settings=settings))
        ),
        flight_plan=SimpleNamespace(
            waypoints=[SimpleNamespace(waypoint_type=t) for t in route or ROUTE]
        ),
    )


def _group(*units: Any) -> Any:
    return SimpleNamespace(units=list(units))


def test_the_aircraft_ids_are_the_mods_own() -> None:
    assert JAMMER_AIRCRAFT == {EA_18G.id, EA_6B.id}


@pytest.mark.parametrize("clsid", [ALQ99, ALQ249, PROWLER_POD])
def test_the_pods_are_known_weapons(clsid: str) -> None:
    assert Weapon.with_clsid(clsid) is not None


@pytest.mark.parametrize(
    "alq99, alq249, key",
    [
        (0, 0, None),
        (1, 0, "1xALQ99"),
        (3, 0, "3xALQ99"),
        (5, 0, "3xALQ99"),
        (0, 1, "1xALQ249"),
        (2, 1, "1xALQ249_2xALQ99"),
        (3, 2, "2xALQ249_1xALQ99"),
    ],
)
def test_loadout_key(alq99: int, alq249: int, key: Optional[str]) -> None:
    assert loadout_key(alq99, alq249) == key


def test_only_blue_jamming_aircraft_with_pods() -> None:
    group = _group(
        _unit("growler", ALQ99, ALQ99),
        _unit("prowler", PROWLER_POD, type_="EA_6B"),
        _unit("no pods"),
        _unit("hornet", ALQ99, type_="FA-18C_hornet"),
    )
    found = {j.unit_name: j.loadout for j in jammers_in_group(_flight(), group)}
    assert found == {"growler": "2xALQ99", "prowler": "1xALQ99"}
    assert jammers_in_group(_flight(blue=False), group) == []
    assert jammers_in_group(_flight(plugins={"aeajamming": False}), group) == []


def test_ai_flight_is_gated_from_join_to_split() -> None:
    flight, group = _flight(), _group(_unit('a "1"', ALQ99), _unit("b", ALQ99))
    assert all(
        j.ai and j.gated and not j.armed for j in jammers_in_group(flight, group)
    )
    opening = window_action(flight, group, opening=True)
    assert opening is not None
    script = str(opening.params["action"]["params"]["command"])
    assert 'AEA_SetArmed("a \\"1\\"", true)' in script
    assert 'AEA_SetArmed("b", true)' in script
    closing = window_action(flight, group, opening=False)
    assert closing is not None
    assert "false" in str(closing.params)


def test_a_players_ai_wingman_is_not_gated() -> None:
    """DCS runs no waypoint action for a group with a player in it."""
    flight = _flight(clients=1)
    group = _group(_unit("me", ALQ99, human=True), _unit("wingman", ALQ99))
    me, wingman = jammers_in_group(flight, group)
    assert not me.ai and not me.gated
    assert wingman.ai and not wingman.gated
    assert window_action(flight, group, opening=True) is None


def test_a_flight_without_join_is_not_gated() -> None:
    flight = _flight(route=[Wpt.TAKEOFF, Wpt.PATROL_TRACK, Wpt.LANDING_POINT])
    (jammer,) = jammers_in_group(flight, _group(_unit("a", ALQ99)))
    assert not jammer.gated


@pytest.mark.parametrize("index, armed", [(0, False), (1, True), (2, True), (3, False)])
def test_an_air_spawn_between_join_and_split_starts_armed(
    index: int, armed: bool
) -> None:
    (jammer,) = jammers_in_group(_flight(airborne_at=index), _group(_unit("a", ALQ99)))
    assert jammer.armed is armed


def test_the_lua_table_is_written_only_with_a_jammer() -> None:
    empty = LuaData("dcsRetribution")
    populate_aea_jamming_lua(empty, SimpleNamespace(aea_jammers=[]))  # type: ignore[arg-type]
    assert not empty.objects

    data = LuaData("dcsRetribution")
    jammers = jammers_in_group(_flight(), _group(_unit("a", ALQ99)))
    populate_aea_jamming_lua(data, SimpleNamespace(aea_jammers=jammers))  # type: ignore[arg-type]
    text = data.create_operations_lua()
    assert "aeaJammers" in text and '"1xALQ99"' in text and '"true"' in text
