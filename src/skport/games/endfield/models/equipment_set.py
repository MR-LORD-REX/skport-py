"""Equipment set summaries shared by build and comparison card layouts."""

from __future__ import annotations

from pydantic import Field, computed_field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.stats import StatModifier


class EquipmentSet(OutputModel):
    """Summary of one set represented in a character's equipped gear.

    The build retains each represented set, including sets below the activation threshold.
    `CharacterBuild.set_effects` collects declared static effects only from active sets.

    Attributes:
        id: SKPORT set ID when supplied.
        template_id: Enka suit ID used to look up canonical set data, if known.
        name: SKPORT set name with a canonical localized fallback.
        pieces: Number of equipped pieces assigned to this set.
        required_pieces: Minimum piece count for activation, positive and defaulting to 3.
        icon: Available SKPORT and Enka set artwork.
        description: Display text of the set skill with available parameters applied.
        effects: Declared static modifiers, independent of the current piece count.
    """

    id: str = ""
    template_id: str | None = None
    name: str = ""
    pieces: int = Field(default=0, ge=0)
    required_pieces: int = Field(default=3, ge=1)
    icon: ImageLinks = Field(default_factory=ImageLinks)
    description: str = ""
    effects: list[StatModifier] = Field(default_factory=list)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def active(self) -> bool:
        """Return whether the equipped count reaches the activation threshold.

        This computed boolean is included in model dumps and changes with `pieces` and `required_pieces`.
        """
        return self.pieces >= self.required_pieces
