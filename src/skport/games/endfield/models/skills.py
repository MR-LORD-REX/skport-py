"""Observed skill levels and display-ready canonical effects."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks, SemanticLabel
from skport.games.endfield.models.stats import StatModifier


class SkillForm(OutputModel):
    """An alternate form listed for a character skill.

    The containing [Skill][skport.games.endfield.models.skills.Skill] keeps forms in source order. Each form
    has its own description parameters.

    Attributes:
        name: Name of the form in the requested language.
        description: Display text after substituting available form parameters.
        params: Source parameter values used in this form's description.
    """

    name: str = ""
    description: str = ""
    params: dict[str, Any] = Field(default_factory=dict)


class Skill(OutputModel):
    """An operator or weapon skill with its effective level and display data.

    For weapon skills, `level` is the observed or derived total. The parser exposes `base_level` and
    `bonus_level` together only when the split agrees with available weapon and essence data.

    Attributes:
        id: SKPORT character skill ID or, for a weapon, the resolved skill ID or source key.
        key: Canonical character skill key when resolved, or a weapon skill's source key.
        name: Localized skill name.
        type: Skill classification for character skills, when available.
        icon: Skill icon links, including available canonical artwork.
        level: Current effective level. A missing character skill level is represented by zero.
        max_level: Reported level cap. The model defaults to 12 and the weapon parser falls back to 9.
        tag_id: Weapon skill tag used to match essence terms, when known.
        base_level: Level from weapon refinement and breakthrough before essence points, if established.
        bonus_level: Applied essence levels above the base, or `None` if the split is unknown.
        description: Display text with available description parameters substituted.
        params: Parameters used for this level, including applicable level-specific overrides.
        effects: Static modifiers available for this skill at its effective level.
        forms: Alternative character skill forms and their own parameters.
        raw_description: Original character skill description before substituting values.
        level_params: Source description parameters keyed by level for character skills.
    """

    id: str = ""
    key: str = ""
    name: str = ""
    type: SemanticLabel | None = None
    icon: ImageLinks = Field(default_factory=ImageLinks)
    level: int = Field(default=0, ge=0)
    max_level: int = Field(default=12, ge=0)
    # Weapon display provenance: unlock/refinement base plus applied essence bonus.
    # Ordinary skills and incomplete assets leave the optional split unknown.
    tag_id: int | str | None = None
    base_level: int | None = Field(default=None, ge=0)
    bonus_level: int | None = Field(default=None, ge=0)
    description: str = ""
    params: dict[str, Any] = Field(default_factory=dict)
    effects: list[StatModifier] = Field(default_factory=list)
    forms: list[SkillForm] = Field(default_factory=list)
    raw_description: str = ""
    level_params: dict[str, Any] = Field(default_factory=dict)
