"""Equipment slots and enhancement-aware stat lines for build cards."""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field, computed_field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.stats import StatModifier, StatUnit, format_percent


class EquipmentSlot(StrEnum):
    """Position occupied by a piece of gear in a character build.

    A build allows at most one piece per position. The two accessory slots can be occupied independently.

    Attributes:
        BODY: `body` corresponds to the SKPORT `bodyEquip` record.
        ARMS: `arms` corresponds to `armEquip`.
        ACCESSORY1: `accessory1` corresponds to `firstAccessory`.
        ACCESSORY2: `accessory2` corresponds to `secondAccessory`.
    """

    BODY = "body"
    ARMS = "arms"
    ACCESSORY1 = "accessory1"
    ACCESSORY2 = "accessory2"


class StatLine(OutputModel):
    """A single visible affix on a piece of equipment.

    A line can combine several properties. Its summary displays the first resolved modifier. Inspect `effects`
    for each individual formula and amount.

    Attributes:
        name: Display label for the property or property group.
        value: First modifier's value at the current level, or `None` when unresolved.
        unit: Unit for `value`, defaulting to an unqualified number.
        level: Current enhancement level of this line, with zero for an unenhanced line.
        max_level: Highest level supported by all resolved modifiers, defaulting to 3.
        stat_ids: Property IDs represented by this line, including identifiable unresolved properties.
        formula: First resolved modifier's formula, empty when unavailable.
        icon: Image candidates for the affix, if supplied.
        effects: All resolved [StatModifier][skport.games.endfield.models.stats.StatModifier] entries
            represented by the line.
    """

    name: str = ""
    value: float | None = None
    unit: StatUnit = StatUnit.NUMBER
    level: int = Field(default=0, ge=0)
    max_level: int = Field(default=3, ge=0)
    stat_ids: list[int] = Field(default_factory=list)
    formula: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    effects: list[StatModifier] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def display(self) -> str | None:
        """Format the first visible value for this affix.

        Returns:
            Percentage text for a fraction, a number followed by `×` for a factor, plain numeric text for
            other units, or `None` for an unresolved value. Model dumps include this field.
        """
        if self.value is None:
            return None
        if self.unit is StatUnit.FRACTION:
            return format_percent(self.value)
        if self.unit is StatUnit.FACTOR:
            return f"{self.value:g}×"
        return f"{self.value:g}"


class Equipment(OutputModel):
    """An equipped item with observed upgrades and optional canonical data.

    The character parser omits empty positions. It can retain an item's name, slot, defense or enhancement
    levels when canonical effects are unavailable.

    Attributes:
        slot: Occupied [EquipmentSlot][skport.games.endfield.models.equipment.EquipmentSlot] within the build.
        id: SKPORT gear ID from the item definition or equipped record.
        template_id: Positive canonical Enka item ID when resolved.
        name: Localized gear name from SKPORT.
        rarity: Rarity number parsed from the service key, defaulting to zero.
        suit_id: Canonical set ID for resolved gear or the SKPORT suit ID otherwise.
        suit_name: Set name supplied by SKPORT, if present.
        icon: Item artwork candidates for this piece.
        defense: Base defense from `baseAttrValue`, or `None` when missing.
        stat_lines: Visible affixes in slot order. Each may affect several properties.
        enhance_count: Sum of all observed enhancement levels for the piece.
        max_enhance: Sum of the resolved affixes' maximum levels, or `None` when unresolved.
    """

    slot: EquipmentSlot
    id: str = ""
    template_id: int | None = Field(default=None, gt=0)
    name: str = ""
    rarity: int = Field(default=0, ge=0)
    suit_id: int | str | None = None
    suit_name: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    defense: float | None = None
    stat_lines: list[StatLine] = Field(default_factory=list)
    enhance_count: int = Field(default=0, ge=0)
    max_enhance: int | None = Field(default=None, ge=0)
