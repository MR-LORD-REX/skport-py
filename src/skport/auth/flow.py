"""Asynchronous SKPORT login and credential renewal."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from skport.auth.credential import Credential
from skport.config import ClientConfig
from skport.errors import DecodeError, check_envelope
from skport.transport import RawResponse, Transport, account_headers, compact_json, retry_after_seconds

_GRANT = "/user/oauth2/v2/grant"
_CREDENTIAL = "/web/v1/user/auth/generate_cred_by_code"
_REFRESH = "/web/v1/auth/refresh"


class AuthFlow:
    """Authenticate an account and renew its SKPORT credential.

    The pool normally invokes these coroutines under its account lock and
    manages caching. A standalone flow performs each exchange on demand.

    Attributes:
        config (ClientConfig): Login language, hosts and protocol settings.
        transport (Transport): Caller-owned HTTP transport used for all exchanges.
    """

    def __init__(self, config: ClientConfig, transport: Transport) -> None:
        """Bind the flow to existing request resources.

        Args:
            config: [ClientConfig][skport.config.ClientConfig] for the deployment.
            transport: Open [Transport][skport.transport.session.Transport].
                The caller is responsible for closing it.
        """
        self.config = config
        self.transport = transport

    async def authenticate(self, token: str) -> Credential:
        """Exchange an account token for a SKPORT credential.

        The two-request login consumes the application grant immediately.
        The returned credential can be used across languages. This operation
        leaves game binding discovery to the caller.

        Args:
            token: Account token supplied by the account owner.

        Returns:
            A new [Credential][skport.auth.credential.Credential] with
            reusable login state and the account IDs supplied by the service.

        Raises:
            AuthError: An account grant or credential exchange was rejected.
            DecodeError: A response is malformed or a required value is absent.
            APIError: An endpoint reported a rate limit or another HTTP failure.
            NetworkError: An HTTP exchange did not complete.
            ConfigError: The configured deployment or transport is unavailable.
        """
        headers = account_headers(language=self.config.lang, user_agent=self.config.user_agent)
        grant_response = await self.transport.request(
            "POST",
            f"{self.config.hosts.account}{_GRANT}",
            headers=headers,
            body=compact_json({"appCode": self.config.protocol.app_code, "token": token, "type": 0}),
        )
        grant = self._data(grant_response, _GRANT)
        grant_code = self._required(grant, "code", _GRANT)
        response = await self.transport.request(
            "POST",
            f"{self.config.hosts.game}{_CREDENTIAL}",
            headers={
                **headers,
                "platform": self.config.protocol.platform,
                "vName": self.config.protocol.version,
            },
            body=compact_json({"kind": 1, "code": grant_code}),
        )
        data = self._data(response, _CREDENTIAL)
        return Credential(
            token=token,
            cred=self._required(data, "cred", _CREDENTIAL),
            salt=self._required(data, "token", _CREDENTIAL),
            user_id=str(data.get("userId") or ""),
            account_uid=str(grant.get("uid") or ""),
        )

    async def refresh(self, credential: Credential) -> Credential:
        """Update the signing key of an existing SKPORT credential in place.

        Args:
            credential: Login state for the account to renew.

        Returns:
            The same [Credential][skport.auth.credential.Credential] with
            its new key, renewal timestamps and incremented generation.

        Raises:
            AuthError: The service rejected renewal. The calling pool can
                attempt a new login for that account.
            DecodeError: The response or replacement key is malformed.
            APIError: The endpoint reported a rate limit or another HTTP failure.
            NetworkError: The renewal request did not complete.
            ConfigError: The configured deployment or transport is unavailable.
        """
        headers = {
            **account_headers(language=self.config.lang, user_agent=self.config.user_agent),
            "cred": credential.cred,
            "platform": self.config.protocol.platform,
            "vName": self.config.protocol.version,
        }
        response = await self.transport.request("GET", f"{self.config.hosts.game}{_REFRESH}", headers=headers)
        data = self._data(response, _REFRESH)
        credential.salt = self._required(data, "token", _REFRESH)
        credential.touch()
        return credential

    @staticmethod
    def _data(response: RawResponse, path: str) -> Mapping[str, Any]:
        delay = retry_after_seconds(
            response.headers.get("Retry-After") or response.headers.get("retry-after")
        )
        try:
            payload = response.json()
        except DecodeError:
            if response.status >= 400:
                check_envelope(None, status=response.status, path=path, retry_after=delay)
            raise
        if not isinstance(payload, Mapping):
            raise DecodeError("authentication response must be an object", status=response.status, path=path)
        data = check_envelope(payload, status=response.status, path=path, retry_after=delay)
        if not isinstance(data, Mapping):
            raise DecodeError(
                "authentication response data must be an object", status=response.status, path=path
            )
        return data

    @staticmethod
    def _required(data: Mapping[str, Any], key: str, path: str) -> str:
        value = data.get(key)
        if not isinstance(value, str) or not value:
            raise DecodeError("authentication response is missing a required credential", path=path)
        return value
