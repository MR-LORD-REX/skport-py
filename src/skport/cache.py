"""Bounded asynchronous caching with independent producer lifetimes."""

from __future__ import annotations

import asyncio
import copy
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Hashable
from typing import Any, TypeVar

T = TypeVar("T")


class TTLCache:
    """Share asynchronous fetches and keep a bounded cache of deep copies.

    Each key can have one current producer. Cancelling an individual waiter
    leaves that producer running. Invalidating a key detaches its producer
    and prevents older results from overwriting a newer entry. Use `close()`
    to cancel and drain outstanding fetches during shutdown.
    """

    def __init__(self, max_entries: int = 512) -> None:
        """Create an empty in-memory response cache.

        Args:
            max_entries: Nonnegative bound on retained values, 512 by default.
                When full, the least recently used value is evicted. A bound
                of zero still permits callers to share a concurrent fetch.
        """
        self._values: OrderedDict[Hashable, tuple[float, Any]] = OrderedDict()
        self._running: dict[Hashable, asyncio.Task[Any]] = {}
        self._invalidated: set[asyncio.Task[Any]] = set()
        self._max_entries = max_entries

    async def get(
        self,
        key: Hashable,
        ttl: float,
        fetch: Callable[[], Awaitable[T]],
        *,
        keep: Callable[[T], bool] = lambda _: True,
    ) -> T:
        """Get a cached value or share a fetch with simultaneous callers.

        An unexpired hit uses its original deadline. On a miss, the first
        caller for the key supplies the producer and its cache policy.
        Producer and copying errors propagate, and failed fetches are never
        retained. Cancellation of a waiter does not cancel a shared fetch.

        Args:
            key: Hashable identifier that distinguishes all inputs affecting
                the result, including language and account scope.
            ttl: Seconds to retain a newly fetched value after completion.
                Nonpositive values skip storage of a miss but can still read
                an earlier unexpired entry.
            fetch: No-argument callable returning an awaitable result that
                supports deep copying.
            keep: Optional predicate applied before storing a positive-lifetime
                result. The default accepts every value.

        Returns:
            An independent deep copy of the cached or fetched value, including
            `None` when the producer returns it.
        """
        now = time.monotonic()
        hit = self._values.get(key)
        if hit is not None:
            if hit[0] > now:
                self._values.move_to_end(key)
                return copy.deepcopy(hit[1])
            self._values.pop(key, None)
        running = self._running.get(key)
        if running is None:
            running = asyncio.create_task(self._produce(key, ttl, fetch, keep))
            self._running[key] = running
            running.add_done_callback(self._observe_failure)
        return copy.deepcopy(await asyncio.shield(running))

    async def _produce(
        self,
        key: Hashable,
        ttl: float,
        fetch: Callable[[], Awaitable[T]],
        keep: Callable[[T], bool],
    ) -> T:
        task = asyncio.current_task()
        try:
            value = await fetch()
            if task not in self._invalidated and ttl > 0 and keep(value):
                now = time.monotonic()
                for expired in [key for key, (until, _) in self._values.items() if until <= now]:
                    self._values.pop(expired, None)
                self._values[key] = (now + ttl, copy.deepcopy(value))
                self._values.move_to_end(key)
                while len(self._values) > self._max_entries:
                    self._values.popitem(last=False)
            return value
        finally:
            if self._running.get(key) is task:
                self._running.pop(key, None)
            if task is not None:
                self._invalidated.discard(task)

    @staticmethod
    def _observe_failure(task: asyncio.Task[Any]) -> None:
        if not task.cancelled():
            task.exception()

    def drop(self, match: Callable[[Hashable], bool] = lambda _: True) -> None:
        """Invalidate matching values and detach their active fetches.

        Existing waiters can still receive the old result. New callers start
        a fresh fetch and the earlier result cannot repopulate the cache.

        Args:
            match: Predicate receiving each key. A true result invalidates
                the key. By default every key is invalidated.
        """
        for key in list(self._values):
            if match(key):
                self._values.pop(key, None)
        for key, task in list(self._running.items()):
            if match(key):
                self._invalidated.add(task)
                self._running.pop(key, None)

    def clear(self) -> None:
        """Invalidate all keys without cancelling fetches already in progress."""
        self.drop()

    async def close(self) -> None:
        """Clear stored values, cancel unfinished fetches and await their exit.

        This includes fetches detached by an earlier invalidation. Other
        callers awaiting those tasks can receive `asyncio.CancelledError`.
        """
        tasks = set(self._running.values()) | self._invalidated
        self.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._invalidated.clear()

    def __len__(self) -> int:
        """Count stored entries, including expired values pending removal."""
        return len(self._values)
