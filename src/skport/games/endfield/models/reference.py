"""Localized bulletin and game-enum output."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.images import SemanticLabel


class EnumCatalog(OutputModel):
    """Localized game classifications returned by `EndfieldClient.enums()`.

    Read `groups` to discover available keys or use `label()` for an exact lookup within a known group.

    Attributes:
        groups: Service group names mapped to ordered labels with nonempty keys.
        locale: Language code used for this catalog.
    """

    groups: dict[str, list[SemanticLabel]] = Field(default_factory=dict)
    locale: str = ""

    def label(self, group: str, key: str) -> SemanticLabel | None:
        """Look up a localized classification in one group.

        Args:
            group: Exact group name, such as `professions`.
            key: Service key to match within that group, compared case-sensitively.

        Returns:
            The first matching [SemanticLabel][skport.games.endfield.models.images.SemanticLabel], or `None`
            for a missing group or key.
        """
        return next((entry for entry in self.groups.get(group, []) if entry.key == key), None)


class Notice(OutputModel):
    """A game bulletin returned by `EndfieldClient.news()`.

    The bulletin parser converts the supplied HTML to plain text. It ignores script and style bodies,
    collapses whitespace within lines and removes empty lines.

    Attributes:
        id: Bulletin content ID from `cid`, represented as text.
        title: Display title of the bulletin.
        header: Header supplied separately from the title.
        text: Readable content extracted from the HTML body.
        category: Service tab associated with the bulletin.
        locale: Language code used for the bulletin list.
        published_at: UTC time from the bulletin's `startAt` field, if available.
        url: Link from the content or jump button, or `None` if neither supplies one.
    """

    id: str
    title: str = ""
    header: str = ""
    text: str = ""
    category: str = ""
    locale: str = ""
    published_at: datetime | None = None
    url: str | None = None
