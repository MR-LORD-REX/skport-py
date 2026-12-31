"""Inputs and diagnostic outputs shared by resolution and calculation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ResolvedEquipment:
    """Tie an equipped SKPORT item to its Enka modifiers for calculation.

    Attributes:
        slot: Character response key such as `bodyEquip` or `firstAccessory`.
        item_id: Numeric ID of the selected Enka equipment template.
        record: Template row including its ordered `AttrModifiers`.
        enhancements: String slot numbers mapped to observed enhancement counts.
        modifier_slots: Enhancement slot for each modifier in order. Zero selects
            the first curve value for base defense. Combined lines share a slot.
        raw: Original piece data, empty when no source record was supplied.
    """

    slot: str
    item_id: int
    record: dict[str, Any]
    enhancements: dict[str, int]
    modifier_slots: tuple[int, ...]
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ResolvedCharacter:
    """Collect one operator's matched records from a single asset snapshot.

    [resolve_character][skport.games.endfield.resolve.resolver.resolve_character] prepares this
    input for the static calculator. The dataclass is frozen but references the source mappings.

    Attributes:
        avatar_id: Numeric ID of the avatar used for all stat calculations.
        avatar: Enka avatar row containing level curves, attributes and talent data.
        raw: Original SKPORT character record, including observed progression.
        weapon_id: Matched weapon template ID, or `None` for an absent weapon.
        weapon: Weapon template row, or `None` for an absent weapon.
        equipment: Matched pieces in the resolver's slot order. Empty slots are omitted.
        weapon_skill_levels: Effective levels aligned with the template's skill list.
        gem_template_id: Matched essence template ID, if essence metadata was present.
        gem_terms: Ordered pairs of canonical term IDs and observed point costs.
        revision: Asset revision supplied by the caller, empty when unspecified.
        warnings: Notices about equivalent matches retained for diagnostics.
        display_avatar_id: Variant identified from equivalent unlock nodes, when known.
        attribute_nodes: Attribute node IDs translated to the calculation avatar.
    """

    avatar_id: int
    avatar: dict[str, Any]
    raw: dict[str, Any]
    weapon_id: int | None = None
    weapon: dict[str, Any] | None = None
    equipment: tuple[ResolvedEquipment, ...] = ()
    weapon_skill_levels: tuple[int, ...] = ()
    gem_template_id: int | None = None
    gem_terms: tuple[tuple[int, int], ...] = ()
    revision: str = ""
    warnings: tuple[str, ...] = ()
    display_avatar_id: int | None = None
    attribute_nodes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Contribution:
    """Record one input to a stat formula before aggregation and rounding.

    Attributes:
        stat_id: Property ID after converting main and secondary attribute references.
        value: Amount passed to the named formula stage.
        formula: Stage such as `BaseAddition` or `BaseFinalMultiplier`.
        source: Origin assigned by the caller, such as a skill or a derived bonus.
        original_stat_id: Input property ID before substitution, if recorded.
    """

    stat_id: int
    value: float
    formula: str
    source: str
    original_stat_id: int | None = None


@dataclass(frozen=True, slots=True)
class CalculationResult:
    """Hold a static sheet and the evidence used to calculate it.

    The client converts this record into a [StatBlock][skport.games.endfield.models.stats.StatBlock]
    with display labels and icons.

    Attributes:
        values: Final amounts keyed by numeric property ID. Flat values are floored.
        units: Presentation unit per property, including `number` for unknown IDs.
        contributions: Individual modifier inputs in application order.
        main_attribute: Property ID used for the main attribute attack bonus.
        sub_attribute: Property ID used for the secondary attribute attack bonus.
        warnings: Notices passed through from the resolved loadout.
    """

    values: dict[int, float | int]
    units: dict[int, str]
    contributions: tuple[Contribution, ...]
    main_attribute: int
    sub_attribute: int
    warnings: tuple[str, ...] = ()
