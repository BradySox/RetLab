"""Generated mission data flows through both runtimes (upstream #1004's harness).

The metadata is built by the real generator and LuaData serializer, then
loaded ahead of recon_reporting.lua and kicas.lua.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID

from dcs.unit import Unit

from game.ato import FlightType
from game.ato.flight import Flight
from game.data.units import UnitClass
from game.missiongenerator.aircraft.flightdata import FlightData
from game.missiongenerator.luagenerator import LuaData
from game.missiongenerator.missiondata import MissionData
from game.missiongenerator.reconkicasmetadata import ReportingMetadataGenerator
from game.theater import TheaterUnit
from game.theater.player import Player
from game.unitmap import FlyingUnit, TheaterUnitMapping, UnitMap
from tests.lua.reconkicas.runner import PLUGIN_DIR, run_harness


def generated_metadata_lua() -> str:
    """Serialize metadata through the production generator/LuaData path."""
    site_id = UUID("11111111-1111-1111-1111-111111111111")
    unknown_site_id = UUID("22222222-2222-2222-2222-222222222222")

    def ground_object(uuid: UUID, x: float, y: float) -> Any:
        return SimpleNamespace(
            id=uuid,
            position=SimpleNamespace(x=x, y=y),
            control_point=SimpleNamespace(captured=Player.RED),
        )

    site = ground_object(site_id, 1000, 1000)
    unknown_site = ground_object(unknown_site_id, 50000, 50000)
    classes = [
        ("AAA observed", UnitClass.AAA),
        ("SAM observed", UnitClass.SHORAD),
        ("Armor observed", UnitClass.TANK),
        ("Building observed", UnitClass.FORTIFICATION),
        ("AAA sibling unseen", UnitClass.AAA),
        ("Unknown contact", UnitClass.AAA),
    ]
    unit_map = UnitMap()
    for index, (name, unit_class) in enumerate(classes, start=101):
        theater_unit = cast(
            TheaterUnit,
            SimpleNamespace(
                ground_object=site,
                unit_type=SimpleNamespace(unit_class=unit_class),
                id=index + 1000,
                type=SimpleNamespace(id=name.replace(" observed", "-type")),
                is_anti_air=unit_class in {UnitClass.AAA, UnitClass.SHORAD},
            ),
        )
        dcs_unit = cast(Unit, SimpleNamespace(name=name, id=index))
        unit_map.theater_objects[name] = TheaterUnitMapping(theater_unit, dcs_unit)
    unknown_theater_unit = cast(
        TheaterUnit,
        SimpleNamespace(
            ground_object=unknown_site,
            unit_type=SimpleNamespace(unit_class=UnitClass.AAA),
            id=2006,
            type=SimpleNamespace(id="AAA-hidden-type"),
            is_anti_air=True,
        ),
    )
    unit_map.theater_objects["Unknown contact"] = TheaterUnitMapping(
        unknown_theater_unit,
        cast(Unit, SimpleNamespace(name="Unknown contact", id=106)),
    )
    unit_map.aircraft["Recon KICAS-1"] = FlyingUnit(
        flight=cast(Flight, SimpleNamespace(group_id=41)), pilot=None
    )
    flight_unit_player = SimpleNamespace(name="Recon KICAS-1", is_human=lambda: True)
    flight_unit_ai = SimpleNamespace(name="Recon KICAS-2", is_human=lambda: False)
    flight = cast(
        FlightData,
        SimpleNamespace(
            friendly=Player.BLUE,
            units=[flight_unit_player, flight_unit_ai],
            client_units=[flight_unit_player],
            flight_type=FlightType.KICAS,
            callsign="KICAS 1",
            package=SimpleNamespace(target=None),
        ),
    )
    generator = ReportingMetadataGenerator(MissionData(flights=[flight]), unit_map)
    generator.generate()
    lua_data = LuaData("dcsRetribution")
    generator.add_to(lua_data)
    return lua_data.create_operations_lua()


def test_generated_metadata_flows_through_reporting_and_kicas(tmp_path: Path) -> None:
    metadata_path = tmp_path / "generated_metadata.lua"
    metadata_path.write_text(generated_metadata_lua(), encoding="utf-8")
    printed = run_harness(
        "recon_kicas_integrated_harness",
        metadata_path,
        PLUGIN_DIR / "recon_reporting.lua",
        PLUGIN_DIR / "kicas.lua",
    )
    assert "RECON-KICAS-INTEGRATED-OK" in printed
