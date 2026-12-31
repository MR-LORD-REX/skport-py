"""In-memory counters and timing samples for the asynchronous request pipeline."""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field


@dataclass(slots=True)
class RequestMetric:
    """Record the timing and outcome of one signed HTTP attempt.

    A single API operation may produce multiple samples when it retries or
    renews a credential. Cached reads skip the signed request pipeline.

    Attributes:
        method: HTTP verb used for the attempt.
        path: Endpoint path without query parameters.
        status: HTTP status, or `None` if the request yielded no response.
        seconds: Elapsed monotonic time in seconds for the send and response
            processing, excluding time spent acquiring the account.
        cache_hit: Whether the result came from cache. The built-in pipeline
            only records network attempts, so its samples use `False`.
        attempt: One-based attempt number for the selected account. A replay
            after credential renewal can reuse the current attempt number.
        unit: Pseudonymous account fingerprint, or `None` when unavailable.
    """

    method: str
    path: str
    status: int | None
    seconds: float
    cache_hit: bool
    attempt: int
    unit: str | None


@dataclass(slots=True)
class Metrics:
    """Collect local counters and recent request timings for a shared API.

    Read these values through `api.metrics` or supply a collector to
    [SkportAPI][skport.api.raw.SkportAPI]. Each signed attempt increments
    `"ok"` or an SDK error class name in the built-in pipeline.

    Attributes:
        counters: Mutable named counts, initially empty.
        samples: Mutable list of retained [RequestMetric][skport.metrics.RequestMetric]
            objects from oldest to newest, initially empty.
        max_samples: Number of recent samples to retain. Defaults to 500.
            A limit of zero discards each sample as it is recorded.
    """

    counters: Counter[str] = field(default_factory=Counter)
    samples: list[RequestMetric] = field(default_factory=list)
    max_samples: int = 500

    def count(self, name: str, amount: int = 1) -> None:
        """Add an amount to a named counter, creating it when needed.

        Args:
            name: Counter key such as `"ok"` or `"NetworkError"`.
            amount: Signed count to add, defaulting to one.
        """
        self.counters[name] += amount

    def record(self, metric: RequestMetric) -> None:
        """Append a sample and remove the oldest entries above the limit.

        Args:
            metric: Completed attempt to retain. The object is stored by
                reference and this method leaves the counters unchanged.
        """
        self.samples.append(metric)
        if len(self.samples) > self.max_samples:
            del self.samples[: len(self.samples) - self.max_samples]

    @contextmanager
    def timer(self) -> Iterator[None]:
        """Accumulate elapsed milliseconds for a synchronous `with` block.

        On exit, adds the elapsed time truncated to whole milliseconds to
        `request_milliseconds_total`, even if the block raises an exception.

        Yields:
            `None` while the caller executes the timed block.
        """
        started = time.perf_counter()
        try:
            yield
        finally:
            self.count("request_milliseconds_total", int((time.perf_counter() - started) * 1000))
