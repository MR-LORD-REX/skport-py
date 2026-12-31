"""HTTP retry timing for safe requests and asset downloads."""

from __future__ import annotations

import asyncio
import math
import random
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from skport.errors import ConfigError


def retry_after_seconds(value: str | None) -> float | None:
    """Interpret a Retry-After header relative to the current UTC time.

    Args:
        value: Numeric delay in seconds, HTTP date string, or `None`
            for an absent header. Dates lacking a time zone use UTC.

    Returns:
        A nonnegative delay in seconds, clamped to zero for negative delays
        or past dates. Returns `None` for missing, malformed or non-finite values.
    """
    if not value:
        return None
    try:
        delay = float(value)
        return max(0.0, delay) if math.isfinite(delay) else None
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=UTC)
            return max(0.0, (retry_at - datetime.now(UTC)).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return None


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    """Configure the attempt budget and delays for safe requests.

    The request pipeline decides which failures to retry. This frozen
    dataclass calculates delays for those retries. The local cap applies
    before jitter and any longer delay requested by the server.

    Attributes:
        attempts: Positive attempt limit, including the initial request.
            Defaults to three. One disables ordinary transient retries.
        backoff: Base exponential delay in seconds, initially 0.25.
        max_backoff: Maximum exponential component in seconds, initially 4.
        jitter: Upper bound of the additional uniform random delay in
            seconds, initially 0.15. Zero disables jitter.

    Raises:
        ConfigError: Attempts is not a positive integer or a delay is
            negative or non-finite.
    """

    attempts: int = 3
    backoff: float = 0.25
    max_backoff: float = 4.0
    jitter: float = 0.15

    def __post_init__(self) -> None:
        """Validate the attempt budget and nonnegative finite delays."""
        if isinstance(self.attempts, bool) or not isinstance(self.attempts, int) or self.attempts < 1:
            raise ConfigError("retry attempts must be a positive integer")
        for value in (self.backoff, self.max_backoff, self.jitter):
            if not math.isfinite(value) or value < 0:
                raise ConfigError("retry delays must be finite and nonnegative")

    def delay(self, attempt: int, retry_after: float | None = None) -> float:
        """Calculate the wait before retrying a failed attempt.

        Args:
            attempt: One-based number of the failed attempt. The first
                delay starts at `backoff` and subsequent base delays double.
            retry_after: Optional minimum delay in seconds requested by
                the service.

        Returns:
            The longer of the capped exponential delay plus jitter and the
            server delay, in seconds.
        """
        base = min(self.max_backoff, self.backoff * (2 ** max(attempt - 1, 0)))
        return max(base + random.uniform(0, self.jitter), retry_after or 0.0)

    async def sleep(self, attempt: int, retry_after: float | None = None) -> None:
        """Wait asynchronously before the next request attempt.

        Args:
            attempt: One-based number of the failed attempt.
            retry_after: Optional minimum delay in seconds requested by
                the service. Without it, only local backoff and jitter apply.

        Raises:
            asyncio.CancelledError: The waiting task was cancelled.
        """
        await asyncio.sleep(self.delay(attempt, retry_after))
