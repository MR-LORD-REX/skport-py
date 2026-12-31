"""SKPORT social profiles and verified Endfield game identities."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import ImageLinks


class SocialProfileCounts(OutputModel):
    """Community counters attached to a [SocialProfile][skport.games.endfield.models.user.SocialProfile].

    The parser preserves published zeros. Missing or empty counters become `None`.

    Attributes:
        following: Number of accounts followed by this user.
        followers: Number of accounts following this user.
        likes_received: Number of likes received, from the service's `liked` counter.
    """

    following: int | None = Field(default=None, ge=0)
    followers: int | None = Field(default=None, ge=0)
    likes_received: int | None = Field(default=None, ge=0)


class SocialProfilePendant(OutputModel):
    """Decoration attached to a SKPORT social profile.

    Read this through [SocialProfile][skport.games.endfield.models.user.SocialProfile] when the profile
    includes pendant metadata.

    Attributes:
        id: Numeric pendant identifier when published.
        title: Display title of the decoration.
        description: Description supplied with the pendant.
        icon: Available image links for the decoration.
    """

    id: int | None = None
    title: str = ""
    description: str = ""
    icon: ImageLinks = Field(default_factory=ImageLinks)


class SocialProfile(OutputModel):
    """Community profile returned by `EndfieldClient.skport_profile()` in typed mode.

    These fields come from the SKPORT user response. For the corresponding Endfield game name and server, see
    [VerifiedUser][skport.games.endfield.models.user.VerifiedUser].

    Attributes:
        skport_id: Nonempty SKPORT user ID, normalized to a trimmed string by the parser.
        skport_username: SKPORT community nickname from `basicUser.nickname`.
        biography: Profile text or an empty string when omitted.
        avatar: Profile image candidates, with the client's preferred source.
        avatar_code: Optional numeric `avatarCode` from the community profile.
        gender_code: Service's numeric gender value, if published.
        status_code: User status code as reported by SKPORT.
        operation_status_code: Separate `operationStatus` value from the social response.
        identity_code: Optional numeric `identity` field on the SKPORT user.
        kind_code: Optional user `kind` code as provided by the service.
        created_at: UTC creation time derived from `createdAt`, or `None` for a missing or zero timestamp.
        last_login_at: Most recent SKPORT login time in UTC when supplied.
        pendant: Attached [SocialProfilePendant][skport.games.endfield.models.user.SocialProfilePendant], or
            `None` for an absent or empty decoration.
        counts: Community counters, each independently nullable.
    """

    skport_id: str = Field(min_length=1)
    skport_username: str
    biography: str = ""
    avatar: ImageLinks = Field(default_factory=ImageLinks)
    avatar_code: int | None = None
    gender_code: int | None = None
    status_code: int | None = None
    operation_status_code: int | None = None
    identity_code: int | None = None
    kind_code: int | None = None
    created_at: datetime | None = None
    last_login_at: datetime | None = None
    pendant: SocialProfilePendant | None = None
    counts: SocialProfileCounts = Field(default_factory=SocialProfileCounts)


class VerifiedUser(OutputModel):
    """Pair a SKPORT identity with the selected Endfield role.

    `EndfieldClient.verify_skid()` resolves a public binding. `verify_token()` resolves the token owner's
    binding. The result keeps the community and game names separate and contains no credential fields.

    Attributes:
        skport_id: Nonempty SKPORT social profile ID.
        skport_username: Community nickname read from the SKPORT user response.
        game_uid: Nonempty Endfield role ID from the selected binding.
        in_game_name: Nickname from the game binding, possibly empty.
        server_id: Nonempty server identifier associated with the role.
        server_name: Display name of the server, empty when absent.
        source_scope: `public` for a social-ID lookup or `owner` for an owner-token lookup.
    """

    skport_id: str = Field(min_length=1)
    skport_username: str
    game_uid: str = Field(min_length=1)
    in_game_name: str
    server_id: str = Field(min_length=1)
    server_name: str = ""
    source_scope: Literal["public", "owner"]
