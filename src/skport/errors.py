"""Public exceptions and context-sensitive response classification."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class SkportError(Exception):
    """Catch SDK failures and inspect any available request context.

    Catch a specific subclass when recovery depends on the cause. For
    example, a [PrivacyError][skport.errors.PrivacyError] can be handled
    separately from a [NetworkError][skport.errors.NetworkError].

    Attributes:
        message (str): Text returned by `str(error)`.
        code (int | str | None): Business code from the response, if available.
        status (int | None): HTTP status, or `None` if the failure has no status.
        path (str): Endpoint path without query parameters, empty if unknown.
        retry_after (float | None): Suggested delay in seconds when the service provides one.
        attempt (int | None): One-based attempt number if assigned by the request pipeline.
        context (dict[str, Any]): Mutable copy of the supplied metadata with `endpoint`,
            `status` and `api_code` populated. Signed calls can add a
            request ID and attempt number.
        retryable (bool): Class flag used by the retry policy on safe requests.
    """

    retryable = False

    def __init__(
        self,
        message: str = "",
        *,
        code: int | str | None = None,
        status: int | None = None,
        path: str = "",
        retry_after: float | None = None,
        attempt: int | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        """Capture a failure with optional diagnostic information.

        Args:
            message: Human-readable explanation. Defaults to an empty string.
            code: Optional service response code.
            status: Optional HTTP status.
            path: Request path, defaulting to empty. A query string is removed.
            retry_after: Optional server-requested delay in seconds.
            attempt: Optional request attempt number, starting at one.
            context: Additional metadata to copy. Supply only non-sensitive
                values. Endpoint, status and API code come from the arguments.
        """
        super().__init__(message)
        self.message = message
        self.code = code
        self.status = status
        self.path = path.split("?", 1)[0]
        self.retry_after = retry_after
        self.attempt = attempt
        self.context = dict(context or {})
        self.context.update(endpoint=self.path, status=status, api_code=code)

    def __repr__(self) -> str:
        """Show the exception class, code, HTTP status and endpoint path."""
        return f"{type(self).__name__}(code={self.code!r}, status={self.status!r}, path={self.path!r})"


class ConfigError(SkportError):
    """An argument, client setting or resource state prevents the operation.

    Examples include an unsupported locale, an ambiguous choice of account
    and an attempt to send a request after closing the API.
    """


class NetworkError(SkportError):
    """A timeout or HTTP client error prevented a complete response.

    Safe requests can retry. A failed write may already have reached the
    server, so check the account state before submitting the action again.

    Attributes:
        retryable (bool): `True` for network failures. The pipeline also checks
            the method and the remaining attempt budget before retrying.
    """

    retryable = True


class AuthError(SkportError):
    """An account token, login grant or SKPORT credential was rejected.

    A signed safe request can attempt one credential renewal per account
    before reporting an authentication failure.
    """


class APIError(SkportError):
    """An HTTP or service response indicates a failed operation.

    Catch this class for general service rejections, including its more
    specific subclasses. Inspect `status`, `code` and `path` together because
    the same code can have different meanings on different endpoints.
    """


class ServerError(APIError):
    """The server returned a temporary failure or an HTTP server error.

    Attributes:
        retryable (bool): `True` so safe requests can retry while attempts remain.
    """

    retryable = True


class RateLimitError(APIError):
    """The service throttled a request by HTTP status or business code.

    When supplied, `retry_after` is the server's requested delay in seconds.

    Attributes:
        retryable (bool): `True` so the policy can schedule another safe read.
    """

    retryable = True


class AlreadyCheckedIn(APIError):
    """The attendance service reports an existing daily reward claim.

    The classifier requires a matching attendance POST and an explicit
    already-claimed message. Other rejections can raise `APIError`.
    """


class ForbiddenError(APIError):
    """Access was denied by the service.

    A 403 response raises this error. A specific visibility signal in a
    service message can raise its subclass `PrivacyError`.
    """


class PrivacyError(ForbiddenError):
    """The service explicitly identifies the requested information as hidden."""


class TargetNotFound(APIError):
    """A resource was not found or a target could not be selected uniquely.

    For ambiguous Endfield bindings, supply both the role and server IDs.
    This error also covers HTTP 404 responses in the envelope classifier.
    """


class WikiNotFound(APIError):
    """The wiki lookup did not provide a published article for the ID and locale."""


class PoolExhausted(SkportError):
    """No eligible account can be leased for the operation.

    Public selection can exhaust its candidates through exclusions, failed
    logins or cooldowns. An explicitly selected account in cooldown can also
    raise this error with the remaining wait in `retry_after`.
    """


class TokenNotInPool(SkportError):
    """Represent an account token absent from a pool.

    The built-in [TokenPool][skport.auth.pool.TokenPool] retains new
    explicit owner accounts separately, so that lookup does not raise this
    exported exception for an owner outside public rotation.
    """


class MappingError(SkportError):
    """A game entity cannot be resolved to one canonical asset.

    Partial character builds can report this as an issue. Selecting the
    strict missing-asset policy allows the underlying error to propagate.
    """


class AssetError(SkportError):
    """A canonical asset could not be loaded, validated or installed.

    Also used for invalid Enka image paths, a missing offline snapshot
    and operations on a closed asset manager.
    """


class UnsupportedFormula(SkportError):
    """A requested stat calculation uses a formula the engine cannot evaluate."""


class DecodeError(SkportError):
    """Response JSON, its service envelope or an expected data structure is malformed."""


AUTH_PATHS = frozenset(
    {
        "/user/oauth2/v2/grant",
        "/web/v1/auth/refresh",
        "/web/v1/user/auth/generate_cred_by_code",
    }
)
"""Login and renewal paths with authentication-specific error handling."""

RATE_LIMIT_CODES = frozenset({10002, 10003, 429})
"""Business codes classified as rate limiting, even on a successful HTTP exchange."""

TRANSIENT_STATUS = frozenset({408, 425, 500, 502, 503, 504})
"""HTTP statuses recognized by [is_transient][skport.errors.is_transient] in addition to 429."""

ATTENDANCE_PATH = "/web/v1/game/endfield/attendance"
"""Endpoint where a duplicate POST claim can raise `AlreadyCheckedIn`."""


def envelope(payload: Any) -> tuple[int | str | None, str, Any]:
    """Read the common fields without checking whether the request succeeded.

    Args:
        payload: Decoded JSON object returned by the service.

    Returns:
        A tuple of the `code` (falling back to `status`), message string and
        unmodified `data`. Absent codes and data become `None`. An absent
        message becomes an empty string. Treat server messages as sensitive.

    Raises:
        DecodeError: The payload is not a mapping.
    """
    if not isinstance(payload, Mapping):
        raise DecodeError("expected a JSON response object")
    code = payload.get("code", payload.get("status"))
    return code, str(payload.get("message") or payload.get("msg") or ""), payload.get("data")


def check_envelope(
    payload: Any,
    *,
    status: int,
    path: str,
    method: str = "GET",
    target: bool = False,
    retry_after: float | None = None,
) -> Any:
    """Validate a response and classify failures using the operation and endpoint.

    HTTP and rate-limit failures take precedence over success codes.
    The exceptions omit upstream messages, which may contain sensitive data.

    Args:
        payload: Decoded service response. An HTTP failure can be classified
            even when its body could not be decoded.
        status: HTTP response status.
        path: Endpoint path used for login, attendance and target checks.
        method: HTTP verb, defaulting to GET. POST enables claim classification.
        target: Whether this is a lookup for a specific user. Defaults to
            `False` and affects how missing bindings and users are reported.
        retry_after: Optional server delay in seconds to attach to failures.

    Returns:
        The original `data` value for HTTP 200 and code zero. This may be
        a dictionary, list, scalar or `None`. A missing key is an error.

    Raises:
        AuthError: HTTP 401, a rejected login or an explicit session expiry.
        RateLimitError: HTTP 429 or a recognized throttling code.
        ServerError: A transient HTTP status or server error.
        ForbiddenError: HTTP 403.
        TargetNotFound: HTTP 404 or a matching target lookup failure.
        DecodeError: The response lacks a valid object, code or success data.
        PrivacyError: A service message identifies hidden information.
        AlreadyCheckedIn: A daily attendance claim was already made.
        APIError: The service otherwise rejected the request.
    """
    code = payload.get("code", payload.get("status")) if isinstance(payload, Mapping) else None
    context: dict[str, Any] = {"code": code, "status": status, "path": path, "retry_after": retry_after}
    if status == 401:
        raise AuthError("authentication rejected", **context)
    if status == 429 or code in RATE_LIMIT_CODES:
        raise RateLimitError("request rate limited", **context)
    if status in TRANSIENT_STATUS or status >= 500:
        raise ServerError("upstream server failure", **context)
    if status == 403:
        raise ForbiddenError("account is not permitted to perform this request", **context)
    if status == 404:
        raise TargetNotFound("requested endpoint or target was not found", **context)
    if not isinstance(payload, Mapping):
        raise DecodeError("expected a JSON response object", **context)
    if status == 200 and code == 0:
        if "data" not in payload:
            raise DecodeError("successful envelope is missing data", **context)
        return payload["data"]
    if path in AUTH_PATHS:
        raise AuthError("account token or credential rejected", **context)
    message = str(payload.get("message") or payload.get("msg") or "").casefold()
    if code == 10001 and any(
        text in message
        for text in (
            "login expired",
            "not logged",
            "登录",
            "session expired",
            "credential",
        )
    ):
        raise AuthError("SKPORT session rejected", **context)
    if any(text in message for text in ("privacy", "private", "not public", "hidden")):
        raise PrivacyError("requested information is hidden", **context)
    if code == 10001:
        if path == ATTENDANCE_PATH and method.upper() == "POST":
            if any(
                text in message
                for text in ("already", "重复", "已签到", "signed today", "do not sign in again")
            ):
                raise AlreadyCheckedIn("daily reward was already claimed", **context)
        if target and ("binding" in path or path.endswith("/user") or "not found" in message):
            raise TargetNotFound("no valid information found for target", **context)
    if code is None:
        raise DecodeError("response is missing its success code", **context)
    raise APIError("SKPORT request rejected", **context)


def is_success(payload: Any) -> bool:
    """Check the service code without checking HTTP status or data.

    Args:
        payload: Any decoded response value.

    Returns:
        `True` when a mapping's `code`, or `status` if `code` is absent,
        compares equal to zero. Use [check_envelope][skport.errors.check_envelope]
        for full response validation.
    """
    return isinstance(payload, Mapping) and payload.get("code", payload.get("status")) == 0


def is_transient(status: int, payload: Any = None) -> bool:
    """Recognize selected temporary HTTP failures and rate-limit codes.

    Args:
        status: HTTP response status.
        payload: Optional decoded response. Only the `code` key is consulted.

    Returns:
        `True` for a status in `TRANSIENT_STATUS`, HTTP 429 or a known
        rate-limit code. This helper does not check the HTTP method,
        remaining attempts or exception retry policy.
    """
    code = payload.get("code") if isinstance(payload, Mapping) else None
    return status in TRANSIENT_STATUS or status == 429 or code in RATE_LIMIT_CODES
