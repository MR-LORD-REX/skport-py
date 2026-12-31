"""The small interface shared by independently implemented game clients."""

from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from skport.api import SkportAPI


class Game(StrEnum):
    """Built-in game names accepted by the client and its registry.

    Custom game factories can register a plain string alongside these names.

    Attributes:
        ENDFIELD: Select the Endfield client with the value `"endfield"`.
    """

    ENDFIELD = "endfield"


class GameClient(Protocol):
    """Interface for a game client returned by a registered factory.

    The factory receives the facade's shared API. Each game manages its own
    resources and leaves the API's lifetime to its owner.

    Attributes:
        game: Built-in game member or custom game name.
        api: Shared [SkportAPI][skport.api.raw.SkportAPI] used for requests.
    """

    game: Game | str
    api: SkportAPI

    async def close(self) -> None:
        """Release game-specific resources when the registry closes its clients.

        Implementations must leave the shared API open for other clients.
        """
        ...
