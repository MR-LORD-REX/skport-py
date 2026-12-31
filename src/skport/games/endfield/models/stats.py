"""Explicit stat units, formula inputs, and calculated property output."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import Field, computed_field, model_validator

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks


class StatUnit(StrEnum):
    """Presentation units for stat values, modifiers and equipment lines.

    The builder selects units by property ID and formula. A fraction may exceed one.

    Attributes:
        FLAT: `flat` denotes a flat quantity, such as HP or Strength.
        FRACTION: `fraction` stores ratios such as `0.05`, displayed as `5.0%`.
        FACTOR: `factor` denotes a multiplier, displayed with a trailing multiplication sign.
        NUMBER: `number` is a scalar without additional unit formatting.
    """

    FLAT = "flat"
    FRACTION = "fraction"
    FACTOR = "factor"
    NUMBER = "number"


def format_percent(value: float, places: int = 1) -> str:
    """Format a fraction as a percentage with decimal half-up rounding.

    Args:
        value: Fraction to scale by 100. Values above one are allowed.
        places: Number of decimal places to display, from 0 through 12. Defaults to 1.

    Returns:
        A string with the requested precision and a trailing percent sign.

    Raises:
        ValueError: The requested precision is outside the supported range.

    Examples:
        >>> from skport.games.endfield.models import format_percent
        >>> format_percent(0.0005)
        '0.1%'
        >>> format_percent(1.892, places=2)
        '189.20%'
    """
    if places < 0 or places > 12:
        raise ValueError("percent precision must be between zero and twelve")
    quantum = Decimal(1).scaleb(-places)
    amount = (Decimal(str(value)) * 100).quantize(quantum, rounding=ROUND_HALF_UP)
    return f"{amount:.{places}f}%"


class StatModifier(OutputModel):
    """Static property effect declared by gear, a skill or a talent.

    Interpret the amount with its formula. For example, `BaseMultiplier` contributes a fraction even if the
    resulting property is a flat amount.

    Attributes:
        id: Target property ID after any available main or sub-attribute substitution.
        formula: Calculation stage or operation, such as `BaseAddition` or `BaseMultiplier`.
        value: Input amount for this effect at the relevant level.
        unit: Presentation unit of the input amount.
    """

    id: int
    formula: str
    value: float
    unit: StatUnit = StatUnit.NUMBER


class StatValue(OutputModel):
    """One final property in a calculated stat block.

    The numeric value remains in its original unit. The computed `display` field provides text for a card or
    report and is included in serialization.

    Attributes:
        id: Numeric property identifier matching its key in `StatBlock.values`.
        value: Calculated amount, expressed in the declared unit.
        unit: [StatUnit][skport.games.endfield.models.stats.StatUnit] specifying how to interpret and format
            the amount.
        name: Localized label or fallback name for the property.
        icon: Artwork links when the property has an associated icon.
        is_main: Whether this property is the operator's main attribute.
        is_sub: Whether this property is the operator's secondary attribute.
    """

    id: int
    value: float
    unit: StatUnit = StatUnit.NUMBER
    name: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    is_main: bool = False
    is_sub: bool = False

    @computed_field  # type: ignore[prop-decorator]
    @property
    def display(self) -> str:
        """Format the current value using its declared unit.

        Returns:
            Percentage text for fractions, a number followed by `×` for factors, or a plain numeric string for
            flat amounts and other numbers.
        """
        if self.unit is StatUnit.FRACTION:
            return format_percent(self.value)
        if self.unit is StatUnit.FACTOR:
            return f"{self.value:g}×"
        return f"{self.value:g}"


class StatContribution(OutputModel):
    """One formula input recorded during calculation of a stat block.

    A property can receive additions, ratios and factors at different stages. Read the formula alongside each
    amount to trace the calculation.

    Attributes:
        stat_id: Numeric ID of the property receiving the contribution.
        source: Calculation source label, including any component or slot details.
        formula: Operation used to apply this contribution.
        value: Numeric input before combination with other contributions.
        source_id: Identifier extracted from the source label, or an empty string when absent.
    """

    stat_id: int
    source: str
    formula: str
    value: float
    source_id: str = ""


_STAT_NAMES = {
    "hp": 1,
    "attack": 2,
    "atk": 2,
    "defense": 3,
    "def": 3,
    "critical_rate": 9,
    "crit_rate": 9,
    "critical_damage": 10,
    "crit_damage": 10,
    "strength": 39,
    "agility": 40,
    "intellect": 41,
    "will": 42,
    "ultimate_gain": 44,
    "physical_damage": 50,
    "heat_damage": 51,
    "electric_damage": 52,
    "cryo_damage": 53,
    "nature_damage": 54,
    "ether_damage": 55,
    "arts_intensity": 87,
}


class StatBlock(OutputModel):
    """Calculated character properties and the inputs behind them.

    Use `values` to distinguish missing properties from zero and to access unfamiliar property IDs.
    Convenience properties return zero for absent stats. JSON converts the numeric dictionary keys to strings.

    Attributes:
        values: Map from property ID to [StatValue][skport.games.endfield.models.stats.StatValue]. Each key
            must equal the value's `id`.
        main_attribute: Property ID of the operator's main attribute, when resolved.
        sub_attribute: Property ID of the secondary attribute, when resolved.
        contributions: Formula inputs in calculation order, with source and target information.

    Examples:
        >>> from skport.games.endfield.models import StatBlock, StatValue, StatUnit
        >>> rate = StatValue(id=9, value=0.125, unit=StatUnit.FRACTION)
        >>> stats = StatBlock(values={9: rate})
        >>> stats.percent("critical rate")
        '12.5%'
        >>> stats.hp
        0
    """

    values: dict[int, StatValue] = Field(default_factory=dict)
    main_attribute: int | None = None
    sub_attribute: int | None = None
    contributions: list[StatContribution] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_property_keys(self) -> StatBlock:
        """Verify the ID of each stored property after field validation.

        Returns:
            The validated [StatBlock][skport.games.endfield.models.stats.StatBlock].

        Raises:
            ValueError: A key in `values` differs from its property ID.
        """
        if any(property_id != stat.id for property_id, stat in self.values.items()):
            raise ValueError("stat dictionary keys must match property IDs")
        return self

    def value(self, property_id: int) -> float:
        """Look up a raw stat without applying display formatting.

        Args:
            property_id: Numeric property ID to look up in `values`.

        Returns:
            The stored float, or `0.0` if the property is absent.
        """
        stat = self.values.get(property_id)
        return stat.value if stat is not None else 0.0

    def percent(self, property_id: int | str, places: int = 1) -> str:
        """Format a fractional stat by ID or supported English name.

        Args:
            property_id: Numeric ID, decimal ID string or known name such as `critical_rate`, `crit_rate` or
                `ultimate_gain`. Names ignore case and surrounding whitespace. Spaces become underscores.
            places: Decimal precision from 0 through 12, defaulting to 1.

        Returns:
            Percentage text using the rounding rules of
            [format_percent][skport.games.endfield.models.stats.format_percent].

        Raises:
            KeyError: The property is missing. Unknown names look up the sentinel ID `-1`.
            ValueError: The unit is not `fraction` or the precision is out of range.
        """
        if isinstance(property_id, str):
            key = property_id.strip().casefold().replace(" ", "_")
            property_id = int(key) if key.isdecimal() else _STAT_NAMES.get(key, -1)
        stat = self.values.get(property_id)
        if stat is None:
            raise KeyError(property_id)
        if stat.unit is not StatUnit.FRACTION:
            raise ValueError("percent formatting requires a fraction property")
        return format_percent(stat.value, places)

    @property
    def hp(self) -> int:
        """Return HP (property 1) as an integer, or zero when absent."""
        return int(self.value(1))

    @property
    def attack(self) -> int:
        """Return attack (property 2) as an integer, or zero when absent."""
        return int(self.value(2))

    @property
    def defense(self) -> int:
        """Return defense (property 3) as an integer, or zero when absent."""
        return int(self.value(3))

    @property
    def strength(self) -> int:
        """Return Strength (property 39) as an integer, or zero when absent."""
        return int(self.value(39))

    @property
    def agility(self) -> int:
        """Return Agility (property 40) as an integer, or zero when absent."""
        return int(self.value(40))

    @property
    def intellect(self) -> int:
        """Return Intellect (property 41) as an integer, or zero when absent."""
        return int(self.value(41))

    @property
    def will(self) -> int:
        """Return Will (property 42) as an integer, or zero when absent."""
        return int(self.value(42))

    @property
    def critical_rate(self) -> float:
        """Return the critical rate fraction (property 9), or `0.0` when absent."""
        return self.value(9)

    @property
    def critical_damage(self) -> float:
        """Return the critical damage fraction (property 10), or `0.0` when absent."""
        return self.value(10)

    @property
    def arts_intensity(self) -> int:
        """Return Arts Intensity (property 87) as an integer, or zero when absent."""
        return int(self.value(87))
