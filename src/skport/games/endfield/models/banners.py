"""Public character and weapon banner metadata."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import Field

from skport.games.endfield.models.base import ModelIssue, OutputModel
from skport.games.endfield.models.item import ItemSummary


class BannerItem(ItemSummary):
    """Character or weapon advertised on a public banner.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary]. The listing's `id` is preserved
    when a matching wiki article supplies a missing name.

    Attributes:
        dot_type: Service display marker, such as `label_type_up`, or `None` for a missing or empty marker.
        link: Desktop link supplied with the listing, if present.
        wiki_id: Numeric article ID as text when the link matches the expected SKPORT wiki category.
    """

    dot_type: str | int | None = None
    link: str | None = None
    wiki_id: str | None = None


class BannerWindow(OutputModel):
    """One region's pool schedule within a banner listing.

    The parser includes a window when at least one of its two timestamps is available.

    Attributes:
        region: Schedule identifier. The banner parser emits `default` and `europe`.
        starts_at: Regional pool opening time in UTC, if known.
        ends_at: Regional pool closing time in UTC, if known.
    """

    region: str
    starts_at: datetime | None = None
    ends_at: datetime | None = None


class Banner(OutputModel):
    """Public listing from `char_banners()` or `weapon_banners()`.

    The listing's display dates are separate from each regional pool's availability. For an owner's observed
    draws see [PullHistory][skport.games.endfield.models.pulls.PullHistory].

    Attributes:
        id: Public banner listing ID.
        kind: `character` or `weapon` according to the endpoint used.
        name: Localized title of the listing.
        sort_id: Service-provided sort key, if present.
        items: Characters or weapons in listing order.
        windows: [BannerWindow][skport.games.endfield.models.banners.BannerWindow] entries for regional pool
            schedules.
        starts_at: UTC listing start from `startAtTs`, if present.
        ends_at: UTC listing end from `endAtTs`, if present.
        issues: Problems resolving missing item names through optional wiki lookups.
    """

    id: str
    kind: Literal["character", "weapon"]
    name: str = ""
    sort_id: int | None = None
    items: list[BannerItem] = Field(default_factory=list)
    windows: list[BannerWindow] = Field(default_factory=list)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    issues: list[ModelIssue] = Field(default_factory=list)
