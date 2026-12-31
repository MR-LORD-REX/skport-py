"""The multi-game facade and ownership of shared API resources."""

from __future__ import annotations

from dataclasses import replace
from typing import cast

from skport.api import SkportAPI
from skport.assets import AssetManager, AssetUpdate
from skport.config import ClientConfig, ImageSource, Language, Region, parse_language, parse_region
from skport.errors import ConfigError
from skport.games.base import Game, GameClient
from skport.games.endfield.client import EndfieldClient
from skport.games.registry import GameRegistry


class SkportClient:
    """Share one asynchronous SKPORT API across registered game clients.

    Supply account tokens for a new API or borrow an existing API. Construction
    and context entry perform no network requests. Access `client.endfield` for
    typed profiles, character builds, owner operations and game reference data.
    Use `async with` or await `close()` to release resources created here.

    Attributes:
        api (SkportAPI): Shared API for authentication, caching and HTTP requests.
        config (ClientConfig): Effective settings for the facade, including
            any local artwork preference.
        registry (GameRegistry): Game factories and lazily created client instances.

    Examples:
        Read a public identity using an account token supplied by the caller.

        ```python
        from skport import SkportClient

        async def player_name(token: str, skport_id: str) -> str:
            async with SkportClient(tokens=[token]) as client:
                user = await client.endfield.verify_skid(skport_id)
                return user.in_game_name
        ```
    """

    def __init__(
        self,
        api: SkportAPI | None = None,
        *,
        tokens: list[str] | None = None,
        config: ClientConfig | None = None,
        lang: str | Language | None = None,
        region: str | Region | None = None,
        icon_source: str | ImageSource | None = None,
        assets: AssetManager | None = None,
    ) -> None:
        """Create a client from an existing API or a list of account tokens.

        Args:
            api: Existing `SkportAPI` to share across clients. The caller
                manages its lifetime.
            tokens: Nonempty list of account tokens for public requests.
                Required when `api` is omitted.
            config: Settings for a new API. Defaults to `ClientConfig()`.
            lang: Optional language or alias overriding `config.lang` for a
                new API. The default configuration uses English.
            region: Optional override for `config.region` on a new API.
                Only the global deployment is supported.
            icon_source: Optional `"skport"` or `"enka"` artwork preference.
                Overrides the facade's setting without modifying a shared API.
            assets: Existing [AssetManager][skport.assets.store.AssetManager]
                owned by the caller. When omitted, the facade creates its own
                manager on first use.

        Raises:
            ConfigError: Neither data source was supplied, `api` was combined
                with `tokens`, `config`, `lang` or `region`, or a token or setting
                is invalid.
        """
        try:
            preferred_icons = ImageSource(icon_source) if icon_source is not None else None
        except ValueError as exc:
            raise ConfigError("unsupported image source") from exc
        if api is not None:
            if tokens is not None or config is not None or lang is not None or region is not None:
                raise ConfigError("Supply api= or tokens/config/lang/region, not both")
            self.api = api
        else:
            if not tokens:
                raise ConfigError("SkportClient requires api= or a non-empty tokens= list")
            settings = config or ClientConfig()
            if lang is not None:
                settings = replace(settings, lang=parse_language(lang))
            if region is not None:
                settings = replace(settings, region=parse_region(region))
            self.api = SkportAPI(tokens, config=settings)
        self._owns_api = api is None
        self.config = self.api.config
        if preferred_icons is not None:
            self.config = replace(self.config, icon_source=preferred_icons)
        self._assets = assets
        self._owns_assets = assets is None
        self._closed = False
        self.registry = GameRegistry()
        self.registry.register(
            Game.ENDFIELD,
            lambda shared_api: EndfieldClient(shared_api, assets=self.assets, config=self.config),
        )

    async def __aenter__(self) -> SkportClient:
        """Enter the client context without warming the account pool.

        Returns:
            This open client.

        Raises:
            ConfigError: The client has already been closed.
        """
        self._require_open()
        return self

    async def __aexit__(self, *_: object) -> None:
        """Release client resources when the context ends."""
        await self.close()

    @property
    def endfield(self) -> EndfieldClient:
        """Access the Endfield client backed by the shared API and assets.

        Returns:
            The cached [EndfieldClient][skport.games.endfield.client.EndfieldClient],
            created the first time the game is selected.

        Raises:
            ConfigError: The facade is closed.
            OSError: The default asset directory cannot be created.
        """
        return cast(EndfieldClient, self.game(Game.ENDFIELD))

    @property
    def assets(self) -> AssetManager:
        """Access the shared manager for Enka game data.

        Returns:
            The supplied [AssetManager][skport.assets.store.AssetManager] or
            one created on first access. This property can create the default
            cache directory without downloading any tables.

        Raises:
            OSError: The default asset directory cannot be created.
        """
        if self._assets is None:
            self._assets = AssetManager(self.config, self.api.transport)
        return self._assets

    async def update_assets(self) -> AssetUpdate:
        """Update the Enka game-data snapshot used by game clients.

        Returns:
            An [AssetUpdate][skport.assets.manifest.AssetUpdate] describing
            the installed snapshot, previous revision and whether it changed.

        Raises:
            AssetError: The manager is closed, offline mode prevents updates,
                or loading, validating or installing the snapshot failed.
            ConfigError: The client is closed.
            OSError: The default asset directory cannot be created.
        """
        self._require_open()
        return await self.assets.update()

    def game(self, game: Game | str) -> GameClient:
        """Get a client for a registered game.

        Args:
            game: A [Game][skport.games.base.Game] member or registered
                name. Names are stripped and lowercased before lookup.

        Returns:
            The registered [GameClient][skport.games.base.GameClient]
            instance, created on first access and reused thereafter.

        Raises:
            ConfigError: The name is blank or unregistered, or the facade is closed.
            OSError: The Endfield factory cannot create its default asset directory.
        """
        self._require_open()
        return self.registry.create(game, self.api)

    async def warm(self) -> None:
        """Prepare the public accounts concurrently before serving requests.

        Warming is optional. It succeeds when at least one account is ready
        and leaves asset downloads and game lookups for later requests.

        Raises:
            PoolExhausted: The pool has no account available to serve a request.
            ConfigError: The client or its API is closed.
        """
        self._require_open()
        await self.api.warm()

    async def close(self) -> None:
        """Release the game clients and any API or asset manager created here.

        Borrowed resources remain the caller's responsibility. Repeated calls
        have no effect. A registered client's cleanup error propagates after
        the registry has attempted to close the other game clients.
        """
        if self._closed:
            return
        self._closed = True
        try:
            await self.registry.close()
        finally:
            if self._owns_assets and self._assets is not None:
                await self._assets.close()
            if self._owns_api:
                await self.api.close()

    def _require_open(self) -> None:
        if self._closed:
            raise ConfigError("This SkportClient is closed")
