"""Weapon progression, essence terms and stat-bearing skill effects."""

from __future__ import annotations

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.skills import Skill
from skport.games.endfield.models.stats import StatModifier


class GemTerm(OutputModel):
    """One term on a weapon essence.

    Terms with the same resolved tag can jointly supply points toward a weapon skill.

    Attributes:
        id: SKPORT term ID within the observed essence.
        name: Localized name of the term.
        tag_id: Canonical tag ID linking this term to a weapon skill, if matched.
        points: Nonnegative skill points from the observed term's `cost`.
        icon: SKPORT term artwork and any resolved Enka tag icon.
    """

    id: str = ""
    name: str = ""
    tag_id: int | str | None = None
    points: int = Field(default=0, ge=0)
    icon: ImageLinks = Field(default_factory=ImageLinks)


class Gem(OutputModel):
    """Essence equipped on a weapon, including its individual terms.

    The weapon parser creates this record when the service includes a gem definition.

    Attributes:
        id: SKPORT identifier for the equipped essence.
        template_id: Canonical gem template ID where resolved, otherwise the source template ID.
        name: Localized essence name.
        rarity: Numeric rarity parsed from the template suffix when available.
        icon: Observed essence icon and any available badge artwork.
        base_icon: Underlying template icon from Enka, if resolved.
        terms: Observed [GemTerm][skport.games.endfield.models.weapon.GemTerm] entries in socket order.
    """

    id: str = ""
    template_id: int | str | None = None
    name: str = ""
    rarity: int | None = Field(default=None, ge=0)
    icon: ImageLinks = Field(default_factory=ImageLinks)
    base_icon: ImageLinks = Field(default_factory=ImageLinks)
    terms: list[GemTerm] = Field(default_factory=list)


class Weapon(OutputModel):
    """Weapon equipped by a character, with progression, skills and optional essence.

    Resolved game data can add a base attack and static skill effects. Partial builds keep observed levels and
    names even when those values cannot be calculated.

    Attributes:
        id: SKPORT weapon definition ID.
        template_id: Positive Enka weapon ID when resolved.
        str_id: Identifier derived from the canonical weapon icon filename when available.
        name: Localized weapon name.
        level: Weapon level, at least 1.
        refinement: Refinement level used when deriving skill levels.
        breakthrough: Breakthrough level used for skill unlocks.
        rarity: Number parsed from the rarity key, defaulting to zero.
        base_attack: Level-curve attack before skill effects, or `None` without a matching curve entry.
        images: SKPORT and canonical image candidates for the weapon.
        skills: Weapon skills in resolved order where available, with effective levels.
        effects: Static modifiers collected from all resolved weapon skills.
        gem: Equipped [Gem][skport.games.endfield.models.weapon.Gem], or `None` when no essence definition is
            available.
    """

    id: str = ""
    template_id: int | None = Field(default=None, gt=0)
    str_id: str | None = None
    name: str = ""
    level: int = Field(default=1, ge=1)
    refinement: int = Field(default=0, ge=0)
    breakthrough: int = Field(default=0, ge=0)
    rarity: int = Field(default=0, ge=0)
    base_attack: float | None = None
    images: ImageLinks = Field(default_factory=ImageLinks)
    skills: list[Skill] = Field(default_factory=list)
    effects: list[StatModifier] = Field(default_factory=list)
    gem: Gem | None = None
