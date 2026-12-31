"""Canonical stat metadata and presentation without magnitude-based units."""

from __future__ import annotations

from typing import Any

from skport.config import ImageSource
from skport.games.endfield.calc.sheet import stat_unit
from skport.games.endfield.calc.types import CalculationResult
from skport.games.endfield.clean.common import image_links
from skport.games.endfield.models.stats import StatBlock, StatContribution, StatModifier, StatUnit, StatValue

STAT_LABELS = {
    1: "HP",
    2: "ATK",
    3: "DEF",
    4: "Physical Damage Taken",
    5: "Heat Damage Taken",
    6: "Electric Damage Taken",
    7: "Cryo Damage Taken",
    9: "Critical Rate",
    10: "Critical Damage",
    15: "Attack Speed",
    17: "Basic Attack Damage",
    26: "Stagger Output",
    28: "Ultimate Damage",
    29: "Treatment Bonus",
    30: "Treatment Received",
    32: "Battle Skill Damage",
    33: "Combo Skill Damage",
    39: "Strength",
    40: "Agility",
    41: "Intellect",
    42: "Will",
    44: "Ultimate Gain",
    47: "Combo Skill Cooldown",
    48: "Nature Damage Taken",
    50: "Physical Damage",
    51: "Heat Damage",
    52: "Electric Damage",
    53: "Cryo Damage",
    54: "Nature Damage",
    55: "Ether Damage",
    60: "Ether Damage Taken",
    61: "Damage Against Staggered",
    87: "Arts Intensity",
}
"""English fallback labels keyed by numeric property ID."""
STAT_ICONS = {
    39: "Str",
    40: "Agi",
    41: "Wisd",
    42: "Will",
    50: "PhysicalDamageIncrease",
    51: "FireDamageIncrease",
    52: "PulseDamageIncrease",
    53: "CrystDamageIncrease",
    54: "NaturalDamageIncrease",
    55: "EtherDamageIncrease",
}
"""Canonical Enka icon stems available for supported attributes and damage types."""
GROUP_LABELS = {
    frozenset({52, 53}): "Cryo & Electric Damage",
    frozenset({51, 54}): "Heat & Nature Damage",
    frozenset({51, 52, 53, 54}): "Arts Damage",
    frozenset({28, 32, 33}): "All Skill Damage",
    frozenset({4, 5, 6, 7, 48, 60}): "Damage Taken",
}
"""Fallback display labels for stat lines containing multiple property IDs."""


def stat_name(stat_id: int, labels: dict[str, str] | None = None) -> str:
    """Select a human-readable name for a property.

    Args:
        stat_id: Numeric Enka property ID.
        labels: Optional localized overrides keyed by stringified ID.

    Returns:
        A nonempty override, the English label or `Stat <id>` for unknown IDs.
    """
    return (labels or {}).get(str(stat_id)) or STAT_LABELS.get(stat_id, f"Stat {stat_id}")


def modifier_unit(stat_id: int, formula: str) -> StatUnit:
    """Determine how to display a single modifier before aggregation.

    Args:
        stat_id: Numeric property ID used for additive stages.
        formula: Stage applied to this modifier.

    Returns:
        A [StatUnit][skport.games.endfield.models.stats.StatUnit]. Base
        multipliers use fractions, final multipliers use factors and other
        stages follow the property's unit.
    """
    if formula == "BaseMultiplier":
        return StatUnit.FRACTION
    if formula == "BaseFinalMultiplier":
        return StatUnit.FACTOR
    return StatUnit(stat_unit(stat_id))


def stat_modifier(
    stat_id: int | str,
    value: float,
    formula: str,
    avatar: dict[str, Any] | None = None,
) -> StatModifier:
    """Normalize one property modifier and its formula-specific unit.

    Args:
        stat_id: Integer ID or decimal ID string, including placeholders 10000 and 10001.
        value: Input amount before aggregation.
        formula: Formula stage to preserve with the amount.
        avatar: Optional canonical row providing main and secondary attribute
            IDs. Placeholders are preserved when this is absent.

    Returns:
        A [StatModifier][skport.games.endfield.models.stats.StatModifier] for
        presentation in a skill, talent or equipment line.

    Raises:
        ValueError: An ID cannot be converted to an integer.
        KeyError: The supplied avatar lacks either attribute ID.
        ValidationError: The amount fails numeric validation.
    """
    key = int(stat_id)
    if avatar is not None:
        key = {10000: int(avatar["MainAttrId"]), 10001: int(avatar["SubAttrId"])}.get(key, key)
    return StatModifier(id=key, value=value, formula=formula, unit=modifier_unit(key, formula))


def build_stats(
    result: CalculationResult,
    preferred: ImageSource,
    labels: dict[str, str] | None = None,
) -> StatBlock:
    """Attach names, icons and source identifiers to a calculated sheet.

    Args:
        result: Calculation output with a unit for every reported property.
        preferred: Image provider preference for attribute icons.
        labels: Optional localized overrides keyed by stringified property ID.

    Returns:
        A [StatBlock][skport.games.endfield.models.stats.StatBlock] retaining
        every calculated property and its ordered contribution history.

    Raises:
        KeyError: A property lacks its corresponding unit.
        ValueError: A supplied unit is unknown.
        ValidationError: A normalized value or contribution fails validation.
    """
    values = {}
    for stat_id, amount in result.values.items():
        icon = STAT_ICONS.get(stat_id)
        values[stat_id] = StatValue(
            id=stat_id,
            value=amount,
            unit=StatUnit(result.units[stat_id]),
            name=stat_name(stat_id, labels),
            icon=image_links(enka=f"/ui/ef/attributeicon/{icon}.png" if icon else None, preferred=preferred),
            is_main=stat_id == result.main_attribute,
            is_sub=stat_id == result.sub_attribute,
        )
    contributions = []
    for source in result.contributions:
        parts = source.source.split(":")
        source_id = (
            parts[2] if parts[0] == "equipment" and len(parts) > 2 else parts[1] if len(parts) > 1 else ""
        )
        contributions.append(
            StatContribution(
                stat_id=source.stat_id,
                source=source.source,
                formula=source.formula,
                value=source.value,
                source_id=source_id,
            )
        )
    return StatBlock(
        values=values,
        main_attribute=result.main_attribute,
        sub_attribute=result.sub_attribute,
        contributions=contributions,
    )
