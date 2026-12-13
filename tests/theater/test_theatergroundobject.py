from types import SimpleNamespace

import pytest
from dcs.mapping import Point

from game.ato.flighttype import FlightType
from game.sidc import StandardIdentity, Status
from game.theater.controlpoint import OffMapSpawn, Player
from game.theater.presetlocation import PresetLocation
from game.theater.theatergroundobject import (
    BuildingGroundObject,
    CarrierGroundObject,
    LhaGroundObject,
    MissileSiteGroundObject,
    CoastalSiteGroundObject,
    SamGroundObject,
    VehicleGroupGroundObject,
    EwrGroundObject,
    ShipGroundObject,
    IadsBuildingGroundObject,
    TheaterGroundObject,
)
from game.utils import Heading


def test_mission_types_friendly(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Test the mission types that can be planned against friendly Theater Ground Objects
    """
    # Set up dummy inputs
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )

    # Patch is_friendly as it's difficult to set up a proper ControlPoint.
    # mission_types calls self.is_friendly on the TGO, so patch it there.
    monkeypatch.setattr(TheaterGroundObject, "is_friendly", lambda self, player: True)

    # These constructors no longer take a `task` argument (Carrier/LHA/Ship and
    # the missile/coastal/EWR sites hard-code their own GroupTask); SAM and the
    # vehicle group still do. Build each with its real signature.
    ground_objects = [
        CarrierGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        LhaGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        MissileSiteGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        CoastalSiteGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        SamGroundObject(
            name="test",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        ),
        VehicleGroupGroundObject(
            name="test",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        ),
        EwrGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        ShipGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
    ]
    for ground_object in ground_objects:
        mission_types = list(ground_object.mission_types(for_player=Player.BLUE))
        assert mission_types == [FlightType.BARCAP]

    for ground_object_type in [BuildingGroundObject, IadsBuildingGroundObject]:
        ground_object = ground_object_type(
            name="test",
            category="ammo",
            location=dummy_location,
            control_point=dummy_control_point,
            task=None,
        )
        mission_types = list(ground_object.mission_types(for_player=Player.BLUE))
        assert mission_types == [FlightType.BARCAP]


def test_mission_types_enemy(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Test the mission types that can be planned against enemy Theater Ground Objects
    """
    # Set up dummy inputs
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )

    # Patch is_friendly as it's difficult to set up a proper ControlPoint.
    # mission_types calls self.is_friendly on the TGO, so patch it there.
    monkeypatch.setattr(TheaterGroundObject, "is_friendly", lambda self, player: False)

    # Strategic-recon gate: air defenses (SAM/EWR/IADS) get a TARPS BDA pass;
    # mundane targets (ammo dumps, armor, ships, missile/coastal sites) do not.
    building = BuildingGroundObject(
        name="test",
        category="ammo",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(building.mission_types(for_player=Player.RED))
    assert len(mission_types) == 9
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SEAD_SWEEP in mission_types
    assert FlightType.ARMED_RECON in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.JAMMING in mission_types
    assert FlightType.TARPS not in mission_types  # ammo does not warrant recon

    iads_building = IadsBuildingGroundObject(
        name="test",
        category="ammo",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(iads_building.mission_types(for_player=Player.RED))
    assert len(mission_types) == 10
    assert FlightType.STRIKE in mission_types
    assert FlightType.DEAD in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SEAD_SWEEP in mission_types
    assert FlightType.ARMED_RECON in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.JAMMING in mission_types
    assert FlightType.TARPS not in mission_types  # ammo does not warrant recon

    ground_object: TheaterGroundObject
    naval_objects = [
        CarrierGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        LhaGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        ShipGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
    ]
    for ground_object in naval_objects:
        mission_types = list(ground_object.mission_types(for_player=Player.RED))
        assert len(mission_types) == 11
        assert FlightType.ANTISHIP in mission_types
        assert FlightType.SEAD in mission_types
        assert FlightType.STRIKE in mission_types
        assert FlightType.REFUELING in mission_types
        assert FlightType.ESCORT in mission_types
        assert FlightType.TARCAP in mission_types
        assert FlightType.SEAD_ESCORT in mission_types
        assert FlightType.SEAD_SWEEP in mission_types
        assert FlightType.ARMED_RECON in mission_types
        assert FlightType.SWEEP in mission_types
        assert FlightType.JAMMING in mission_types
        assert FlightType.TARPS not in mission_types

    sam = SamGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(sam.mission_types(for_player=Player.RED))
    assert len(mission_types) == 12
    assert FlightType.DEAD in mission_types
    assert FlightType.SEAD in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.TARPS in mission_types  # +TARPS: air defenses warrant recon
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SEAD_SWEEP in mission_types
    assert FlightType.ARMED_RECON in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.JAMMING in mission_types

    ewr = EwrGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
    )
    mission_types = list(ewr.mission_types(for_player=Player.RED))
    assert len(mission_types) == 11
    assert FlightType.DEAD in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.TARPS in mission_types  # +TARPS: air defenses warrant recon
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SEAD_SWEEP in mission_types
    assert FlightType.ARMED_RECON in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.JAMMING in mission_types

    site_objects = [
        CoastalSiteGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
        MissileSiteGroundObject(
            name="test", location=dummy_location, control_point=dummy_control_point
        ),
    ]
    for ground_object in site_objects:
        mission_types = list(ground_object.mission_types(for_player=Player.RED))
        assert len(mission_types) == 10
        assert FlightType.BAI in mission_types
        assert FlightType.STRIKE in mission_types
        assert FlightType.REFUELING in mission_types
        assert FlightType.ESCORT in mission_types
        assert FlightType.TARCAP in mission_types
        assert FlightType.SEAD_ESCORT in mission_types
        assert FlightType.SEAD_SWEEP in mission_types
        assert FlightType.ARMED_RECON in mission_types
        assert FlightType.SWEEP in mission_types
        assert FlightType.JAMMING in mission_types
        assert FlightType.TARPS not in mission_types

    vehicles = VehicleGroupGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(vehicles.mission_types(for_player=Player.RED))
    assert len(mission_types) == 10
    assert FlightType.BAI in mission_types
    assert FlightType.STRIKE in mission_types
    assert FlightType.REFUELING in mission_types
    assert FlightType.ESCORT in mission_types
    assert FlightType.TARCAP in mission_types
    assert FlightType.SEAD_ESCORT in mission_types
    assert FlightType.SEAD_SWEEP in mission_types
    assert FlightType.ARMED_RECON in mission_types
    assert FlightType.SWEEP in mission_types
    assert FlightType.JAMMING in mission_types
    assert FlightType.TARPS not in mission_types


def _vehicle_group_tgo(monkeypatch: pytest.MonkeyPatch) -> VehicleGroupGroundObject:
    # standard_identity + sidc_status read control_point.captured (needs a live
    # coalition, awkward to build here). Patch both — neither the identity digit nor
    # the status digit is what these SIDC tests assert on (symbol set / entity only).
    monkeypatch.setattr(
        TheaterGroundObject,
        "standard_identity",
        property(lambda self: StandardIdentity.HOSTILE_FAKER),
    )
    monkeypatch.setattr(
        TheaterGroundObject,
        "sidc_status",
        property(lambda self: Status.PRESENT),
    )
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )
    return VehicleGroupGroundObject(
        name="test",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )


def test_sidc_uses_the_class_default_symbol(monkeypatch: pytest.MonkeyPatch) -> None:
    # The SIDC string is positional: symbol set at [4:6], entity at [10:16].
    tgo = _vehicle_group_tgo(monkeypatch)
    sidc = str(tgo.sidc_for(None))
    assert sidc[4:6] == "10"  # LAND_UNIT
    assert sidc[10:16] == "120500"  # ARMOR, the vehicle-group class default


def test_old_coin_fields_are_dropped_on_load(monkeypatch: pytest.MonkeyPatch) -> None:
    """COIN's symbol override, concealment and spawn marker went 2026-11-28."""
    tgo = _vehicle_group_tgo(monkeypatch)
    state = tgo.__getstate__()
    state.update(
        sidc_entity_override=None,
        concealed=True,
        concealed_route=None,
        coin_spawned=True,
    )
    tgo.__setstate__(state)
    for key in ("sidc_entity_override", "concealed", "concealed_route", "coin_spawned"):
        assert not hasattr(tgo, key)


def test_sof_insert_is_never_offered(monkeypatch: pytest.MonkeyPatch) -> None:
    """The SOF capture economy was removed 2026-07-01: no target offers a SOF
    insert any more ("SOF Insert" isn't even a live FlightType value)."""
    dummy_location = PresetLocation(
        name="dummy_location", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    dummy_control_point = OffMapSpawn(
        name="dummy_control_point",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )
    monkeypatch.setattr(TheaterGroundObject, "is_friendly", lambda self, player: False)

    building = BuildingGroundObject(
        name="test",
        category="ammo",
        location=dummy_location,
        control_point=dummy_control_point,
        task=None,
    )
    mission_types = list(building.mission_types(for_player=Player.RED))
    assert "SOF Insert" not in [task.value for task in mission_types]


def test_faction_color_follows_the_owning_player() -> None:
    """captured is the Player enum -- truthiness made every TGO read BLUE."""
    from game.theater.theatergroundobject import TheaterGroundObject

    fget = TheaterGroundObject.faction_color.fget  # type: ignore[attr-defined]
    assert fget is not None
    red = SimpleNamespace(control_point=SimpleNamespace(captured=Player.RED))
    blue = SimpleNamespace(control_point=SimpleNamespace(captured=Player.BLUE))
    assert fget(red) == "RED"
    assert fget(blue) == "BLUE"


def test_a_missile_site_can_be_rebought_after_turn_zero() -> None:
    """dcs-escalation #600/#624: disband and rebuy a battery mid-campaign."""
    location = PresetLocation(
        name="site", position=Point(0, 0, None), heading=Heading(0)  # type: ignore
    )
    cp = OffMapSpawn(
        name="cp",
        position=Point(0, 0, None),  # type: ignore
        theater=None,  # type: ignore
        starts_blue=Player.BLUE,
    )
    site = MissileSiteGroundObject(name="site", location=location, control_point=cp)
    assert site.purchasable
