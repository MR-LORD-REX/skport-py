"""Endfield game client for public profiles, owner requests and game reference data."""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Mapping
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal, overload

from skport.api import SkportAPI
from skport.assets import AssetManager
from skport.config import ClientConfig, Language, parse_language
from skport.errors import ConfigError, DecodeError, SkportError, WikiNotFound
from skport.games.base import Game
from skport.games.endfield.clean.attendance import attendance_status, check_in_result
from skport.games.endfield.clean.inventory import enrich_inventory, inventory_wiki_ids
from skport.games.endfield.clean.inventory import inventory as build_inventory
from skport.games.endfield.clean.reference import enum_catalog, notices
from skport.games.endfield.clean.user import build_social_profile, build_verified_user
from skport.games.endfield.identity import Role, Target, parse_roles, select_role
from skport.games.endfield.models import (
    Banner,
    CharacterBuild,
    ContractState,
    FactoryState,
    LiveStatus,
    MonumentState,
    PlayerCard,
    PlayerIdentity,
    PullHistory,
    SocialProfile,
    VerifiedUser,
)
from skport.games.endfield.models.attendance import AttendanceStatus, CheckInResult
from skport.games.endfield.models.base import ModelIssue
from skport.games.endfield.models.inventory import Inventory
from skport.games.endfield.models.reference import EnumCatalog, Notice
from skport.games.endfield.models.wiki import WikiMaterial, WikiPage, WikiSummary
from skport.games.endfield.models.wiki_catalog import WikiBatchResult, WikiCatalogTree, WikiIndex
from skport.games.endfield.selection import character_records, select_character

if TYPE_CHECKING:
    from skport.games.endfield.builds import BuildService
    from skport.games.endfield.models.wiki_operator import WikiOperatorReference
    from skport.games.endfield.models.wiki_upgrade import WikiUpgradeGuide

_WIKI_TTL = 3600
_BANNER_TTL = 600
_WIKI_BATCH_SIZE = 30


def _optional_lookup_issue(path: str, exc: SkportError) -> ModelIssue:
    return ModelIssue(
        code="metadata_lookup_failed",
        message=f"Optional metadata lookup failed ({type(exc).__name__})",
        path=path,
    )


class EndfieldClient:
    """Read Endfield profiles, builds, game reports and wiki articles asynchronously.

    Use `client.endfield` on [SkportClient][skport.client.SkportClient].
    Public game reads resolve a SKPORT community ID to a visible game role.
    Owner requests require an explicit account token and check the selected
    role against that token's bindings.

    Most reads return Pydantic models. `attendance()`, `check_in()` and
    `inventory()` return decoded data by default. Pass `raw=False` on these
    methods for typed results. `check_in()` submits a reward claim.

    Requests can raise [SkportError][skport.errors.SkportError] subclasses
    for authentication failures, unavailable accounts, rate limits, network
    failures and service errors. Method documentation covers input checks
    and endpoint-specific failures.

    The facade manages its game clients. If constructing this class directly,
    use `async with` or await `close()` to release any assets created here.
    The caller remains responsible for the API and any supplied asset manager.

    Attributes:
        game: Registry name, `Game.ENDFIELD` by default.
        api: Shared [SkportAPI][skport.api.raw.SkportAPI] for account and
            game requests.
        raw: [EndfieldRawAPI][skport.games.endfield.api.EndfieldRawAPI]
            exposing decoded endpoint data.
        config: [ClientConfig][skport.config.ClientConfig] used for model
            language, artwork and build calculation.

    Examples:
        Read the public game card with a configured client inside a coroutine.

        ```python
        card = await client.endfield.profile(skport_id)
        print(card.player.name, card.authority_level)
        for operator in card.characters:
            print(operator.name, operator.level)
        ```
    """

    game: Game | str = Game.ENDFIELD

    def __init__(
        self,
        api: SkportAPI,
        *,
        assets: AssetManager | None = None,
        config: ClientConfig | None = None,
    ) -> None:
        """Create an Endfield client over an existing SKPORT API.

        Args:
            api: Shared API for authentication and requests.
            assets: Optional shared canonical asset manager. The caller manages
                its lifetime. The client creates its own manager when needed.
            config: Optional settings for normalizing responses and creating
                assets. Defaults to the API configuration. The shared API
                retains its own request settings.
        """
        self.api = api
        self.raw = api.endfield
        self.config = config or api.config
        self._assets = assets
        self._owns_assets = assets is None
        self._build_service: Any = None

    @property
    def assets(self) -> AssetManager:
        """Get the asset manager without downloading game tables.

        Returns:
            The supplied [AssetManager][skport.assets.store.AssetManager]
            or one created and retained on first access.

        Raises:
            OSError: A new manager cannot create its default cache directory.
        """
        if self._assets is None:
            self._assets = AssetManager(self.config, self.api.transport)
        return self._assets

    @property
    def builds(self) -> BuildService:
        """Get the service used to normalize player cards and operator builds.

        Returns:
            A [BuildService][skport.games.endfield.builds.BuildService] created
            on first access using this client's asset manager, configuration
            and shared API.

        Raises:
            OSError: The asset manager cannot create its default cache directory.
        """
        from skport.games.endfield.builds import BuildService

        if self._build_service is None:
            self._build_service = BuildService(self.api, self.assets, self.config)
        return self._build_service

    async def __aenter__(self) -> EndfieldClient:
        """Return this client for an `async with` block."""
        return self

    async def __aexit__(self, *_: object) -> None:
        """Release the client's owned assets when its context ends."""
        await self.close()

    async def close(self) -> None:
        """Close the asset manager if this client created it.

        The shared API and any caller-supplied asset manager remain open.
        """
        if self._owns_assets and self._assets is not None:
            await self._assets.close()

    async def resolve(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> Target:
        """Resolve a public SKPORT ID to a visible Endfield role.

        The target's binding is checked even when both filters are supplied.
        With no filters, [select_role][skport.games.endfield.identity.select_role]
        uses the account and role defaults when needed.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Optional Endfield game UID to match across accounts.
            server_id: Optional server ID to disambiguate the role.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [Target][skport.games.endfield.identity.Target] containing the
            three IDs as strings, ready for raw card requests.

        Raises:
            ConfigError: The SKPORT ID is blank or boolean, or the language
                is unsupported.
            TargetNotFound: No visible role matches or the selection is ambiguous.
            PrivacyError: SKPORT reports that the requested information is hidden.
            DecodeError: The binding response is malformed.
        """
        return await self.api.resolve_target(skport_id, role_id=role_id, server_id=server_id, lang=lang)

    @overload
    async def skport_profile(
        self,
        skport_id: str | int,
        *,
        lang: str | Language | None = None,
        raw: Literal[False] = False,
    ) -> SocialProfile: ...

    @overload
    async def skport_profile(
        self,
        skport_id: str | int,
        *,
        lang: str | Language | None = None,
        raw: Literal[True],
    ) -> dict[str, Any]: ...

    @overload
    async def skport_profile(
        self,
        skport_id: str | int,
        *,
        lang: str | Language | None = None,
        raw: bool,
    ) -> SocialProfile | dict[str, Any]: ...

    async def skport_profile(
        self,
        skport_id: str | int,
        *,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> SocialProfile | dict[str, Any]:
        """Fetch a public SKPORT community profile.

        This read skips game bindings, cards and asset loading. Use
        [profile][skport.games.endfield.client.EndfieldClient.profile]
        for the player's Endfield game data.

        Args:
            skport_id: Public SKPORT community ID of the user.
            lang: Response language. Defaults to the configured language.
            raw: Set to `True` to skip identity validation and normalization.
                Defaults to `False`.

        Returns:
            A [SocialProfile][skport.games.endfield.models.user.SocialProfile]
            with the community username, biography, avatar and available
            social counts. With `raw=True`, the original `data` value is
            returned, normally a profile dictionary or `None` for JSON null.

        Raises:
            ConfigError: The SKPORT ID is blank or boolean, or the language
                is unsupported.
            TargetNotFound: The requested community user cannot be found.
            PrivacyError: SKPORT reports that the profile is hidden.
            DecodeError: The typed response is malformed or identifies a
                different user from the requested SKPORT ID.
        """
        data = await self.api.user(skport_id=skport_id, lang=lang)
        if raw:
            return data
        return build_social_profile(data, self.config.icon_source, expected_id=str(skport_id).strip())

    async def verify_skid(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> VerifiedUser:
        """Verify a public community profile and its visible Endfield binding.

        The profile and binding requests bypass the response cache and run
        concurrently. No game card or calculation assets are needed.

        Args:
            skport_id: Public SKPORT community ID as a string or integer.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [VerifiedUser][skport.games.endfield.models.user.VerifiedUser]
            with public scope, separate community and game names, and the
            selected role and server IDs.

        Raises:
            ConfigError: The SKPORT ID is blank or has an unsupported type,
                or the language is unsupported.
            TargetNotFound: The filters select no visible role or are ambiguous.
            PrivacyError: SKPORT reports that the requested information is hidden.
            DecodeError: A response is malformed or the profile identifies
                a different SKPORT user.
        """
        if not isinstance(skport_id, (str, int)) or isinstance(skport_id, bool) or not str(skport_id).strip():
            raise ConfigError("skport_id must be a nonempty identifier")
        normalized_id = str(skport_id).strip()
        language = self._language(lang)
        bindings, social = await asyncio.gather(
            self.api.binding(skport_id=normalized_id, lang=language, ttl=0),
            self.api.user(skport_id=normalized_id, lang=language, ttl=0),
        )
        selected = select_role(parse_roles(bindings), role_id=role_id, server_id=server_id)
        return build_verified_user(social, selected, "public", expected_id=normalized_id)

    async def verify_token(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> VerifiedUser:
        """Verify an account token and its selected Endfield role.

        Both the binding and community profile reads bypass the response
        cache and use the supplied account. No game card or assets are needed.

        Args:
            token: SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [VerifiedUser][skport.games.endfield.models.user.VerifiedUser]
            with owner scope, community identity and game role. The result
            contains no account credentials.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: The selector matches no owned role or is ambiguous.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: A social profile or binding response is malformed.
        """
        if not isinstance(token, str) or not token.strip():
            raise ConfigError("account tokens must be nonempty strings")
        language = self._language(lang)
        selected, social = await asyncio.gather(
            self.raw.role_for(token, role=role, lang=language, ttl=0),
            self.api.user(token=token, lang=language, ttl=0),
        )
        return build_verified_user(social, selected, "owner")

    @overload
    async def profile(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
        raw: Literal[False] = False,
    ) -> PlayerCard: ...

    @overload
    async def profile(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
        raw: Literal[True],
    ) -> dict[str, Any]: ...

    @overload
    async def profile(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
        raw: bool,
    ) -> PlayerCard | dict[str, Any]: ...

    async def profile(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> PlayerCard | dict[str, Any]:
        """Read the Endfield card shared by a SKPORT user.

        This method delegates to [card][skport.games.endfield.client.EndfieldClient.card].
        For the community username, biography and social counts, use
        [skport_profile][skport.games.endfield.client.EndfieldClient.skport_profile].

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip asset loading and normalization.
                Defaults to `False`.

        Returns:
            A [PlayerCard][skport.games.endfield.models.profile.PlayerCard]
            with exposed player information, builds and progress. With
            `raw=True`, the original `data` value is returned, normally a
            card dictionary or `None` for JSON null.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: Binding or card data cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed card data violates a model constraint.
        """
        return await self.card(skport_id, role_id=role_id, server_id=server_id, lang=lang, raw=raw)

    async def card(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> PlayerCard | dict[str, Any]:
        """Fetch the player's public Endfield game card.

        The typed card keeps the reported ownership counts separate from
        the visible roster and the ordered showcase IDs. Builds can be
        partial if the default asset policy encounters missing data.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip asset loading and normalization.
                Defaults to `False`.

        Returns:
            A [PlayerCard][skport.games.endfield.models.profile.PlayerCard]
            with public scope. With `raw=True`, the original `data` value
            is returned, normally a dictionary containing the card's
            `detail` object or `None` for JSON null.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: Binding or card data cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed card data violates a model constraint.
        """
        target = await self.resolve(skport_id, role_id=role_id, server_id=server_id, lang=lang)
        data = await self.raw.detail(target, lang=lang)
        return data if raw else await self.builds.card(data, target, self._language(lang))

    async def characters(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        showcase_only: bool = False,
        full: bool = False,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> list[CharacterBuild] | list[dict[str, Any]]:
        """Fetch the operators exposed by a public Endfield game card.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            showcase_only: Use the configured showcase and its order when
                true. Defaults to the whole exposed roster in card order.
            full: Fetch each selected operator's detail concurrently when
                true. Defaults to the snapshot records.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip build normalization. Selection and
                optional detail requests still apply. Defaults to `False`.

        Returns:
            An ordered list of [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
            models, or the selected record dictionaries when `raw=True`.
            Either list can be empty.

        Raises:
            ConfigError: The SKPORT ID, language or requested character ID is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: The roster, required showcase IDs or character
                details are malformed.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed build data violates a model constraint.
        """
        target = await self.resolve(skport_id, role_id=role_id, server_id=server_id, lang=lang)
        data = await self.raw.detail(target, lang=lang)
        records = character_records(data, showcase_only)
        if full:
            responses = await asyncio.gather(
                *(self.raw.character(target, char_id=str(item["id"]), lang=lang) for item in records)
            )
            records = [_character_detail(response) for response in responses]
        if raw:
            return records
        return await self.builds.characters(records, self._player(target, data), self._language(lang))

    async def character(
        self,
        skport_id: str | int,
        *,
        char_id: str | None = None,
        name: str | None = None,
        index: int | None = None,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        showcase_only: bool = False,
        full: bool = True,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> CharacterBuild | dict[str, Any]:
        """Fetch a public operator by character ID, localized name or index.

        Supply exactly one selector. With `char_id` and `full=True`, the
        client requests the individual detail directly, bypassing showcase
        selection. It then reads the card for the player's in-game name
        only when building a typed result. Other selectors use the card
        roster first.

        Args:
            skport_id: Public SKPORT community ID of the player.
            char_id: Optional nonempty opaque character ID returned by SKPORT.
            name: Optional localized name. It must match one operator after
                Unicode normalization, case folding and trimming.
            index: Optional zero-based integer position in the selected roster.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            showcase_only: Restrict roster selection to showcase order.
                Defaults to the entire exposed roster.
            full: Fetch individual operator detail by default. Set `False`
                to use only the card's snapshot record.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip build normalization. Defaults to `False`.

        Returns:
            A [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
            with player identity, or the selected character dictionary
            when `raw=True`. For a full raw read this is the inner `detail`.

        Raises:
            ConfigError: The number of selectors is wrong, a selector is
                invalid or ambiguous, or the SKPORT ID or language is invalid.
            TargetNotFound: The public role is missing or ambiguous, the
                selected operator is absent, or the index is out of range.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: The roster or character detail cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed build data violates a model constraint.
        """
        if sum(value is not None for value in (char_id, name, index)) != 1:
            raise ConfigError("Supply exactly one of char_id=, name=, or index=")
        if char_id is not None and not char_id:
            raise ConfigError("char_id cannot be empty")
        target = await self.resolve(skport_id, role_id=role_id, server_id=server_id, lang=lang)
        card_data = None
        if char_id is None or not full:
            card_data = await self.raw.detail(target, lang=lang)
            selected = select_character(
                character_records(card_data, showcase_only),
                char_id=char_id,
                name=name,
                index=index,
            )
            if not full:
                record = selected
            else:
                record = _character_detail(
                    await self.raw.character(target, char_id=str(selected["id"]), lang=lang)
                )
        else:
            record = _character_detail(await self.raw.character(target, char_id=char_id, lang=lang))
        if raw:
            return record
        if card_data is None:
            card_data = await self.raw.detail(target, lang=lang)
        return (
            await self.builds.characters([record], self._player(target, card_data), self._language(lang))
        )[0]

    async def owned_card(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> PlayerCard | dict[str, Any]:
        """Fetch an Endfield game card using its owner's account token.

        The role comes from the owner's bindings. For a typed card, the
        client obtains the SKPORT user ID from the owner's credential and
        normalizes the roster using the same build service as public cards.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip asset loading and normalization.
                Defaults to `False`.

        Returns:
            A [PlayerCard][skport.games.endfield.models.profile.PlayerCard]
            with owner scope. With `raw=True`, the original `data` value is
            returned, normally a card dictionary or `None` for JSON null.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: Binding or card data cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed card data violates a model constraint.
        """
        selected = await self.raw.role_for(token, role=role, lang=lang)
        data = await self.raw.owned_card(token=token, role=selected, lang=lang)
        if raw:
            return data
        target = await self._owner_target(token, selected)
        return await self.builds.card(data, target, self._language(lang), scope="owner")

    async def owned_characters(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        full: bool = False,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> list[CharacterBuild] | list[dict[str, Any]]:
        """Fetch the operator roster returned to the selected owner.

        Selection includes all operators returned by the owner card,
        including those outside the public showcase.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            full: Fetch each operator's detail concurrently when true.
                Defaults to the card's snapshot records.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip build normalization. Optional detail
                requests still apply. Defaults to `False`.

        Returns:
            A list of [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
            models in roster order, or character dictionaries when `raw=True`.
            Either list can be empty.

        Raises:
            ConfigError: The token, role header, language or requested character
                ID is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The roster or character details cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed build data violates a model constraint.
        """
        selected = await self.raw.role_for(token, role=role, lang=lang)
        data = await self.raw.owned_card(token=token, role=selected, lang=lang)
        records = character_records(data, False)
        if full:
            responses = await asyncio.gather(
                *(
                    self.raw.owned_character(token=token, role=selected, char_id=str(item["id"]), lang=lang)
                    for item in records
                )
            )
            records = [_character_detail(response) for response in responses]
        if raw:
            return records
        target = await self._owner_target(token, selected)
        return await self.builds.characters(records, self._player(target, data), self._language(lang))

    async def owned_character(
        self,
        token: str,
        *,
        char_id: str | None = None,
        name: str | None = None,
        index: int | None = None,
        operator_id: str | None = None,
        role: Role | str | None = None,
        full: bool = True,
        lang: str | Language | None = None,
        raw: bool = False,
    ) -> CharacterBuild | dict[str, Any]:
        """Fetch one operator from the selected owner's Endfield roster.

        Supply exactly one selector. With `char_id` and `full=True`, the
        client can read the detail directly. It also reads the owner card
        for the in-game name when returning a model. Other lookups use
        the owner roster to select the operator.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            char_id: Optional nonempty opaque character ID returned by SKPORT.
            name: Optional localized name. It must match one operator after
                Unicode normalization, case folding and trimming.
            index: Optional zero-based integer position in the owner roster.
            operator_id: Optional nonempty `operatorId` sent for full detail.
                Defaults to the selected character ID. It cannot be used
                as the operator selector.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            full: Fetch individual operator detail by default. Set `False`
                to use only the card's snapshot record.
            lang: Response and model language. Defaults to the configured language.
            raw: Set to `True` to skip build normalization. Defaults to `False`.

        Returns:
            A [CharacterBuild][skport.games.endfield.models.character.CharacterBuild]
            with owner identity, or the selected character dictionary when
            `raw=True`. For a full raw read this is the inner `detail`.

        Raises:
            ConfigError: The number of selectors is wrong, a selector is invalid
                or ambiguous, `operator_id` is empty, or the token, role header
                or language is invalid.
            TargetNotFound: The owner role is missing or ambiguous, the selected
                operator is absent, or the index is out of range.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The roster or character detail cannot be decoded.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Typed build data violates a model constraint.
        """
        if sum(value is not None for value in (char_id, name, index)) != 1:
            raise ConfigError("Supply exactly one of char_id=, name=, or index=")
        if char_id is not None and not char_id:
            raise ConfigError("char_id cannot be empty")
        if operator_id is not None and not operator_id:
            raise ConfigError("operator_id cannot be empty")
        selected = await self.raw.role_for(token, role=role, lang=lang)
        card_data = None
        if char_id is None or not full:
            card_data = await self.raw.owned_card(token=token, role=selected, lang=lang)
            record = select_character(
                character_records(card_data, False), char_id=char_id, name=name, index=index
            )
            char_id = str(record["id"])
        if full:
            record = _character_detail(
                await self.raw.owned_character(
                    token=token,
                    char_id=char_id,
                    operator_id=operator_id,
                    role=selected,
                    lang=lang,
                )
            )
        if raw:
            return record
        if card_data is None:
            card_data = await self.raw.owned_card(token=token, role=selected, lang=lang)
        target = await self._owner_target(token, selected)
        return (
            await self.builds.characters([record], self._player(target, card_data), self._language(lang))
        )[0]

    async def activity(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> LiveStatus:
        """Fetch the resource and activity state exposed by a public game card.

        This reads the card snapshot directly. Resource values retain any
        overflow reported by the service and do not advance with local time.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [LiveStatus][skport.games.endfield.models.progress.LiveStatus]
            with resource meters, recovery times and activity state. Missing
            meter sections yield `None` for the corresponding fields.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: Binding data, numeric values or timestamps are malformed.
            pydantic.ValidationError: A resource meter violates its constraints.
        """
        from skport.games.endfield.clean.progress import build_live_status

        data, target = await self._snapshot_data(skport_id, role_id, server_id, lang)
        return build_live_status(data, self._player(target, data), self.config.icon_source)

    async def owned_activity(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> LiveStatus:
        """Fetch resource and activity state for the selected Endfield owner.

        The client reads the owner's card directly and skips roster
        normalization and asset loading.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [LiveStatus][skport.games.endfield.models.progress.LiveStatus]
            with the owner's identity and available resource readings,
            including overflow and service-provided recovery times.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: Binding data, numeric values or timestamps are malformed.
            pydantic.ValidationError: A resource meter violates its constraints.
        """
        from skport.games.endfield.clean.progress import build_live_status

        selected = await self.raw.role_for(token, role=role, lang=lang)
        data = await self.raw.owned_card(token=token, role=selected, lang=lang)
        target = await self._owner_target(token, selected)
        return build_live_status(data, self._player(target, data), self.config.icon_source)

    async def factory(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> FactoryState:
        """Fetch public factory, exploration, and Dijiang state.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response language. Defaults to the configured language.

        Returns:
            A [FactoryState][skport.games.endfield.models.world.FactoryState]
            with each reported region, settlement, exploration counter,
            Dijiang cabin and crew assignment from the card snapshot.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: Binding data, numeric values or timestamps are malformed.
            pydantic.ValidationError: The regional or cabin data violates a
                model constraint.
        """
        from skport.games.endfield.clean.world import build_factory_state

        data, target = await self._snapshot_data(skport_id, role_id, server_id, lang)
        return build_factory_state(data, self._player(target, data), self.config.icon_source)

    async def monument(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> MonumentState:
        """Fetch the player's public Monument records.

        The client combines the Monument endpoint with the card roster to
        supply team names, artwork and available progression information.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response and model language. Defaults to the configured language.

        Returns:
            A [MonumentState][skport.games.endfield.models.endgame.MonumentState]
            with events, medals, stages and teams. A clear flag can be
            present even when a detailed best run is unavailable.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: The roster, numeric values or timestamps are malformed.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Build or report data violates a model constraint.
        """
        from skport.games.endfield.clean.endgame import build_monument_report

        data, target = await self._snapshot_data(skport_id, role_id, server_id, lang)
        detail = await self.raw.indie_hard(target, lang=lang)
        roster = await self.builds.characters(
            character_records(data, False),
            self._player(target, data),
            self._language(lang),
        )
        return build_monument_report(
            detail, self._player(target, data), self.config.icon_source, roster=roster
        )

    async def contract(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> ContractState:
        """Fetch the player's public Contingency Contract records.

        The client combines the contract endpoint with the exposed roster
        for team details. To request one contract by ID, use
        [crisis_contract][skport.games.endfield.api.EndfieldRawAPI.crisis_contract].

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Endfield role ID to match when supplied.
            server_id: Endfield server ID to match when supplied.
            lang: Response and model language. Defaults to the configured language.

        Returns:
            A [ContractState][skport.games.endfield.models.endgame.ContractState]
            with available contracts, runs, modifiers and teams. The first
            contract is also available as `current`, or `None` for an empty list.

        Raises:
            ConfigError: The SKPORT ID or response language is invalid.
            TargetNotFound: The visible binding is missing or ambiguous.
            PrivacyError: SKPORT reports that the requested data is hidden.
            DecodeError: The roster, numeric values or timestamps are malformed.
            SkportError: A build fails under `MissingAssetPolicy.RAISE`.
            pydantic.ValidationError: Build or report data violates a model constraint.
        """
        from skport.games.endfield.clean.endgame import build_contract_report

        data, target = await self._snapshot_data(skport_id, role_id, server_id, lang)
        detail = await self.raw.crisis_contract(target, lang=lang)
        roster = await self.builds.characters(
            character_records(data, False),
            self._player(target, data),
            self._language(lang),
        )
        return build_contract_report(
            detail, self._player(target, data), self.config.icon_source, roster=roster
        )

    async def pulls(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        since: PullHistory | None = None,
        after: datetime | None = None,
        featured_items: Mapping[tuple[str, str, int | None], Collection[str]] | None = None,
    ) -> PullHistory:
        """Fetch or refresh the selected owner's pull history.

        [PullHistoryAPI.history][skport.games.endfield.pulls.PullHistoryAPI.history]
        follows the character and weapon streams. Saved observations are
        preserved if a previous sequence falls outside the service window.
        Check `issues` for gaps before interpreting pity counters.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.
            since: Optional previous history for this SKPORT user, role
                and server. It is copied before merging, leaving the input
                unchanged. Mutually exclusive with `after`.
            after: Optional exclusive, timezone-aware cutoff for pull times.
            featured_items: Optional verified featured item IDs keyed by
                `(stream.key, banner_id, pool_version)`. Supplied entries
                replace matching values from the saved history.

        Returns:
            A [PullHistory][skport.games.endfield.models.pulls.PullHistory]
            with deduplicated records ordered newest first, stream checkpoints,
            totals and pity observations. `complete_history` stays false.

        Raises:
            ConfigError: The token, role header or language is invalid, both
                boundaries are given, the cutoff lacks a timezone, or the
                saved history has a different owner or missing record IDs.
            TargetNotFound: The selected role has no unique owner binding.
            AuthError: Authentication or record access is rejected.
            DecodeError: A pool, record, timestamp or page continuation is malformed.
        """
        return await self.raw.pulls.history(
            token=token, role=role, lang=lang, since=since, after=after, featured_items=featured_items
        )

    async def wiki_categories(
        self, *, lang: str | Language | None = None, ttl: float | None = _WIKI_TTL
    ) -> WikiCatalogTree:
        """Fetch the Endfield wiki's category and filter tree.

        Args:
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime in seconds. Defaults to 3600. Pass `None`
                for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiCatalogTree][skport.games.endfield.models.wiki_catalog.WikiCatalogTree]
            with localized categories, subcategories and filters in service order.
            Use the category keys with `wiki_catalog()` to list articles.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The catalog or category artwork cannot be decoded.
        """
        from skport.games.endfield.clean.wiki import wiki_categories

        locale = self._language(lang)
        data = await self.raw.wiki_categories(lang=locale, ttl=ttl)
        return wiki_categories(data, self.config.icon_source, locale)

    async def wiki_catalog(
        self,
        *,
        type_sub_id: int | None = None,
        type_main_id: int = 1,
        lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> list[WikiSummary]:
        """List the articles in a localized wiki category.

        Args:
            type_sub_id: Optional subcategory ID, such as 1 for operators
                or 2 for weapons under the default main category.
            type_main_id: Main category ID. Defaults to 1 for Endfield Database.
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime in seconds. Defaults to 3600. Pass `None`
                for 60 seconds or zero to bypass the cache.

        Returns:
            A list of [WikiSummary][skport.games.endfield.models.wiki.WikiSummary]
            records flattened across the returned categories. The list may
            be empty. Use a summary's `id` for `wiki_item()`.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The catalog, article IDs, timestamps or artwork
                cannot be decoded.
        """
        from skport.games.endfield.clean.wiki import wiki_catalog

        data = await self.raw.wiki_catalog(
            type_sub_id=type_sub_id, type_main_id=type_main_id, lang=self._language(lang), ttl=ttl
        )
        return wiki_catalog(data, self.config.icon_source)

    async def wiki_search(
        self,
        keyword: str,
        *,
        category: tuple[int, int] | None = None,
        lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> list[WikiSummary]:
        """Search published wiki articles using the service's search results.

        Args:
            keyword: Search text in the requested language. Surrounding
                whitespace is removed before the request.
            category: Optional `(main_type_id, type_sub_id)` pair used
                locally to filter the returned matches.
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime in seconds. Defaults to 3600. Pass `None`
                for 60 seconds or zero to bypass the cache.

        Returns:
            A list of [WikiSummary][skport.games.endfield.models.wiki.WikiSummary]
            matches in service order. A blank keyword returns an empty list
            without a request.

        Raises:
            ConfigError: A nonblank search uses an invalid language or TTL.
            DecodeError: The result list or article metadata is malformed.
        """
        from skport.games.endfield.clean.wiki import wiki_search

        if not keyword.strip():
            return []
        data = await self.raw.wiki_search(keyword.strip(), lang=self._language(lang), ttl=ttl)
        results = wiki_search(data, self.config.icon_source)
        if category is not None:
            main_id, sub_id = map(str, category)
            results = [row for row in results if (row.main_type_id, row.sub_type_id) == (main_id, sub_id)]
        return results

    async def wiki_items(
        self,
        ids: Collection[str | int],
        *,
        lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> WikiBatchResult:
        """Resolve exact wiki article IDs in batches of up to 30.

        Args:
            ids: Collection of nonempty wiki article IDs as strings or integers.
                IDs are trimmed, converted to strings and deduplicated in
                encounter order. An empty collection sends no requests.
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime per batch in seconds. Defaults to 3600.
                Pass `None` for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiBatchResult][skport.games.endfield.models.wiki_catalog.WikiBatchResult]
            with summaries keyed by article ID, category metadata and
            `missing_ids` for articles omitted by the service.

        Raises:
            ConfigError: A bare string or bytes object was supplied, an ID is
                blank, boolean or unsupported, or the language or TTL is invalid.
            DecodeError: A response map is malformed, a key disagrees with its
                article ID or summary metadata cannot be decoded.
        """
        from skport.games.endfield.clean.wiki import wiki_batch

        if isinstance(ids, (str, bytes)) or any(
            isinstance(key, bool) or not isinstance(key, (int, str)) or not str(key).strip() for key in ids
        ):
            raise ConfigError("ids must be a collection of nonempty wiki article IDs")
        locale = self._language(lang)
        keys = list(dict.fromkeys(str(key).strip() for key in ids))
        batches = [keys[i : i + _WIKI_BATCH_SIZE] for i in range(0, len(keys), _WIKI_BATCH_SIZE)]
        data = await asyncio.gather(*(self.raw.wiki_items(group, lang=locale, ttl=ttl) for group in batches))
        result = WikiBatchResult(locale=locale, requested_ids=keys)
        for group, payload in zip(batches, data, strict=True):
            batch = wiki_batch(payload, group, self.config.icon_source, locale)
            result.items.update(batch.items)
            result.missing_ids.extend(batch.missing_ids)
            result.main_categories.update(batch.main_categories)
            result.subcategories.update(batch.subcategories)
        return result

    async def wiki_index(
        self,
        *,
        categories: Collection[tuple[int, int]] | None = None,
        lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> WikiIndex:
        """Build an index of wiki articles and their game associations.

        Catalogs are requested concurrently. Each catalog's `SkportError`
        becomes an issue on the index, allowing successful categories to
        remain available. Errors in the initial category discovery propagate.

        Args:
            categories: Optional collection of `(main_type_id, type_sub_id)`
                pairs. Duplicates are requested once. Omit to discover all
                main categories with decimal keys. An empty collection
                requests none.
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime per request in seconds. Defaults to 3600.
                Pass `None` for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiIndex][skport.games.endfield.models.wiki_catalog.WikiIndex]
            keyed by article ID. `by_game_id()` finds matches within a
            category. Inspect `issues` for failed catalog reads.

        Raises:
            ConfigError: The language is invalid or discovery uses an invalid TTL.
            SkportError: The initial category tree request or decoding fails.
        """
        locale = self._language(lang)
        selections: list[tuple[int, int | None]]
        if categories is None:
            tree = await self.wiki_categories(lang=locale, ttl=ttl)
            selections = [(int(main.key), None) for main in tree.categories if main.key.isdecimal()]
        else:
            selections = list(dict.fromkeys(categories))
        results = await asyncio.gather(
            *(
                self.wiki_catalog(type_main_id=main, type_sub_id=sub, lang=locale, ttl=ttl)
                for main, sub in selections
            ),
            return_exceptions=True,
        )
        index = WikiIndex(locale=locale)
        for (main, sub), result in zip(selections, results, strict=True):
            if isinstance(result, SkportError):
                index.issues.append(_optional_lookup_issue(f"catalog.{main}.{sub or ''}", result))
            elif isinstance(result, BaseException):
                raise result
            else:
                index.items.update((row.id, row) for row in result)
        return index

    async def wiki_item(
        self,
        item_id: str | int,
        *,
        lang: str | Language | None = None,
        index: Mapping[str, WikiSummary] | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> WikiPage:
        """Fetch one published wiki article.

        Args:
            item_id: Wiki article ID from the catalog or search.
            lang: Wiki language. Defaults to the configured language.
            index: Optional [WikiSummary][skport.games.endfield.models.wiki.WikiSummary]
                mapping keyed by article ID, such as `wiki_index_result.items`.
                Matching entries resolve inline item references locally.
            ttl: Cache lifetime in seconds. Defaults to 3600. Pass `None`
                for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiPage][skport.games.endfield.models.wiki.WikiPage] with
            article metadata, ordered sections, media, tables, lists and
            any parsing issues.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            WikiNotFound: The response explicitly contains a null `item`.
            DecodeError: The article lacks its ID or required metadata
                cannot be decoded.
        """
        from skport.games.endfield.clean.wiki import wiki_page

        data = await self.raw.wiki_item(item_id, lang=self._language(lang), ttl=ttl)
        return wiki_page(data, self.config.icon_source, index=index)

    async def _wiki_reference_page(
        self, item_id: str | int, lang: str, fallback_lang: str | Language | None, ttl: float | None
    ) -> WikiPage:
        try:
            return await self.wiki_item(item_id, lang=lang, ttl=ttl)
        except WikiNotFound:
            if fallback_lang is None or self._language(fallback_lang) == lang:
                raise
        return await self.wiki_item(item_id, lang=fallback_lang, ttl=ttl)

    async def wiki_operator(
        self,
        item_id: str | int,
        *,
        lang: str | Language | None = None,
        fallback_lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> WikiOperatorReference:
        """Fetch a published operator reference from the wiki.

        The result describes the published article, independently of
        owned builds and calculated character stats.

        Args:
            item_id: Wiki article ID in the Operators category.
            lang: Wiki language. Defaults to the configured language.
            fallback_lang: Optional different language to try once on
                `WikiNotFound`. Existing partial translations are preserved.
            ttl: Cache lifetime per request in seconds. Defaults to 3600.
                Pass `None` for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiOperatorReference][skport.games.endfield.models.wiki_operator.WikiOperatorReference]
            with profile fields, artwork, published base stats by level and
            skill metrics by rank when available.
            Compare `requested_locale` and `summary.locale` to check the language.

        Raises:
            ConfigError: The article is outside the Operators category, or
                a requested language or TTL is invalid.
            WikiNotFound: The article is absent in all attempted languages.
            DecodeError: The article metadata cannot be decoded.
        """
        from skport.games.endfield.clean.wiki_operator import wiki_operator

        locale = self._language(lang)
        page = await self._wiki_reference_page(item_id, locale, fallback_lang, ttl)
        return wiki_operator(page, requested_locale=locale)

    async def wiki_upgrade_guide(
        self,
        item_id: str | int,
        *,
        lang: str | Language | None = None,
        fallback_lang: str | Language | None = None,
        ttl: float | None = _WIKI_TTL,
    ) -> WikiUpgradeGuide:
        """Fetch an operator's published upgrade steps and material costs.

        If the article references materials, a batch lookup adds summaries
        in the article's language when known. Missing summaries and optional
        lookup failures are recorded in `issues`.

        Args:
            item_id: Wiki article ID in the Operators category.
            lang: Wiki language. Defaults to the configured language.
            fallback_lang: Optional different language to try once on
                `WikiNotFound`. Existing partial translations are preserved.
            ttl: Cache lifetime per request in seconds. Defaults to 3600.
                Pass `None` for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiUpgradeGuide][skport.games.endfield.models.wiki_upgrade.WikiUpgradeGuide]
            with selectable steps, published cost options, source cells and
            available material summaries. Use `total()` to sum selected
            steps and identify costs that remain unpriced.

        Raises:
            ConfigError: The article is outside the Operators category, or
                a requested language or TTL is invalid.
            WikiNotFound: The article is absent in all attempted languages.
            DecodeError: The article metadata cannot be decoded.
        """
        from skport.games.endfield.clean.wiki_upgrade import wiki_upgrade_guide

        locale = self._language(lang)
        page = await self._wiki_reference_page(item_id, locale, fallback_lang, ttl)
        guide = wiki_upgrade_guide(page)
        guide.requested_locale = locale
        if guide.material_ids:
            try:
                batch = await self.wiki_items(guide.material_ids, lang=page.summary.locale or locale, ttl=ttl)
            except SkportError as exc:
                guide.issues.append(_optional_lookup_issue("materials", exc))
            else:
                guide = wiki_upgrade_guide(page, index=batch.items)
                guide.requested_locale = locale
                guide.issues.extend(batch.issues)
                guide.issues.extend(
                    ModelIssue(
                        code="wiki_material_summary_missing",
                        message="The batch returned no summary for a referenced material",
                        path=f"materials.{key}",
                    )
                    for key in batch.missing_ids
                )
        return guide

    async def wiki_material(
        self, item_id: str | int, *, lang: str | Language | None = None, ttl: float | None = _WIKI_TTL
    ) -> WikiMaterial:
        """Fetch a wiki article's material acquisition and usage information.

        Args:
            item_id: Wiki article ID of the material.
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime in seconds. Defaults to 3600. Pass `None`
                for 60 seconds or zero to bypass the cache.

        Returns:
            A [WikiMaterial][skport.games.endfield.models.wiki.WikiMaterial]
            with acquisition and usage sections, recipes and parsing issues.
            Unrecognized section headings can leave these lists empty.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            WikiNotFound: The article is unavailable in the selected language.
            DecodeError: The article metadata cannot be decoded.
        """
        from skport.games.endfield.clean.wiki import wiki_material

        return wiki_material(await self.wiki_item(item_id, lang=lang, ttl=ttl))

    async def char_banners(
        self, *, lang: str | Language | None = None, ttl: float | None = _BANNER_TTL, enrich: bool = True
    ) -> list[Banner]:
        """Fetch published character banners from the wiki.

        Args:
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime per request in seconds. Defaults to 600.
                Pass `None` for 60 seconds or zero to bypass the cache.
            enrich: By default, look up missing names for items with links
                to operator articles. Pass `False` to skip this extra lookup.

        Returns:
            A list of [Banner][skport.games.endfield.models.banners.Banner]
            models with listed operators and available regional schedules.
            Failed lookups or missing summaries appear in each affected
            banner's `issues`. The list may be empty.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The listing, banner ID, artwork or timestamps are invalid.
            pydantic.ValidationError: Banner data violates a model constraint.
        """
        return await self._wiki_banners("character", self._language(lang), ttl, enrich)

    async def weapon_banners(
        self, *, lang: str | Language | None = None, ttl: float | None = _BANNER_TTL, enrich: bool = True
    ) -> list[Banner]:
        """Fetch published weapon banners from the wiki.

        Args:
            lang: Wiki language. Defaults to the configured language.
            ttl: Cache lifetime per request in seconds. Defaults to 600.
                Pass `None` for 60 seconds or zero to bypass the cache.
            enrich: By default, look up missing names for items with links
                to weapon articles. Pass `False` to skip this extra lookup.

        Returns:
            A list of [Banner][skport.games.endfield.models.banners.Banner]
            models with listed weapons and available regional schedules.
            Failed lookups or missing summaries appear in each affected
            banner's `issues`. The list may be empty.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The listing, banner ID, artwork or timestamps are invalid.
            pydantic.ValidationError: Banner data violates a model constraint.
        """
        return await self._wiki_banners("weapon", self._language(lang), ttl, enrich)

    async def _wiki_banners(
        self, kind: Literal["character", "weapon"], locale: str, ttl: float | None, enrich: bool
    ) -> list[Banner]:
        from skport.games.endfield.clean.wiki import banners

        fetch = self.raw.char_banners if kind == "character" else self.raw.weapon_banners
        result = banners(await fetch(lang=locale, ttl=ttl), kind=kind, preferred=self.config.icon_source)
        targets = [
            (banner, item) for banner in result for item in banner.items if item.wiki_id and not item.name
        ]
        if enrich and targets:
            try:
                batch = await self.wiki_items(
                    [item.wiki_id for _, item in targets if item.wiki_id], lang=locale, ttl=ttl
                )
            except SkportError as exc:
                for banner in result:
                    if any(item.wiki_id and not item.name for item in banner.items):
                        banner.issues.append(_optional_lookup_issue("items", exc))
            else:
                sub_id = "1" if kind == "character" else "2"
                for banner, item in targets:
                    summary = batch.items.get(item.wiki_id or "")
                    if (
                        summary
                        and (summary.main_type_id, summary.sub_type_id) == ("1", sub_id)
                        and summary.name
                    ):
                        item.name = summary.name
                    else:
                        banner.issues.append(
                            ModelIssue(
                                code="wiki_banner_item_missing",
                                message="The linked article has no matching banner summary",
                                path=f"items.{item.id}",
                            )
                        )
        return result

    async def enums(self, *, lang: str | Language | None = None) -> EnumCatalog:
        """Fetch the game's localized enum catalog.

        Args:
            lang: Response language. Defaults to the configured language.

        Returns:
            An [EnumCatalog][skport.games.endfield.models.reference.EnumCatalog]
            grouping stable keys with localized labels and available icons.
            Use `label(group, key)` to look up one entry.

        Raises:
            ConfigError: The language is unsupported or the API is closed.
            DecodeError: The enum response is missing its group mapping.
            pydantic.ValidationError: An enum icon violates URL validation.
        """
        locale = self._language(lang)
        return enum_catalog(await self.raw.enums(lang=locale), locale, self.config.icon_source)

    async def news(self, *, lang: str | Language | None = None) -> list[Notice]:
        """Fetch the official Endfield news feed.

        Args:
            lang: Bulletin language. Defaults to the configured language.

        Returns:
            A list of [Notice][skport.games.endfield.models.reference.Notice]
            models in bulletin order, with plain text extracted from HTML,
            available links and publication times. The list may be empty.

        Raises:
            ConfigError: The language is unsupported or the API is closed.
            DecodeError: The story list, content or timestamps are malformed.
            APIError: The bulletin service returns an unsuccessful response.
        """
        locale = self._language(lang)
        return notices(await self.raw.news(lang=locale), locale)

    @overload
    async def attendance(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[True] = True,
    ) -> dict[str, Any]: ...

    @overload
    async def attendance(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[False],
    ) -> AttendanceStatus: ...

    @overload
    async def attendance(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool,
    ) -> AttendanceStatus | dict[str, Any]: ...

    async def attendance(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool = True,
    ) -> AttendanceStatus | dict[str, Any]:
        """Fetch the selected owner's daily attendance calendar.

        This read makes no reward claim. Use `check_in()` for that action.
        With caching enabled, the calendar can be reused for 60 seconds.
        To check an uncertain claim, call
        [raw.attendance][skport.games.endfield.api.EndfieldRawAPI.attendance]
        with `ttl=0` for a fresh calendar.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.
            raw: Defaults to `True`. Pass `False` to normalize the calendar.

        Returns:
            By default, the decoded `data` value, normally a calendar
            dictionary or `None` for JSON null. With `raw=False`,
            an [AttendanceStatus][skport.games.endfield.models.attendance.AttendanceStatus]
            provides monthly and first-time reward slots, reward metadata
            and the independent `has_today` flag.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or typed calendar data is malformed.
        """
        data = await self.raw.attendance(token=token, role=role, lang=lang)
        return data if raw else attendance_status(data, self.config.icon_source)

    @overload
    async def check_in(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[True] = True,
    ) -> dict[str, Any]: ...

    @overload
    async def check_in(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[False],
    ) -> CheckInResult: ...

    @overload
    async def check_in(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool,
    ) -> CheckInResult | dict[str, Any]: ...

    async def check_in(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool = True,
    ) -> CheckInResult | dict[str, Any]:
        """Submit one daily attendance claim for the selected owner role.

        This changes account state. The claim POST is sent once without
        automatic retries. Success invalidates cached reads scoped to the
        owner token. If the outcome is uncertain, check the calendar with
        `await client.endfield.raw.attendance(token=token, role=role, ttl=0)`
        before submitting another claim.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.
            raw: Defaults to `True`. Pass `False` to normalize reward metadata.

        Returns:
            By default, the decoded `data` value, normally a claim
            dictionary or `None` for JSON null. With `raw=False`, a
            [CheckInResult][skport.games.endfield.models.attendance.CheckInResult]
            preserves award order and available reward metadata.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            AlreadyCheckedIn: The service reports an existing daily claim.
            DecodeError: Binding or claim data cannot be decoded. A typed
                conversion can fail after the service has accepted a claim.
            NetworkError: A transport failure interrupts the request.
        """
        data = await self.raw.check_in(token=token, role=role, lang=lang)
        return data if raw else check_in_result(data, self.config.icon_source)

    @overload
    async def inventory(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[True] = True,
        enrich: bool = False,
    ) -> dict[str, Any]: ...

    @overload
    async def inventory(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: Literal[False],
        enrich: bool = False,
    ) -> Inventory: ...

    @overload
    async def inventory(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool,
        enrich: bool = False,
    ) -> Inventory | dict[str, Any]: ...

    async def inventory(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        raw: bool = True,
        enrich: bool = False,
    ) -> Inventory | dict[str, Any]:
        """Fetch the operators, weapons, gear, and tacticals owned by an Endfield role.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language. Defaults to the configured language.
            raw: Defaults to `True`. Pass `False` to normalize the inventory.
            enrich: For typed output, request the owner's card with the supplied
                token and use the viewer pool for operator and weapon catalogs
                and additional wiki summaries. Defaults to `False`. Ignored
                in raw mode.

        Returns:
            By default, the decoded `data` value, normally an inventory
            dictionary or `None` for JSON null. With `raw=False`,
            an [Inventory][skport.games.endfield.models.inventory.Inventory]
            provides reported ownership, counts and progression. Optional
            lookup failures are recorded in `issues`.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or typed inventory data is malformed.
        """
        if raw:
            return await self.raw.inventory(token=token, role=role, lang=lang)
        locale = self._language(lang)
        owner = await self.raw.role_for(token, role=role, lang=locale) if enrich else role
        data = await self.raw.inventory(token=token, role=owner, lang=locale)
        result = build_inventory(data, self.config.icon_source, lang=locale)
        if not enrich:
            return result
        return await self._enrich_inventory(result, token=token, role=owner, locale=locale)

    async def _enrich_inventory(
        self, result: Inventory, *, token: str, role: Role | str | None, locale: str
    ) -> Inventory:
        sources = (
            ("owner_card", self.raw.owned_card(token=token, role=role, lang=locale)),
            ("operator_catalog", self.wiki_catalog(type_sub_id=1, lang=locale)),
            ("weapon_catalog", self.wiki_catalog(type_sub_id=2, lang=locale)),
        )
        metadata = await asyncio.gather(*(fetch for _, fetch in sources), return_exceptions=True)
        owner_card: Any = None
        catalog: list[WikiSummary] = []
        for (source, _), payload in zip(sources, metadata, strict=True):
            if isinstance(payload, SkportError):
                result.issues.append(_optional_lookup_issue(source, payload))
            elif isinstance(payload, BaseException):
                raise payload
            elif source == "owner_card":
                owner_card = payload
            else:
                catalog.extend(payload)
        ids = inventory_wiki_ids(result, owner_card) - {row.id for row in catalog}
        summaries: dict[str, WikiSummary] = {}
        if ids:
            try:
                summaries = (await self.wiki_items(sorted(ids), lang=locale)).items
            except SkportError as exc:
                result.issues.append(_optional_lookup_issue("wiki_batch", exc))
        return enrich_inventory(
            result,
            self.config.icon_source,
            lang=locale,
            owner_card=owner_card,
            catalog=catalog,
            summaries=summaries,
        )

    async def _owner_target(self, token: str, role: Role) -> Target:
        credential = await self.api.pool.credential_for(token)
        return Target(credential.user_id, role.role_id, role.server_id)

    async def _snapshot_data(
        self,
        skport_id: str | int,
        role_id: str | int | None,
        server_id: str | int | None,
        lang: str | Language | None,
    ) -> tuple[dict[str, Any], Target]:
        target = await self.resolve(skport_id, role_id=role_id, server_id=server_id, lang=lang)
        return await self.raw.detail(target, lang=lang), target

    def _language(self, value: str | Language | None) -> str:
        return parse_language(value or self.config.lang).value

    @staticmethod
    def _player(target: Target, data: dict[str, Any] | None = None) -> PlayerIdentity:
        base = ((data or {}).get("detail") or {}).get("base") or {}
        return PlayerIdentity(
            skport_id=target.user_id,
            game_uid=target.role_id,
            server_id=target.server_id,
            name=str(base.get("name") or ""),
        )


def _character_detail(response: dict[str, Any]) -> dict[str, Any]:
    """Require a real build response instead of silently returning a summary."""
    detail = response.get("detail")
    if not isinstance(detail, dict):
        raise DecodeError("The character endpoint did not return a detail object")
    return detail
