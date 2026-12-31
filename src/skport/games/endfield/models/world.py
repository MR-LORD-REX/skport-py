"""Regional progression and factory information without layout-specific fields."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.identity import PlayerIdentity
from skport.games.endfield.models.item import ItemSummary
from skport.games.endfield.models.progress import ResourceMeter


class AreaProgress(OutputModel):
    """Exploration progress for one area within a region.

    The parser adds a meter for each recognized counter supplied as an object. This preserves the distinction
    between an absent category and a reported zero.

    Attributes:
        id: Area identifier from the region's `levelId`.
        name: Localized area name.
        counters: Available meters for puzzles, chests, equipment chests, fragments, blackboxes and Aurylenes.
    """

    id: str = ""
    name: str = ""
    counters: list[ResourceMeter] = Field(default_factory=list)


class Settlement(OutputModel):
    """Level, balances and assigned officer at one settlement.

    The world parser preserves field presence for `level` and `maximum_level`. Use `model_fields_set` when
    omitted values matter.

    Attributes:
        id: Settlement ID from the region record.
        name: Settlement display name.
        level: Current settlement level with a default of zero.
        experience: Experience toward the next level, with a note when at maximum level.
        stock: Remaining money and capacity from `remainMoney` and `moneyMax`.
        officer: Assigned operator's ID and available avatar, or `None` if neither was supplied.
        maximum_level: Whether the service explicitly reports the final level, defaulting to `False`.
        last_tick_at: Most recent settlement update time in UTC, if known.
    """

    id: str = ""
    name: str = ""
    level: int = Field(default=0, ge=0)
    experience: ResourceMeter = Field(default_factory=ResourceMeter)
    stock: ResourceMeter = Field(default_factory=ResourceMeter)
    officer: ItemSummary | None = None
    maximum_level: bool = False
    last_tick_at: datetime | None = None


class RegionProgress(OutputModel):
    """One domain in a player card or factory report.

    Use `model_fields_set` on the region and its meters to distinguish missing numeric data from a reported
    zero.

    Attributes:
        id: Domain ID from the source's `domainId`.
        name: Localized region name.
        level: Nonnegative domain level, defaulting to zero.
        funds: Regional money count and total as a
            [ResourceMeter][skport.games.endfield.models.progress.ResourceMeter].
        settlements: Settlement balances, progression and officers in response order.
        areas: Exploration counters grouped by area.
        factory: Unprocessed domain factory object, or `None` when absent.
    """

    id: str = ""
    name: str = ""
    level: int = Field(default=0, ge=0)
    funds: ResourceMeter = Field(default_factory=ResourceMeter)
    settlements: list[Settlement] = Field(default_factory=list)
    areas: list[AreaProgress] = Field(default_factory=list)
    factory: dict[str, Any] | None = None


class CrewMember(ItemSummary):
    """Operator assigned to a spaceship cabin.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary]. The world parser uses the
    operator's ID, name and avatar for the shared item fields.

    Attributes:
        physical_strength: Stamina value reported for this crew member, if available.
        favorability: Favorability value from the assignment record, if available.
    """

    physical_strength: float | None = None
    favorability: float | None = None


class Cabin(OutputModel):
    """A spaceship room and its operator assignments in a factory report.

    The parser leaves `level` out of `model_fields_set` if the room omits a level.

    Attributes:
        id: Room identifier from the spaceship snapshot.
        name: Display name of the room.
        level: Room level, defaulting to zero.
        crew: Assigned [CrewMember][skport.games.endfield.models.world.CrewMember] records in the supplied
            order.
        kind: Numeric room type when present.
        reports: Room-specific report data preserved as a mapping.
    """

    id: str = ""
    name: str = ""
    level: int = Field(default=0, ge=0)
    crew: list[CrewMember] = Field(default_factory=list)
    kind: int | None = None
    reports: dict[str, Any] = Field(default_factory=dict)


class FactoryState(OutputModel):
    """Regional and spaceship snapshot from `EndfieldClient.factory()`.

    Inspect `regions` for settlements and exploration or `cabins` for room reports and assigned operators.

    Attributes:
        player: Identity associated with this game snapshot.
        regions: Domain records containing funds, settlements and factory details.
        cabins: Rooms reported by the spaceship section.
        snapshot_at: UTC save time of the underlying player data, if present.
    """

    player: PlayerIdentity
    regions: list[RegionProgress] = Field(default_factory=list)
    cabins: list[Cabin] = Field(default_factory=list)
    snapshot_at: datetime | None = None
