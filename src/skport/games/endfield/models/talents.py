"""Talent nodes and potential unlocks without flattening distinct properties."""

from __future__ import annotations

from pydantic import Field, computed_field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.stats import StatModifier


class TalentNode(OutputModel):
    """A character talent entry and its current unlock state.

    The parser recognizes earlier tiers of the same named combat or base progression. Attribute nodes require
    an explicit unlock ID.

    Attributes:
        id: SKPORT talent node ID matched against the unlock state.
        name: Localized talent name.
        kind: Node family. The parser uses `attribute`, `combat` or `base`.
        icon: Normal talent artwork, including canonical imagery when available.
        locked_icon: Alternative artwork supplied for the locked state.
        level: Current tier when active, zero for a locked node.
        max_level: Canonical tier of the node, defaulting to 1.
        unlocked: Whether the parser recognized a direct or inferred unlock.
        description: Display text with available parameters applied.
        effects: Canonical attribute modifiers associated with this node.
    """

    id: str
    name: str = ""
    kind: str = "combat"
    icon: ImageLinks = Field(default_factory=ImageLinks)
    locked_icon: ImageLinks = Field(default_factory=ImageLinks)
    level: int = Field(default=0, ge=0)
    max_level: int = Field(default=1, ge=0)
    unlocked: bool = False
    description: str = ""
    effects: list[StatModifier] = Field(default_factory=list)


class Potential(OutputModel):
    """One potential tier in a character's talent tree.

    Tiers can appear before they unlock. Inspect `unlocked` when displaying active effects.

    Attributes:
        level: Potential tier number. The character parser enumerates tiers starting at 1.
        name: Tier label, such as `Potential 1`.
        description: Additional description when provided, empty by default.
        unlocked: Whether the character's observed potential reaches this tier.
        effects: Static modifiers declared for this tier, which can affect multiple stats.
    """

    level: int = Field(ge=0)
    name: str = ""
    description: str = ""
    unlocked: bool = False
    effects: list[StatModifier] = Field(default_factory=list)


class TalentTree(OutputModel):
    """Talent and potential progression in a character build.

    The computed counts and progress cover talent nodes only. Pydantic includes these three computed values in
    model dumps.

    Attributes:
        nodes: Attribute, combat and base talent entries.
        potentials: Potential tiers with their independent unlock flags and effects.
        unlocked_node_ids: Unique IDs reported by the source's attribute and latest-tier lists, sorted by the
            parser.
    """

    nodes: list[TalentNode] = Field(default_factory=list)
    potentials: list[Potential] = Field(default_factory=list)
    unlocked_node_ids: list[str] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def unlocked_count(self) -> int:
        """Count nodes marked unlocked or listed by ID in `unlocked_node_ids`."""
        return sum(node.unlocked or node.id in self.unlocked_node_ids for node in self.nodes)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def total_count(self) -> int:
        """Return the number of talent nodes, excluding potential tiers."""
        return len(self.nodes)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def progress(self) -> float:
        """Return the unlocked fraction of all talent nodes, or `0.0` when the tree has none."""
        return self.unlocked_count / self.total_count if self.total_count else 0.0
