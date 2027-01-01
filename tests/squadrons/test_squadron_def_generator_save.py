"""Python 3.14 cannot pickle an itertools.count, and one in here broke every save."""

from __future__ import annotations

import pickle
from itertools import count
from typing import Any

from game.campaignloader.squadrondefgenerator import SquadronDefGenerator


def test_the_generator_keeps_its_number_through_a_save() -> None:
    faction: Any = None
    generator = SquadronDefGenerator(faction)
    generator.next_number = 7
    assert pickle.loads(pickle.dumps(generator)).next_number == 7


def test_a_save_holding_the_old_counter_keeps_its_place() -> None:
    generator = SquadronDefGenerator.__new__(SquadronDefGenerator)
    generator.__setstate__(
        {"faction": None, "used_nicknames": set(), "count": count(4)}
    )
    assert generator.next_number == 4
    assert "count" not in vars(generator)
