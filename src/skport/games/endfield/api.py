"""Raw Endfield endpoints with explicit public and owner identities."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from skport.config import Language, parse_language, service_language
from skport.errors import ConfigError
from skport.games.endfield import endpoints as ep
from skport.games.endfield.identity import Role, Target, parse_roles, select_role
from skport.games.endfield.pulls import PullHistoryAPI

if TYPE_CHECKING:
    from skport.api.raw import SkportAPI


class EndfieldRawAPI:
    """Access asynchronous Endfield endpoints through a shared SKPORT API.

    Get this group from `api.endfield` or `client.endfield.raw`. Endpoint
    methods expose the decoded envelope's `data` value, including any
    unknown fields or explicit nulls. They skip model construction and
    stat calculation. `role_for()` resolves a binding to a role object.

    Signed reads use pooled accounts for public targets and the explicit
    account token for owner requests. On cacheable reads, `ttl=None` uses
    60 seconds and `ttl=0` bypasses the cache for that request. Owner
    methods check the binding separately using its default cache policy.

    Request failures propagate as [SkportError][skport.errors.SkportError]
    subclasses, including authentication, pool availability, rate limits,
    transport errors and malformed envelopes. See each method for specific
    input and selection errors.

    Attributes:
        api: Borrowed [SkportAPI][skport.api.raw.SkportAPI] that owns requests.
        pulls: [PullHistoryAPI][skport.games.endfield.pulls.PullHistoryAPI]
            for page iteration and owner history synchronization.
    """

    def __init__(self, api: SkportAPI) -> None:
        """Attach a raw endpoint group and its pull-history service.

        Args:
            api: Existing SKPORT API. Its owner manages its lifetime.
        """
        self.api = api
        self.pulls = PullHistoryAPI(self)

    async def detail(
        self,
        target: Target,
        *,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a player's public Endfield card snapshot.

        Args:
            target: Public SKPORT user, role and server from `resolve_target()`.
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw card data, normally a dictionary with the player's `detail`
            object, including the exposed roster and progress.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            PrivacyError: SKPORT reports the requested information as hidden.
            TargetNotFound: The requested target cannot be found.
        """
        return await self.api.request("GET", ep.DETAIL, params=target.query(), lang=lang, ttl=ttl)

    async def character(
        self,
        target: Target,
        *,
        char_id: str,
        operator_id: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read one public operator directly by its SKPORT character ID.

        Args:
            target: Public SKPORT user, role and server from `resolve_target()`.
            char_id: Nonempty opaque character ID from the game card.
            operator_id: Optional separate `operatorId`. Defaults to `char_id`
                if omitted or empty.
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw character payload, including the surrounding `detail` key
            when provided by the service.

        Raises:
            ConfigError: The character ID is empty or the language or TTL is invalid.
            PrivacyError: SKPORT reports that character details are hidden.
            TargetNotFound: The requested target cannot be found.
        """
        if not char_id:
            raise ConfigError("char_id must not be empty")
        params = {**target.query(), "operatorId": operator_id or char_id, "charId": char_id}
        return await self.api.request("GET", ep.CHARACTER, params=params, lang=lang, ttl=ttl)

    async def crisis_contract(
        self,
        target: Target,
        *,
        contract_id: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read public Contingency Contract progress and run records.

        Args:
            target: Public SKPORT user, role and server from `resolve_target()`.
            contract_id: Optional contract identifier. `None` omits the filter.
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw contract data, normally a dictionary with the reported
            contract status, indicators and run history.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            PrivacyError: SKPORT reports that the records are hidden.
            TargetNotFound: The requested target cannot be found.
        """
        params = target.query()
        if contract_id is not None:
            params["contractId"] = contract_id
        return await self.api.request("GET", ep.CONTRACT, params=params, lang=lang, ttl=ttl)

    async def owned_card(
        self,
        *,
        token: str,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a game card using the authenticated owner's role.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.
            ttl: Card cache lifetime in seconds. `None` uses 60 and zero
                bypasses the card cache.

        Returns:
            Raw owner card data, normally a dictionary with `detail`.

        Raises:
            ConfigError: The token, role header, language or TTL is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or response envelope is malformed.
        """
        owner = await self.role_for(token, role=role, lang=lang)
        return await self.api.request(
            "GET",
            ep.DETAIL,
            params={"roleId": owner.role_id, "serverId": owner.server_id},
            token=token,
            role=owner.game_role,
            lang=lang,
            ttl=ttl,
        )

    async def owned_character(
        self,
        *,
        token: str,
        char_id: str,
        operator_id: str | None = None,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read one operator from the authenticated owner's role.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            char_id: Nonempty opaque character ID from the owner's roster.
            operator_id: Optional separate `operatorId`. Defaults to `char_id`
                if omitted or empty.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.
            ttl: Character cache lifetime in seconds. `None` uses 60 and
                zero bypasses the character cache.

        Returns:
            Raw owner character payload, including the surrounding `detail`
            key when provided by the service.

        Raises:
            ConfigError: The character ID is empty, or the token, role header,
                language or TTL is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or response envelope is malformed.
        """
        if not char_id:
            raise ConfigError("char_id must not be empty")
        owner = await self.role_for(token, role=role, lang=lang)
        return await self.api.request(
            "GET",
            ep.CHARACTER,
            params={
                "roleId": owner.role_id,
                "serverId": owner.server_id,
                "operatorId": operator_id or char_id,
                "charId": char_id,
            },
            token=token,
            role=owner.game_role,
            lang=lang,
            ttl=ttl,
        )

    async def indie_hard(
        self,
        target: Target,
        *,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read the public Monument stages for one player.

        Args:
            target: Public SKPORT user, role and server from `resolve_target()`.
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw Monument data, normally a dictionary containing dungeon
            groups, clear flags and available run records.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            PrivacyError: SKPORT reports that the records are hidden.
            TargetNotFound: The requested target cannot be found.
        """
        return await self.api.request("GET", ep.MONUMENT, params=target.query(), lang=lang, ttl=ttl)

    async def enums(self, *, lang: str | Language | None = None, ttl: float | None = None) -> Any:
        """Read localized labels and icons for Endfield game values.

        Args:
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw enum data, normally a dictionary of groups such as `professions`.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request("GET", ep.ENUMS, lang=lang, ttl=ttl)

    async def wiki_catalog(
        self,
        *,
        type_sub_id: int | None = None,
        type_main_id: int | None = 1,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read the wiki catalog with optional category filters.

        Args:
            type_sub_id: Subcategory ID. Omit to leave the subcategory unfiltered.
            type_main_id: Main category ID, defaulting to 1 for the Endfield
                database. Pass `None` to omit the main category filter.
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw catalog data, normally a dictionary with a `catalog` list.
            The nested entries depend on the requested filters.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request(
            "GET",
            ep.WIKI_CATALOG,
            params={"typeMainId": type_main_id, "typeSubId": type_sub_id},
            lang=lang,
            ttl=ttl,
        )

    async def wiki_categories(self, *, lang: str | Language | None = None, ttl: float | None = None) -> Any:
        """Request wiki categories without sending either category filter.

        Args:
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw catalog data for the category tree and available filters.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.wiki_catalog(type_main_id=None, lang=lang, ttl=ttl)

    async def wiki_items(
        self,
        ids: Sequence[str | int],
        *,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Request one batch of wiki summaries using repeated `ids` keys.

        Args:
            ids: Wiki article IDs to send in order. Use
                [EndfieldClient.wiki_items][skport.games.endfield.client.EndfieldClient.wiki_items]
                for automatic deduplication and batching.
            lang: Wiki language or alias. Defaults to the API language and
                is also sent as a normalized query parameter.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw metadata, normally a dictionary containing `items`,
            `mainTypes` and `subTypes` maps. The service may omit IDs.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        language = parse_language(lang if lang is not None else self.api.config.lang)
        return await self.api.request(
            "GET", ep.WIKI_ITEMS, params={"ids": list(ids), "lang": language.value}, lang=language, ttl=ttl
        )

    async def wiki_search(
        self, keyword: str, *, lang: str | Language | None = None, ttl: float | None = None
    ) -> Any:
        """Send a keyword to the wiki search service unchanged.

        Args:
            keyword: Search text passed verbatim to the service.
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw search data, normally a dictionary with an `items` list
            in service order.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request("GET", ep.WIKI_SEARCH, params={"keyword": keyword}, lang=lang, ttl=ttl)

    async def wiki_item(
        self,
        item_id: str | int,
        *,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a wiki article without parsing its document.

        Args:
            item_id: Wiki article identifier, sent as a string.
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw article data. A dictionary containing `item=None` is
            preserved. The [typed lookup][skport.games.endfield.client.EndfieldClient.wiki_item]
            translates this case to `WikiNotFound`.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request("GET", ep.WIKI_INFO, params={"id": str(item_id)}, lang=lang, ttl=ttl)

    async def char_banners(self, *, lang: str | Language | None = None, ttl: float | None = None) -> Any:
        """Read published character banner listings from the wiki.

        Args:
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw banner data, normally a dictionary with a `list` of
            character pools and their published schedules.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request("GET", ep.CHAR_BANNERS, lang=lang, ttl=ttl)

    async def weapon_banners(self, *, lang: str | Language | None = None, ttl: float | None = None) -> Any:
        """Read published weapon banner listings from the wiki.

        Args:
            lang: Wiki language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            Raw banner data, normally a dictionary with a `list` of weapon
            pools and their published schedules. Use `weapon_pools()` for
            the pools in an owner's pull history.

        Raises:
            ConfigError: The language or cache lifetime is invalid.
            DecodeError: The service response envelope cannot be decoded.
        """
        return await self.api.request("GET", ep.WEAPON_BANNERS, lang=lang, ttl=ttl)

    async def role_for(
        self,
        token: str,
        *,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Role:
        """Match an owner selector against the supplied account's bindings.

        Both a role object and a role header select by game UID and server.
        The result uses the metadata from the matching binding.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                [automatic role selection][skport.games.endfield.identity.select_role].
            lang: Binding language or alias. Defaults to the API language.
            ttl: Binding cache lifetime in seconds. `None` uses 60 and zero
                requests a fresh binding.

        Returns:
            The [Role][skport.games.endfield.identity.Role] belonging to
            the selected account and server.

        Raises:
            ConfigError: The token, role header, language or TTL is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding response is malformed.
        """
        data = await self.api.binding(token=token, lang=lang, ttl=ttl)
        roles = parse_roles(data)
        if role is None:
            return select_role(roles)
        if isinstance(role, Role):
            return select_role(roles, role_id=role.role_id, server_id=role.server_id)
        parts = role.split("_")
        if len(parts) != 3 or parts[0] != "3":
            raise ConfigError("role must be an Endfield Role or a '3_<roleId>_<serverId>' header")
        return select_role(roles, role_id=parts[1], server_id=parts[2])

    async def attendance(
        self,
        *,
        token: str,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read the attendance calendar for a verified owner role.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.
            ttl: Attendance cache lifetime in seconds. `None` uses 60 and
                zero requests fresh calendar data.

        Returns:
            Raw calendar data, normally a dictionary with `calendar`,
            `hasToday` and reward metadata. Reading it makes no claim.

        Raises:
            ConfigError: The token, role header, language or TTL is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or response envelope is malformed.
        """
        owner = await self.role_for(token, role=role, lang=lang)
        return await self.api.request(
            "GET",
            ep.ATTENDANCE,
            token=token,
            role=owner.game_role,
            lang=lang,
            ttl=ttl,
        )

    async def check_in(
        self,
        *,
        token: str,
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> Any:
        """Submit one daily reward claim for a verified owner role.

        This POST changes account state. The client sends the claim once,
        without automatic retries. Success invalidates cached reads scoped
        to this owner token.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.

        Returns:
            Raw claim result, normally a dictionary with `awardIds` and
            available reward metadata.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            AlreadyCheckedIn: The service explicitly reports a previous claim.
            DecodeError: The binding or response envelope is malformed.
            NetworkError: The request fails in transit. Check attendance
                before submitting another claim if the outcome is uncertain.
        """
        owner = await self.role_for(token, role=role, lang=lang)
        return await self.api.request(
            "POST",
            ep.ATTENDANCE,
            payload={},
            token=token,
            role=owner.game_role,
            lang=lang,
            cache=False,
        )

    async def inventory(
        self,
        *,
        token: str,
        role: Role | str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read inventory for a verified owner role.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.
            ttl: Inventory cache lifetime in seconds. `None` uses 60 and
                zero requests fresh inventory data.

        Returns:
            Raw inventory data, normally a dictionary containing
            `userGameData`. This call performs no metadata enrichment.

        Raises:
            ConfigError: The token, role header, language or TTL is invalid.
            TargetNotFound: No unique role matches the owner's bindings.
            AuthError: SKPORT rejects the owner's credentials.
            DecodeError: The binding or response envelope is malformed.
        """
        owner = await self.role_for(token, role=role, lang=lang)
        return await self.api.request(
            "GET",
            ep.INVENTORY,
            params={"roleId": owner.role_id, "serverId": owner.server_id},
            token=token,
            role=owner.game_role,
            lang=lang,
            ttl=ttl,
        )

    async def news(self, *, lang: str | Language | None = None) -> Any:
        """Request the official game bulletin outside the SKPORT card service.

        Args:
            lang: SKPORT language or alias, converted to the bulletin
                service's locale. Defaults to the API language.

        Returns:
            Raw bulletin data, normally a dictionary with a `list` of
            notices. HTML in the announcement content is preserved.

        Raises:
            ConfigError: The language is unsupported or the API is closed.
            DecodeError: The bulletin envelope cannot be decoded.
            APIError: The bulletin service returns an unsuccessful response.
        """
        language = parse_language(lang or self.api.config.lang)
        return await self.api.external_request(
            "GET",
            self.api.config.hosts.news + ep.NEWS,
            params={
                "lang": service_language(language),
                "platform": "Windows",
                "channel": 6,
                "type": 0,
                "code": self.api.config.protocol.bulletin_code,
                "hideDetail": 0,
                "server": 3,
            },
            lang=language,
        )

    async def character_pulls(
        self,
        *,
        token: str,
        pool_type: str = "E_CharacterGachaPoolType_Special",
        seq_id: str = "",
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> Any:
        """Forward a single character history request to the pull service.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            pool_type: Character record stream, defaulting to
                `E_CharacterGachaPoolType_Special`.
            seq_id: Last row's `seqId` from the previous page. The empty
                default starts at the newest page.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.

        Returns:
            Decoded page data, normally a dictionary with `list` and `hasMore`.
            Use [iter_character_pages][skport.games.endfield.pulls.PullHistoryAPI.iter_character_pages]
            to follow continuations automatically.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: The selected role has no unique owner binding.
            AuthError: Authentication or record access is rejected.
            DecodeError: A response envelope or record authorization is malformed.
        """
        return await self.pulls.character_pulls(
            token=token,
            pool_type=pool_type,
            seq_id=seq_id,
            role=role,
            lang=lang,
        )

    async def weapon_pools(
        self,
        *,
        token: str,
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> Any:
        """Discover the weapon pools in an owner's pull history.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.

        Returns:
            Decoded pool data, typically a list of rows with `poolId`
            values for `weapon_pulls()`.

        Raises:
            ConfigError: The token, role header or language is invalid.
            TargetNotFound: The selected role has no unique owner binding.
            AuthError: Authentication or record access is rejected.
            DecodeError: A response envelope or record authorization is malformed.
        """
        return await self.pulls.weapon_pools(token=token, role=role, lang=lang)

    async def weapon_pulls(
        self,
        *,
        token: str,
        pool_id: str,
        seq_id: str = "",
        role: Role | str | None = None,
        lang: str | Language | None = None,
    ) -> Any:
        """Read one page of an owner's weapon pulls.

        Args:
            token: Nonempty SKPORT account token belonging to the owner.
            pool_id: Nonempty pool ID from `weapon_pools()`.
            seq_id: Last row's `seqId` from the previous page. The empty
                default starts at the newest page.
            role: Owner `Role` or `3_<roleId>_<serverId>` header. Omit for
                automatic selection from the owner's bindings.
            lang: Response language or alias. Defaults to the API language.

        Returns:
            Decoded page data, normally a dictionary with `list` and `hasMore`.

        Raises:
            ConfigError: The pool ID is empty or the token, role header or
                language is invalid.
            TargetNotFound: The selected role has no unique owner binding.
            AuthError: Authentication or record access is rejected.
            DecodeError: A response envelope or record authorization is malformed.
        """
        return await self.pulls.weapon_pulls(
            token=token, pool_id=pool_id, seq_id=seq_id, role=role, lang=lang
        )

    async def user_items(
        self,
        user_id: str | int,
        *,
        view_kind: int = 2,
        page_token: str = "",
        page_size: int = 20,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a page of a user's public SKPORT community feed.

        Args:
            user_id: Nonempty SKPORT community ID as a string or integer.
            view_kind: Service `viewKind` filter. Defaults to 2.
            page_token: Opaque continuation token. The empty default requests
                the initial page.
            page_size: Positive number of items to request. Defaults to 20.
            lang: Response language or alias. Defaults to the API language.
            ttl: Cache lifetime in seconds. `None` uses 60 and zero bypasses caching.

        Returns:
            The decoded feed data from
            [SkportAPI.user_items][skport.api.raw.SkportAPI.user_items],
            including any continuation information supplied by SKPORT.

        Raises:
            ConfigError: The user ID is blank or boolean, the page size is
                below one, or the language or TTL is invalid.
            PrivacyError: SKPORT reports that the feed is hidden.
            TargetNotFound: The requested target cannot be found.
        """
        return await self.api.user_items(
            user_id,
            view_kind=view_kind,
            page_token=page_token,
            page_size=page_size,
            lang=lang,
            ttl=ttl,
        )
