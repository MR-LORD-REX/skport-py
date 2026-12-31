"""Shared asset-backed assembly for public and owner character data."""

from __future__ import annotations

from typing import Any, Literal

from skport.api import SkportAPI
from skport.assets import AssetManager, AssetSnapshot
from skport.config import ClientConfig, MissingAssetPolicy, parse_language
from skport.errors import AssetError, MappingError, SkportError
from skport.games.endfield.clean.character import build_character
from skport.games.endfield.clean.profile import build_player_card
from skport.games.endfield.clean.reference import enum_catalog
from skport.games.endfield.identity import Target
from skport.games.endfield.models import CharacterBuild, ModelIssue, PlayerCard, PlayerIdentity


class BuildService:
    """Turn public or owner card data into models using one asset revision.

    [EndfieldClient][skport.games.endfield.client.EndfieldClient] reuses
    this service across requests. A nonempty roster can trigger asset loading
    and a localized enum lookup. If automatic updates are enabled online,
    a missing mapping can trigger one refresh attempt for the current
    revision. A changed revision causes the entire batch to be rebuilt.
    Strict mode means `config.missing_assets` is `MissingAssetPolicy.RAISE`.

    Attributes:
        api: Shared API used for localized labels.
        assets: Borrowed manager for the canonical Enka tables.
        config: Settings for assets, calculations, language and artwork.
    """

    def __init__(self, api: SkportAPI, assets: AssetManager, config: ClientConfig) -> None:
        """Attach the services used to normalize Endfield snapshots.

        Args:
            api: Existing SKPORT API for localized enum requests.
            assets: Asset manager owned by the caller.
            config: Client settings to use when assembling builds.
        """
        self.api = api
        self.assets = assets
        self.config = config
        self._refreshed_revision: str | None = None

    async def _snapshot(self) -> tuple[AssetSnapshot | None, ModelIssue | None]:
        """Retain renderable wire data when canonical assets are unavailable."""
        try:
            return await self.assets.ensure(), None
        except AssetError as exc:
            if self.config.missing_assets is MissingAssetPolicy.RAISE:
                raise
            return None, ModelIssue(code=type(exc).__name__, message=str(exc))

    async def _labels(self, locale: str) -> dict[str, str]:
        """Use stable enum keys for localized equipment labels when available."""
        try:
            enums = await self.api.endfield.enums(lang=locale)
            catalog = enum_catalog(enums, locale, self.config.icon_source)
        except SkportError:
            return {}
        return {
            entry.key: entry.name for entries in catalog.groups.values() for entry in entries if entry.key
        }

    async def characters(
        self,
        records: list[dict[str, Any]],
        owner: PlayerIdentity,
        locale: str,
    ) -> list[CharacterBuild]:
        """Build an ordered roster from card records or individual details.

        A failed SKPORT enum lookup leaves the optional label map empty.
        With the default partial policy, asset, mapping and calculation
        problems appear in the affected builds' `issues`.

        Args:
            records: Decoded operator dictionaries from `detail.chars` or
                individual character responses' `detail` objects.
            owner: Player identity to attach to each build.
            locale: Normalized SKPORT language code for labels and output.

        Returns:
            A list of [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
            objects in input order. Empty input skips asset and label reads.

        Raises:
            AssetError: The required asset snapshot is unavailable in strict mode.
            MappingError: An operator or item cannot be resolved in strict mode.
            UnsupportedFormula: A required stat formula is unsupported in strict mode.
            ConfigError: Calculation inputs are invalid in strict mode.
            pydantic.ValidationError: Operator data violates a model constraint.
        """
        if not records:
            return []
        snapshot, issue = await self._snapshot()
        labels = await self._labels(locale)

        def assemble(current: AssetSnapshot | None) -> list[CharacterBuild]:
            return [
                build_character(
                    raw,
                    current,
                    self.config,
                    owner=owner,
                    locale=locale,
                    labels=labels,
                    asset_issue=issue,
                )
                for raw in records
            ]

        try:
            builds = assemble(snapshot)
        except MappingError:
            if not await self._refresh_mapping(snapshot):
                raise
            return assemble(self.assets.current)
        missing = any(any(problem.code == "MappingError" for problem in build.issues) for build in builds)
        if missing and await self._refresh_mapping(snapshot):
            return assemble(self.assets.current)
        return builds

    async def _refresh_mapping(self, snapshot: AssetSnapshot | None) -> bool:
        """Refresh once per revision when an otherwise valid entity is missing."""
        if snapshot is None or self.config.assets_offline or not self.config.assets_auto_update:
            return False
        if self._refreshed_revision == snapshot.revision:
            return False
        self._refreshed_revision = snapshot.revision
        try:
            update = await self.assets.update()
        except AssetError:
            return False
        return update.changed

    async def card(
        self,
        data: dict[str, Any],
        target: Target,
        locale: str,
        scope: Literal["public", "owner"] = "public",
    ) -> PlayerCard:
        """Assemble a game card and normalize every operator it exposes.

        Args:
            data: Decoded card payload containing `detail.base` and `detail.chars`.
            target: Player identifiers used for the card and build owners.
            locale: Normalized SKPORT language code for labels and output.
            scope: Set `"owner"` for a token-bound card. The default is `"public"`.

        Returns:
            A [PlayerCard][skport.games.endfield.models.profile.PlayerCard]
            with the returned roster, separately ordered showcase IDs, and
            a completeness flag when the card reports a character count.

        Raises:
            DecodeError: Required card sections are missing or a numeric
                field or timestamp cannot be decoded.
            SkportError: Strict asset or calculation checks fail while
                building the roster.
            pydantic.ValidationError: The player or build data violates a
                model constraint.
        """
        from skport.games.endfield.selection import character_records

        base = (data.get("detail") or {}).get("base") or {}
        owner = PlayerIdentity(
            skport_id=target.user_id,
            game_uid=target.role_id,
            server_id=target.server_id,
            name=str(base.get("name") or ""),
        )
        builds = await self.characters(character_records(data, False), owner, locale)
        card = build_player_card(data, builds, target, locale, self.config.icon_source)
        card.source_scope = scope
        if "charNum" in base:
            card.roster_complete = card.counts.characters == len(builds)
        return card

    def language(self, value: str | None) -> str:
        """Resolve a per-call language without changing the shared configuration.

        Args:
            value: SKPORT language code or alias. `None` and the empty string
                use the configured language.

        Returns:
            The normalized SKPORT language string.

        Raises:
            ConfigError: The language is unsupported.
        """
        return parse_language(value or self.config.lang).value
