"""CurrentHill Ukraine 2.0.0 jets: every shipped fit hangs, and each has its pictures."""

from pathlib import Path

import pytest
from dcs.payloads import PayloadDirectories
from dcs.unittype import FlyingType

from game.ato.loadouts import Loadout
from game.data.weapons import Pylon
from game import persistency
from game.dcs.aircrafttype import AircraftType

RESOURCES = Path(__file__).parent.parent / "resources"
ICONS = RESOURCES / "ui/units/aircrafts/icons"
BANNERS = RESOURCES / "ui/units/aircrafts/banners"

JETS = ["CH_MiG-29MU2", "CH_Su-24MU", "CH_Su-27P1M"]


@pytest.fixture(autouse=True)
def unit_data(tmp_path: Path) -> None:
    persistency.setup(str(tmp_path), prefer_liberation_payloads=False, port=16893)
    PayloadDirectories.set_fallback(RESOURCES / "customized_payloads")
    FlyingType._payload_cache = None  # type: ignore[assignment]


def aircraft(dcs_id: str) -> AircraftType:
    AircraftType._load_all()
    return next(
        a
        for variants in AircraftType._by_unit_type.values()
        for a in variants
        if a.dcs_id == dcs_id
    )


@pytest.mark.parametrize("dcs_id", JETS)
def test_every_shipped_fit_loads_on_its_pylons(dcs_id: str) -> None:
    jet = aircraft(dcs_id)
    shipped = jet.dcs_unit_type.load_payloads()
    loadouts = {loadout.name: loadout for loadout in Loadout.iter_for_aircraft(jet)}
    for name, payload in shipped.items():
        assert name in loadouts, f"{dcs_id} {name} was thrown away as invalid"
        for number, weapon in loadouts[name].pylons.items():
            assert weapon is not None
            assert Pylon.for_aircraft(jet, number).can_equip(
                weapon
            ), f"{dcs_id} {name}: {weapon.name} does not fit pylon {number}"


@pytest.mark.parametrize("dcs_id", [*JETS, "CH_B-21"])
def test_pictures_are_named_for_the_current_unit_id(dcs_id: str) -> None:
    assert (ICONS / f"{dcs_id}_24.jpg").exists()
    assert (BANNERS / f"{dcs_id}.jpg").exists()
