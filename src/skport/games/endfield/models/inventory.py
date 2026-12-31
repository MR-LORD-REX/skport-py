"""Owner inventory organized by item family and service identity."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.item import ItemSummary


class InventoryMetadataSource(OutputModel):
    """Identify the response that supplied one inventory field.

    A name, icon and wiki article ID on the same entry may have different sources or languages.

    Attributes:
        source: `inventory` for a direct value, `owner_card` for a same-role card, or `wiki_catalog` or
            `wiki_batch` for a matched article.
        locale: Language associated with the source, if known.
    """

    source: Literal["inventory", "owner_card", "wiki_catalog", "wiki_batch"]
    locale: str | None = None


class InventoryEntry(ItemSummary):
    """One inventory item with separate ownership, quantity and metadata evidence.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary]. During parsing an explicit
    ownership flag takes precedence. If only a count is available the parser treats a positive count as owned.
    Enrichment can fill display fields independently.

    Attributes:
        owned: Ownership flag, inferred from count if needed, or `None` when unknown.
        count: Nonnegative `ownedCount`, or `None` when no quantity was reported.
        wiki_item_id: Associated wiki article ID, if supplied or identified by enrichment.
        wiki_item_source: Source of the article ID when known.
        name_source: Source of the display name, if present.
        icon_source: Source of the populated icon, if present.
    """

    owned: bool | None = None
    count: int | None = Field(default=None, ge=0)
    wiki_item_id: str | None = None
    wiki_item_source: InventoryMetadataSource | None = None
    name_source: InventoryMetadataSource | None = None
    icon_source: InventoryMetadataSource | None = None


class InventorySkill(OutputModel):
    """One reported skill or form in an operator's inventory record.

    The source skill map can have a key distinct from its embedded `skillId`.

    Attributes:
        id: Skill ID, falling back to the source map key.
        level: Required nonnegative skill level from the inventory.
        form: Service's `skillFormType` value, empty when omitted.
    """

    id: str
    level: int = Field(ge=0)
    form: str = ""


class InventoryOperator(InventoryEntry):
    """An operator entry in the owner's inventory.

    Inherits ownership, quantity, wiki associations and display metadata from
    [InventoryEntry][skport.games.endfield.models.inventory.InventoryEntry]. Progression comes from the
    inventory response.

    Attributes:
        level: Observed operator level, if reported.
        evolution: Observed evolution phase, if reported.
        potential: Observed potential level, if reported.
        gender: Gender identifier on the operator entry, empty if absent.
        skills: Skill records indexed by their original `userSkills` keys.
    """

    level: int | None = Field(default=None, ge=0)
    evolution: int | None = Field(default=None, ge=0)
    potential: int | None = Field(default=None, ge=0)
    gender: str = ""
    skills: dict[str, InventorySkill] = Field(default_factory=dict)


class Inventory(OutputModel):
    """Token owner's inventory from `EndfieldClient.inventory()` in typed mode.

    Each collection is keyed by a game ID within that family. With `enrich=True` the client attempts to fill
    missing display data using the selected role's card and matching wiki articles.

    Attributes:
        game_uid: Endfield role ID as a string, empty when omitted.
        server_id: Server paired with the game role.
        game_level: Account level reported by the inventory service, if available.
        gender: Gender identifier on the game record, empty when omitted.
        operators: Operator IDs mapped to
            [InventoryOperator][skport.games.endfield.models.inventory.InventoryOperator] records with
            progression.
        weapons: Weapon IDs mapped to ownership records.
        equipment: Equipment IDs mapped to ownership records.
        tactical_items: Tactical item IDs mapped to ownership records.
        issues: Lookup failures, identity conflicts or ambiguous matches encountered during enrichment.
    """

    game_uid: str = ""
    server_id: str = ""
    game_level: int | None = Field(default=None, ge=0)
    gender: str = ""
    operators: dict[str, InventoryOperator] = Field(default_factory=dict)
    weapons: dict[str, InventoryEntry] = Field(default_factory=dict)
    equipment: dict[str, InventoryEntry] = Field(default_factory=dict)
    tactical_items: dict[str, InventoryEntry] = Field(default_factory=dict)
    issues: list[ModelIssue] = Field(default_factory=list)
