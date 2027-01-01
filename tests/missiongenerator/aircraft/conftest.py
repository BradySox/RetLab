"""Building a pydcs flight group fills pydcs's per-airframe payload cache from
whatever payload folders are set at the time. Empty it after each module, so a
later loadout test scans the repo's payloads for itself.
"""

from __future__ import annotations

from typing import Iterator

import pytest
from dcs.unittype import FlyingType


def _flying_types(base: type = FlyingType) -> Iterator[type]:
    for sub in base.__subclasses__():  # type: ignore[var-annotated]
        yield sub
        yield from _flying_types(sub)


@pytest.fixture(scope="module", autouse=True)
def _forget_payloads() -> Iterator[None]:
    yield
    FlyingType._payload_cache = None
    for flying_type in _flying_types():
        if "payloads" in vars(flying_type):
            flying_type.payloads = None  # type: ignore[attr-defined]
