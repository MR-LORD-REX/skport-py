"""Official Enka image URLs, independent of Enka player API availability."""

from __future__ import annotations

from pathlib import PurePosixPath
from urllib.parse import quote, urlsplit

from skport.errors import AssetError

ENKA_IMAGE_BASE = "https://enka.network/ui/ef/"
"""HTTPS base URL used to resolve Endfield artwork on the Enka CDN."""


def enka_image(path: str | None) -> str | None:
    """Build an Enka Endfield image URL without fetching the image.

    Args:
        path: A store image path, an existing HTTPS URL under
            `enka.network/ui/ef/`, or `None`. Store paths can include the
            `ui/ef/` prefix. Missing file extensions default to `.png`.

    Returns:
        The normalized HTTPS URL, or `None` for an absent or blank path.
        Relative paths are URL encoded after normalizing slashes.

    Raises:
        AssetError: An absolute URL points outside the supported CDN, or
            a relative path contains a parent directory, query or fragment.
        ValueError: The URL parser rejects a malformed address.
    """
    if not path or not path.strip():
        return None
    value = path.strip().replace("\\", "/")
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc:
        if parsed.scheme == "https" and parsed.netloc == "enka.network" and parsed.path.startswith("/ui/ef/"):
            return value
        raise AssetError("canonical image URL must use the official Enka CDN")
    if parsed.query or parsed.fragment or ".." in PurePosixPath(value).parts:
        raise AssetError("canonical image path is invalid")
    value = value.lstrip("/")
    if value.startswith("ui/ef/"):
        value = value[len("ui/ef/") :]
    if not PurePosixPath(value).suffix:
        value += ".png"
    return ENKA_IMAGE_BASE + quote(value, safe="/%_-.")


def enka_item_image(path: str | None) -> str | None:
    """Resolve a weapon or essence icon under the CDN's `itemicon/` directory.

    Args:
        path: Optional icon path or URL accepted by
            [enka_image][skport.assets.images.enka_image].

    Returns:
        A URL built from the normalized filename, discarding any previous
        directory, or `None` if the input was absent or blank.

    Raises:
        AssetError: The image path or CDN is unsupported.
        ValueError: The URL parser rejects a malformed address.
    """
    normalized = enka_image(path)
    if normalized is None:
        return None
    filename = PurePosixPath(urlsplit(normalized).path).name
    return ENKA_IMAGE_BASE + "itemicon/" + filename
