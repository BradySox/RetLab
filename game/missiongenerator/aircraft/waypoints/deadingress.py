import logging
import math

from dcs.point import MovingPoint
from dcs.task import AttackGroup, Bombing, Expend, OptECMUsing, WeaponType
from dcs.weapons_data import weapon_ids

from game.data.weapons import Weapon, WeaponType as LoadoutWeaponType
from game.retlab.gps_jamming import GPS_GUIDED_WEAPON_PATTERNS
from game.retlab.range_fuel import is_fuel_tank
from game.theater import TheaterGroundObject
from .pydcswaypointbuilder import PydcsWaypointBuilder

_GPS_STORE_PATTERNS = tuple(
    pattern.upper().replace("-", "_") for pattern in GPS_GUIDED_WEAPON_PATTERNS
)
_SUPPORT_STORE_TYPES = {
    LoadoutWeaponType.TGP,
    LoadoutWeaponType.DECOY,
    LoadoutWeaponType.JAMMER,
    LoadoutWeaponType.OFFENSIVE_JAMMER,
}


class DeadIngressBuilder(PydcsWaypointBuilder):
    def _uses_coordinate_tasks(self) -> bool:
        """True when the flight carries GPS weapons and nothing that needs a group.

        DCS AI with only JDAM or JSOW never released on an AttackGroup task; a
        point task with the same parameters did (dcs-escalation #742, #743).
        """
        clsids = {
            pylon["CLSID"]
            for unit in self.group.units
            for pylon in unit.pylons.values()
        }
        has_gps_store = False
        for clsid in clsids:
            data = weapon_ids.get(clsid)
            name = str(data.get("name", "")) if isinstance(data, dict) else ""
            store = f"{clsid} {name}".upper().replace("-", "_").replace(" ", "_")
            if any(pattern in store for pattern in _GPS_STORE_PATTERNS):
                has_gps_store = True
                continue
            if (
                clsid == "<CLEAN>"
                or name.upper().startswith("AIM-")
                or "AAM" in store.split("_")
                or is_fuel_tank(clsid)
            ):
                continue
            weapon = Weapon.with_clsid(clsid)
            if weapon is not None and weapon.weapon_group.type in _SUPPORT_STORE_TYPES:
                continue
            # An ARM, another strike weapon or an unknown store keeps group tasks.
            return False
        return has_gps_store

    def add_tasks(self, waypoint: MovingPoint) -> None:
        self.register_special_strike_points(self.waypoint.targets)
        self.register_special_ingress_points()

        target = self.package.target
        if not isinstance(target, TheaterGroundObject):
            logging.error(
                "Unexpected target type for DEAD mission: %s",
                target.__class__.__name__,
            )
            return

        # Preemptively use ECM to better avoid getting swatted.
        ecm_option = OptECMUsing(value=OptECMUsing.Values.UseIfDetectedLockByRadar)
        waypoint.tasks.append(ecm_option)

        use_coordinates = self._uses_coordinate_tasks()
        for group in target.groups:
            miz_group = self.mission.find_group(group.group_name)
            if miz_group is None:
                logging.error(
                    f"Could not find group for DEAD mission {group.group_name}"
                )
                continue

            direction = target.position.heading_between_point(waypoint.position)
            tasks = [
                AttackGroup(
                    miz_group.id,
                    weapon_type=WeaponType.ARM,
                    expend=Expend.All,
                    altitude=waypoint.alt,
                    group_attack=True,
                ),
                AttackGroup(
                    miz_group.id,
                    weapon_type=WeaponType.ASM,
                    expend=Expend.All,
                    altitude=waypoint.alt,
                    group_attack=True,
                ),
                AttackGroup(
                    miz_group.id,
                    weapon_type=WeaponType.GuidedBombs,
                    altitude=waypoint.alt,
                ),
                AttackGroup(
                    miz_group.id,
                    weapon_type=WeaponType.Unguided,
                    attack_limit=1,
                    expend=Expend.All,
                    direction=math.radians(direction),
                    altitude=waypoint.alt,
                ),
            ]
            tasks[-1].params["altitudeEnabled"] = False
            if use_coordinates and miz_group.units:
                # The same sequence as point tasks on the group's lead unit.
                for task in tasks:
                    bombing = Bombing(miz_group.units[0].position)
                    bombing.params.update(task.params)
                    del bombing.params["groupId"]
                    waypoint.tasks.append(bombing)
            else:
                waypoint.tasks.extend(tasks)
