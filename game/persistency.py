from __future__ import annotations

import logging
import os
import pickle
from datetime import date
from pathlib import Path
from typing import Optional, TYPE_CHECKING, Any

import dcs.terrain.falklands.airports

import pydcs_extensions
from game.profiling import logged_duration
from pydcs_extensions import (
    ELM2084_MMR_AD_RT,
    Iron_Dome_David_Sling_CP,
    RBS_70,
    RBS_90,
    CH_BVS10,
    Artillerisystem08_M982,
)

if TYPE_CHECKING:
    from game import Game

_dcs_saved_game_folder: Optional[str] = None
_prefer_liberation_payloads: bool = False
_server_port: int = 16880


# fmt: off
class DummyObject:
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        # Permissive so a removed *enum* member (pickle reconstructs it via
        # ``cls(value)``) degrades to an inert placeholder too, not only a removed
        # dataclass (reconstructed via ``__new__`` + ``__setstate__``).
        pass

    def __setstate__(self, state: Any) -> None:
        if isinstance(state, dict):
            self.__dict__.update(state)


# Modules deleted since a save could have pickled them. Pickle resolves a class
# in find_class BEFORE __setstate__ runs, so an owner that already drops the
# orphan key still cannot load without an entry here -- that pairing is exactly
# what the §82 wing_growth removal missed.
#
# Deliberately an allowlist, not a blanket ModuleNotFoundError catch: a genuinely
# missing module (bad install, a typo in a refactor) must still fail loudly
# rather than silently degrade a save.
#
# The ``game.fourteenth.*`` paths below are deliberately NOT renamed to
# ``game.retlab.*``: all nine were deleted while the package still carried the
# old name, so a pickle can only ever name the old path. They are matched before
# the prefix remap in _handle_retlab_rename, which would otherwise send them to a
# module that never existed under either name.
REMOVED_MODULES = (
    "game.fourteenth.phases",
    "game.fourteenth.red_intent",
    "game.fourteenth.zone_drawings",
    "game.fourteenth.political_will",
    "game.fourteenth.commitment_ceiling",
    "game.fourteenth.static_front",
    "game.fourteenth.war_economy",
    "game.fourteenth.wing_growth",
    "game.data.escort_jamming",
    "game.pow_recovery",
    "game.fourteenth.downed_pilots",
    "game.ato.flightplans.combatsar",
    "game.ato.flightplans.scar",
    "game.theater.unitplacement",
    "game.ato.codewords",
    "game.retlab.flight_grades",
)


class MigrationUnpickler(pickle.Unpickler):
    """Custom unpickler to migrate campaign save-files for when components have been moved"""

    def find_class(self, module: Any, name: str) -> Any:
        handlers = [
            self._handle_airport_migrations,
            self._handle_weather_classes,
            self._handle_ch_russian_assets,
            self._handle_ch_usa_assets,
            self._handle_frenchpack,
            self._handle_su30,
            self._handle_flight_type,
            self._handle_flight_waypoint_type,
            self._handle_misc,
            self._handle_retlab_rename,
        ]

        for handler in handlers:
            result = handler(module, name)
            if result is not None:
                return result

        # Fallback to default behavior with special handling
        return self._handle_default(module, name)

    def _handle_airport_migrations(self, module: str, name: str) -> Any:
        """Handle airport name changes across all terrains"""
        # Kola terrain airports
        if module == "dcs.terrain.kola.airports":
            if name == "Lakselv":
                from dcs.terrain.kola.airports import Banak
                return Banak
            elif name == "Severomorsk1":
                from dcs.terrain.kola.airports import Severomorsk_1
                return Severomorsk_1
            elif name == "Severomorsk3":
                from dcs.terrain.kola.airports import Severomorsk_3
                return Severomorsk_3
            elif name == "Olenegorsk":
                from dcs.terrain.kola.airports import Olenya
                return Olenya
            elif name == "Bas_100":
                from dcs.terrain.kola.airports import Vuojarvi
                return Vuojarvi
            elif name == "Alakourtti":
                from dcs.terrain.kola.airports import Alakurtti
                return Alakurtti
        
        # Sinai terrain airports
        if module == "dcs.terrain.sinai.airports":
            if name == "Borj_El_Arab_International_Airport":
                from dcs.terrain.sinai.airports import Borg_El_Arab_International_Airport
                return Borg_El_Arab_International_Airport
            elif name == "Palmahim":
                from dcs.terrain.sinai.airports import Palmachim
                return Palmachim
        
        # Syria terrain airports
        if module == "dcs.terrain.syria.airports":
            if name == "Amman":
                from dcs.terrain.syria.airports import Marka
                return Marka
            elif name.startswith("Helipad_"):
                # The Syria map update (pydcs b0fc06a) renamed/removed every
                # Helipad_NN class (now HC01/HMed00/... themed names). Old saves
                # that pinned a control point to one of these can no longer
                # resolve the class, so fall back to the base Airport class.
                return dcs.terrain.Airport
        
        # Afghanistan terrain airports
        if module == "dcs.terrain.afghanistan.airports":
            if name == "Khost_Heliport":
                from dcs.terrain.afghanistan.airports import FOB_Salerno
                return FOB_Salerno
        
        # Falklands terrain airports
        if module == "dcs.terrain.falklands.airports":
            if name == "Aerodromo_De_Tolhuin":
                from dcs.terrain.falklands.airports import Tolhuin
                return Tolhuin
            elif name == "Porvenir_Airfield":
                from dcs.terrain.falklands.airports import Porvenir
                return Porvenir
            elif name == "Aeropuerto_de_Gobernador_Gregores":
                from dcs.terrain.falklands.airports import Gobernador_Gregores
                return Gobernador_Gregores
            elif name == "Aerodromo_O_Higgins":
                from dcs.terrain.falklands.airports import O_Higgins
                return O_Higgins
            elif name == "Hipico":
                from dcs.terrain.falklands.airports import Hipico_Flying_Club
                return Hipico_Flying_Club
        
        # Germany Cold War terrain airports
        if module == "dcs.terrain.germanycoldwar.airports":
            if name == "Leipzig_Halle":
                from dcs.terrain.germanycoldwar.airports import Schkeuditz
                return Schkeuditz
        
        return None

    def _handle_weather_classes(self, module: str, name: str) -> Any:
        """Handle migrations for weather-related classes"""
        if name == "NightMissions":
            from game.settings import NightMissions
            return NightMissions
        if name == "Conditions":
            from game.weather.conditions import Conditions
            return Conditions
        if name == "AtmosphericConditions":
            from game.weather.atmosphericconditions import AtmosphericConditions
            return AtmosphericConditions
        if name == "WindConditions":
            from game.weather.wind import WindConditions
            return WindConditions
        if name == "Clouds":
            from game.weather.clouds import Clouds
            return Clouds
        if name == "Fog":
            from game.weather.fog import Fog
            return Fog
        if name == "ClearSkies":
            from game.weather.weather import ClearSkies
            return ClearSkies
        if name == "Cloudy":
            from game.weather.weather import Cloudy
            return Cloudy
        if name == "Raining":
            from game.weather.weather import Raining
            return Raining
        if name == "Thunderstorm":
            from game.weather.weather import Thunderstorm
            return Thunderstorm
        
        return None

    def _handle_ch_russian_assets(self, module: str, name: str) -> Any:
        """Handle migrations for Russian military assets pack"""
        if module != "pydcs_extensions.russianmilitaryassetspack.russianmilitaryassetspack":
            return None
        
        if name == "Admiral_Gorshkov":
            from pydcs_extensions.russianmilitaryassetspack import CH_Admiral_Gorshkov
            return CH_Admiral_Gorshkov
        if name == "Karakurt_AShM":
            from pydcs_extensions.russianmilitaryassetspack import CH_Karakurt_AShM
            return CH_Karakurt_AShM
        if name == "Karakurt_LACM":
            from pydcs_extensions.russianmilitaryassetspack import CH_Karakurt_LACM
            return CH_Karakurt_LACM
        if name == "K300P":
            from pydcs_extensions.russianmilitaryassetspack import CH_K300P
            return CH_K300P
        if name == "MonolitB":
            from pydcs_extensions.russianmilitaryassetspack import CH_MonolitB
            return CH_MonolitB
        if name == "TorM2K":
            from pydcs_extensions.russianmilitaryassetspack import CH_TorM2K
            return CH_TorM2K
        if name == "PantsirS2":
            from pydcs_extensions.russianmilitaryassetspack import CH_PantsirS2
            return CH_PantsirS2
        if name == "CH_TOS1A":
            from dcs.vehicles import Artillery
            return Artillery.CHAP_TOS1A
        if name == "CH_Mi28N":
            from dcs.helicopters import Mi_28N
            return Mi_28N
        if name == "CH_Tu_95MSM":
            from dcs.planes import Tu_95MS
            return Tu_95MS
        if name == "PantsirS1":
            from dcs.vehicles import AirDefence
            return AirDefence.CHAP_PantsirS1
        if name == "TorM2":
            from dcs.vehicles import AirDefence
            return AirDefence.CHAP_TorM2
        if name == "TorM2M":
            from dcs.vehicles import AirDefence
            return AirDefence.CHAP_TorM2
        if name == "CH_T90A":
            from dcs.vehicles import Armor
            return Armor.CHAP_T90M
        if name == "CH_T90M":
            from dcs.vehicles import Armor
            return Armor.CHAP_T90M
        if name == "CH_IskanderM":
            from dcs.vehicles import MissilesSS
            return MissilesSS.CHAP_9K720_HE
        if name == "CH_Project22160":
            from dcs.ships import CHAP_Project22160
            return CHAP_Project22160
        
        return None
    
    def _handle_ch_usa_assets(self, module: str, name: str) -> Any:
        """Handle migrations for the US military assets pack: the MIM-104 Patriot
        classes were renamed with the pack's CH_ prefix (MIM104_* -> CH_MIM104_*), and
        the mod 2.4.x export refresh renamed/removed units (HIMARS M142 -> M270A1, the
        FMTV/M-ATV trucks, B-21) -> map old saves to the closest current class."""
        if module != "pydcs_extensions.usamilitaryassetspack.usamilitaryassetspack":
            return None
        from pydcs_extensions.usamilitaryassetspack import usamilitaryassetspack

        if name.startswith("MIM104_"):
            return getattr(usamilitaryassetspack, "CH_" + name, None)
        if name.endswith("_KAT1"):
            # CH 1.5.0 moved the Patriot KAT1 battery to the Germany pack.
            from pydcs_extensions.germanymilitaryassetspack import (
                germanymilitaryassetspack,
            )

            return getattr(germanymilitaryassetspack, name, None)
        # Mod -> native DCS: ED shipped these as CHAP units, so migrate old saves to the
        # native class (mirrors the CH Russia handler above and the groundunittype
        # display-name migrator). The HIMARS variants ED didn't add (GLSDB / PrSM /
        # PrSM-AShM) fall back to the closest native CHAP HIMARS.
        from dcs.vehicles import Armor, Artillery, Unarmed

        native = {
            "M142_HIMARS_GLSDB": Artillery.CHAP_M142_GMLRS_M31,
            "M142_HIMARS_ATACMS": Artillery.CHAP_M142_ATACMS_M48,
            "M142_HIMARS_GMLRS": Artillery.CHAP_M142_GMLRS_M31,
            "M142_HIMARS_PRSM": Artillery.CHAP_M142_ATACMS_M48,
            "M142_HIMARS_PRSM_ASHM": Artillery.CHAP_M142_ATACMS_M48,
            "CH_FMTV_M1083": Unarmed.CHAP_M1083,
            "CH_OshkoshMATV_M2": Armor.CHAP_MATV,
        }
        if name in native:
            return native[name]
        # The B-21 has no native DCS equivalent -> a rename within the mod.
        if name == "B_21":
            return getattr(usamilitaryassetspack, "CH_B_21", None)
        return None

    def _handle_frenchpack(self, module: str, name: str) -> Any:
        """Frenchpack 5.0 dropped its own VAB Mephisto; DCS ships one natively."""
        if module != "pydcs_extensions.frenchpack.frenchpack":
            return None
        if name == "VAB_MEPHISTO":
            from dcs.vehicles import Armor

            return Armor.VAB_Mephisto
        return None

    def _handle_su30(self, module: str, name: str) -> Any:
        """Handle migrations for Su-30 aircraft variants"""
        if name == "Su_30MKA_AG":
            from pydcs_extensions.su30 import Su_30MKA
            return Su_30MKA
        if name == "Su_30MKI_AG":
            from pydcs_extensions.su30 import Su_30MKI
            return Su_30MKI
        if name == "Su_30SM_AG":
            from pydcs_extensions.su30 import Su_30SM
            return Su_30SM
        if name == "Su_30MKM_AG":
            from pydcs_extensions.su30 import Su_30MKM
            return Su_30MKM

        return None
    
    def _handle_flight_type(self, module: str, name: str) -> Any:
        """Migrate legacy FlightType values from older RetLab builds.

        Value renames (ISR -> JAMMING, the retired SCRAMBLE -> BARCAP, etc.) live
        in FlightType._missing_ (game/ato/flighttype.py) as the single source of
        truth; ``FlightType(value)`` routes legacy values through it. This handler
        adds only the unknown-value tolerance: a flight type this build lacks
        degrades to BARCAP instead of aborting the entire load.
        """
        if name != "FlightType" or not module.endswith("flighttype"):
            return None

        from game.ato.flighttype import FlightType

        def migrate(value: str) -> FlightType:
            try:
                # Routes legacy renames through FlightType._missing_.
                return FlightType(value)
            except ValueError:
                # A flight type this build lacks (e.g. a save written by a build
                # WITH SCAR loaded by one without it) must not abort the whole
                # load -- degrade to BARCAP; the next turn re-plans. Mirrors the
                # FlightWaypointType -> NAV tolerance.
                logging.warning(
                    "Unknown FlightType %s in save; substituting BARCAP", value
                )
                return FlightType.BARCAP

        return migrate

    def _handle_flight_waypoint_type(self, module: str, name: str) -> Any:
        """Tolerate unknown FlightWaypointType values from other builds.

        A save written by a build whose FlightWaypointType enum carried a value
        this fork lacks (e.g. an upstream/experimental waypoint type, or a SCAR
        ingress type that was renumbered) would otherwise abort the entire load
        with ``ValueError: N is not a valid FlightWaypointType``. Map any
        unknown value to NAV -- a passthrough nav point with no special AI
        behaviour -- so the campaign still loads; the next turn regenerates
        flight plans fresh.
        """
        if name != "FlightWaypointType" or not module.endswith("flightwaypointtype"):
            return None

        from game.ato.flightwaypointtype import FlightWaypointType

        def migrate(value: int) -> FlightWaypointType:
            try:
                return FlightWaypointType(value)
            except ValueError:
                logging.warning(
                    "Unknown FlightWaypointType %s in save; substituting NAV", value
                )
                return FlightWaypointType.NAV

        return migrate

    def _handle_misc(self, module: str, name: str) -> Any:
        """Handle migrations for mods"""
        if module == "pydcs_extensions.iranmissilemods.iranmissilemods":
            from pydcs_extensions.iranairdefensepack import iranairdefensepack as irad

            return {
                "PGIR_Sejjil_Launcher": irad.IRAD_Sejjil_TEL,
                "PGIR_Emad_Launcher": irad.IRAD_Emad_TEL,
                "PGIR_Fattah2_Launcher": irad.IRAD_Fattah2_TEL,
                "PGAD_Shahed238_TEL": irad.IRAD_Shahed238_TEL,
                "KHEIBAR_TEL_Launcher": irad.IRAD_Kheibar_TEL,
            }.get(name)

        if module == "pydcs_extensions.iranairdefensepack.iranairdefensepack" and name in (
            "IRAD_Bavar373_LN_4B",
            "IRAD_Bavar373_TELAR",
        ):
            # One Bavar-373 launcher since 2026-09-30 (DM call).
            from pydcs_extensions.iranairdefensepack import iranairdefensepack as irad

            return irad.IRAD_Bavar373_LN

        if module == "pydcs_extensions.f4b.f4b":
            return pydcs_extensions.f4

        if module == "pydcs_extensions.irondome.irondome":
            if name in ["I9K57_URAGAN", "I9K51_GRAD", "I9K58_SMERCH"]:
                return None
            elif name == "ELM2048_MMR":
                return ELM2084_MMR_AD_RT
            elif name == "IRON_DOME_CP":
                return Iron_Dome_David_Sling_CP
        
        if module == "pydcs_extensions.swedishmilitaryassetspack.swedishmilitaryassetspack":
            if name == "BV410_RBS90":
                return RBS_90
            elif name == "BV410":
                return CH_BVS10
            elif name == "Artillerisystem08":
                return Artillerisystem08_M982
            elif name == "BV410_RBS70":
                return RBS_70
        
        if name == "Superbug_AITanker":
            return pydcs_extensions.fa18efg.FA_18ET
        
        if name in ["SaveManager", "SaveGameBundle"]:
            return DummyObject
        if name in ["CaletaTortel", "Caleta_Tortel_Airport"]:
            return dcs.terrain.Airport  # use base-class if airport was removed

        # Tombstones for modules deleted since a save could have pickled them; the
        # removals themselves are documented in docs/dev/retlab-features.md.
        #
        # A placeholder here only stops the LOAD failing. A class whose instances are
        # actually reachable ALSO needs a __setstate__ that drops or rebuilds the
        # orphan, or the crash just moves to first use (Coalition, Game, Flight).
        # game.fourteenth.downed_pilots is degraded rather than remapped: the class
        # moved, but upstream #929's replacement is a different shape, so
        # Coalition.__setstate__ filters the placeholders out instead.
        # Modules defining only functions can never appear in a pickle and are
        # deliberately absent -- a tombstone would document an impossible migration.
        if module in REMOVED_MODULES:
            return DummyObject

        return None
    
    def _handle_retlab_rename(self, module: str, name: str) -> Any:
        """Resolve a pre-rebrand save: ``game.fourteenth.*`` is now ``game.retlab.*``.

        The package was renamed with the fork, so every save written before that
        names the old path for live classes too (RegionPriority reaches a pickle
        through ControlPoint, VictoryBaseline and SuperGaggleCommitment through
        Game). Runs AFTER _handle_misc so the REMOVED_MODULES tombstones -- which
        keep the old name on purpose -- are matched first.
        """
        if module == "game.fourteenth" or module.startswith("game.fourteenth."):
            return super().find_class(
                "game.retlab" + module[len("game.fourteenth") :], name
            )
        return None

    def _handle_default(self, module: str, name: str) -> Any:
        """Handle default class resolution with fallback logic"""
        # Special handling for vehicles and ships with case conversion
        if module in ["dcs.vehicles", "dcs.ships"]:
            try:
                return super().find_class(module, name)
            except AttributeError:
                alternate = name.split('.')[:-1] + [name.split('.')[-1][0].lower() + name.split('.')[-1][1:]]
                name = '.'.join(alternate)
        try:
            return super().find_class(module, name)
        except AttributeError:
            if "dcs.terrain" in module and "airports" not in module:
                module = f"{module}.airports"
            else:
                raise
        return super().find_class(module, name)
# fmt: on


def _create_dir_if_needed(path: Path) -> Path:
    # 755 as a decimal literal is 0o1363, which leaves the directory unlistable
    # by its owner on Linux/macOS. Upstream #915.
    path.mkdir(parents=True, exist_ok=True)
    return path


def setup(user_folder: str, prefer_liberation_payloads: bool, port: int) -> None:
    global _dcs_saved_game_folder
    global _prefer_liberation_payloads
    global _server_port
    _dcs_saved_game_folder = user_folder
    _prefer_liberation_payloads = prefer_liberation_payloads
    _server_port = port
    _create_dir_if_needed(save_dir())
    # A mod payload file pydcs cannot parse otherwise raises out of whatever first
    # asked for a loadout -- which aborts a whole planning pass when that caller is
    # inside plan_missions. Patched here because every entry point (app, tools,
    # tests) goes through setup(); qt_ui.main also calls it, and it is idempotent.
    from game.dcs.payloadpatch import patch_pydcs_payload_loader

    patch_pydcs_payload_loader()


def base_path() -> Path:
    global _dcs_saved_game_folder
    assert _dcs_saved_game_folder
    return _create_dir_if_needed(Path(_dcs_saved_game_folder))


def tile_cache_dir() -> Path:
    """Directory for cached basemap tiles used by recon kneeboards.

    Prefers ``<save_dir>/Retribution/TileCache`` under the Saved Games tree
    that retribution already writes to. When ``persistency.setup`` has not
    been called (standalone dev scripts, golden-image generators, ad-hoc
    test harnesses), falls back to the OS-conventional user cache location
    so the tile pipeline still works.

    Users may delete this directory at any time to reclaim space or force
    a fresh fetch.
    """
    global _dcs_saved_game_folder
    if _dcs_saved_game_folder:
        return _create_dir_if_needed(base_path() / "Retribution" / "TileCache")
    import os
    import platform

    if platform.system() == "Windows":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    path = root / "retribution" / "tilecache"
    return _create_dir_if_needed(path)


def debug_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Debug")


def factions_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Factions")


def groups_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Groups")


def layouts_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Layouts")


def waypoint_debug_directory() -> Path:
    return _create_dir_if_needed(debug_dir() / "Waypoints")


def settings_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Settings")


def forced_options_path() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution") / "forced_options.lua"


def airwing_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "AirWing")


def kneeboards_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Kneeboards")


def flight_defaults_path() -> Path:
    """JSON store for the RetLab per-aircraft "save flight defaults" QOL feature.

    Holds each airframe's preferred internal fuel + cockpit properties so a new
    flight starts pre-configured. Global (survives across campaigns), never part of
    a save game. See ``game/retlab/flight_defaults.py``.
    """
    return _create_dir_if_needed(base_path() / "Retribution") / "flight_defaults.json"


def saved_loadouts_path() -> Path:
    """The player's saved loadouts, for every campaign (§128).

    RetLab's own file, never DCS's ``MissionEditor/UnitPayloads``: a fit there
    replaced the shipped preset of the same name (§73).
    """
    return _create_dir_if_needed(base_path() / "Retribution") / "saved_loadouts.json"


def squadron_standards_path() -> Path:
    """The player's squadron standards, for every campaign (§138).

    RetLab's own file, never the settings ``Default.zip``: upstream reads that
    one too. See ``game/retlab/squadron_standards.py``.
    """
    return (
        _create_dir_if_needed(base_path() / "Retribution") / "squadron_standards.json"
    )


def dks_sign_in_path() -> Path:
    """The Digital Kneeboard Simulator sign-in, encrypted for this Windows user (§139).

    Never part of a save or a settings file, which players share.
    """
    return _create_dir_if_needed(base_path() / "Retribution") / "dks_sign_in.bin"


def dks_wing_path() -> Path:
    """The squadron the last Upload to DKS went to (§139)."""
    return _create_dir_if_needed(base_path() / "Retribution") / "dks_wing.txt"


def dtc_defaults_path() -> Path:
    """JSON store for the per-airframe, per-task DTC tab defaults (§74).

    Global and never part of a save game, like ``flight_defaults_path`` above.
    See ``game/retlab/dtc_defaults.py``.
    """
    return _create_dir_if_needed(base_path() / "Retribution") / "dtc_defaults.json"


def pilot_profiles_path() -> Path:
    """JSON store for the §97 lifetime pilot profiles.

    A pilot's career across EVERY campaign, keyed by DCS player name, so it
    survives starting a new campaign, deleting a save, or updating the build.
    Global and never part of a save game -- the same shape as
    ``flight_defaults_path`` above. See ``game/retlab/pilot_profile.py``.
    """
    return _create_dir_if_needed(base_path() / "Retribution") / "pilot_profiles.json"


def prefer_liberation_payloads() -> bool:
    global _prefer_liberation_payloads
    return _prefer_liberation_payloads


def user_custom_weapon_injections_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "WeaponInjections")


def save_dir() -> Path:
    return _create_dir_if_needed(base_path() / "Retribution" / "Saves")


def suggested_save_path(game: Game, today: date) -> Path:
    """The first save's prefilled file: campaign name and today's date, so two
    playthroughs of one campaign get different files."""
    name = game.campaign_name or game.theater.terrain.name
    # Characters Windows refuses in a file name.
    name = "".join("_" if c in '<>:"/\\|?*' else c for c in name).strip(" .")
    return save_dir() / f"{name or 'Campaign'} {today.isoformat()}.retribution"


def server_port() -> int:
    global _server_port
    return _server_port


def _temporary_save_file() -> str:
    return str(save_dir() / "tmpsave.retribution")


def _autosave_path() -> str:
    return str(save_dir() / "autosave.retribution")


def mission_path_for(name: str) -> Path:
    return base_path() / "Missions" / name


def mission_archive_dir() -> Path:
    """Directory holding the archived copy of each generated mission.

    A subfolder of ``Missions`` (rather than the Retribution tree) so DCS's own
    mission browser lists it and an archived turn can be opened straight from the
    game. See ``game/retlab/mission_archive.py``.
    """
    return _create_dir_if_needed(base_path() / "Missions" / "Retribution Archive")


def load_game(path: str) -> Optional[Game]:
    # The fog-overview reveal is a process global: without this, loading a
    # different campaign in the same session would inherit a previous game's
    # god-view (the client checkbox re-syncs later, but the server must not
    # serve ground truth in the meantime).
    from game.theater.fogofwar import set_fog_revealed

    set_fog_revealed(False)
    with open(path, "rb") as f:
        try:
            save = MigrationUnpickler(f).load()
            save.savepath = path
            return save
        except Exception:
            logging.exception("Invalid Save game")
            return None


def save_game(game: Game, path: str | Path | None = None) -> bool:
    with logged_duration("Saving game"):
        destination_value = path if path is not None else game.savepath
        if not destination_value:
            logging.error("Could not save game: no destination path")
            return False
        destination = Path(destination_value)

        previous_savepath = game.savepath
        game.savepath = str(destination)
        if _write_game_atomically(game, destination):
            return True

        game.savepath = previous_savepath
        return False


def _write_game_atomically(game: Game, destination: Path) -> bool:
    temporary = destination.with_name(f".{destination.name}.tmp")
    static_data: dict[str, Any] | None = None
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with open(temporary, "wb") as save_file:
            static_data = _unload_static_data(game)
            pickle.dump(game, save_file)
            save_file.flush()
            os.fsync(save_file.fileno())
        temporary.replace(destination)
        return True
    except Exception:
        logging.exception("Could not save game to %s", destination)
        return False
    finally:
        if static_data is not None:
            _restore_static_data(game, static_data)
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            logging.exception("Could not remove temporary save file %s", temporary)


def _restore_static_data(game: Game, data: dict[str, Any]) -> None:
    game.theater.landmap = data["landmap"]
    # Pickle bypasses Landmap.__post_init__, so rebuild the prepared spatial index
    # (otherwise is_on_land/is_in_sea fall back to a full polygon scan).
    if game.theater.landmap is not None:
        game.theater.landmap.prepare()


def _unload_static_data(game: Game) -> dict[str, Any]:
    landmap = game.theater.landmap
    game.theater.landmap = None
    return {
        "landmap": landmap,
    }


def autosave(game: Game) -> bool:
    """
    Autosave to the autosave location
    :param game: Game to save
    :return: True if saved successfully
    """
    return _write_game_atomically(game, Path(_autosave_path()))
