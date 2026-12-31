"""One-shot asynchronous HTTP requests and raw response decoding."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlencode, urlsplit

import aiohttp
from yarl import URL

from skport.config import ClientConfig
from skport.errors import ConfigError, DecodeError, NetworkError
from skport.logging import get_logger

_log = get_logger("transport")


@dataclass(slots=True)
class RawResponse:
    """Hold a completed HTTP exchange after its network resources are released.

    [Transport.request][skport.transport.session.Transport.request] returns
    this object for all HTTP statuses. The API classifies the response
    separately after reading the body.

    Attributes:
        status: HTTP response status code.
        text: Decoded response body. Omitted from the representation.
        headers: Response headers, including any `Retry-After` value. Defaults
            to an empty dictionary and is omitted from the representation.
    """

    status: int
    text: str = field(repr=False)
    headers: Mapping[str, str] = field(default_factory=dict, repr=False)

    def json(self) -> Any:
        """Decode the stored response text as JSON.

        Returns:
            The decoded JSON object, array, scalar or `None` for JSON null.
            No service envelope is removed.

        Raises:
            DecodeError: The body cannot be decoded as JSON. The error
                includes the HTTP status and omits the response body.
        """
        try:
            return json.loads(self.text)
        except ValueError as exc:
            raise DecodeError("SKPORT returned malformed JSON", status=self.status) from exc


class Transport:
    """Send prepared asynchronous requests through one reusable aiohttp session.

    Signing, response classification, and retries belong to the API pipeline.
    A transport constructed directly should be closed by its caller. Closing
    it leaves an externally supplied session open.
    """

    def __init__(self, config: ClientConfig, session: aiohttp.ClientSession | None = None) -> None:
        """Configure connection reuse without sending a request.

        Args:
            config: Shared request settings. `timeout` applies to each call,
                including calls made through a supplied session.
            session: Optional open session owned by the caller. When omitted,
                the transport creates its own session on first access using
                the configured timeout and user agent.
        """
        self._config = config
        self._session = session
        self._owns_session = session is None
        self._closed = False
        self._close_lock = asyncio.Lock()

    @property
    def session(self) -> aiohttp.ClientSession:
        """Access the HTTP session from the running event loop.

        Returns:
            The borrowed or lazily created `aiohttp.ClientSession`, shared
            across subsequent requests.

        Raises:
            ConfigError: The transport or HTTP session is closed.
            RuntimeError: An owned session cannot be created outside a running loop.
        """
        if self._closed:
            raise ConfigError("transport is closed")
        if self._session is None:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self._config.timeout),
                headers={"User-Agent": self._config.user_agent},
            )
        if self._session.closed:
            raise ConfigError("HTTP session is closed")
        return self._session

    async def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        params: Mapping[str, Any] | Sequence[tuple[str, str]] | None = None,
        body: str | None = None,
    ) -> RawResponse:
        """Send one HTTP request and read its response text.

        The transport preserves already encoded paths and disables automatic
        redirects so request headers stay with the intended service.

        Args:
            method: HTTP verb to uppercase and send.
            url: Absolute service URL with an already encoded path.
            headers: Optional request headers to pass to aiohttp.
            params: Optional query mapping or ordered pairs appended to the
                URL. Ordered pairs preserve duplicate keys.
            body: Optional serialized text sent as request data.

        Returns:
            A [RawResponse][skport.transport.session.RawResponse] with status,
            response text and headers, including for redirects and HTTP errors.

        Raises:
            ConfigError: The transport or session is closed.
            NetworkError: The request timed out or aiohttp reported a client error.
            UnicodeDecodeError: The response cannot be decoded as text.
            ValueError: The URL parser rejects a malformed address.
        """
        if params:
            query = urlencode(params, doseq=True)
            url = f"{url}{'&' if '?' in url else '?'}{query}"
        endpoint = urlsplit(url).path
        started = asyncio.get_running_loop().time()
        status = None
        try:
            async with self.session.request(
                method.upper(),
                URL(url, encoded=True),
                headers=headers,
                data=body,
                timeout=aiohttp.ClientTimeout(total=self._config.timeout),
                allow_redirects=False,
            ) as response:
                status = response.status
                return RawResponse(response.status, await response.text(), dict(response.headers))
        except (TimeoutError, aiohttp.ClientError) as exc:
            raise NetworkError("HTTP request did not complete", path=endpoint) from exc
        finally:
            elapsed = asyncio.get_running_loop().time() - started
            _log.debug("%s %s status=%s duration_ms=%.0f", method.upper(), endpoint, status, elapsed * 1000)

    async def close(self) -> None:
        """Close any owned session and prevent further use of the transport.

        Borrowed sessions remain open. Repeated calls have no effect.
        """
        async with self._close_lock:
            if self._closed:
                return
            self._closed = True
            if self._owns_session and self._session is not None:
                await self._session.close()
            self._session = None
