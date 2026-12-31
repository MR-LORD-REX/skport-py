"""Order-independent property aggregation with explicit formula stages."""

from __future__ import annotations

import math
from dataclasses import dataclass

from skport.errors import ConfigError, UnsupportedFormula
from skport.games.endfield.calc.types import Contribution

FLAT_STATS = frozenset({1, 2, 3, 39, 40, 41, 42, 87})
"""Property IDs floored to whole units in the output sheet."""
FRACTION_STATS = frozenset(
    {
        9,
        10,
        17,
        19,
        28,
        29,
        30,
        32,
        33,
        35,
        36,
        37,
        38,
        43,
        44,
        50,
        51,
        52,
        53,
        54,
        55,
        56,
        57,
        58,
        59,
        61,
        64,
        65,
        66,
        67,
        68,
        69,
        70,
        71,
        72,
        73,
        74,
        75,
        88,
        89,
    }
)
"""Property IDs stored as fractions and displayed as percentages."""
FACTOR_STATS = frozenset(
    {4, 5, 6, 7, 13, 14, 15, 16, 23, 24, 25, 26, 27, 31, 47, 48, 49, 60, 80, 81, 82, 83, 84, 85, 86}
)
"""Multiplicative properties with a neutral base of one when a modifier exists."""
FORMULAS = frozenset(
    {"BaseAddition", "BaseMultiplier", "BaseFinalAddition", "BaseFinalMultiplier", "Addition"}
)
"""Accepted formula stages for a stat contribution."""


def stat_unit(stat_id: int) -> str:
    """Look up the display unit for a property without inspecting its magnitude.

    Args:
        stat_id: Numeric Enka property ID.

    Returns:
        One of `flat`, `fraction` or `factor`, with `number` as the fallback.
    """
    if stat_id in FLAT_STATS:
        return "flat"
    if stat_id in FRACTION_STATS:
        return "fraction"
    if stat_id in FACTOR_STATS:
        return "factor"
    return "number"


@dataclass(slots=True)
class _Property:
    base: float = 0.0
    ratio: float = 0.0
    final_addition: float = 0.0
    final_factor: float = 1.0
    addition: float = 0.0
    has_base: bool = False

    def total(self, neutral: float) -> float:
        base = self.base if self.has_base else neutral
        return (base * (1 + self.ratio) + self.final_addition) * self.final_factor + self.addition


class StatSheet:
    """Accumulate static modifiers before deriving and rounding operator stats.

    Add contributions with a source label. Read intermediate totals with `value()`
    or obtain the final sorted map with `output()`.

    Attributes:
        main: Property ID substituted for the main attribute placeholder.
        secondary: Property ID substituted for the secondary attribute placeholder.
        properties: Per-property formula accumulators populated by `add()`.
        contributions: Ordered diagnostic entries for accepted inputs.
    """

    def __init__(self, main: int, secondary: int) -> None:
        """Start an empty sheet for one operator.

        Args:
            main: Numeric property ID to use for placeholder `10000`.
            secondary: Numeric property ID to use for placeholder `10001`.
        """
        self.main = main
        self.secondary = secondary
        self.properties: dict[int, _Property] = {}
        self.contributions: list[Contribution] = []

    def add(self, stat_id: int | str, value: float, formula: str = "BaseAddition", *, source: str) -> None:
        """Apply a modifier and record its original property and source.

        Args:
            stat_id: Integer or decimal ID string. IDs 10000 and 10001 select the
                main and secondary attributes.
            value: Finite amount for this formula stage.
            formula: `BaseAddition` by default. Other accepted stages are
                `BaseMultiplier`, `BaseFinalAddition`, `BaseFinalMultiplier`
                and `Addition`. Only final multipliers compound by multiplication.
            source: Label to retain in the contribution history.

        Raises:
            UnsupportedFormula: The stage is unknown.
            ConfigError: The amount is infinite or NaN.
            ValueError: The property ID cannot be converted to an integer.
        """
        original = int(stat_id)
        resolved = {10000: self.main, 10001: self.secondary}.get(original, original)
        if formula not in FORMULAS:
            raise UnsupportedFormula(
                f"unsupported stat formula {formula!r}",
                context={"stat_id": resolved, "formula": formula, "source": source},
            )
        amount = float(value)
        if not math.isfinite(amount):
            raise ConfigError("stat contributions must be finite", context={"stat_id": resolved})
        prop = self.properties.setdefault(resolved, _Property())
        if formula == "BaseAddition":
            prop.base += amount
            prop.has_base = True
        elif formula == "BaseMultiplier":
            prop.ratio += amount
        elif formula == "BaseFinalAddition":
            prop.final_addition += amount
        elif formula == "BaseFinalMultiplier":
            prop.final_factor *= amount
        else:
            prop.addition += amount
        self.contributions.append(Contribution(resolved, amount, formula, source, original))

    def value(self, stat_id: int) -> float:
        """Evaluate the current formula stages without rounding.

        Args:
            stat_id: Resolved numeric property ID.

        Returns:
            The current total, or zero for an absent property. A factor with
            modifiers but no explicit base starts at one.
        """
        prop = self.properties.get(stat_id)
        if prop is None:
            return 0.0
        return prop.total(1.0 if stat_id in FACTOR_STATS else 0.0)

    def integer(self, stat_id: int) -> int:
        """Floor a total at a derived-stat boundary.

        Args:
            stat_id: Resolved property ID to evaluate.

        Returns:
            The integer floor after adding a `1e-9` rounding allowance, or zero
            for an absent property.
        """
        return math.floor(self.value(stat_id) + 1e-9)

    def output(self) -> dict[int, float | int]:
        """Evaluate each property in numeric ID order.

        Returns:
            A new mapping of property IDs to amounts. Known flat properties use
            `integer()` and all others retain their unrounded totals.
        """
        return {
            stat: self.integer(stat) if stat in FLAT_STATS else self.value(stat)
            for stat in sorted(self.properties)
        }
