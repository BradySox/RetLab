"""The New Game campaign list names each campaign's map."""

from dataclasses import dataclass, field
from typing import Any

from qt_ui.windows.newgame.WizardPages.QTheaterConfiguration import (
    campaign_list_label,
)


@dataclass
class _FakeCampaign:
    name: str
    theater: str
    is_compatible: bool = True
    data: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.data["theater"] = self.theater


def test_the_two_marianas_maps_read_differently() -> None:
    modern = _FakeCampaign("Marianas - Guam", "MarianaIslands")
    wwii = _FakeCampaign("Marianas - Operation Forager (1944)", "MarianasWWII")
    assert campaign_list_label(modern) == "Marianas - Guam (Mariana Islands)"  # type: ignore[arg-type]
    assert (
        campaign_list_label(wwii)  # type: ignore[arg-type]
        == "Marianas - Operation Forager (1944) (Marianas WWII)"
    )


def test_an_incompatible_campaign_keeps_its_prefix() -> None:
    campaign = _FakeCampaign("Old One", "Caucasus", is_compatible=False)
    assert campaign_list_label(campaign) == "[INCOMPATIBLE] Old One (Caucasus)"  # type: ignore[arg-type]


def test_an_unknown_map_shows_its_key_and_no_map_shows_nothing() -> None:
    assert campaign_list_label(_FakeCampaign("A", "Nowhere")) == "A (Nowhere)"  # type: ignore[arg-type]
    assert campaign_list_label(_FakeCampaign("B", "")) == "B"  # type: ignore[arg-type]
