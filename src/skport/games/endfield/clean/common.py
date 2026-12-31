"""Shared wire-to-output helpers without network access or game arithmetic."""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime
from typing import Any

from skport.assets import enka_image
from skport.config import ImageSource
from skport.errors import DecodeError
from skport.games.endfield.models.images import ImageLinks, SemanticLabel
from skport.games.endfield.models.stats import format_percent

_MARKUP = re.compile(r"<(?:[@#][^>]+|/)>|</?(?:color|b|i)(?:=[^>]*)?>")
_PARAMETER = re.compile(r"\{([A-Za-z0-9_]+)(?::([^}]+))?\}")


def wire_object(value: Any, source: str) -> dict[str, Any]:
    """Check that a decoded response section is a dictionary.

    Args:
        value: JSON value to inspect.
        source: Section name to include in the error.

    Returns:
        The original dictionary without copying or checking its entries.

    Raises:
        DecodeError: The value is not a dictionary.
    """
    if not isinstance(value, dict):
        raise DecodeError(f"{source} must be an object")
    return value


def wire_list(value: Any, source: str) -> list[Any]:
    """Require an array at a named response boundary.

    Args:
        value: Decoded JSON value to check.
        source: Name used to identify the section in diagnostics.

    Returns:
        The original list with its order and elements unchanged.

    Raises:
        DecodeError: The value is not a list.
    """
    if not isinstance(value, list):
        raise DecodeError(f"{source} must be an array")
    return value


def image_links(
    skport: str | None = None,
    enka: str | None = None,
    preferred: ImageSource = ImageSource.SKPORT,
) -> ImageLinks:
    """Combine source artwork and a canonical image path.

    Args:
        skport: Optional absolute SKPORT URL. Blank strings become `None`.
        enka: Optional Enka path or supported CDN URL.
        preferred: First choice for display, defaulting to SKPORT.

    Returns:
        [ImageLinks][skport.games.endfield.models.images.ImageLinks] retaining both
        candidates. The selected URL may be absent.

    Raises:
        AssetError: The Enka path is invalid or uses an unsupported host.
        ValidationError: A candidate fails the model's HTTP URL check.
    """
    return ImageLinks(skport=skport or None, enka=enka_image(enka), preferred=preferred)


def numeric(value: Any, default: float = 0) -> float:
    """Convert a service number while preserving an explicit fallback for missing data.

    Args:
        value: Number or value accepted by `float()`.
        default: Value returned unchanged for `None` or an empty string. Defaults to zero.

    Returns:
        The finite floating-point value or the supplied default.

    Raises:
        DecodeError: Float conversion raises a type or value error, or the result
            is infinite or NaN.
    """
    if value is None or value == "":
        return default
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise DecodeError("expected a numeric game-data field") from exc
    if not math.isfinite(result):
        raise DecodeError("game-data number is not finite")
    return result


def timestamp(value: Any, *, milliseconds: bool = False) -> datetime | None:
    """Convert a service clock reading to a timezone-aware UTC instant.

    Args:
        value: Unix time as a number or numeric string.
        milliseconds: Divide by 1,000 before conversion when true. Defaults to seconds.

    Returns:
        A UTC datetime, or `None` for an absent, empty or zero value.

    Raises:
        DecodeError: The number is malformed, non-finite or outside the supported range.
    """
    if value is None or value == "" or numeric(value) == 0:
        return None
    seconds = numeric(value) / (1000 if milliseconds else 1)
    try:
        return datetime.fromtimestamp(seconds, UTC)
    except (OverflowError, OSError, ValueError) as exc:
        raise DecodeError("game-data timestamp is outside its supported range") from exc


def rarity(value: Any) -> int:
    """Extract the numeric rank from a service rarity key.

    Args:
        value: Rarity key or a dictionary with a string `key`.

    Returns:
        The trailing integer, falling back to zero when no digits are present.
    """
    key = value.get("key", "") if isinstance(value, dict) else str(value or "")
    match = re.search(r"(\d+)$", key)
    return int(match[1]) if match else 0


def semantic(value: Any, preferred: ImageSource = ImageSource.SKPORT) -> SemanticLabel:
    """Normalize a service label while retaining its stable key.

    Args:
        value: An object with `key`, `value` and optional artwork, or a scalar
            used as both the key and the display name.
        preferred: Artwork preference, defaulting to SKPORT.

    Returns:
        A [SemanticLabel][skport.games.endfield.models.images.SemanticLabel] with
        empty text for unavailable values.

    Raises:
        ValidationError: The supplied icon URL fails image validation.
    """
    if isinstance(value, dict):
        return SemanticLabel(
            key=str(value.get("key") or ""),
            name=str(value.get("value") or ""),
            icons=image_links(value.get("iconUrl") or value.get("icon"), preferred=preferred),
        )
    return SemanticLabel(key=str(value or ""), name=str(value or ""))


def description(text: str, params: dict[str, Any] | None = None) -> str:
    """Render parameters and remove recognized formatting tags from game text.

    Args:
        text: Template containing named placeholders such as `{amount:0.0%}`.
        params: Optional placeholder values. Unmatched placeholders remain visible.

    Returns:
        Plain display text. Numeric percentages use zero or one decimal place
        according to the format. Other numeric values use general formatting
        and nonnumeric values are converted to strings.
    """
    values = params or {}

    def replace(match: re.Match[str]) -> str:
        key, formatting = match.groups()
        if key not in values:
            return match.group(0)
        value = values[key]
        try:
            amount = float(value)
        except (TypeError, ValueError):
            return str(value)
        if formatting and "%" in formatting:
            return format_percent(amount, 0 if "." not in formatting else 1)
        return f"{amount:g}"

    return _MARKUP.sub("", _PARAMETER.sub(replace, text or ""))
