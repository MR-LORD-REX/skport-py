"""Distinct public, game, and canonical character identities."""

from __future__ import annotations

from pydantic import Field

from skport.games.endfield.models.base import OutputModel


class CharacterIdentity(OutputModel):
    """Identify a build across SKPORT and the Enka game data tables.

    Use `skport_id` to request the character again. Resolution can associate the same build with one template
    for calculations and a different template for artwork.

    Attributes:
        skport_id: Nonempty, opaque SKPORT character ID used by the character selectors.
        template_id: Positive Enka avatar ID for stat and equipment resolution, if matched.
        str_id: Canonical avatar's `StrId` used to identify skills and other assets.
        display_template_id: Positive Enka avatar ID selected for the visible variant, if resolved.
        display_str_id: Display avatar's `StrId` used for Enka avatar and splash artwork.
    """

    skport_id: str = Field(min_length=1)
    template_id: int | None = Field(default=None, gt=0)
    str_id: str | None = None
    display_template_id: int | None = Field(default=None, gt=0)
    display_str_id: str | None = None


class PlayerIdentity(OutputModel):
    """Identify the player associated with a card, build, report or pull history.

    A SKPORT profile can have several game bindings. Saved pull histories match all three IDs before resuming.

    Attributes:
        skport_id: SKPORT social user ID shared by the player's roles.
        game_uid: Endfield role ID when a game binding is available.
        server_id: Server ID paired with the selected role, if known.
        name: Display name from the snapshot or binding. Empty when unavailable.
    """

    skport_id: str
    game_uid: str | None = None
    server_id: str | None = None
    name: str = ""
