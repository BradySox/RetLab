"""F-4E waypoints carry Jester's IP/TGT/HB/ALT tags (Heatblur manual)."""

from pathlib import Path

from game import persistency
from game.dcs.aircrafttype import AircraftType

from game.ato.flightwaypointtype import FlightWaypointType as T
from game.missiongenerator.aircraft.waypoints.pydcswaypointbuilder import (
    with_jester_tag,
)


def test_the_four_tags() -> None:
    assert with_jester_tag("INGRESS", T.INGRESS_STRIKE) == "INGRESS IP"
    assert with_jester_tag("INGRESS", T.INGRESS_SEAD) == "INGRESS IP"
    assert with_jester_tag("TARGET", T.TARGET_POINT) == "TARGET TGT"
    assert with_jester_tag("TARGET", T.TARGET_GROUP_LOC) == "TARGET TGT"
    assert with_jester_tag("LANDING", T.LANDING_POINT) == "LANDING HB"
    assert with_jester_tag("DIVERT", T.DIVERT) == "DIVERT ALT"


def test_other_waypoints_and_a_present_tag_are_left_alone() -> None:
    assert with_jester_tag("JOIN", T.JOIN) == "JOIN"
    assert with_jester_tag("HOLD", T.LOITER) == "HOLD"
    assert with_jester_tag("RUN IP", T.INGRESS_BAI) == "RUN IP"


def test_only_the_f4e_opts_in(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=16884)

    opted = {a.dcs_id for a in AircraftType.iter_all() if a.jester_waypoint_tags}
    assert opted == {"F-4E-45MC"}
