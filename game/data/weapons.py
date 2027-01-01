from __future__ import annotations

import datetime
import inspect
import logging
import re
from dataclasses import dataclass, field
from enum import unique, Enum
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Iterator, Optional, Any, ClassVar, Dict

from game.yamlload import safe_load_yaml
from dcs.flyingunit import FlyingUnit
from dcs.weapons_data import weapon_ids
from dcs.weapon_settings import WeaponSettings, has_settings, create_settings

from game.data.cleanpylons import CLEAN_PYLONS
from game.dcs.aircrafttype import AircraftType
from game.utils import Distance, nautical_miles
from game.factions.faction import Faction

PydcsWeapon = Any
PydcsWeaponAssignment = tuple[int, PydcsWeapon]

# The Loadout editor's training filter, ported from juanjux/dcs-escalation
# #504/#505. Short designations catch racks that omit the descriptive suffix.
_TRAINING_OR_NON_COMBAT = re.compile(
    r"\b(training|practice|captive|inert|dummy|smoke|smokewinder|"
    r"illumination|illum|ACMI|TCTS|CATM|TGM|Trg|BDU|LGTR|LUU|SAB|travel\s+pod)\b",
    re.IGNORECASE,
)
# SM, IL and TP mark smoke, illumination and target-practice rockets. Scoped to
# rockets: TP also names the live Mk-84 AIR's chute, and SM is in missile names.
_ROCKET_STORE = re.compile(
    r"\b(rkts?|rockets?|hydra|FFAR|SNEB|LAU[- ](?:3|61|68|131))\b",
    re.IGNORECASE,
)
_NON_COMBAT_ROCKET_ROLE = re.compile(r"\b(SM|IL|TP)\b", re.IGNORECASE)
# The A-10's Mk 1 practice round is labelled "Mk 1 HE" in pydcs.
_HYDRA_MK1_PRACTICE = re.compile(r"\bHydra\s+70\s+Mk\s*1\b", re.IGNORECASE)
# White phosphorus marks targets for the §38 FAC(A), so it is never hidden. pydcs
# names the M156 WP round "M156 SM", which the rocket rule would otherwise catch.
_WHITE_PHOSPHORUS = re.compile(r"\b(WP|M156)\b|\bWht\s+Phos", re.IGNORECASE)


def weapons_migrator(name: str) -> str:
    migration_map = {
        "AGM-88C HARM - High Speed Anti-Radiation Missile": "AGM-88C HARM",
        "Kh-25MPU (Updated AS-12 Kegler) - 320kg, ARM, IN & Pas Rdr": "Kh-25MPU",
        "Kh-31P (AS-17 Krypton) - 600kg, ARM, IN & Pas Rdr": "Kh-31P",
        "Kh-58U (AS-11 Kilter) - 640kg, ARM, IN & Pas Rdr": "Kh-58U",
    }
    while name in migration_map:
        name = migration_map[name]
    return name


def clsid_migrator(clsid: str) -> str:
    migration_map = {
        "{SUPERHORNET_PYLON_03_IB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_03_IB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_04_IB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_04_IB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_08_IB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_08_IB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_09_IB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_09_IB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_03_MB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_03_MB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_09_MB_FT_1X_FPU-8A}": "{SUPERHORNET_PYLON_09_MB_FT_1X_FPU-12A}",
        "{SUPERHORNET_PYLON_03_IB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_03_IB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_04_IB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_04_IB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_08_IB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_08_IB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_09_IB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_09_IB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_03_MB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_03_MB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_09_MB_FT_1X_FPU-8A_HV}": "{SUPERHORNET_PYLON_09_MB_FT_1X_FPU-12A_HV}",
        "{SUPERHORNET_PYLON_02_MB_JS_2X_BRU_AGM-154C}": "{SUPERHORNET_PYLON_02_MB_JS_2X_BRU55_AGM-154A}",
        # F-111C mod v2.261223 dropped its own Harpoon for the stock one.
        "{F111C_AGM_84_ARM}": "{AGM_84D}",
    }
    while clsid in migration_map:
        clsid = migration_map[clsid]
    return clsid


def weapons_migrator_lib(name: str) -> str:
    # Splitting this from our own migrations
    if "KH" in name:
        return "Kh" + name[2:]
    # UNCOMMENT BELOW WHEN IT BECOMES APPLICABLE
    # migration_map = {}
    # while name in migration_map:
    #     name = migration_map[name]
    return name


@dataclass(frozen=True)
class Weapon:
    """Wrapper for DCS weapons."""

    #: The CLSID used by DCS.
    clsid: str

    #: The group this weapon belongs to.
    weapon_group: WeaponGroup = field(compare=False)

    _by_clsid: ClassVar[dict[str, Weapon]] = {}
    _loaded: ClassVar[bool] = False

    def __str__(self) -> str:
        return self.name

    @cached_property
    def pydcs_data(self) -> PydcsWeapon:
        if self.clsid == "<CLEAN>":
            # Special case for a "weapon" that isn't exposed by pydcs.
            return {
                "clsid": self.clsid,
                "name": "Clean (pylon removed)",
                "weight": 0,
            }
        return weapon_ids[self.clsid]

    @property
    def name(self) -> str:
        return self.pydcs_data["name"]

    @property
    def is_training_or_non_combat(self) -> bool:
        """Whether the Loadout editor hides this store until asked to show it.

        Not classified by weapon group: captive and live missiles can share one.
        """
        if _WHITE_PHOSPHORUS.search(self.name) is not None:
            return False
        text = f"{self.name} {self.clsid}".replace("_", " ")
        return (
            _TRAINING_OR_NON_COMBAT.search(text) is not None
            or _HYDRA_MK1_PRACTICE.search(self.name) is not None
            or (
                _ROCKET_STORE.search(self.name) is not None
                and _NON_COMBAT_ROCKET_ROLE.search(self.name) is not None
            )
        )

    @property
    def standoff_range(self) -> Optional[Distance]:
        return self.weapon_group.standoff_range

    def __setstate__(self, state: dict[str, Any]) -> None:
        # Update any existing models with new data on load.
        updated = Weapon.with_clsid(state["clsid"])
        if updated is not None:
            state.update(updated.__dict__)
        else:
            # The clsid is unknown to this build (a mod pack was disabled, or
            # the weapon data was removed without a migrator entry). Keep the
            # pickled state rather than leaving an EMPTY object whose first
            # attribute access blows up far from the cause.
            logging.warning(
                "Unknown weapon clsid %r in save; keeping pickled data",
                state.get("clsid"),
            )
        self.__dict__.update(state)

    @property
    def is_known(self) -> bool:
        return self.clsid == "<CLEAN>" or Weapon.with_clsid(self.clsid) is not None

    @classmethod
    def register(cls, weapon: Weapon) -> None:
        if weapon.clsid in cls._by_clsid:
            duplicate = cls._by_clsid[weapon.clsid]
            raise ValueError(
                "Weapon CLSID used in more than one weapon type: "
                f"{duplicate.name} and {weapon.name}: {weapon.clsid}"
            )
        cls._by_clsid[weapon.clsid] = weapon

    @classmethod
    def with_clsid(cls, clsid: str) -> Optional[Weapon]:
        if not cls._loaded:
            cls._load_all()
        clsid = clsid_migrator(clsid)
        return cls._by_clsid.get(clsid)

    @classmethod
    def _load_all(cls) -> None:
        WeaponGroup.load_all()
        cls._loaded = True

    def available_on(self, date: datetime.date, faction: Faction) -> bool:
        introduction_year = self.weapon_group.introduction_year
        faction_introduction_year_overrides = getattr(
            faction, "weapons_introduction_year_overrides", {}
        )
        if self.weapon_group.name in faction_introduction_year_overrides:
            introduction_year = faction_introduction_year_overrides[
                self.weapon_group.name
            ]
        if introduction_year is None:
            return True
        return date >= datetime.date(introduction_year, 1, 1)

    @property
    def fallbacks(self) -> Iterator[Weapon]:
        yield self
        fallback: Optional[WeaponGroup] = self.weapon_group
        # Two groups that name each other must end the walk, not loop it: a jet
        # that could carry neither hung mission generation (R530F EM/IR, 2026-10).
        seen: set[str] = set()
        while fallback is not None and fallback.name not in seen:
            seen.add(fallback.name)
            yield from fallback.weapons
            fallback = fallback.fallback

    def has_settings(self) -> bool:
        try:
            return has_settings(self.pydcs_data)
        except Exception:
            return False

    def accepts_laser_code(self) -> bool:
        try:
            settings = self.pydcs_data.get("settings")
        except Exception:
            return False
        if not isinstance(settings, list):
            return False
        return any(
            isinstance(s, dict) and s.get("id") == "laser_code" for s in settings
        )

    def create_settings(
        self, initial_values: Optional[Dict[str, Any]] = None
    ) -> Optional[WeaponSettings]:
        """Create settings, optionally loading initial values."""
        ws = create_settings(self.pydcs_data)
        if ws and initial_values:
            ws.from_dict(initial_values)
        return ws

    @lru_cache(maxsize=1)
    def get_target_overrides(self, targets: tuple[Any]) -> Dict[str, Any]:
        """
        Get weapon settings overrides for specific targets.

        Args:
            targets: Tuple of target IDs (strings)

        Returns:
            Dictionary of setting overrides, empty dict if none apply

        The target_overrides in weapon YAML is a list of override rules.
        Each rule has unit_ids (list) and settings (dict).
        First matching rule wins.
        """
        if targets and self.weapon_group.target_overrides:
            target_overrides_list = self.weapon_group.target_overrides
            target_ids = set(targets)

            for override_rule in target_overrides_list:
                rule_unit_ids = set(override_rule.get("unit_ids", []))
                try:
                    if target_ids & rule_unit_ids:
                        return override_rule["settings"].copy()
                except Exception as e:
                    raise ValueError(
                        f"Error processing target overrides for {self.name}, targets: {targets}: {e}"
                    )
            return dict(getattr(self.weapon_group, "target_overrides_fallback", {}))
        return {}

    def settings_for_target(
        self, stored: Optional[Dict[str, Any]], targets: tuple[Any, ...]
    ) -> Optional[Dict[str, Any]]:
        """The pylon settings to fly against these target unit ids.

        A target-matched value replaces only a setting left at its default, so a
        hand-set seeker head survives. The result is the full table, because DCS
        reads an absent key as not fitted.
        """
        matched = self.get_target_overrides(targets)
        settings = self.create_settings(stored)
        if not matched or settings is None:
            return stored
        defaults = self._default_settings()
        for key, value in matched.items():
            current = (stored or {}).get(key, defaults.get(key))
            if current == defaults.get(key):
                settings.set_value(key, value)
        return settings.to_dict()

    def strip_target_settings(
        self, saved: Dict[str, Any], targets: tuple[Any, ...]
    ) -> Dict[str, Any]:
        """Undo `settings_for_target` for a value the player left as matched.

        Stored at its default, it keeps following the target if the target changes.
        """
        matched = self.get_target_overrides(targets)
        defaults = self._default_settings()
        result = dict(saved)
        for key, value in matched.items():
            if key in result and result[key] == value and key in defaults:
                result[key] = defaults[key]
        return result

    def _default_settings(self) -> Dict[str, Any]:
        settings = self.create_settings()
        return settings.to_dict() if settings is not None else {}


@unique
class WeaponType(Enum):
    ARM = "ARM"
    LGB = "LGB"
    TGP = "TGP"
    DECOY = "DECOY"
    JAMMER = "JAMMER"
    OFFENSIVE_JAMMER = "OFFENSIVE_JAMMER"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class WeaponGroup:
    """Group of "identical" weapons loaded from resources/weapons.

    DCS has multiple unique "weapons" for each type of weapon. There are four distinct
    class IDs for the AIM-7M, some unique to certain aircraft. We group them in the
    resources to make year/fallback data easier to track.
    """

    #: The name of the weapon group in the resource file.
    name: str

    #: The type of the weapon group.
    type: WeaponType = field(compare=False)

    #: The year of introduction.
    introduction_year: Optional[int] = field(compare=False)

    #: The name of the fallback weapon group.
    fallback_name: Optional[str] = field(compare=False)

    #: How far from the target this weapon can be released, when that is further
    #: than the doctrine ingress distance. Authored ONLY for air-to-ground
    #: stand-off weapons -- an air-to-air range here would drag an attack
    #: package's ingress out for a missile that has nothing to do with the
    #: target. Consumed by `PackageWaypoints.create`. The Shrike's short reach is
    #: authored too; `Flight.short_arm_reach` reads it.
    standoff_range: Optional[Distance] = field(compare=False, default=None)

    #: The specific weapons that belong to this weapon group.
    weapons: list[Weapon] = field(init=False, default_factory=list)

    #: Target-based overrides for weapon settings
    target_overrides: list[Dict[str, Any]] = field(init=False, default_factory=list)

    #: Settings for a target that no override rule names
    target_overrides_fallback: Dict[str, Any] = field(init=False, default_factory=dict)

    _by_name: ClassVar[dict[str, WeaponGroup]] = {}
    _loaded: ClassVar[bool] = False

    def __str__(self) -> str:
        return self.name

    @property
    def fallback(self) -> Optional[WeaponGroup]:
        if self.fallback_name is None:
            return None
        return WeaponGroup.named(self.fallback_name)

    def __setstate__(self, state: dict[str, Any]) -> None:
        # Update any existing models with new data on load.
        name = weapons_migrator(state["name"])
        name = weapons_migrator_lib(name)
        try:
            updated = WeaponGroup.named(name)
        except KeyError:
            # The group was removed/renamed without a migrator entry. Keep the
            # pickled state instead of aborting the entire load ("Invalid Save
            # game") -- the same unknown-value tolerance FlightType has.
            logging.warning(
                "Unknown weapon group %r in save; keeping pickled data", name
            )
            self.__dict__.update(state)
            return
        state.update(updated.__dict__)
        self.__dict__.update(state)

    @classmethod
    def register(cls, group: WeaponGroup) -> None:
        if group.name in cls._by_name:
            duplicate = cls._by_name[group.name]
            raise ValueError(
                "Weapon group name used in more than one weapon type: "
                f"{duplicate.name} and {group.name}"
            )
        cls._by_name[group.name] = group

    @classmethod
    def named(cls, name: str) -> WeaponGroup:
        if not cls._loaded:
            cls.load_all()
        return cls._by_name[name]

    @classmethod
    def _each_weapon_group(cls) -> Iterator[WeaponGroup]:
        names = []
        links = []
        for group_file_path in Path("resources/weapons").glob("**/*.yaml"):
            with group_file_path.open(encoding="utf8") as group_file:
                data = safe_load_yaml(group_file)
            name = data["name"]
            names.append(name)
            try:
                weapon_type = WeaponType(data["type"])
            except KeyError:
                weapon_type = WeaponType.UNKNOWN
            year = data.get("year")
            fallback_name = data.get("fallback")
            if fallback_name:
                links.append((name, fallback_name))
            authored_range = data.get("range")
            group = WeaponGroup(
                name,
                weapon_type,
                year,
                fallback_name,
                nautical_miles(authored_range) if authored_range is not None else None,
            )

            target_overrides = data.get("target_overrides", {})
            object.__setattr__(group, "target_overrides", target_overrides)
            object.__setattr__(
                group,
                "target_overrides_fallback",
                data.get("target_overrides_fallback", {}),
            )

            for clsid in data["clsids"]:
                weapon = Weapon(clsid, group)
                Weapon.register(weapon)
                group.weapons.append(weapon)
            yield group

        for name, fb in links:
            if fb not in names:
                sn = "Unknown"
                for n in names:
                    if fb in n:
                        sn = n
                        break
                logging.error(
                    f"Weapon '{name}' has invalid fallback '{fb}': suggested = {sn}"
                )

    @classmethod
    def register_clean_pylon(cls) -> None:
        group = WeaponGroup(
            "Clean pylon",
            type=WeaponType.UNKNOWN,
            introduction_year=None,
            fallback_name=None,
        )
        cls.register(group)
        weapon = Weapon("<CLEAN>", group)
        Weapon.register(weapon)
        group.weapons.append(weapon)

    @classmethod
    def register_unknown_weapons(cls, seen_clsids: set[str]) -> None:
        unknown_weapons = set(weapon_ids.keys()) - seen_clsids
        group = WeaponGroup(
            "Unknown",
            type=WeaponType.UNKNOWN,
            introduction_year=None,
            fallback_name=None,
        )
        cls.register(group)
        for clsid in unknown_weapons:
            weapon = Weapon(clsid, group)
            Weapon.register(weapon)
            group.weapons.append(weapon)

    @classmethod
    def load_all(cls) -> None:
        if cls._loaded:
            return
        seen_clsids: set[str] = set()
        for group in cls._each_weapon_group():
            cls.register(group)
            seen_clsids.update(w.clsid for w in group.weapons)
        cls.register_clean_pylon()
        cls.register_unknown_weapons(seen_clsids)
        cls._loaded = True


@dataclass(frozen=True)
class Pylon:
    number: int
    allowed: set[Weapon]
    #: DCS offers <CLEAN> here: the pylon itself comes off. pydcs drops that store
    #: from ``allowed``, so it comes from the generated CLEAN_PYLONS table.
    removable: bool = False

    def can_equip(self, weapon: Weapon) -> bool:
        # <CLEAN> is not in ``allowed`` (see ``removable``); trust a loadout that uses it.
        return weapon in self.allowed or weapon.clsid == "<CLEAN>"

    def equip(
        self,
        unit: FlyingUnit,
        weapon: Weapon,
        settings: Optional[Dict[str, Any]] = None,
    ) -> None:
        if not self.can_equip(weapon):
            logging.error(f"Pylon {self.number} cannot equip {weapon.name}")
        assignment = self.make_pydcs_assignment(weapon, settings)
        unit.load_pylon(assignment, self.number)

    def make_pydcs_assignment(
        self, weapon: Weapon, settings: Optional[Dict[str, Any]] = None
    ) -> PydcsWeaponAssignment:
        weapon_data = dict(weapon.pydcs_data)
        # pydcs keeps the weapon's settings *menu* under this key (a list of option
        # descriptors). Written to the mission it is a settings table holding none of
        # the real keys; with no table DCS applies the weapon's defaults (test 55).
        if isinstance(weapon_data.get("settings"), list):
            del weapon_data["settings"]
        if settings and weapon.has_settings():
            weapon_data["settings"] = settings
        return self.number, weapon_data

    def available_on(self, date: datetime.date, faction: Faction) -> Iterator[Weapon]:
        for weapon in self.allowed:
            if weapon.available_on(date, faction):
                yield weapon

    @classmethod
    def for_aircraft(cls, aircraft: AircraftType, number: int) -> Pylon:
        # In pydcs these are all arbitrary inner classes of the aircraft type.
        # The only way to identify them is by their name.
        pylons = [
            v
            for v in aircraft.dcs_unit_type.__dict__.values()
            if inspect.isclass(v) and v.__name__.startswith("Pylon")
        ]

        # And that Pylon class has members with irrelevant names that have
        # values of (pylon number, allowed weapon).
        allowed = set()
        for pylon in pylons:
            for key, value in pylon.__dict__.items():
                if key.startswith("__"):
                    continue
                pylon_number, weapon = value
                if pylon_number != number:
                    continue
                allowed_weapon = Weapon.with_clsid(weapon["clsid"])
                if allowed_weapon is not None:
                    allowed.add(allowed_weapon)

        removable = number in CLEAN_PYLONS.get(aircraft.dcs_unit_type.id, ())
        return cls(number, allowed, removable)

    @classmethod
    def iter_pylons(cls, aircraft: AircraftType) -> Iterator[Pylon]:
        for pylon in sorted(list(aircraft.dcs_unit_type.pylons)):
            yield cls.for_aircraft(aircraft, pylon)
