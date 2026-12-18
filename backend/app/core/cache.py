"""Small thread-safe cache with expiry, a size limit and request sharing."""
import asyncio
import threading
import time
from collections import OrderedDict
from typing import Any, Awaitable, Callable

_MISSING = object()


class TTLCache:
    def __init__(self, maxsize: int = 1000):
        self._data: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._inflight: dict[tuple[int, str], asyncio.Task] = {}
        self._lock = threading.Lock()
        self.maxsize, self.hits, self.misses = maxsize, 0, 0

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            item = self._data.get(key)
            if item and item[0] > time.monotonic():
                self._data.move_to_end(key)
                self.hits += 1
                return item[1]
            self._data.pop(key, None)
            self.misses += 1
            return default

    def set(self, key: str, value: Any, ttl: float) -> None:
        with self._lock:
            self._data[key] = (time.monotonic() + ttl, value)
            self._data.move_to_end(key)
            while len(self._data) > self.maxsize:
                self._data.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    async def get_or_load(self, key: str, ttl: float, loader: Callable[[], Awaitable[Any]]) -> Any:
        """Return the cached value or load it once, even when many requests ask
        for the same key together. Errors are passed on and never cached."""
        value = self.get(key, _MISSING)
        if value is not _MISSING:
            return value
        flight = (id(asyncio.get_running_loop()), key)
        task = self._inflight.get(flight)
        if task is None:
            async def load():
                loaded = await loader()
                self.set(key, loaded, ttl)
                return loaded
            task = asyncio.create_task(load())
            self._inflight[flight] = task
            task.add_done_callback(lambda t: (self._inflight.pop(flight, None),
                                              t.cancelled() or t.exception()))
        return await asyncio.shield(task)

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {"entries": len(self._data), "hits": self.hits, "misses": self.misses,
                "hit_rate": round(self.hits / total, 3) if total else None}
