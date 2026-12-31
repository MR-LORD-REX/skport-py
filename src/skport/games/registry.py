"""Registration and lazy construction of game-specific clients."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from skport.errors import ConfigError
from skport.games.base import Game, GameClient

if TYPE_CHECKING:
    from skport.api import SkportAPI

GameFactory = Callable[["SkportAPI"], GameClient]
"""A synchronous factory that creates a game client from the shared SKPORT API."""


def _game_name(value: Game | str) -> str:
    name = str(value).strip().lower()
    if not name:
        raise ConfigError("A game name cannot be empty")
    return name


class GameRegistry:
    """Create game clients on demand and reuse each one until `close()`.

    [SkportClient][skport.client.SkportClient] registers Endfield on its own
    registry. Applications can add factories through `client.registry`. A
    registry constructed separately starts empty. Names are stripped of
    surrounding whitespace and converted to lowercase.
    """

    def __init__(self) -> None:
        """Start with no registered factories or active clients."""
        self._factories: dict[str, GameFactory] = {}
        self._instances: dict[str, GameClient] = {}

    def register(self, game: Game | str, factory: GameFactory, *, replace: bool = False) -> None:
        """Associate a game name with a factory for future lookups.

        Args:
            game: Built-in game member or nonempty custom name.
            factory: Callable accepting the shared API and returning a
                [GameClient][skport.games.base.GameClient].
            replace: Allow overwriting an unused registration. Defaults to
                `False`. Close active clients before replacing a factory.

        Raises:
            ConfigError: The name is blank, a client is active under that name,
                or a registration exists and `replace` is false.
        """
        key = _game_name(game)
        if key in self._instances:
            raise ConfigError(f"Close the active {key!r} client before replacing its factory")
        if key in self._factories and not replace:
            raise ConfigError(f"Game {key!r} is already registered")
        self._factories[key] = factory

    def create(self, game: Game | str, api: SkportAPI) -> GameClient:
        """Look up a game, calling its factory only on first use.

        Args:
            game: Built-in game member or registered string name.
            api: Shared API passed to the factory. A cached client keeps the
                API supplied when it was created.

        Returns:
            The [GameClient][skport.games.base.GameClient] cached under the
            normalized game name.

        Raises:
            ConfigError: The name is blank or no factory is registered for it.
        """
        key = _game_name(game)
        if key not in self._instances:
            try:
                factory = self._factories[key]
            except KeyError as exc:
                raise ConfigError(f"Unsupported game {key!r}; register a client factory first") from exc
            self._instances[key] = factory(api)
        return self._instances[key]

    async def close(self) -> None:
        """Forget the active clients and await each one's `close()` method.

        Factories remain registered, so later lookups create fresh clients.

        Raises:
            Exception: The first client cleanup failure, after attempting to
                close the remaining clients.
        """
        clients = tuple(self._instances.values())
        self._instances.clear()
        first_error: Exception | None = None
        for client in clients:
            try:
                await client.close()
            except Exception as exc:
                if first_error is None:
                    first_error = exc
        if first_error is not None:
            raise first_error

    @property
    def names(self) -> tuple[str, ...]:
        """List the games for which this registry has a factory.

        Returns:
            A sorted tuple of normalized names, including games whose clients
            have yet to be created.
        """
        return tuple(sorted(self._factories))
