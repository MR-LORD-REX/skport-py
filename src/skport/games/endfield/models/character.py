"""Character summaries and resolved builds independent of card templates."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import Field, model_validator

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.equipment import Equipment
from skport.games.endfield.models.equipment_set import EquipmentSet
from skport.games.endfield.models.identity import CharacterIdentity, PlayerIdentity
from skport.games.endfield.models.images import CharacterImages, SemanticLabel
from skport.games.endfield.models.item import ItemSummary
from skport.games.endfield.models.skills import Skill
from skport.games.endfield.models.stats import StatBlock, StatModifier
from skport.games.endfield.models.talents import TalentTree
from skport.games.endfield.models.weapon import Weapon


class BuildStatus(StrEnum):
    """Completeness of a normalized character build.

    Check [CalculationState][skport.games.endfield.models.character.CalculationState] separately to determine
    whether stats were requested.

    Attributes:
        COMPLETE: `complete` means canonical resolution succeeded and any requested stat calculation produced
            a result.
        PARTIAL: `partial` means the build lacks canonical resolution or a requested calculation. Inspect
            `issues` for details.
    """

    COMPLETE = "complete"
    PARTIAL = "partial"


class CalculationState(StrEnum):
    """Status of the optional static calculation for a character build.

    Attributes:
        CALCULATED: `calculated` requires an accompanying stat block.
        UNAVAILABLE: `unavailable` indicates that a requested calculation could not produce stats.
        NOT_REQUESTED: `not_requested` indicates that calculation was disabled or no request was recorded.
    """

    CALCULATED = "calculated"
    UNAVAILABLE = "unavailable"
    NOT_REQUESTED = "not_requested"


class CharacterSummary(OutputModel):
    """Identity, progression and display metadata shared by character builds.

    These fields are inherited by [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]. The
    available operator data can still support a roster view when canonical game data is unavailable.

    Attributes:
        identity: SKPORT character ID and any resolved Enka template and display IDs.
        name: Localized character name from the game record.
        level: Current character level, at least 1.
        max_level: Positive level cap, defaulting to 90. It does not constrain `level`.
        evolution: Current evolution phase from `evolvePhase`.
        potential: Unlocked potential level.
        rarity: Numeric suffix of the rarity key, or zero when unrecognized.
        element: Element key, localized label and available artwork.
        profession: Profession key, localized label and available artwork.
        weapon_type: Weapon class the operator uses.
        images: Independent avatar, portrait, half-body and splash artwork.
        showcase_index: Optional nonnegative showcase position. The build parser leaves it unset. Use the
            card's `showcase_ids` for configured order.
    """

    identity: CharacterIdentity
    name: str = ""
    level: int = Field(default=1, ge=1)
    max_level: int = Field(default=90, ge=1)
    evolution: int = Field(default=0, ge=0)
    potential: int = Field(default=0, ge=0)
    rarity: int = Field(default=0, ge=0)
    element: SemanticLabel = Field(default_factory=SemanticLabel)
    profession: SemanticLabel = Field(default_factory=SemanticLabel)
    weapon_type: SemanticLabel = Field(default_factory=SemanticLabel)
    images: CharacterImages = Field(default_factory=CharacterImages)
    showcase_index: int | None = Field(default=None, ge=0)


class CharacterBuild(CharacterSummary):
    """A character's loadout and optional calculated stats.

    The character methods and player cards return builds with the progression and artwork fields of
    [CharacterSummary][skport.games.endfield.models.character.CharacterSummary]. A `complete` build can have
    `stats=None` when calculation was disabled. Check `calculation_state` and `issues` before displaying a
    stat sheet.

    Attributes:
        owner: Player and role associated with the build, if supplied.
        stats: Calculated [StatBlock][skport.games.endfield.models.stats.StatBlock], or `None` when skipped or
            unavailable.
        skills: Character skills with levels and descriptions in source order.
        talents: Talent nodes, unlock evidence and potential tiers.
        equipment: Equipped pieces. Each occupied slot occurs at most once.
        equipment_sets: Sets represented by equipped pieces, including inactive sets.
        weapon: Equipped weapon and any attached essence, or `None` when absent.
        tactical_item: Tactical item metadata, when the source provides a definition.
        set_effects: Static modifiers collected from active equipment sets.
        asset_revision: Revision of the Enka snapshot used during assembly, if available.
        locale: Language code used for the build's localized data.
        status: [BuildStatus][skport.games.endfield.models.character.BuildStatus] describing canonical
            resolution and any requested calculation.
        calculation_state: Whether stats were calculated, unavailable or skipped.
        issues: Details of missing assets, mapping problems or canonical aliases.
        source_fields: Remaining source attributes after excluding character metadata, weapon, gear and
            tactical item objects.
    """

    owner: PlayerIdentity | None = None
    stats: StatBlock | None = None
    skills: list[Skill] = Field(default_factory=list)
    talents: TalentTree = Field(default_factory=TalentTree)
    equipment: list[Equipment] = Field(default_factory=list)
    equipment_sets: list[EquipmentSet] = Field(default_factory=list)
    weapon: Weapon | None = None
    tactical_item: ItemSummary | None = None
    set_effects: list[StatModifier] = Field(default_factory=list)
    asset_revision: str | None = None
    locale: str = "en"
    status: BuildStatus = BuildStatus.PARTIAL
    calculation_state: CalculationState = CalculationState.NOT_REQUESTED
    issues: list[ModelIssue] = Field(default_factory=list)
    source_fields: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_equipment_slots(self) -> CharacterBuild:
        """Check consistency after validating the build fields.

        Returns:
            The validated [CharacterBuild][skport.games.endfield.models.character.CharacterBuild].
            Empty gear slots are allowed.

        Raises:
            ValueError: Two equipped pieces share a slot or a calculated build lacks a stat block.
        """
        slots = [piece.slot for piece in self.equipment]
        if len(slots) != len(set(slots)):
            raise ValueError("each equipment slot can contain only one piece")
        if self.calculation_state is CalculationState.CALCULATED and self.stats is None:
            raise ValueError("a calculated build must include statistics")
        return self
