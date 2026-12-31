"""Resource and activity state measured against SKPORT's server clock."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field, computed_field

from skport.config import ImageSource
from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.identity import PlayerIdentity


class ResourceMeter(OutputModel):
    """A resource balance or progress counter from a captured snapshot.

    Read `ratio` for the true fraction, which can exceed 1. Both `ratio` and `complete` are serialized
    computed fields. For region and settlement meters, check `model_fields_set` to distinguish omitted values
    from explicit zeros.

    Attributes:
        key: Identifier of the resource or counted category, such as `sanity` or `region_funds`.
        name: Display label assigned by the parser.
        current: Nonnegative observed amount. Overflow above `maximum` is allowed.
        maximum: Nonnegative cap or goal, defaulting to zero.
        recovery_at: UTC time of expected full recovery when the source supplies it.
        refresh_at: Next scheduled refresh time in UTC, if available.
        note: Additional state such as `claimed today` or `maximum level`.

    Examples:
        >>> from skport.games.endfield.models import ResourceMeter
        >>> meter = ResourceMeter(current=225, maximum=100)
        >>> meter.ratio, meter.complete
        (2.25, True)
    """

    key: str = ""
    name: str = ""
    current: float = Field(default=0, ge=0)
    maximum: float = Field(default=0, ge=0)
    recovery_at: datetime | None = None
    refresh_at: datetime | None = None
    note: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def ratio(self) -> float:
        """Return `current / maximum` without clamping, or `0.0` for a zero maximum."""
        return self.current / self.maximum if self.maximum else 0.0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def complete(self) -> bool:
        """Return `True` when the maximum is positive and the current value reaches or exceeds it."""
        return self.maximum > 0 and self.current >= self.maximum


class LiveStatus(OutputModel):
    """Resource and activity snapshot from `activity()` or `owned_activity()`.

    Each populated [ResourceMeter][skport.games.endfield.models.progress.ResourceMeter] reflects the
    response's recorded values. The client leaves missing sections as `None` and does not advance meters using
    the local clock.

    Attributes:
        player: Selected player and game binding.
        server_time: SKPORT server time at capture, if known.
        sanity: Current stamina, capacity and full-recovery time when available.
        daily: Daily activity points against the reported daily goal.
        weekly: Weekly routine score and total.
        battle_pass: Current and maximum battle pass levels.
        credits: Credit count, total, next refresh and any claim note.
        activities: Additional activity meters. The snapshot parser leaves this collection empty.
        current_event: Source event data grouped under `war_echoes` and `crisis_contract` by the parser.
        preferred_image_source: Configured artwork preference for this snapshot.
    """

    player: PlayerIdentity
    server_time: datetime | None = None
    sanity: ResourceMeter | None = None
    daily: ResourceMeter | None = None
    weekly: ResourceMeter | None = None
    battle_pass: ResourceMeter | None = None
    credits: ResourceMeter | None = None
    activities: list[ResourceMeter] = Field(default_factory=list)
    current_event: dict[str, Any] = Field(default_factory=dict)
    preferred_image_source: ImageSource = ImageSource.SKPORT
