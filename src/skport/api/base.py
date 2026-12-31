"""Shared API lifecycle, caching, and transport entry points."""

from __future__ import annotations

import asyncio
import copy
import math
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Any, Self
from urllib.parse import urlsplit

from skport.api import endpoints as ep
from skport.api.request import SAFE_METHODS, execute, query_pairs
from skport.auth import AuthFlow, TokenPool
from skport.cache import TTLCache
from skport.config import ClientConfig, Language, parse_language
from skport.errors import ConfigError, DecodeError, SkportError, check_envelope
from skport.logging import fingerprint
from skport.metrics import Metrics
from skport.transport import RetryPolicy, Transport, compact_json, plain_headers, retry_after_seconds


@dataclass(slots=True)
class _Lifecycle:
    closed: bool = False
    closing: bool = False
    active: dict[asyncio.Task[Any], asyncio.Future[None]] = field(default_factory=dict)


class RequestAPI:
    """Coordinate authentication, caching and asynchronous HTTP requests.

    [SkportAPI][skport.api.raw.SkportAPI] adds account, community and game
    endpoints to this base. Use `async with` or await `close()` on the
    original API when all requests and language views are finished.

    Attributes:
        config (ClientConfig): Effective settings after constructor overrides.
        transport (Transport): HTTP transport shared by signed and external requests.
        pool (TokenPool): Account manager that prepares credentials and
            controls concurrent use of each account.
        cache (TTLCache | None): Cache for eligible GET responses, or `None`
            when disabled.
        metrics (Metrics): Counters and samples for signed request attempts.
        retry (RetryPolicy): Attempt limit and delays for safe reads.
        owner_paths: Endpoint paths that always require a specific account.
            Subclasses can extend the empty default.
    """

    owner_paths: frozenset[str] = frozenset()

    def __init__(
        self,
        tokens: Sequence[str] | None = None,
        *,
        pool: TokenPool | None = None,
        config: ClientConfig | None = None,
        transport: Transport | None = None,
        cache: TTLCache | bool | None = None,
        metrics: Metrics | None = None,
        retry: RetryPolicy | None = None,
        lang: str | Language | None = None,
        **settings: Any,
    ) -> None:
        """Set up request resources without contacting SKPORT.

        Args:
            tokens: Nonempty sequence of nonblank account tokens for a new
                pool. Pass these or `pool`. Duplicate tokens share one unit.
            pool: Optional prepared pool owned by the caller. Its transport
                and configuration supply defaults for this API.
            config: Optional base configuration. Defaults to the pool's
                configuration when supplied, otherwise `ClientConfig()`.
            transport: Caller-owned HTTP transport. If omitted, reuse the
                pool's transport or create one for a new pool.
            cache: Optional response cache or boolean override. `None` follows
                the configuration. Closing the API also clears and closes
                a cache supplied here.
            metrics: Optional collector to share. Defaults to a new collector.
            retry: Optional policy overriding `max_attempts` and `retry_backoff`
                for requests on this API.
            lang: Optional default language or alias overriding the base locale.
            **settings: Other [ClientConfig][skport.config.ClientConfig] field
                overrides applied to a copy. They do not reconfigure previously
                constructed pools or transports.

        Raises:
            ConfigError: Tokens are missing or invalid, both identity sources
                were provided, or a setting fails validation.
            TypeError: An override names an unknown configuration field.
        """
        if isinstance(tokens, (str, bytes)):
            raise ConfigError("tokens must be a sequence of account tokens")
        if tokens is not None and pool is not None:
            raise ConfigError("provide tokens or a prepared pool, not both")
        base = config or (pool.config if pool is not None else ClientConfig())
        if lang is not None:
            settings["lang"] = parse_language(lang)
        self.config = replace(base, **settings)
        self.transport = transport or (pool.flow.transport if pool is not None else Transport(self.config))
        self._owns_transport = transport is None and pool is None
        self.pool = (
            pool
            if pool is not None
            else TokenPool(list(tokens or []), self.config, AuthFlow(self.config, self.transport))
        )
        self._owns_pool = pool is None
        self.cache = (
            cache
            if isinstance(cache, TTLCache)
            else (
                TTLCache(self.config.cache_size) if (self.config.cache if cache is None else cache) else None
            )
        )
        self.metrics = metrics if metrics is not None else Metrics()
        self.retry = retry or RetryPolicy(
            attempts=self.config.max_attempts, backoff=self.config.retry_backoff
        )
        self._state = _Lifecycle()
        self._view = False
        self._close_lock = asyncio.Lock()
        self._credential_cache: dict[tuple[str, str, str], tuple[float, str]] = {}

    async def __aenter__(self) -> Self:
        """Enter the API context without authenticating.

        Returns:
            This API or language view.

        Raises:
            ConfigError: The API has closed or is closing to new operations.
        """
        self._assert_open()
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the API when the context ends, propagating any block error."""
        await self.close()

    def _assert_open(self) -> None:
        task = asyncio.current_task()
        if self._state.closed or (self._state.closing and task not in self._state.active):
            raise ConfigError("API is closed")

    @contextmanager
    def _operation(self) -> Iterator[None]:
        self._assert_open()
        task = asyncio.current_task()
        owned = task is not None and task not in self._state.active
        if owned and task is not None:
            self._state.active[task] = asyncio.get_running_loop().create_future()
        try:
            yield
        finally:
            if owned and task is not None:
                completion = self._state.active.pop(task)
                if not completion.done():
                    completion.set_result(None)

    def with_language(self, lang: str | Language) -> Self:
        """Select a default language without changing this API.

        Args:
            lang: Language member or alias for requests through the view.

        Returns:
            A shallow copy of the same API type with its own configuration.
            The view shares the pool, transport, cache, metrics and lifecycle.
            Closing the view has no effect. Closing the original API also
            prevents new operations through the view.

        Raises:
            ConfigError: The locale is unsupported or shutdown has begun.
        """
        if self._state.closed or self._state.closing:
            raise ConfigError("API is closed")
        view = copy.copy(self)
        view.config = replace(self.config, lang=parse_language(lang))
        view._view = True
        return view

    async def warm(self) -> None:
        """Prepare public accounts concurrently before serving requests.

        This optional step loads or obtains credentials and renews them if
        due. One ready account is sufficient for success.

        Raises:
            ConfigError: The API or pool is closed.
            PoolExhausted: No public account could be prepared.
        """
        with self._operation():
            await self.pool.warm_all()

    async def refresh(self, *, token: str) -> None:
        """Renew the selected account's credential under its request lease.

        The pool authenticates a new account if needed. A rejected renewal
        triggers a full login for the same account.

        Args:
            token: Account token belonging to the owner to refresh.

        Raises:
            ConfigError: The token is invalid, the API or pool is closed,
                or the configured credential store could not be written.
            PoolExhausted: The selected account is cooling down.
            AuthError: The service rejected the account login.
            DecodeError: A credential response is malformed.
            NetworkError: An authentication request failed to complete.
            APIError: An authentication endpoint returned an HTTP error
                such as a rate limit or server failure.
        """
        with self._operation():
            async with self.pool.lease(token=token) as unit:
                assert unit.credential is not None
                await self.pool.renew(unit, unit.credential.generation)

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        payload: Mapping[str, Any] | None = None,
        token: str | None = None,
        role: str | None = None,
        lang: str | Language | None = None,
        ttl: float | None = None,
        cache: bool = True,
    ) -> Any:
        """Send a signed request to the configured SKPORT game host.

        Safe reads can retry transient failures and recover a rejected
        credential. Public reads can select another eligible account.
        Writes run once, even on a timeout. On success a write invalidates
        cached responses for that account.

        Args:
            method: HTTP verb, converted to uppercase. GET, HEAD and OPTIONS
                are treated as safe. Other verbs require an explicit token.
            path: Absolute endpoint path beginning with a single slash,
                without a query string or fragment.
            params: Optional query mapping. Lists and tuples repeat the key,
                `None` values are skipped, and order is preserved.
            payload: Optional JSON object serialized as the request body.
                Use query parameters for GET requests, whose cache keys
                exclude the body.
            token: Optional explicit account token. Required for writes,
                owner paths, role headers and untargeted account lookups.
                Omitting it for public reads uses the viewer pool.
            role: Optional owner game-role header. Prefer the game helpers
                to validate the role against the account's bindings.
            lang: Language or alias for this request. Defaults to `config.lang`.
            ttl: Finite, nonnegative GET cache lifetime in seconds. `None`
                selects 60 seconds. Zero bypasses caching for this call.
            cache: Allow the configured response cache for eligible GETs.
                Set to `False` to bypass both reading and storing the result.

        Returns:
            The decoded service `data` value, which may be a dictionary, list,
            scalar or `None`. Cached responses are returned as deep copies.

        Raises:
            ConfigError: The API is closed or the path, account selection,
                language or cache lifetime is invalid.
            PoolExhausted: No eligible account is available.
            AuthError: Authentication failed after applicable recovery.
            NetworkError: The HTTP exchange failed or timed out.
            DecodeError: The response is malformed or lacks expected data.
            APIError: The service rejected the operation. See
                [check_envelope][skport.errors.check_envelope] for subclasses.
            TypeError: The payload contains a value that cannot be JSON encoded.
            ValueError: The payload contains a non-finite number or a cycle.
        """
        with self._operation():
            method = method.upper()
            if not path.startswith("/") or "?" in path or "#" in path or path.startswith("//"):
                raise ConfigError("path must be an absolute endpoint path without a query")
            if method not in SAFE_METHODS and token is None:
                raise ConfigError("write requests require an explicit account token")
            if path in self.owner_paths and token is None:
                raise ConfigError("this endpoint requires an explicit owner token")
            if role and token is None:
                raise ConfigError("owner role headers require an explicit account token")
            if path in (ep.CARDS, ep.BINDING, ep.PROFILE, ep.WEB_PROFILE) and token is None:
                identity = (params or {}).get("uid", (params or {}).get("id"))
                if identity is None or isinstance(identity, bool) or not str(identity).strip():
                    raise ConfigError("owner lookups require an explicit account token")
            language = parse_language(lang if lang is not None else self.config.lang)
            body = compact_json(payload) if payload is not None else None
            seconds = 60.0 if ttl is None else ttl
            if not math.isfinite(seconds) or seconds < 0:
                raise ConfigError("ttl must be finite and nonnegative")
            scope = fingerprint(token.strip()) if token is not None else "public"
            key = (
                self.config.hosts.game,
                language.value,
                method,
                path,
                tuple(query_pairs(params)),
                role,
                scope,
            )

            async def fetch() -> Any:
                return await execute(self, method, path, params, body, token, role, language)

            if method == "GET" and cache and seconds > 0 and self.cache is not None:
                result = await self.cache.get(key, seconds, fetch)
            else:
                result = await fetch()
            if method not in SAFE_METHODS and self.cache is not None:
                self.cache.drop(lambda key: isinstance(key, tuple) and key[-1] == scope)
            return result

    async def external_request(
        self,
        method: str,
        url: str,
        *,
        params: Mapping[str, Any] | None = None,
        payload: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        lang: str | Language | None = None,
        envelope: bool = True,
    ) -> Any:
        """Send an unsigned JSON request using the shared transport.

        Used for account, binding, pull-record and bulletin services. Account
        helpers acquire their own lease. This call does no account selection,
        game signing or response caching. Only safe methods can retry.

        Args:
            method: HTTP verb, converted to uppercase.
            url: Absolute URL of the intended service endpoint.
            params: Optional ordered query mapping. Lists and tuples create
                repeated keys and `None` values are omitted.
            payload: Optional JSON object to serialize for the request body.
            headers: Optional request headers overriding defaults of the
                same name. Only send sensitive values to trusted services.
            lang: Optional language or alias used for both language headers.
                Defaults to the API's configured language.
            envelope: Validate the service envelope by default. Set to
                `False` for an endpoint returning standalone JSON on HTTP 200.

        Returns:
            The service `data` field, or the full decoded JSON value on
            HTTP 200 with `envelope=False`. Either can be `None`.

        Raises:
            ConfigError: The API is closed or the language is unsupported.
            AuthError: The service rejected authentication.
            NetworkError: The HTTP exchange failed or timed out.
            DecodeError: JSON or a required response envelope is malformed.
            APIError: An HTTP or business failure was reported.
            TypeError: The payload contains a value that cannot be JSON encoded.
            ValueError: The payload contains a non-finite number or a cycle.
        """
        with self._operation():
            method = method.upper()
            language = parse_language(lang if lang is not None else self.config.lang)
            merged = {
                **plain_headers(user_agent=self.config.user_agent),
                "sk-language": language.value,
                "x-language": language.value,
                **dict(headers or {}),
            }
            body = compact_json(payload) if payload is not None else None
            attempts = self.retry.attempts if method in SAFE_METHODS else 1
            for attempt in range(1, attempts + 1):
                try:
                    response = await self.transport.request(
                        method, url, params=query_pairs(params), body=body, headers=merged
                    )
                    try:
                        data = response.json()
                    except DecodeError:
                        if response.status < 400:
                            raise
                        data = None
                    if not envelope and response.status == 200:
                        return data
                    return check_envelope(
                        data,
                        status=response.status,
                        path=urlsplit(url).path,
                        method=method,
                        retry_after=retry_after_seconds(response.headers.get("Retry-After")),
                    )
                except SkportError as exc:
                    exc.attempt = attempt
                    if method not in SAFE_METHODS or not exc.retryable or attempt == attempts:
                        raise
                    await self.retry.sleep(attempt, exc.retry_after)
            raise AssertionError("unreachable request state")

    async def close(self) -> None:
        """Stop new operations and release shared request resources.

        The original API closes its response cache, including an injected
        cache, and waits for other active operations. It clears retained
        pull-record credentials and closes the pool and transport it created.
        Caller-supplied pools and transports remain open. Repeated calls
        and calls on a language view have no effect.
        """
        if self._view:
            return
        async with self._close_lock:
            if self._state.closed:
                return
            self._state.closing = True
            if self.cache is not None:
                await self.cache.close()
            task = asyncio.current_task()
            active = [done for item, done in self._state.active.items() if item is not task]
            if active:
                await asyncio.gather(*(asyncio.shield(done) for done in active), return_exceptions=True)
            if self._owns_pool:
                await self.pool.close()
            self._credential_cache.clear()
            if self._owns_transport:
                await self.transport.close()
            self._state.closed = True
