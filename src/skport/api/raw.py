"""Raw account, community, and game access over one request pipeline."""

from __future__ import annotations

from typing import Any

from skport.api import endpoints as ep
from skport.api.base import RequestAPI
from skport.config import Language, parse_language
from skport.errors import ConfigError
from skport.games.endfield.api import EndfieldRawAPI
from skport.games.endfield.endpoints import OWNER_PATHS
from skport.games.endfield.identity import Target, parse_roles, select_role


class SkportAPI(RequestAPI):
    """Fetch raw SKPORT account, community and game data asynchronously.

    Initialize with a sequence of viewer tokens or a prepared pool using the
    [RequestAPI][skport.api.base.RequestAPI] constructor. That base class also
    provides language views, warming, credential renewal and shutdown. Keep
    the API open while any borrowing [SkportClient][skport.client.SkportClient]
    uses it.

    For profile, card and binding reads, select one public SKPORT ID or
    explicitly supply the owner's account token. Raw helpers return the
    service's decoded `data` value. Use the game client to work with typed
    response models.

    Attributes:
        owner_paths (frozenset[str]): Endfield attendance and inventory paths that require
            an explicit account, even for a read.

    Examples:
        Resolve a public role, then read its raw card with the same API.

        ```python
        from skport import SkportAPI

        async def read_card(token: str, skport_id: str):
            async with SkportAPI(tokens=[token]) as api:
                target = await api.resolve_target(skport_id)
                return await api.endfield.detail(target)
        ```
    """

    owner_paths = OWNER_PATHS

    @property
    def endfield(self) -> EndfieldRawAPI:
        """Access raw Endfield endpoints for this API or language view.

        Returns:
            The [EndfieldRawAPI][skport.games.endfield.api.EndfieldRawAPI]
            group, created on first access and reused by this API instance.
        """
        group = getattr(self, "_endfield", None)
        if group is None or group.api is not self:
            group = self._endfield = EndfieldRawAPI(self)
        return group

    async def cards(
        self,
        *,
        skport_id: str | int | None = None,
        token: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read the visible game cards associated with one SKPORT account.

        Args:
            skport_id: Nonblank community ID for a public lookup. Omit for
                an owner lookup.
            token: Owner account token. Required when `skport_id` is omitted
                and mutually exclusive with it.
            lang: Optional language or alias overriding the API default.
            ttl: GET cache lifetime in seconds, 60 by default. Zero bypasses it.

        Returns:
            The decoded card listing from `data`, including any service-specific
            fields. A JSON null is returned as `None`.

        Raises:
            ConfigError: The identity selection, language or cache lifetime
                is invalid, or the API is closed.
            PrivacyError: The service identifies hidden game cards.
            SkportError: Another account, transport or response error occurred
                during [request][skport.api.base.RequestAPI.request].
        """
        params = _lookup(skport_id, token, "uid")
        return await self.request("GET", ep.CARDS, params=params, token=token, lang=lang, ttl=ttl)

    async def binding(
        self,
        *,
        skport_id: str | int | None = None,
        token: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a SKPORT user's visible game accounts and role bindings.

        Args:
            skport_id: Public SKPORT community ID to look up. Omit for the owner.
            token: Explicit owner account token in place of `skport_id`.
            lang: Optional language or alias overriding the API default.
            ttl: GET cache lifetime in seconds, 60 by default. Zero bypasses it.

        Returns:
            The raw `data` value, normally an object of app and account
            bindings. A JSON null is preserved as `None`. For a single
            public role use [resolve_target][skport.api.raw.SkportAPI.resolve_target].

        Raises:
            ConfigError: The request lacks exactly one valid identity, uses
                an invalid language or lifetime, or the API is closed.
            TargetNotFound: The service reports a missing public target.
            PrivacyError: The service identifies hidden binding data.
            SkportError: Another account, transport or response error occurred
                during [request][skport.api.base.RequestAPI.request].
        """
        params = _lookup(skport_id, token, "uid")
        return await self.request("GET", ep.BINDING, params=params, token=token, lang=lang, ttl=ttl)

    async def user(
        self,
        *,
        skport_id: str | int | None = None,
        token: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a social profile through the SKPORT API route.

        Args:
            skport_id: Public community ID. Omit to read the owner's profile.
            token: Owner account token to use in place of a public ID.
            lang: Optional language or alias overriding the API default.
            ttl: GET cache lifetime in seconds, 60 by default. Zero bypasses it.

        Returns:
            The decoded community profile from `data`, preserving original
            field names and any JSON null as `None`. For normalized public
            data use [skport_profile][skport.games.endfield.client.EndfieldClient.skport_profile].

        Raises:
            ConfigError: Identity, language or lifetime is invalid, or the
                API is closed. Provide exactly one of `skport_id` and `token`.
            TargetNotFound: The public profile could not be found.
            PrivacyError: The service reports a hidden profile.
            SkportError: Another account, transport or response error occurred
                during [request][skport.api.base.RequestAPI.request].
        """
        params = _lookup(skport_id, token, "id")
        return await self.request("GET", ep.PROFILE, params=params, token=token, lang=lang, ttl=ttl)

    async def web_user(
        self,
        *,
        skport_id: str | int | None = None,
        token: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
    ) -> Any:
        """Read a social profile through SKPORT's separate web route.

        Args:
            skport_id: Public community ID. Omit to read the owner's profile.
            token: Owner account token to use in place of a public ID.
            lang: Optional language or alias overriding the API default.
            ttl: GET cache lifetime in seconds, 60 by default. Zero bypasses it.

        Returns:
            The web endpoint's decoded `data` value, preserving its fields
            without conversion to a model. A JSON null becomes `None`.

        Raises:
            ConfigError: Identity, language or lifetime is invalid, or the
                API is closed. Provide exactly one of `skport_id` and `token`.
            TargetNotFound: The public profile could not be found.
            PrivacyError: The service reports a hidden profile.
            SkportError: Another account, transport or response error occurred
                during [request][skport.api.base.RequestAPI.request].
        """
        params = _lookup(skport_id, token, "id")
        return await self.request("GET", ep.WEB_PROFILE, params=params, token=token, lang=lang, ttl=ttl)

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
        """Fetch one page of a public user's community feed.

        Args:
            user_id: Nonblank SKPORT community ID for the feed.
            view_kind: Service view selector, passed through as `viewKind`.
                The default is 2.
            page_token: Opaque continuation value. The initial request
                sends the default empty string.
            page_size: Positive number of items to request, initially 20.
            lang: Optional language or alias overriding the API default.
            ttl: GET cache lifetime in seconds, 60 by default. Zero bypasses it.

        Returns:
            The raw `data` value for this page, including any pagination
            metadata supplied by SKPORT. A JSON null becomes `None`.
            Further pages require another call.

        Raises:
            ConfigError: The ID, page size, language or cache lifetime is
                invalid, or the API is closed.
            TargetNotFound: The service reports a missing public target.
            SkportError: Another account, transport or response error occurred
                during [request][skport.api.base.RequestAPI.request].
        """
        if page_size < 1:
            raise ConfigError("page_size must be positive")
        target = _lookup(user_id, None, "userId")
        return await self.request(
            "GET",
            ep.USER_ITEMS,
            params={**(target or {}), "viewKind": view_kind, "pageToken": page_token, "pageSize": page_size},
            lang=lang,
            ttl=ttl,
        )

    async def account_basic(self, *, token: str, lang: str | Language | None = None) -> Any:
        """Fetch publisher account details under an explicit owner lease.

        Args:
            token: Account token for the owner whose details to read.
            lang: Optional language or alias overriding the API default.

        Returns:
            The Gryphline account `data` value, possibly `None`. This
            uncached result can contain private account information.

        Raises:
            ConfigError: The account token or language is invalid, or the
                API or pool is closed.
            AuthError: The selected account failed authentication.
            PoolExhausted: The owner account is cooling down.
            SkportError: Another account, transport or response error occurred.
        """
        return await self._account_info(ep.ACCOUNT_BASIC, token, lang)

    async def third_party(self, *, token: str, lang: str | Language | None = None) -> Any:
        """Read the selected owner's third-party account connections.

        Args:
            token: Account token for the owner whose connections to read.
            lang: Optional language or alias overriding the API default.

        Returns:
            The raw Gryphline `data` describing linked accounts, possibly
            `None`. The result bypasses the signed response cache.

        Raises:
            ConfigError: The account token or language is invalid, or the
                API or pool is closed.
            AuthError: The selected account failed authentication.
            PoolExhausted: The owner account is cooling down.
            SkportError: Another account, transport or response error occurred.
        """
        return await self._account_info(ep.THIRD_PARTY, token, lang)

    async def _account_info(self, path: str, token: str, lang: str | Language | None) -> Any:
        """Serialize publisher-account reads with other requests using this token."""
        language = parse_language(lang or self.config.lang)
        async with self.pool.lease(token=token):
            return await self.external_request(
                "GET",
                self.config.hosts.account + path,
                params={"token": token},
                headers={"x-language": language.value},
                lang=language,
            )

    async def resolve_target(
        self,
        skport_id: str | int,
        *,
        role_id: str | int | None = None,
        server_id: str | int | None = None,
        lang: str | Language | None = None,
    ) -> Target:
        """Resolve a public SKPORT account to one visible Endfield role.

        Binding data is checked even when both filters are supplied.
        Explicit filters must select one role. Without filters the SDK can
        use the default binding and default role to resolve ambiguity.

        Args:
            skport_id: Public SKPORT community ID of the player.
            role_id: Optional Endfield role UID to match across bindings.
            server_id: Optional server ID to restrict the role selection.
            lang: Optional language or alias for the binding lookup.

        Returns:
            A [Target][skport.games.endfield.identity.Target] containing the
            community ID and the verified role and server IDs.

        Raises:
            ConfigError: The community ID or language is invalid, the API
                is closed, or a binding contains an invalid identifier.
            DecodeError: An expected binding object is malformed.
            TargetNotFound: No visible role matches or selection is ambiguous.
            PrivacyError: The target's binding information is hidden.
            SkportError: Another account, transport or response error occurred
                during [binding][skport.api.raw.SkportAPI.binding].
        """
        data = await self.binding(skport_id=skport_id, lang=lang)
        role = select_role(parse_roles(data), role_id=role_id, server_id=server_id)
        return Target(str(skport_id), role.role_id, role.server_id)


def _lookup(skport_id: str | int | None, token: str | None, parameter: str) -> dict[str, str] | None:
    """Require one identity mode before deciding whether to include a target query."""
    if skport_id is None and not token:
        raise ConfigError("provide skport_id for a public lookup or token for an owner lookup")
    if skport_id is not None and token is not None:
        raise ConfigError("provide either skport_id or token for this lookup")
    if skport_id is None:
        return None
    if isinstance(skport_id, bool) or not str(skport_id).strip():
        raise ConfigError("skport_id must be a nonempty identifier")
    return {parameter: str(skport_id).strip()}


AccountRawAPI = SkportAPI
"""Alias for [SkportAPI][skport.api.raw.SkportAPI] with the same constructor and methods."""
