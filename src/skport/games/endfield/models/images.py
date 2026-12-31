"""Artwork candidates that keep source choice independent from game data."""

from __future__ import annotations

from urllib.parse import urlsplit

from pydantic import Field, computed_field, field_validator

from skport.config import ImageSource
from skport.games.endfield.models.base import OutputModel


class ImageLinks(OutputModel):
    """Select artwork from independent SKPORT and Enka image candidates.

    Values are URLs only. Selection uses the preferred provider when a candidate exists, then falls back to
    the other provider. `url` and `effective_source` are computed at access time and included in model dumps.
    No request checks whether an image is reachable.

    Attributes:
        skport: Absolute SKPORT image URL, or `None` for an absent or blank candidate.
        enka: Absolute Enka image URL, or `None` for an absent or blank candidate.
        preferred: Requested [ImageSource][skport.config.ImageSource], defaulting to SKPORT.

    Examples:
        >>> from skport.games.endfield.models import ImageLinks
        >>> image = ImageLinks(enka="https://example.org/avatar.png")
        >>> image.effective_source.value
        'enka'
        >>> image.url
        'https://example.org/avatar.png'
    """

    skport: str | None = None
    enka: str | None = None
    preferred: ImageSource = ImageSource.SKPORT

    @field_validator("skport", "enka")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        """Validate an artwork candidate during model creation or assignment.

        Args:
            value: String supplied for `skport` or `enka`, or `None` if omitted.

        Returns:
            The URL stripped of surrounding whitespace, or `None` for a blank or absent value.

        Raises:
            ValueError: The URL cannot be parsed or lacks an HTTP(S) scheme or network location.
        """
        if value is None or not value.strip():
            return None
        value = value.strip()
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("artwork URLs must use HTTP or HTTPS")
        return value

    @computed_field  # type: ignore[prop-decorator]
    @property
    def effective_source(self) -> ImageSource | None:
        """Identify the source selected from the currently available links.

        Returns:
            The preferred [ImageSource][skport.config.ImageSource] when populated, the alternative when
            available, or `None` if both are missing.
        """
        if self.preferred is ImageSource.SKPORT:
            return ImageSource.SKPORT if self.skport else ImageSource.ENKA if self.enka else None
        return ImageSource.ENKA if self.enka else ImageSource.SKPORT if self.skport else None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def url(self) -> str | None:
        """Read the selected image address without downloading the image.

        Returns:
            The URL from the effective provider, or `None` when both candidates are absent.
        """
        if self.effective_source is ImageSource.SKPORT:
            return self.skport
        if self.effective_source is ImageSource.ENKA:
            return self.enka
        return None


class CharacterImages(OutputModel):
    """Artwork variants for a character build or endgame team member.

    Each [ImageLinks][skport.games.endfield.models.images.ImageLinks] instance selects its own source. An
    unpopulated variant has a `url` of `None`.

    Attributes:
        avatar: Small square icon, used for example in a roster.
        portrait: Character portrait, populated from the SKPORT portrait URL for builds.
        splash: Full illustration, with an Enka display-variant candidate when available.
        half_body: Half-body artwork. The build parser uses the same SKPORT URL as `portrait`.
        focal_point: Optional pair of normalized crop coordinates, each between 0 and 1 inclusive.
    """

    avatar: ImageLinks = Field(default_factory=ImageLinks)
    portrait: ImageLinks = Field(default_factory=ImageLinks)
    splash: ImageLinks = Field(default_factory=ImageLinks)
    half_body: ImageLinks = Field(default_factory=ImageLinks)
    focal_point: tuple[float, float] | None = None

    @field_validator("focal_point")
    @classmethod
    def validate_focus(cls, value: tuple[float, float] | None) -> tuple[float, float] | None:
        """Check that both crop coordinates fit within the image.

        Args:
            value: Pair of normalized coordinates, or `None` to omit crop guidance.

        Returns:
            The input pair unchanged, or `None`.

        Raises:
            ValueError: Either coordinate falls outside the inclusive interval from 0 to 1.
        """
        if value is not None and any(position < 0 or position > 1 for position in value):
            raise ValueError("focal point coordinates must lie between zero and one")
        return value


class SemanticLabel(OutputModel):
    """Pair a machine-readable key with its localized presentation.

    Build classifications, enum groups and wiki categories use this shape. Compare keys across languages when
    the service supplies stable IDs.

    Attributes:
        key: Service key or category identifier as text.
        name: Human-readable label in the response language, possibly empty.
        icons: Image candidates associated with this label.
    """

    key: str = ""
    name: str = ""
    icons: ImageLinks = Field(default_factory=ImageLinks)
