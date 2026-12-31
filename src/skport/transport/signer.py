"""Serialization and signing helpers used by the SKPORT request pipeline."""

from __future__ import annotations

import hashlib
import hmac
import json
import time


def compact_json(value: object) -> str:
    """Serialize request data to compact JSON while preserving Unicode.

    Args:
        value: JSON-serializable data with finite numeric values.

    Returns:
        The serialized string without extra separator whitespace. Mapping
        keys retain their input order.

    Raises:
        TypeError: A value or dictionary key cannot be serialized.
        ValueError: The input contains a cycle or a non-finite number.
    """
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def base_headers(timestamp: str, *, platform: str = "3", version: str = "1.0.0") -> dict[str, str]:
    """Prepare the ordered protocol fields used by the signer.

    Args:
        timestamp: Unix timestamp in seconds as a string.
        platform: SKPORT platform code, defaulting to `"3"`.
        version: Web client version, defaulting to `"1.0.0"`.

    Returns:
        A new dictionary containing platform, timestamp, an empty device
        identifier and the client version.
    """
    return {"platform": platform, "timestamp": timestamp, "dId": "", "vName": version}


def sign_payload(
    path: str, body: str, salt: str, timestamp: str, *, platform: str, version: str
) -> dict[str, str]:
    """Sign prepared request content using an explicit timestamp.

    Args:
        path: Endpoint path without the host or query string.
        body: Prepared query or serialized request content.
        salt: Signing key for the current account credential.
        timestamp: Unix timestamp in seconds as a string.
        platform: Deployment's SKPORT platform code.
        version: Deployment's web client version.

    Returns:
        A new dictionary containing the fixed protocol fields and the
        request signature. Keep the returned values private.
    """
    headers = base_headers(timestamp, platform=platform, version=version)
    encoded = compact_json(headers)
    message = f"{path}{body}{timestamp}{encoded}"
    digest = hmac.new(salt.encode(), message.encode(), hashlib.sha256).hexdigest()
    return {**headers, "sign": hashlib.md5(digest.encode()).hexdigest()}


def sign(
    path: str,
    body: str,
    salt: str,
    *,
    timestamp: str | None = None,
    platform: str = "3",
    version: str = "1.0.0",
) -> dict[str, str]:
    """Prepare signing fields for a single SKPORT request.

    Args:
        path: URL path without the host, exactly as it appears in the request.
        body: Canonical query for safe reads or compact JSON for a write.
        salt: Per-credential signing key.
        timestamp: Optional Unix timestamp in seconds as a string. Omitted
            or empty values select the current whole second.
        platform: SKPORT client platform code, defaulting to `"3"`.
        version: Web client version, defaulting to `"1.0.0"`.

    Returns:
        A dictionary of signing fields including `platform`, `timestamp`,
        `dId`, `vName` and `sign`. The request pipeline builds the complete
        HTTP header set separately.
    """
    ts = timestamp or str(int(time.time()))
    return sign_payload(path, body, salt, ts, platform=platform, version=version)
