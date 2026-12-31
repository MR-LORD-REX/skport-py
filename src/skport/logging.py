"""Opt-in logging that exposes safe metadata and protects credentials."""

from __future__ import annotations

import hashlib
import logging
import re
from collections.abc import Mapping
from weakref import WeakSet

REDACTED = "<redacted>"
"""Replacement text for known secret values in SDK diagnostics."""

SENSITIVE_HEADERS = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "cred",
        "salt",
        "sign",
        "token",
        "account_token",
        "wtoken",
    }
)
"""Lowercase names masked by [redact_headers][skport.logging.redact_headers]."""

_SECRET = re.compile(
    r"""(?i)(["']?(?:account_token|authorization|cookie|set-cookie|cred|salt|sign|wtoken|token)["']?\s*[:=]\s*)(?:["'][^"']*["']|[^\s,;&}]+)"""
)
_URL_QUERY = re.compile(r"(https?://[^\s?]+)\?[^\s]+")
_LOG = logging.getLogger("skport")
_LOG.addHandler(logging.NullHandler())
_CONFIGURED_HANDLERS: WeakSet[logging.Handler] = WeakSet()


class RedactionFilter(logging.Filter):
    """Remove HTTP URL queries and mask known secrets in log messages.

    [get_logger][skport.logging.get_logger] and
    [configure][skport.logging.configure] install this filter automatically.
    It only examines the formatted message. Keep credentials, headers,
    response bodies and sensitive exception details out of logs.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        """Replace the log record's message in place after formatting.

        Args:
            record: Record to sanitize. Its message arguments are cleared
                after substitution so that the output is not formatted twice.

        Returns:
            `True` to let logging process the modified record.
        """
        message = _URL_QUERY.sub(r"\1", record.getMessage())
        record.msg = _SECRET.sub(lambda match: match.group(1) + REDACTED, message)
        record.args = ()
        return True


def get_logger(name: str = "skport") -> logging.Logger:
    """Obtain a library logger with a redaction filter.

    Args:
        name: Logger name. Defaults to `"skport"`. A short name such as
            `"transport"` is placed under the `skport.` namespace.

    Returns:
        The corresponding standard-library logger with a
        [RedactionFilter][skport.logging.RedactionFilter] installed.
        The root logger's handlers remain unchanged.
    """
    logger = logging.getLogger(name if name == "skport" or name.startswith("skport.") else f"skport.{name}")
    if not any(isinstance(item, RedactionFilter) for item in logger.filters):
        logger.addFilter(RedactionFilter())
    return logger


def configure(level: int | str = logging.INFO, *, handler: logging.Handler | None = None) -> None:
    """Enable SDK logging and stop propagation to the root logger.

    This updates the `skport` logger's level. A supplied handler replaces
    any handler previously installed by this function and receives the SDK
    formatter and redaction filter. Independently attached handlers remain.

    Args:
        level: Standard logging level number or recognized name, defaulting
            to `logging.INFO`.
        handler: Optional logging destination. The first call without one
            installs a stream handler. Later calls reuse the configured handler.

    Raises:
        ValueError: A string level name is unknown to the logging module.
        TypeError: The logging level is neither an integer nor a string.
    """
    _LOG.setLevel(level)
    _LOG.propagate = False
    existing = [item for item in _LOG.handlers if item in _CONFIGURED_HANDLERS]
    if existing and handler is None:
        return
    for item in existing:
        _LOG.removeHandler(item)
        _CONFIGURED_HANDLERS.discard(item)
    sink = handler or logging.StreamHandler()
    sink.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    sink.addFilter(RedactionFilter())
    _CONFIGURED_HANDLERS.add(sink)
    _LOG.addHandler(sink)


def fingerprint(secret: str) -> str:
    """Derive a short account label for metrics and log correlation.

    Args:
        secret: Sensitive string to identify without printing its contents.

    Returns:
        A deterministic 16-character hexadecimal label. Treat this as a
        pseudonymous identifier, with no guarantee of uniqueness.
    """
    return hashlib.sha256(secret.encode()).hexdigest()[:16]


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Mask values of recognized sensitive headers in a copy.

    Args:
        headers: HTTP headers to sanitize. Names are matched case-insensitively
            against `SENSITIVE_HEADERS`.

    Returns:
        A new dictionary preserving key spelling and unrecognized values,
        with matching values replaced by `REDACTED`.
    """
    return {key: REDACTED if key.lower() in SENSITIVE_HEADERS else value for key, value in headers.items()}
