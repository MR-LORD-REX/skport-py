"""Request headers for SKPORT game calls and related services."""

from __future__ import annotations

from dataclasses import dataclass, field

from skport.config import Language, Protocol
from skport.transport.signer import sign


@dataclass(frozen=True, slots=True)
class RequestSignature:
    """Group one signed request's headers and signature metadata.

    [game_headers][skport.transport.headers.game_headers] returns this frozen
    dataclass. Its representation hides the credential-bearing headers and
    signature. Keep the underlying values private.

    Attributes:
        headers: Prepared HTTP header dictionary for a single game request.
        timestamp: Unix timestamp in seconds represented as a string.
        signature: Signature value included in the headers.
    """

    headers: dict[str, str] = field(repr=False)
    timestamp: str
    signature: str = field(repr=False)


def account_headers(*, language: Language, user_agent: str) -> dict[str, str]:
    """Prepare base headers for publisher account and login requests.

    Args:
        language: Normalized SKPORT response language.
        user_agent: HTTP client identifier from the configuration.

    Returns:
        A new header dictionary with `User-Agent`, `x-language` and a JSON
        content type.
    """
    return {
        "User-Agent": user_agent,
        "x-language": language.value,
        "Content-Type": "application/json",
    }


def game_headers(
    *,
    language: Language,
    protocol: Protocol,
    user_agent: str,
    cred: str,
    salt: str,
    path: str,
    body: str = "",
    game_role: str | None = None,
) -> RequestSignature:
    """Prepare signed headers for a single SKPORT game request.

    The signed request pipeline normally calls this helper with credentials
    from the currently leased account.

    Args:
        language: Normalized locale to send in the SKPORT language header.
        protocol: Deployment [Protocol][skport.config.Protocol] settings.
        user_agent: HTTP client identifier from the configuration.
        cred: SKPORT credential belonging to the current account.
        salt: Signing key associated with that credential.
        path: Endpoint path without the host or query.
        body: Serialized request content used for signing, empty by default.
        game_role: Optional verified owner role header. Public requests omit it.

    Returns:
        A [RequestSignature][skport.transport.headers.RequestSignature] with
        the complete game headers, timestamp and signature.
    """
    signed = sign(
        path,
        body,
        salt,
        platform=protocol.platform,
        version=protocol.version,
    )
    timestamp = signed["timestamp"]
    headers = {
        "cred": cred,
        "platform": protocol.platform,
        "vName": protocol.version,
        "timestamp": timestamp,
        "sign": signed["sign"],
        "sk-language": language.value,
        "Content-Type": "application/json",
        "User-Agent": user_agent,
        "Origin": protocol.origin,
        "Referer": f"{protocol.origin}/",
        "Accept": "*/*",
    }
    if game_role:
        headers["sk-game-role"] = game_role
    return RequestSignature(headers, timestamp, signed["sign"])


def plain_headers(*, user_agent: str) -> dict[str, str]:
    """Prepare a minimal header set for unsigned service requests.

    Args:
        user_agent: HTTP client identifier from the configuration.

    Returns:
        A new dictionary with `User-Agent` and a JSON content type.
    """
    return {"User-Agent": user_agent, "Content-Type": "application/json"}
