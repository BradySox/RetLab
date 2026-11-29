"""Writes a campaign's laydown as a .miz for a persistent server (§133).

The war's fixed parts go in: bases with their owners, every ground object as
RetLab places it, a capture zone per land base, and the MOOSE forces (forces.py).
No fragged flights, no turn scripts and no debrief state: on the server, the war
script runs the war.
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from dcs.action import DoScript, DoScriptFile
from dcs.lua import dumps
from dcs.terrain import Airport
from dcs.translation import String
from dcs.triggers import TriggerStart
from dcs.unit import Static

from game.naming import namegen
from game.missiongenerator.environmentgenerator import EnvironmentGenerator
from game.missiongenerator.missiongenerator import MissionGenerator
from game.missiongenerator.motorpoolpopulator import MotorpoolPopulator
from game.missiongenerator.tgogenerator import TgoGenerator
from game.missiongenerator.triggergenerator import TriggerGenerator
from game.servercampaign.forces import ForcesBuilder
from game.servercampaign.laydown import (
    build_laydown,
    exported_bases,
    is_capturable,
    side_of,
    zone_name,
)
from game.theater.controlpoint import TRIGGER_RADIUS_CAPTURE
from game.theater.fogofwar import fog_intact
from game.unitmap import UnitMap

if TYPE_CHECKING:
    from game.game import Game

LAYDOWN_GLOBAL = "RETLAB_SERVER_LAYDOWN"
SCRIPTS = (
    Path("resources/plugins/base/Moose.lua"),
    Path("resources/plugins/base/servercampaign_war.lua"),
)


def _plain(value: Any) -> Any:
    # pydcs dumps a tuple as "(a, b)", which is not Lua (the first flown test).
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def laydown_script(laydown: dict[str, Any]) -> str:
    return f"{LAYDOWN_GLOBAL} = " + dumps(_plain(laydown))


class ServerCampaignGenerator(MissionGenerator):
    def __init__(self, game: Game, time: datetime | None = None) -> None:
        super().__init__(game, time or game.conditions.start_time)
        self.laydown: dict[str, Any] = {}

    def generate_miz(self, output: Path) -> UnitMap:
        with fog_intact():
            return self._generate_server_miz(output)

    def _generate_server_miz(self, output: Path) -> UnitMap:
        if self.generation_started:
            raise RuntimeError("Server campaign has already been generated.")
        self.generation_started = True

        self.setup_mission_coalitions()
        self.add_airfields_to_unit_map()
        self.initialize_registries()
        EnvironmentGenerator(
            self.mission, self.game.conditions, self.time, False
        ).generate()

        MotorpoolPopulator(self.game).populate()
        TgoGenerator(
            self.mission,
            self.game,
            self.radio_registry,
            self.tacan_registry,
            self.unit_map,
            self.mission_data,
        ).generate()
        forces = ForcesBuilder(self).build()

        # Owners and skill only: Retribution's own capture triggers report to
        # its turn scripts, which a server campaign does not load.
        triggers = TriggerGenerator(self.mission, self.game)
        triggers._set_skill("blue", "red")
        triggers._set_allegiances("blue", "red")

        self._add_capture_zones()
        self._configure_airfields()
        self.setup_combined_arms()

        self.laydown = build_laydown(self.game, self.mission, self.unit_map)
        self.laydown.update(forces.to_lua())
        trigger = TriggerStart(comment="RetLab server campaign")
        trigger.add_action(DoScript(String(laydown_script(self.laydown))))
        for script in SCRIPTS:
            trigger.add_action(
                DoScriptFile(
                    self.mission.map_resource.add_resource_file(script.resolve())
                )
            )
        self.mission.triggerrules.triggers.append(trigger)

        namegen.reset_numbers()
        output.parent.mkdir(parents=True, exist_ok=True)
        logging.info("Server campaign: saving mission to %s", output)
        self.mission.save(output)
        return self.unit_map

    def _add_capture_zones(self) -> None:
        for cp in exported_bases(self.game):
            if is_capturable(cp):
                self.mission.triggers.add_triggerzone(
                    cp.position,
                    radius=TRIGGER_RADIUS_CAPTURE,
                    hidden=False,
                    name=zone_name(cp),
                )

    def _configure_airfields(self) -> None:
        # Dynamic slots are the only way onto a server campaign (it has no fragged
        # flights), so they are on whatever the campaign's setting says (first test).
        settings = self.game.settings
        for airport in self.mission.terrain.airports.values():
            airport.dynamic_spawn = True
            airport.allow_hot_start = settings.dynamic_slots_hot
            airport.dynamic_cargo = settings.dynamic_cargo
        for tmu in self.unit_map.theater_objects.values():
            unit = tmu.theater_unit
            is_pad = (
                isinstance(tmu.dcs_unit, Static)
                and tmu.dcs_unit.category == "Heliports"
            )
            if not (unit.is_ship or is_pad):
                continue
            warehouse = Airport(unit.position, self.mission.terrain).dict()
            warehouse["coalition"] = side_of(unit.ground_object.control_point)
            warehouse["dynamicSpawn"] = True
            warehouse["allowHotStart"] = settings.dynamic_slots_hot
            warehouse["dynamicCargo"] = settings.dynamic_cargo
            self.mission.warehouses.warehouses[tmu.dcs_unit.id] = warehouse
