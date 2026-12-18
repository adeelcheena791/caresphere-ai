"""Sliding-window limits kept in memory (per process). With several server
processes each has its own counters; move this class to Redis if needed."""
import threading
import time
from collections import deque


class RateLimiter:
    def __init__(self, max_keys: int = 20000):
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()
        self._max_keys = max_keys

    def check(self, key: str, limit: int, window: float = 60.0) -> int:
        """0 when allowed, otherwise the number of seconds to wait."""
        now = time.monotonic()
        with self._lock:
            if key not in self._hits and len(self._hits) >= self._max_keys:
                self._purge(now, window)
            hits = self._hits.setdefault(key, deque())
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, int(hits[0] + window - now) + 1)
            hits.append(now)
            return 0

    def _purge(self, now: float, window: float) -> None:
        for key in [k for k, h in self._hits.items() if not h or h[-1] <= now - window]:
            del self._hits[key]
        while len(self._hits) >= self._max_keys:  # under attack: drop the oldest key
            self._hits.pop(next(iter(self._hits)))

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()
