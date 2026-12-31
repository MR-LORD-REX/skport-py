"""Published operator stats and skill metrics for reference cards."""

from __future__ import annotations

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.wiki import (
    WikiBlock,
    WikiCellSource,
    WikiEntry,
    WikiField,
    WikiSummary,
    WikiTag,
)


class WikiPublishedValue(OutputModel):
    """One published stat or skill metric read from a wiki table.

    The original text is always retained. A cell containing a single recognized measurement also exposes its
    numeric value and optional unit. For example, `15%` yields `value=15` and `unit="%"`.

    Attributes:
        label: Display label from the row's first column.
        text: Readable cell text before numeric interpretation.
        source: [WikiCellSource][skport.games.endfield.models.wiki.WikiCellSource] identifying the article,
            table, row and column.
        key: Normalized attribute key, such as `strength` or `base_hp`, for recognized stats. Skill metrics
            leave it unset.
        value: Single parsed integer or float, or `None` for expressions and other unrecognized text.
        unit: `%` for percentages, `s` for recognized time units, or `None` for values without a recognized
            unit.
    """

    label: str
    text: str
    source: WikiCellSource
    key: str | None = None
    value: int | float | None = None
    unit: str | None = None


class WikiStatSnapshot(OutputModel):
    """Published base attributes for one operator level.

    When overview and detail tables disagree, the overview supplies the primary value. The conflicting detail
    remains in `alternatives` and the reference carries a `wiki_stat_disagreement` issue.

    Attributes:
        level: Positive operator level identified by the table column or entry title.
        values: Recognized [WikiPublishedValue][skport.games.endfield.models.wiki_operator.WikiPublishedValue]
            records for this level.
        alternatives: Conflicting detail readings grouped by normalized attribute key.
    """

    level: int = Field(ge=1)
    values: list[WikiPublishedValue] = Field(default_factory=list)
    alternatives: dict[str, list[WikiPublishedValue]] = Field(default_factory=dict)


class WikiSkillRank(OutputModel):
    """Published measurements for one rank or mastery column.

    A mastery tier and an ordinary rank can have the same number. Use the pair `rank` and `mastery` to
    distinguish them.

    Attributes:
        label: Original heading of the recognized column.
        rank: Positive rank number or mastery tier, including converted Roman numerals.
        mastery: Whether the heading denotes mastery.
        values: Published metrics for this rank, excluding cost rows.
    """

    label: str
    rank: int = Field(ge=1)
    mastery: bool = False
    values: list[WikiPublishedValue] = Field(default_factory=list)


class WikiSkillReference(OutputModel):
    """One operator skill or form from a wiki combat-skills tab.

    The rank list comes from recognized table columns in the tab's body. An untranslated or incomplete tab can
    have no recognized ranks.

    Attributes:
        id: Tab identifier within the section.
        section_id: Widget ID containing this skill tab.
        name: Published skill name or tab title.
        kind: Skill classification from the tab introduction.
        description: Plain text of the introduction.
        icon: Tab icon when available.
        intro_blocks: Structured introduction preserving inline content.
        ranks: Distinct rank and mastery columns in first-seen order.
    """

    id: str
    section_id: str
    name: str
    kind: str = ""
    description: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    intro_blocks: list[WikiBlock] = Field(default_factory=list)
    ranks: list[WikiSkillRank] = Field(default_factory=list)


class WikiOperatorReference(OutputModel):
    """Published operator data returned by `wiki_operator()`.

    The reference describes one wiki article and language. Use
    [CharacterBuild][skport.games.endfield.models.character.CharacterBuild] for a player's equipped weapon,
    earned progression and calculated stats.

    Attributes:
        summary: Source article metadata, including the language of the article used.
        requested_locale: Originally requested language, even if a fallback article supplied the results.
        illustration: Article artwork or its cover fallback.
        rarity: Positive rarity number from a recognized rarity facet.
        element: Published element tag, if present.
        profession: Published profession tag, if present.
        weapon_type: Weapon-class tag from the article's filters.
        faction: Affiliation tag from the article's filters.
        quote: Recognized opening quote from the brief.
        bio: Remaining biographical description.
        info_fields: Labeled overview values preserved in article order.
        stats: [WikiStatSnapshot][skport.games.endfield.models.wiki_operator.WikiStatSnapshot] entries ordered
            by increasing level.
        skills: Recognized combat skill tabs and their published rank metrics.
        lore: Entries from recognized profile sections.
        issues: Article diagnostics, missing stats or skill ranks, and conflicting readings.
    """

    summary: WikiSummary
    requested_locale: str | None = None
    illustration: ImageLinks = Field(default_factory=ImageLinks)
    rarity: int | None = Field(default=None, ge=1)
    element: WikiTag | None = None
    profession: WikiTag | None = None
    weapon_type: WikiTag | None = None
    faction: WikiTag | None = None
    quote: str = ""
    bio: str = ""
    info_fields: list[WikiField] = Field(default_factory=list)
    stats: list[WikiStatSnapshot] = Field(default_factory=list)
    skills: list[WikiSkillReference] = Field(default_factory=list)
    lore: list[WikiEntry] = Field(default_factory=list)
    issues: list[ModelIssue] = Field(default_factory=list)
