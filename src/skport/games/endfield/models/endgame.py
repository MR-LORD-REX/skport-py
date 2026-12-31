"""Event, contract, and team records shared by endgame card families."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.identity import PlayerIdentity
from skport.games.endfield.models.images import CharacterImages, ImageLinks, SemanticLabel
from skport.games.endfield.models.item import ItemSummary, MedalSummary
from skport.games.endfield.models.progress import ResourceMeter


class TeamMember(OutputModel):
    """One participant in a monument or contract run.

    The report parser can supplement a participant with a matching character build by SKPORT ID. The battle
    record takes priority for reported level, rarity and potential.

    Attributes:
        character_id: Opaque SKPORT character ID from the run.
        template_id: Enka avatar ID from a matching build, if available.
        name: Character name from the matched build or battle record.
        level: Operator level for this run, with a roster fallback.
        rarity: Parsed rarity number when a record or matching build supplies it.
        potential: Operator potential level, when known.
        position: Zero-based position in the recorded team.
        element: Element classification from the build or participant.
        profession: Profession classification from the build or participant.
        images: Build artwork where available, using the recorded avatar if supplied.
        evolution: Evolution phase from the participant record, when present.
    """

    character_id: str = ""
    template_id: int | None = None
    name: str = ""
    level: int | None = Field(default=None, ge=0)
    rarity: int | None = Field(default=None, ge=0)
    potential: int | None = Field(default=None, ge=0)
    position: int | None = Field(default=None, ge=0)
    element: SemanticLabel = Field(default_factory=SemanticLabel)
    profession: SemanticLabel = Field(default_factory=SemanticLabel)
    images: CharacterImages = Field(default_factory=CharacterImages)
    evolution: int | None = Field(default=None, ge=0)


class EnemySummary(ItemSummary):
    """An enemy listed for a monument or contract stage.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary], using the stage's enemy ID, name,
    description and image.

    Attributes:
        level: Nonnegative enemy level when supplied.
        ability: Source text describing the enemy's ability, if present.
    """

    level: int | None = Field(default=None, ge=0)
    ability: str | None = None


class StageRun(OutputModel):
    """A recorded monument attempt or contract run.

    A stage can have a clear flag even when the response lacks a detailed run.

    Attributes:
        id: Record identifier, empty if the service omits one.
        duration_seconds: Nonnegative clear duration from `passTs`, in seconds.
        completed_at: UTC timestamp of the record when supplied.
        completed: Run's `isPass` flag with a stage-level fallback where available.
        score: Reported indicator count for scored attempts, if present.
        waves: Number of waves passed when the source provides it.
        is_best: Whether the record explicitly carries the `isBest` flag.
        team: Participants in the original team order.
    """

    id: str = ""
    duration_seconds: float | None = Field(default=None, ge=0)
    completed_at: datetime | None = None
    completed: bool = False
    score: int | None = None
    waves: int | None = Field(default=None, ge=0)
    is_best: bool = False
    team: list[TeamMember] = Field(default_factory=list)


class EventStage(OutputModel):
    """Normal and hard variants of one monument stage.

    Shared stage metadata comes from the normal variant, falling back to the hard variant. Clear flags and
    detailed best records are read independently.

    Attributes:
        id: ID of the variant used for the shared metadata.
        name: Display name of the stage.
        recommended_level: Suggested level for the stage, if supplied.
        enemies: Enemy summaries from the selected variant.
        normal: Normal-mode best [StageRun][skport.games.endfield.models.endgame.StageRun] when available.
        hard: Hard-mode best run when available.
        normal_cleared: Whether the normal variant was marked cleared, defaulting to `False`.
        hard_cleared: Whether the hard variant was marked cleared, defaulting to `False`.
        normal_id: Source identifier for the normal dungeon, when present.
        hard_id: Source identifier for the hard dungeon, when present.
    """

    id: str = ""
    name: str = ""
    recommended_level: int | None = Field(default=None, ge=0)
    enemies: list[EnemySummary] = Field(default_factory=list)
    normal: StageRun | None = None
    hard: StageRun | None = None
    normal_cleared: bool = False
    hard_cleared: bool = False
    normal_id: str | None = None
    hard_id: str | None = None


class MonumentEvent(OutputModel):
    """One monument event group containing its stage pairs and activity window.

    Read individual [EventStage][skport.games.endfield.models.endgame.EventStage] entries for per-difficulty
    clear flags and teams.

    Attributes:
        id: Event group identifier.
        name: Localized event name.
        poster: Event picture supplied by the service.
        medal: Achievement medal metadata when attached to this event.
        rules: Distinct lines of stage descriptions and features, in first-seen order.
        starts_at: Start of the event window in UTC, if known.
        ends_at: End of the event window in UTC, if known.
        is_active: Activity flag reported by SKPORT at the time of the response.
        stages: Paired normal and hard stage records in service order.
    """

    id: str = ""
    name: str = ""
    poster: ImageLinks = Field(default_factory=ImageLinks)
    medal: MedalSummary | None = None
    rules: list[str] = Field(default_factory=list)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    is_active: bool = False
    stages: list[EventStage] = Field(default_factory=list)


class MonumentState(OutputModel):
    """Player progress returned by `EndfieldClient.monument()`.

    Each event preserves its own activity window, medal and stage records.

    Attributes:
        player: Selected player identity.
        events: Monument event groups in response order.
        snapshot_at: UTC save time when the source includes base snapshot data.
        issues: Diagnostics associated with this report, empty by default.
    """

    player: PlayerIdentity
    events: list[MonumentEvent] = Field(default_factory=list)
    snapshot_at: datetime | None = None
    issues: list[ModelIssue] = Field(default_factory=list)


class ContractModifier(OutputModel):
    """An indicator in a Contingency Contract report.

    The detail parser preserves the parameters used to render the description, along with the service's score
    and unlock state.

    Attributes:
        id: Indicator identifier.
        name: Display name of the indicator.
        description: Description after applying available parameters.
        icon: Artwork links for the indicator.
        score: Score assigned to this indicator.
        is_unlocked: Whether the service marks the indicator as unlocked.
        params: Original description parameters.
    """

    id: str = ""
    name: str = ""
    description: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)
    score: int = 0
    is_unlocked: bool = False
    params: dict[str, Any] = Field(default_factory=dict)


class CrisisContract(OutputModel):
    """One Contingency Contract from a summary list or a detailed response.

    A summary can report attempts and a high score even when no run history or detailed dungeon information is
    available.

    Attributes:
        id: Contract identifier from the status record.
        name: Localized contract name.
        poster: Header image with a key-visual fallback.
        medal: Associated achievement medal when present.
        best_score: Highest score recorded in the summary.
        attempts: Total challenges reported by the service.
        missions: Available weekly, indicator and stage mission meters.
        starts_at: UTC start of the contract, when supplied.
        ends_at: UTC gameplay deadline from `gameplayEndAtTs`.
        runs: Detailed history records in the supplied order.
        modifiers: Indicators with their scores and unlock states.
        enemies: Enemies listed in the contract dungeon.
        ends_at_collection: Overall contract deadline from `endAtTs`, separate from the gameplay deadline.
        rules: Display text derived from the dungeon description.
        stage_id: Dungeon ID as a string, or `None` for a missing or blank ID.
        stage_name: Dungeon display name when available.
        stage_recommended_level: Suggested dungeon level, or `None` if absent or not a nonnegative integer.
    """

    id: str = ""
    name: str = ""
    poster: ImageLinks = Field(default_factory=ImageLinks)
    medal: MedalSummary | None = None
    best_score: int = 0
    attempts: int = Field(default=0, ge=0)
    missions: list[ResourceMeter] = Field(default_factory=list)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    runs: list[StageRun] = Field(default_factory=list)
    modifiers: list[ContractModifier] = Field(default_factory=list)
    enemies: list[EnemySummary] = Field(default_factory=list)
    ends_at_collection: datetime | None = None
    rules: str = ""
    stage_id: str | None = None
    stage_name: str = ""
    stage_recommended_level: int | None = Field(default=None, ge=0)


class ContractState(OutputModel):
    """Contract report returned by `EndfieldClient.contract()`.

    The parser accepts an ordered summary list or a single detailed record. It treats the first returned
    contract as current without comparing dates.

    Attributes:
        player: Player associated with the report.
        current: First [CrisisContract][skport.games.endfield.models.endgame.CrisisContract] in the parsed
            list, or `None` for an empty list.
        contracts: All contracts found in the response, including `current` when present.
        snapshot_at: UTC save time of the underlying snapshot when available.
        issues: Report-level diagnostics, empty by default.
    """

    player: PlayerIdentity
    current: CrisisContract | None = None
    contracts: list[CrisisContract] = Field(default_factory=list)
    snapshot_at: datetime | None = None
    issues: list[ModelIssue] = Field(default_factory=list)
