"""Campaign-date gating for era-specific aircraft *properties* (mission options).

This mirrors weapon date-gating (``game.data.weapons.Weapon.available_on``) but for
the DCS unit "properties" exposed in the payload editor — the per-airframe mission
options such as the pilot's helmet-mounted cueing system. Weapons carry an
introduction year in their data; properties do not, so each aircraft's own data file
supplies one: the ``date_gated_properties`` block in
``resources/units/aircraft/<type>.yaml`` maps a property identifier to
``{value label: introduction year}`` and loads into
``AircraftType.property_date_gate``, so lookup is a direct attribute access on the
airframe being configured — no shared table, no cross-airframe iteration.

The block is keyed by the property value *label* (e.g. ``"JHMCS"``), not the numeric
id. That is deliberate: the label pins the gate to what the option actually *is* — if
a DCS/pydcs update renumbers or renames a value, a label key degrades to "not gated"
instead of gating the wrong option (and a test pins the labels against pydcs so that
degradation is caught rather than shipped).

Only genuinely era-defining cueing systems belong in the data; the baseline options
(``Not installed``, ``Visor Only``, ``NVG``) are intentionally absent so they stay
available in every era. The whole layer is a no-op unless the campaign's
``restrict_props_by_date`` setting is on — independent of the weapons toggle so users
can enforce either or both.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import Any, Iterator, Mapping, Optional, Union

from dcs.unitpropertydescription import UnitPropertyDescription

#: The id type pydcs uses for ``UnitPropertyDescription.values`` keys.
PropertyValueId = Union[str, int, float, None]

#: A gated value label -> the DCS checkbox that, unticked, drops that value from the
#: rearm list. Without it the ground crew refits a JHMCS the date gate took off.
REFIT_LOCKS = {"JHMCS": "AllowJHMCS"}


@dataclass(frozen=True)
class PropertyDateGate:
    """Date gate for one airframe's era-specific property values.

    Built by :meth:`from_data` from the aircraft data file's
    ``date_gated_properties`` block. An empty gate (the default for the many
    airframes that declare no block) is falsy and gates nothing, so every method is
    safe to call unconditionally.
    """

    #: Property identifier -> value label -> real-world introduction year.
    introduction_years: Mapping[str, Mapping[str, int]] = field(default_factory=dict)

    @classmethod
    def from_data(cls, data: Optional[Mapping[str, Any]]) -> PropertyDateGate:
        """Build a gate from a yaml ``date_gated_properties`` block (or None)."""
        if not data:
            return cls()
        return cls(
            {
                str(identifier): {
                    str(label): int(year) for label, year in labels.items()
                }
                for identifier, labels in data.items()
            }
        )

    def __bool__(self) -> bool:
        return bool(self.introduction_years)

    def _introduction_year(
        self, prop: UnitPropertyDescription, value_id: PropertyValueId
    ) -> Optional[int]:
        """The introduction year for a property value, or None if not gated."""
        labels = self.introduction_years.get(prop.identifier)
        if labels is None or prop.values is None:
            return None
        label = prop.values.get(value_id)
        if label is None:
            return None
        return labels.get(label)

    def value_available_on(
        self,
        prop: UnitPropertyDescription,
        value_id: PropertyValueId,
        date: datetime.date,
    ) -> bool:
        """Whether a single property value is available at the campaign ``date``.

        Returns True for any value that is not date-gated (the common case), so
        callers can treat every non-gated property — and every era-appropriate
        gated option — as always available.
        """
        year = self._introduction_year(prop, value_id)
        if year is None:
            return True
        return date >= datetime.date(year, 1, 1)

    def available_value_ids(
        self, prop: UnitPropertyDescription, date: datetime.date
    ) -> list[PropertyValueId]:
        """The value ids of ``prop`` available at ``date``, in declared order."""
        if prop.values is None:
            return []
        return [
            value_id
            for value_id in prop.values
            if self.value_available_on(prop, value_id, date)
        ]

    def period_correct_value(
        self,
        prop: UnitPropertyDescription,
        current: PropertyValueId,
        date: datetime.date,
    ) -> PropertyValueId:
        """Clamp ``current`` to a value that is period-correct for ``prop`` at ``date``.

        Returns ``current`` unchanged when it is already available. Otherwise returns
        the first still-available value, which on every affected airframe is the
        baseline "no modern cueing" option (``Not installed`` / ``Visor Only``).
        Falls back to ``current`` if nothing is available (not expected for the
        curated data).
        """
        if self.value_available_on(prop, current, date):
            return current
        allowed = self.available_value_ids(prop, date)
        if not allowed:
            return current
        return allowed[0]

    def gated_props(
        self, properties: Mapping[str, UnitPropertyDescription]
    ) -> Iterator[UnitPropertyDescription]:
        """The subset of an airframe's ``properties`` this gate has data for.

        Iterates only the gated identifiers (not every property of the airframe), so
        a consumer clamping generated missions touches exactly the curated options.
        """
        for identifier in self.introduction_years:
            prop = properties.get(identifier)
            if prop is not None:
                yield prop

    def refit_locks(
        self,
        properties: Mapping[str, UnitPropertyDescription],
        date: datetime.date,
    ) -> Iterator[tuple[str, bool]]:
        """The lock checkboxes to untick at ``date`` (see :data:`REFIT_LOCKS`)."""
        for prop in self.gated_props(properties):
            if prop.values is None:
                continue
            for value_id, label in prop.values.items():
                lock = REFIT_LOCKS.get(str(label))
                if lock is None or lock not in properties:
                    continue
                if not self.value_available_on(prop, value_id, date):
                    yield lock, False


#: Checkbox options that mount goggles in the cockpit (A-6E, F-4E, Harrier, Strike
#: Eagle, Mirage case, Apache and Hind crews).
NVG_SWITCHES = frozenset(
    {
        "MountNVG",
        "Night_Vision",
        "LoadNVGCase",
        "IsNvgAllowed",
        "PltNVG",
        "CpgNVG",
        "PilotNVG",
        "OperatorNVG",
    }
)

#: Helmet values that add goggles to the sight, keyed by the sight they extend. A
#: helmet whose NVG value replaces the sight (F-16C, F/A-18C, Ka-50: "NVG" instead
#: of JHMCS) is left alone; the DM keeps the sight (2026-11-16).
NVG_HELMET_UPGRADES = {"HMCS": "HMCS + NVG"}


def night_vision_overrides(
    properties: Mapping[str, UnitPropertyDescription],
    overrides: Mapping[str, Union[bool, float, int, str]],
    gate: PropertyDateGate,
    date: datetime.date,
) -> Iterator[tuple[str, Union[bool, float, int, str]]]:
    """The property changes that fit goggles to one aircraft for a night flight.

    A value already chosen for the jet (its saved defaults or the payload tab) is
    kept: a checkbox the jet carries is left as set, and a helmet set to anything
    but its plain sight is not touched. Adapted from juanjux/dcs-escalation #732
    (LGPL-3.0).
    """
    for identifier, prop in properties.items():
        if prop.control == "checkbox":
            if identifier in NVG_SWITCHES and identifier not in overrides:
                if prop.default is not True:
                    yield identifier, True
            continue
        if not prop.values:
            continue
        current = overrides.get(identifier, prop.default)
        label = prop.values.get(current)
        upgrade = NVG_HELMET_UPGRADES.get(str(label)) if label is not None else None
        if upgrade is None:
            continue
        for value_id, value_label in prop.values.items():
            if value_id is None or value_label != upgrade:
                continue
            if gate.value_available_on(prop, value_id, date):
                yield identifier, value_id
                break


#: The F-4E's Combat-Tree option, set from the campaign's F-4E Combat-Tree setting.
COMBAT_TREE_PROPERTY = "CombatTreeSpoofable"


def combat_tree_override(
    properties: Mapping[str, UnitPropertyDescription],
    overrides: Mapping[str, Union[bool, float, int, str]],
    label: str,
) -> Iterator[tuple[str, Union[bool, float, int, str]]]:
    """Set Combat-Tree to the option labelled ``label``, unless the flight set it."""
    prop = properties.get(COMBAT_TREE_PROPERTY)
    if prop is None or not prop.values or COMBAT_TREE_PROPERTY in overrides:
        return
    for value_id, value_label in prop.values.items():
        if value_label == label and value_id is not None:
            if value_id != prop.default:
                yield COMBAT_TREE_PROPERTY, value_id
            return


#: DCS's per-seat pilot model options (the A-10C II's since 2.9.34).
PILOT_GENDER_PROPS = ("PilotGender",)


def female_pilot_model(
    properties: Mapping[str, UnitPropertyDescription],
    overrides: Mapping[str, Union[bool, float, int, str]],
) -> Iterator[tuple[str, Union[bool, float, int, str]]]:
    """The property changes that seat a female pilot model, where DCS has one.

    A value already chosen for the jet (saved defaults or the payload tab) is kept.
    """
    for identifier in PILOT_GENDER_PROPS:
        prop = properties.get(identifier)
        if prop is None or not prop.values or identifier in overrides:
            continue
        for value_id, label in prop.values.items():
            if label == "Female" and value_id is not None:
                yield identifier, value_id
                break


def home_tacan_preset(
    properties: Mapping[str, UnitPropertyDescription],
    overrides: Mapping[str, Union[bool, float, int, str]],
    number: int,
    band: str,
) -> Iterator[tuple[str, Union[bool, float, int, str]]]:
    """Preset the TACAN to ``number``/``band``, unless the flight already set one."""
    channel = properties.get("TacanChannel")
    band_prop = properties.get("TacanBand")
    if channel is None or band_prop is None or not band_prop.values:
        return
    if "TacanChannel" in overrides or "TacanBand" in overrides:
        return
    band_id = next((k for k, v in band_prop.values.items() if v == band), None)
    if band_id is None:
        return
    yield "TacanChannel", number
    yield "TacanBand", band_id
