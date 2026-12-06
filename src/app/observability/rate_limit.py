"""In-process sliding-window rate limiter for the MVP.

Single-instance only. Production should replace this with a Redis-backed
implementation when horizontally scaling.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class RateResult:
    allowed: bool
    remaining: int
    retry_after: int


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int, *, now: float | None = None) -> RateResult:
        current = time.time() if now is None else now
        cutoff = current - window_seconds
        with self._lock:
            bucket = self._events[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + window_seconds - current) + 1)
                return RateResult(False, 0, retry_after)
            bucket.append(current)
            return RateResult(True, max(0, limit - len(bucket)), 0)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


limiter = SlidingWindowLimiter()
