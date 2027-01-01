from __future__ import annotations

import copy
import datetime
import logging
from collections.abc import Iterable
from typing import Iterator, Optional, TYPE_CHECKING, Type, Dict, Any

from dcs.unittype import FlyingType

from game.ato.flighttype import FlightType
from game.data.weapons import Pylon, Weapon, WeaponType
from game.dcs.aircrafttype import AircraftType
from game.factions.faction import Faction
from game.persistency import prefer_liberation_payloads
from game.utils import Distance

if TYPE_CHECKING:
    from .flight import Flight
    from game.theater import MissionTarget


class Loadout:
    F16_LITENING_INTRODUCTION_YEAR = 2005
    F16_LITENING_CLSIDS = {"{A111396E-D3E8-4b9c-8AC9-2432489304D5}"}
    HORNET_LITENING_INTRODUCTION_YEAR = 2003
    HORNET_LITENING_CLSIDS = {
        "{AAQ-28_LEFT}",
        "{A111396E-D3E8-4b9c-8AC9-2432489304D5}",
    }
    # Payload names ending in this suffix are expanded-weapons-mod fits (e.g. the
    # F-4E's Standard-ARM/HARM SEAD loadouts from the Expanded F-4E Weapons Pack).
    # They are tried first for their task, but only picked while the mod's pylon
    # injection is active -- a store DCS's unmodded pylon tables can't mount is
    # silently stripped at spawn, so an (XW) fit selected without the mod would
    # fly naked.
    EXPANDED_WEAPONS_SUFFIX = " (XW)"

    def __init__(
        self,
        name: str,
        pylons: Dict[int, Optional[Weapon]],
        date: Optional[datetime.date],
        is_custom: bool = False,
        pylon_settings: Optional[Dict[int, Dict[str, Any]]] = None,
        ammo_type: Optional[int] = None,
    ) -> None:
        self.name = name
        # We clear unused pylon entries on initialization, but UI actions can still
        # cause a pylon to be emptied, so make the optional type explicit.
        self.pylons: Dict[int, Optional[Weapon]] = {
            k: v for k, v in pylons.items() if v is not None
        }
        self.date = date
        self.is_custom = is_custom
        # Store weapon settings per pylon (pylon_number -> settings_dict)
        self.pylon_settings: Dict[int, Dict[str, Any]] = pylon_settings or {}
        # The gun's ammunition as DCS's one-based index; None is the aircraft's own
        # default, which is what old saves and payload files have.
        self.ammo_type = ammo_type if type(ammo_type) is int and ammo_type > 0 else None

    def __setstate__(self, state: Dict[str, Any]) -> None:
        """Handle loading from old save files that lack later fields."""
        state.setdefault("ammo_type", None)
        # Ensure pylon_settings exists for backwards compatibility
        if "pylon_settings" not in state:
            state["pylon_settings"] = {}
        # A weapon its mod no longer defines cannot be equipped, so it comes off.
        pylons = state.get("pylons", {})
        for number, weapon in list(pylons.items()):
            if weapon is not None and not weapon.is_known:
                logging.warning(
                    "Removing unknown weapon %s from pylon %s of loadout %s",
                    weapon.clsid,
                    number,
                    state.get("name"),
                )
                del pylons[number]
                state["pylon_settings"].pop(number, None)
        self.__dict__.update(state)

    def derive_custom(self, name: str) -> Loadout:
        return Loadout(
            name,
            self.pylons,
            self.date,
            is_custom=True,
            pylon_settings=self.pylon_settings.copy(),
            ammo_type=self.ammo_type,
        )

    def clone(self) -> Loadout:
        return Loadout(
            self.name,
            dict(self.pylons),
            copy.deepcopy(self.date),
            self.is_custom,
            copy.deepcopy(self.pylon_settings),
            ammo_type=self.ammo_type,
        )

    @property
    def max_standoff_range(self) -> Optional[Distance]:
        """The furthest a weapon on this loadout can be released from the target.

        None when no weapon on it declares a range, which is every loadout until
        one is authored -- see `WeaponGroup.standoff_range`.
        """
        ranges = [
            weapon.standoff_range
            for weapon in self.pylons.values()
            if weapon is not None and weapon.standoff_range is not None
        ]
        return max(ranges) if ranges else None

    def has_weapon_of_type(self, weapon_type: WeaponType) -> bool:
        for weapon in self.pylons.values():
            if weapon is not None and weapon.weapon_group.type is weapon_type:
                return True
        return False

    def uses_laser_code(self) -> bool:
        """True if the loadout has any use for a laser code.

        That's a laser-guided weapon to drop -- a laser-guided bomb (``WeaponType.LGB``)
        or any store carrying a ``laser_code`` setting (LJDAM, laser Maverick, APKWS laser
        rockets) -- or a **targeting pod** (``WeaponType.TGP``) to designate with (own or
        buddy lase). Used to gate the kneeboard Laser Code page: an escort carrying neither
        has no use for a code, while a DEAD/strike flight with LGBs or a TGP does.

        Pods are matched by *type*, not ``accepts_laser_code`` -- a TGP store exposes no
        ``laser_code`` setting -- and LGBs by type too, since a handful of LGB stores
        (e.g. the AUF2 GBU-12 rack) likewise lack the setting while still being laser-guided.
        """
        for weapon in self.pylons.values():
            if weapon is None:
                continue
            if weapon.weapon_group.type in (WeaponType.LGB, WeaponType.TGP):
                return True
            if weapon.accepts_laser_code():
                return True
        return False

    @staticmethod
    def _fallback_for(
        weapon: Weapon,
        pylon: Pylon,
        unit_type: AircraftType,
        date: datetime.date,
        faction: Faction,
        skip_types: Optional[Iterable[WeaponType]] = None,
    ) -> Optional[Weapon]:
        if skip_types is None:
            skip_types = set()
        for fallback in weapon.fallbacks:
            if not pylon.can_equip(fallback):
                continue
            if not fallback.available_on(date, faction):
                continue
            if not Loadout._weapon_available_for_aircraft(fallback, unit_type, date):
                continue
            if fallback.weapon_group.type in skip_types:
                continue
            return fallback
        return None

    @classmethod
    def _weapon_available_for_aircraft(
        cls, weapon: Weapon, unit_type: AircraftType, date: datetime.date
    ) -> bool:
        aircraft_id = unit_type.dcs_unit_type.id
        if (
            weapon.clsid in cls.F16_LITENING_CLSIDS
            and aircraft_id.startswith("F-16")
            and date < datetime.date(cls.F16_LITENING_INTRODUCTION_YEAR, 1, 1)
        ):
            return False
        if (
            weapon.clsid in cls.HORNET_LITENING_CLSIDS
            and aircraft_id == "FA-18C_hornet"
            and date < datetime.date(cls.HORNET_LITENING_INTRODUCTION_YEAR, 1, 1)
        ):
            return False
        return True

    @staticmethod
    def _is_dated_weapon(weapon: Optional[Weapon]) -> bool:
        """A store the date data covers that is not a pod.

        Fuel tanks and uncatalogued stores carry no year, so they never count.
        """
        if weapon is None or weapon.weapon_group.introduction_year is None:
            return False
        return weapon.weapon_group.type not in (
            WeaponType.TGP,
            WeaponType.JAMMER,
            WeaponType.OFFENSIVE_JAMMER,
        )

    @classmethod
    def _has_weapon_in_service(
        cls, unit_type: AircraftType, date: datetime.date, faction: Faction
    ) -> bool:
        """Whether any station of the airframe takes a dated weapon of the day."""
        return any(
            cls._is_dated_weapon(weapon)
            and weapon.available_on(date, faction)
            and cls._weapon_available_for_aircraft(weapon, unit_type, date)
            for pylon in Pylon.iter_pylons(unit_type)
            for weapon in pylon.allowed
        )

    def degrade_for_date(
        self,
        unit_type: AircraftType,
        date: datetime.date,
        faction: Faction,
        target: Optional["MissionTarget"] = None,
    ) -> Loadout:
        if self.date is not None and self.date <= date:
            return Loadout(
                self.name,
                self.pylons,
                self.date,
                self.is_custom,
                pylon_settings=self.pylon_settings.copy(),
                ammo_type=self.ammo_type,
            )

        new_pylons = dict(self.pylons)
        new_settings = self.pylon_settings.copy()
        stripped: dict[int, Weapon] = {}
        for pylon_number, weapon in self.pylons.items():
            if weapon is None:
                del new_pylons[pylon_number]
                new_settings.pop(pylon_number, None)
                continue
            if not weapon.available_on(
                date, faction
            ) or not self._weapon_available_for_aircraft(weapon, unit_type, date):
                pylon = Pylon.for_aircraft(unit_type, pylon_number)
                fallback = self._fallback_for(weapon, pylon, unit_type, date, faction)
                if fallback is None:
                    stripped[pylon_number] = weapon
                    del new_pylons[pylon_number]
                    new_settings.pop(pylon_number, None)
                else:
                    new_pylons[pylon_number] = fallback
                    new_settings.pop(pylon_number, None)
        if (
            stripped
            and not any(self._is_dated_weapon(w) for w in new_pylons.values())
            and not self._has_weapon_in_service(unit_type, date, faction)
        ):
            # Nothing this airframe can carry is in service yet (the Tu-95MS's only
            # missiles are 2004 and 2012). An unarmed sortie is worse: keep the fit.
            for pylon_number, weapon in stripped.items():
                if self._is_dated_weapon(weapon):
                    new_pylons[pylon_number] = weapon
                    if pylon_number in self.pylon_settings:
                        new_settings[pylon_number] = self.pylon_settings[pylon_number]
        loadout = Loadout(
            self.name,
            new_pylons,
            date,
            self.is_custom,
            pylon_settings=new_settings,
            ammo_type=self.ammo_type,
        )
        # If this is not a custom loadout, we should replace any LGBs with iron bombs if
        # the loadout lost its TGP.
        #
        # If the loadout was chosen explicitly by the user, assume they know what
        # they're doing. They may be coordinating buddy-lase.
        if not loadout.is_custom:
            loadout.replace_lgbs_if_no_tgp(unit_type, date, faction)

        # Apply target-based weapon settings to the degraded loadout if a target is provided
        if target is not None:
            loadout.apply_target_overrides(target)

        return loadout

    def replace_lgbs_if_no_tgp(
        self, unit_type: AircraftType, date: datetime.date, faction: Faction
    ) -> None:
        if self.has_weapon_of_type(WeaponType.TGP):
            return

        if unit_type.has_built_in_target_pod:
            return

        new_pylons = dict(self.pylons)
        for pylon_number, weapon in self.pylons.items():
            if weapon is not None and weapon.weapon_group.type is WeaponType.LGB:
                pylon = Pylon.for_aircraft(unit_type, pylon_number)
                fallback = self._fallback_for(
                    weapon,
                    pylon,
                    unit_type,
                    date,
                    faction,
                    skip_types={WeaponType.LGB},
                )
                if fallback is None:
                    del new_pylons[pylon_number]
                    self.pylon_settings.pop(pylon_number, None)
                else:
                    new_pylons[pylon_number] = fallback
                    self.pylon_settings.pop(pylon_number, None)
        self.pylons = new_pylons

    def apply_target_overrides(self, target: "MissionTarget") -> None:
        """Apply target-based weapon setting overrides to this loadout.

        This applies weapon-specific settings defined in the weapon YAML files
        for the given target type to all weapons in this loadout.
        """
        targets = self.target_unit_ids(target)
        if not targets:
            return
        for pylon_number, weapon in self.pylons.items():
            if weapon is None:
                continue
            settings = weapon.settings_for_target(
                self.pylon_settings.get(pylon_number), targets
            )
            if settings:
                self.pylon_settings[pylon_number] = settings

    @classmethod
    def iter_for(cls, flight: Flight) -> Iterator[Loadout]:
        return cls.iter_for_aircraft(flight.unit_type)

    @classmethod
    def iter_for_aircraft(cls, aircraft: AircraftType) -> Iterator[Loadout]:
        # Dict of payload ID (numeric) to:
        #
        # {
        #   "name": The name the user set in the ME
        #   "pylons": List (as a dict) of dicts of:
        #       {"CLSID": class ID, "num": pylon number}
        #   "tasks": List (as a dict) of task IDs the payload is used by.
        # }
        payloads = aircraft.dcs_unit_type.load_payloads()
        for payload in payloads.values():
            if not cls.valid_payload(payload["pylons"]):
                msg = f'Incompatible loadout for {aircraft} skipped: {payload["name"]}'
                logging.warning(msg)
                continue
            if cls.is_expanded_weapons_name(payload["name"]) and not cls.pylons_allow(
                aircraft,
                ((p["num"], p["CLSID"]) for p in payload["pylons"].values()),
            ):
                # Expanded-weapons fit with the mod off: hide it from the editor
                # list so nobody picks a loadout DCS would strip at spawn.
                logging.debug(
                    "Hiding expanded-weapons loadout %s for %s: mod pylons absent",
                    payload["name"],
                    aircraft,
                )
                continue
            name = payload["name"]
            pylons = payload["pylons"]
            try:
                yield Loadout(
                    name,
                    {p["num"]: Weapon.with_clsid(p["CLSID"]) for p in pylons.values()},
                    date=None,
                    pylon_settings={
                        p["num"]: p.get("settings", {}) for p in pylons.values()
                    },
                    ammo_type=payload.get("ammo_type"),
                )
            except KeyError:
                # invalid loadout
                continue

    @classmethod
    def is_expanded_weapons_name(cls, name: str) -> bool:
        return name.endswith(cls.EXPANDED_WEAPONS_SUFFIX)

    @staticmethod
    def pylons_allow(
        aircraft: Optional[AircraftType], stations: Iterable[tuple[int, str]]
    ) -> bool:
        """Whether every store fits the aircraft's *current* pydcs pylon tables.

        The tables are live state: a weapons mod's ``inject_*``/``eject_*`` (run by
        ``Faction.apply_mod_settings``) adds or removes pylon options, so this is
        the mod-awareness check for expanded-weapons fits. An unknown aircraft is
        not gated.
        """
        if aircraft is None:
            return True
        for pylon_number, clsid in stations:
            if clsid in ("", "<CLEAN>"):
                continue
            weapon = Weapon.with_clsid(clsid)
            if weapon is None:
                return False
            if not Pylon.for_aircraft(aircraft, pylon_number).can_equip(weapon):
                return False
        return True

    @staticmethod
    def valid_payload(pylons: Dict[int, Dict[str, str]]) -> bool:
        for p in pylons.values():
            clsid = p["CLSID"]
            # An empty/cleared station ("" or the DCS "<CLEAN>" sentinel) is a valid
            # empty pylon, not an invalid loadout. Without this, a single stray empty
            # slot makes the whole preset fail validation and get silently skipped --
            # the planner then flies a fallback (often a clean A2A loadout) or nothing.
            # Empty pylons drop out harmlessly when the Loadout is built (None pylons
            # are filtered in __init__), so just skip them here.
            if clsid in ("", "<CLEAN>"):
                continue
            if Weapon.with_clsid(clsid) is None:
                return False
        return True

    @classmethod
    def default_loadout_names_for(cls, task: FlightType) -> Iterator[str]:
        # This is a list of mappings from the FlightType of a Flight to the type of
        # payload defined in the resources/payloads/UNIT_TYPE.lua file. A Flight has no
        # concept of a PyDCS task, so COMMON_OVERRIDE cannot be used here. This is used
        # in the payload editor, for setting the default loadout of an object. The left
        # element is the FlightType name, and the right element is a tuple containing
        # what is used in the lua file. Some aircraft differ from the standard loadout
        # names, so those have been included here too. The priority goes from first to
        # last - the first element in the tuple will be tried first, then the second,
        # etc.
        # The expanded-weapons fit is always the first candidate; selection skips
        # it whenever the backing mod's pylons aren't injected, so with the mod
        # off the chain resolves exactly as it did before the (XW) name existed.
        loadout_names = {
            t: [
                f"Retribution {t.value}{cls.EXPANDED_WEAPONS_SUFFIX}",
                *(
                    [f"Liberation {t.value}", f"Retribution {t.value}"]
                    if prefer_liberation_payloads()
                    else [f"Retribution {t.value}", f"Liberation {t.value}"]
                ),
            ]
            for t in FlightType
        }
        legacy_names = {
            FlightType.TARCAP: (
                "CAP HEAVY",
                "CAP",
                "Retribution BARCAP",
                "Liberation BARCAP",
            ),
            FlightType.BARCAP: (
                "CAP HEAVY",
                "CAP",
                "Retribution TARCAP",
                "Liberation TARCAP",
            ),
            FlightType.CAS: ("CAS MAVERICK F", "CAS"),
            FlightType.STRIKE: ("STRIKE",),
            FlightType.ANTISHIP: ("ANTISHIP",),
            FlightType.DEAD: ("DEAD",),
            FlightType.SEAD: ("SEAD",),
            FlightType.BAI: ("BAI",),
            FlightType.OCA_RUNWAY: ("RUNWAY_ATTACK", "RUNWAY_STRIKE"),
            FlightType.OCA_AIRCRAFT: ("OCA",),
        }
        for flight_type, names in legacy_names.items():
            loadout_names[flight_type].extend(names)
        # A SEAD escort typically does not need a different loadout than a regular
        # SEAD flight, so fall back to SEAD if needed.
        loadout_names[FlightType.SEAD_ESCORT].extend(loadout_names[FlightType.SEAD])
        loadout_names[FlightType.SEAD_SWEEP].extend(
            loadout_names[FlightType.SEAD_ESCORT]
        )
        # Sweep and escort can fall back to TARCAP.
        loadout_names[FlightType.ESCORT].extend(loadout_names[FlightType.TARCAP])
        loadout_names[FlightType.SWEEP].extend(loadout_names[FlightType.TARCAP])
        # Legacy Intercept can fall back to BARCAP for save compatibility.
        loadout_names[FlightType.INTERCEPTION].extend(loadout_names[FlightType.BARCAP])
        # Jamming EW aircraft carry no weapons; fall back to Transport loadout.
        loadout_names[FlightType.JAMMING].extend(loadout_names[FlightType.TRANSPORT])
        # TARPS recon Tomcat: prefer the dedicated recon-pod payload, but fall back to a
        # clean CAP loadout if a variant-specific TARPS payload is missing/invalid so
        # the flight still spawns with sane self-defense stores.
        loadout_names[FlightType.TARPS].extend(loadout_names[FlightType.BARCAP])
        # OCA/Aircraft falls back to BAI, which falls back to CAS.
        loadout_names[FlightType.BAI].extend(loadout_names[FlightType.CAS])
        loadout_names[FlightType.ARMED_RECON].extend(loadout_names[FlightType.CAS])
        # KICAS carries an armed-recon fit; Recon a light CAS fit for self-defense.
        loadout_names[FlightType.KICAS].extend(loadout_names[FlightType.ARMED_RECON])
        loadout_names[FlightType.KICAS].extend(loadout_names[FlightType.BAI])
        loadout_names[FlightType.RECON].extend(loadout_names[FlightType.CAS])
        # The Sandy carries what it would carry on a CAS tasking.
        loadout_names[FlightType.SANDY].extend(loadout_names[FlightType.CAS])
        loadout_names[FlightType.OCA_AIRCRAFT].extend(loadout_names[FlightType.BAI])
        # DEAD also falls back to BAI.
        loadout_names[FlightType.DEAD].extend(loadout_names[FlightType.BAI])
        # OCA/Runway falls back to Strike
        loadout_names[FlightType.OCA_RUNWAY].extend(loadout_names[FlightType.STRIKE])
        # Anti-ship falls back to Strike. Anti-ship is the only A2G task with no
        # fallback, so a jet tasked Anti-ship without a dedicated anti-ship preset
        # (no AShM in its kit) otherwise resolves to an EMPTY loadout and flies clean.
        # Iron bombs on shipping beat no ordnance at all; its own anti-ship preset is
        # still preferred first.
        loadout_names[FlightType.ANTISHIP].extend(loadout_names[FlightType.STRIKE])
        yield from loadout_names[task]

    @classmethod
    def default_for(cls, flight: Flight) -> Loadout:
        from game.retlab.saved_loadouts import squadron_default

        if (saved := squadron_default(flight)) is not None:
            return saved
        return cls.default_for_task_and_aircraft(
            flight.flight_type, flight.unit_type.dcs_unit_type, flight.package.target
        )

    @classmethod
    def default_for_task_and_aircraft(
        cls,
        task: FlightType,
        dcs_unit_type: Type[FlyingType],
        target: Optional[MissionTarget] = None,
    ) -> Loadout:
        # Iterate through each possible payload type for a given aircraft.
        # Some aircraft have custom loadouts that in aren't the standard set.
        for name in cls.default_loadout_names_for(task):
            # This operation is cached, but must be called before load_by_name will
            # work.
            raw_payloads = dcs_unit_type.load_payloads()
            payload = dcs_unit_type.loadout_by_name(name)
            if payload is not None:
                if cls.is_expanded_weapons_name(name) and not cls.pylons_allow(
                    next(AircraftType.for_dcs_type(dcs_unit_type), None),
                    ((i, d["clsid"]) for i, d in payload),
                ):
                    # The mod backing this fit isn't enabled; fall through to the
                    # regular loadout name for the task.
                    continue
                if target:
                    payload = cls.adjust_payload_for_target(payload, target)
                pylons = {i: {"CLSID": d["clsid"]} for i, d in payload}
                if not cls.valid_payload(pylons):
                    aircraft = dcs_unit_type.id
                    msg = f"Incompatible loadout for {aircraft} skipped: {name}"
                    logging.warning(msg)
                    continue
                return Loadout(
                    name,
                    {i: Weapon.with_clsid(d["clsid"]) for i, d in payload},
                    date=None,
                    pylon_settings={i: d.get("settings", {}) for i, d in payload},
                    ammo_type=raw_payloads.get(name, {}).get("ammo_type"),
                )

        # TODO: Try group.load_task_default_loadout(loadout_for_task)
        return cls.empty_loadout()

    @classmethod
    def empty_loadout(cls) -> Loadout:
        return Loadout("Empty", {}, date=None)

    @staticmethod
    def target_unit_ids(target: Optional[MissionTarget]) -> tuple[str, ...]:
        """The DCS unit type ids at a target, for weapon target overrides."""
        from game.theater import TheaterGroundObject
        from game.transfers import Convoy

        targets: tuple[str, ...] = ()
        unit: Any
        if isinstance(target, Convoy):
            for unit in target.units:
                if unit.dcs_unit_type and unit.dcs_unit_type.id:
                    targets += (unit.dcs_unit_type.id,)
        elif isinstance(target, TheaterGroundObject):
            for unit in target.units:
                if unit.type and unit.type.id:
                    targets += (unit.type.id,)
        return targets

    @classmethod
    def adjust_payload_for_target(cls, payload: Any, target: MissionTarget) -> Any:
        """
        Apply target-based weapon settings overrides to a raw pydcs payload.

        This checks each weapon in the payload for target-specific settings overrides
        defined in the weapon YAML files and applies them.

        Args:
            payload: Raw pydcs payload (dict-like with pylon data containing clsid and settings)
            target: The mission target containing type information

        Returns:
            The payload with adjusted weapon settings, or the original if no adjustments apply
        """
        targets = cls.target_unit_ids(target)
        if not targets:
            return payload

        adjusted_payload = copy.deepcopy(payload)

        # payload is a list of (pylon_number, pylon_data) tuples
        for pylon_number, pylon_data in adjusted_payload:
            clsid = pylon_data.get("clsid")
            if not clsid:
                continue

            weapon = Weapon.with_clsid(clsid)
            if weapon is None:
                continue

            settings = weapon.settings_for_target(pylon_data.get("settings"), targets)
            if settings:
                pylon_data["settings"] = settings

        return adjusted_payload
