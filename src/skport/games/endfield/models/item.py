"""Small item and medal summaries reusable across card families."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks


class ItemSummary(OutputModel):
    """Shared item metadata for tactical items, rewards, wiki references and draws.

    Subclasses add context such as an owned count or medal level. A summary can carry just an ID when the
    source lacks display data.

    Attributes:
        id: Identifier in the surrounding record's namespace, such as a game item ID or wiki article ID.
        template_id: Canonical item template identifier when supplied.
        name: Display name in the response language, empty if unavailable.
        description: Display text such as an item's active effect.
        rarity: Nonnegative rarity value if known. A missing value can be `None`.
        icon: Image links for the item's icon.
    """

    id: str = ""
    template_id: int | str | None = None
    name: str = ""
    description: str = ""
    rarity: int | None = Field(default=None, ge=0)
    icon: ImageLinks = Field(default_factory=ImageLinks)


class MedalSummary(ItemSummary):
    """Medal shown on a player card or associated with an endgame event.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary]. The inherited `icon` selects a
    plated or reforged image when applicable, falling back to the initial artwork.

    Attributes:
        level: Medal level used to select reforged artwork.
        plated: Whether the source marks the medal as plated.
        slot: Numeric display slot on a card, or `None` when no slot applies.
        initial_icon: Original artwork before reforging or plating.
        plated_icon: Artwork for the plated variant, if published.
        obtained_at: Medal acquisition time in UTC when recorded.
        category: Category identifier supplied in the medal definition.
    """

    level: int = Field(default=0, ge=0)
    plated: bool = False
    slot: int | None = Field(default=None, ge=0)
    initial_icon: ImageLinks = Field(default_factory=ImageLinks)
    plated_icon: ImageLinks = Field(default_factory=ImageLinks)
    obtained_at: datetime | None = None
    category: str | None = None
