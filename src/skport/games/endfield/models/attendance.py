"""Daily attendance status, rewards, and claim results."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from skport.games.endfield.models.base import OutputModel
from skport.games.endfield.models.item import ItemSummary


class AttendanceDay(OutputModel):
    """One slot in a monthly or first-time attendance calendar.

    Use `award_id` to look up reward details in `AttendanceStatus.rewards_by_id`.

    Attributes:
        award_id: Award key associated with this slot.
        available: Whether the service marks this slot as available.
        done: Whether the service marks this slot as completed.
    """

    award_id: str
    available: bool
    done: bool


class AttendanceReward(ItemSummary):
    """Reward metadata for a calendar slot or check-in claim.

    Inherits [ItemSummary][skport.games.endfield.models.item.ItemSummary]. The reward's own `id` can differ
    from the award key used in the resource map.

    Attributes:
        count: Required nonnegative quantity of the reward item.
    """

    count: int = Field(ge=0)


class AttendanceAwardRef(OutputModel):
    """One reward reference from a check-in result.

    References retain their source order, including entries with unfamiliar reward types.

    Attributes:
        id: Key used to resolve the reward in `CheckInResult.rewards_by_id`.
        type: Integer award type as returned by the service.
    """

    id: str
    type: int


class AttendanceStatus(OutputModel):
    """Current owner calendar from `EndfieldClient.attendance()` in typed mode.

    The two calendars contain [AttendanceDay][skport.games.endfield.models.attendance.AttendanceDay] slots.
    Look up each slot's `award_id` in `rewards_by_id` when the service supplies item metadata.

    Attributes:
        current_at: UTC server time derived from `currentTs`, if available.
        calendar: Monthly calendar entries in service order.
        first: First-time reward slots in service order.
        rewards_by_id: Award keys mapped to the available reward details.
        has_today: Service's `hasToday` flag, independent of the individual slot flags.
    """

    current_at: datetime | None = None
    calendar: list[AttendanceDay] = Field(default_factory=list)
    first: list[AttendanceDay] = Field(default_factory=list)
    rewards_by_id: dict[str, AttendanceReward] = Field(default_factory=dict)
    has_today: bool

    @property
    def available_days(self) -> list[AttendanceDay]:
        """Select available slots the player has yet to complete.

        Returns:
            A new list of [AttendanceDay][skport.games.endfield.models.attendance.AttendanceDay] records with
            `available=True` and `done=False`, monthly calendar first and first-time rewards second.
        """
        return [day for day in (*self.calendar, *self.first) if day.available and not day.done]


class CheckInResult(OutputModel):
    """Result of a successful `EndfieldClient.check_in()` in typed mode.

    Use `rewards` and `tomorrow_rewards` for ordered lookups. The underlying references remain available even
    when SKPORT omits a reward definition.

    Attributes:
        claimed_at: UTC claim time derived from the seconds or milliseconds in `ts`, if recorded.
        awards: Ordered references to the current claim's awards.
        tomorrow_awards: Ordered references for the next claim, when supplied.
        rewards_by_id: Reward metadata indexed by award reference ID.

    Examples:
        >>> from skport.games.endfield.models import AttendanceAwardRef, CheckInResult
        >>> claim = CheckInResult(awards=[AttendanceAwardRef(id="a", type=1)])
        >>> claim.rewards
        [None]
        >>> claim.awards[0].id
        'a'
    """

    claimed_at: datetime | None = None
    awards: list[AttendanceAwardRef] = Field(default_factory=list)
    tomorrow_awards: list[AttendanceAwardRef] = Field(default_factory=list)
    rewards_by_id: dict[str, AttendanceReward] = Field(default_factory=dict)

    @property
    def rewards(self) -> list[AttendanceReward | None]:
        """Resolve the current claim against the reward map.

        Returns:
            A list of [AttendanceReward][skport.games.endfield.models.attendance.AttendanceReward] objects in
            claim order, with `None` in each unresolved position.
        """
        return [self.rewards_by_id.get(ref.id) for ref in self.awards]

    @property
    def tomorrow_rewards(self) -> list[AttendanceReward | None]:
        """Resolve the next claim against the reward map.

        Returns:
            A list of [AttendanceReward][skport.games.endfield.models.attendance.AttendanceReward] objects in
            reference order, with `None` in each unresolved position.
        """
        return [self.rewards_by_id.get(ref.id) for ref in self.tomorrow_awards]
