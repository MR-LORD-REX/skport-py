"""In-memory login state and renewal timing for a single account."""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass(slots=True)
class Credential:
    """Hold mutable, locale-independent login state for one account.

    [AuthFlow][skport.auth.flow.AuthFlow] creates this object and
    [TokenPool][skport.auth.pool.TokenPool] manages its renewal. Game
    bindings are fetched separately. The representation hides the three
    secret fields, but direct access and dataclass serialization expose them.

    Attributes:
        token: Sensitive account token used for login.
        cred: Sensitive SKPORT credential returned by the exchange.
        salt: Current signing key, replaced during renewal.
        user_id: SKPORT community ID, or an empty string when absent.
        account_uid: Gryphline publisher account ID, or an empty string.
            Endfield role IDs come from the game's bindings.
        created_at: Unix timestamp in seconds of initial credential creation.
        refreshed_at: Unix timestamp in seconds of the last renewal,
            initialized to the current time for new credentials.
        generation: Renewal counter, initially zero. The pool uses it to
            recognize a refresh completed by another caller.
    """

    token: str = field(repr=False)
    cred: str = field(repr=False)
    salt: str = field(repr=False)
    user_id: str = ""
    account_uid: str = ""
    created_at: float = field(default_factory=time.time)
    refreshed_at: float = field(default_factory=time.time)
    generation: int = 0
    _renewed_at: float = field(default_factory=time.monotonic, repr=False)

    def touch(self) -> None:
        """Record a successful renewal and advance the generation by one.

        Updates both the wall-clock timestamp and the monotonic clock used
        to decide when the next proactive refresh is due.
        """
        self.refreshed_at = time.time()
        self._renewed_at = time.monotonic()
        self.generation += 1

    def refresh_due(self, interval: float | None) -> bool:
        """Check the elapsed time against the configured refresh policy.

        Args:
            interval: Desired renewal interval in seconds, or `None` to
                disable proactive renewal.

        Returns:
            `True` when the interval is set and has elapsed. This local
            check does not contact the service to determine credential validity.
        """
        return interval is not None and time.monotonic() - self._renewed_at >= interval

    def clear(self) -> None:
        """Replace this object's three secret strings with empty strings.

        Identity and timing fields remain available. Clearing this instance
        leaves any persisted login entry and server session unchanged.
        """
        self.token = self.cred = self.salt = ""
