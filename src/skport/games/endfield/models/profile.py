"""Player information and ordered character collections for profile cards."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.character import CharacterBuild
from skport.games.endfield.models.identity import PlayerIdentity
from skport.games.endfield.models.images import ImageLinks
from skport.games.endfield.models.item import MedalSummary
from skport.games.endfield.models.world import RegionProgress


class OwnershipCounts(OutputModel):
    """Account totals from the card's base and achievement data.

    The service can report more owned characters than it exposes in
    [PlayerCard][skport.games.endfield.models.profile.PlayerCard]. The card parser uses zero for missing
    counts.

    Attributes:
        characters: Reported number of owned characters.
        weapons: Reported number of owned weapons.
        documents: Reported document count from `docNum`.
        achievements: Count from the achievement summary, independent of displayed medals.
    """

    characters: int = Field(default=0, ge=0)
    weapons: int = Field(default=0, ge=0)
    documents: int = Field(default=0, ge=0)
    achievements: int = Field(default=0, ge=0)


class ProfilePrivacy(OutputModel):
    """Visibility settings supplied to the player card parser.

    A missing signal remains `None`. A successful card read alone establishes no particular value for these
    flags.

    Attributes:
        card_visible: `cardOn` from any supplied visibility flags.
        details_visible: `detailOn` from the supplied visibility flags.
        character_visible: `charSwitch` from the character display configuration.
    """

    card_visible: bool | None = None
    details_visible: bool | None = None
    character_visible: bool | None = None


class PlayerCard(OutputModel):
    """Endfield role snapshot from `profile()`, `card()` or `owned_card()`.

    The snapshot includes the visible roster as
    [CharacterBuild][skport.games.endfield.models.character.CharacterBuild] objects. The client assembles the
    card from game data, so supplementary social fields can be empty. Use `skport_profile()` for the community
    profile.

    Attributes:
        player: [PlayerIdentity][skport.games.endfield.models.identity.PlayerIdentity] for the selected role,
            server and social account.
        avatar: Game avatar with a social avatar fallback if supplied to the parser.
        banner: Profile background image links when social data is available.
        biography: Social profile text when supplied, otherwise empty.
        mission: Description or text of the current main mission.
        authority_level: Nonnegative authority level from the game's base record.
        world_level: Nonnegative world level reported for this role.
        experience: Experience from the base record. The parser supplies zero for missing experience.
        counts: Ownership totals from the snapshot, independent of roster visibility.
        created_at: Game role creation time in UTC, if supplied.
        snapshot_at: Time the game snapshot was saved, in UTC.
        server_time: Service clock from `currentTs` at the time of the response.
        medals: Matched [MedalSummary][skport.games.endfield.models.item.MedalSummary] records in numeric
            display-slot order.
        characters: Builds for the returned character records, in response order.
        showcase_ids: Configured character IDs in showcase order. Some may be absent from `characters`.
        privacy: Visibility signals, with unknown settings left unset.
        regions: World progress derived from the card's domain list.
        asset_revision: The sole nonempty asset revision among the builds, or `None` if absent or mixed.
        locale: Language code used to assemble the card and builds, defaulting to `en`.
        issues: Card-level diagnostics. Each build also carries its own issues.
        server_name: Display name of the game server, when supplied.
        last_login_at: Last in-game login time in UTC, if reported.
        modules: Module configuration entries preserved from the card.
        visibility: Additional visibility flags supplied to the parser, empty by default.
        source_scope: `public` for a target card or `owner` for a token-bound card.
        roster_complete: Whether the returned character count matches reported ownership, or `None` when
            unknown.
    """

    player: PlayerIdentity
    avatar: ImageLinks = Field(default_factory=ImageLinks)
    banner: ImageLinks = Field(default_factory=ImageLinks)
    biography: str = ""
    mission: str = ""
    authority_level: int = Field(default=0, ge=0)
    world_level: int = Field(default=0, ge=0)
    experience: int | None = Field(default=None, ge=0)
    counts: OwnershipCounts = Field(default_factory=OwnershipCounts)
    created_at: datetime | None = None
    snapshot_at: datetime | None = None
    server_time: datetime | None = None
    medals: list[MedalSummary] = Field(default_factory=list)
    characters: list[CharacterBuild] = Field(default_factory=list)
    showcase_ids: list[str] = Field(default_factory=list)
    privacy: ProfilePrivacy = Field(default_factory=ProfilePrivacy)
    regions: list[RegionProgress] = Field(default_factory=list)
    asset_revision: str | None = None
    locale: str = "en"
    issues: list[ModelIssue] = Field(default_factory=list)
    server_name: str | None = None
    last_login_at: datetime | None = None
    modules: list[Any] = Field(default_factory=list)
    visibility: dict[str, Any] = Field(default_factory=dict)
    source_scope: Literal["public", "owner"] = "public"
    roster_complete: bool | None = None
