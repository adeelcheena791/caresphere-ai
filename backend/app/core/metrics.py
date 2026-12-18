"""In-process request metrics for the admin overview. No user data."""
import threading
import time
from collections import defaultdict, deque


class Metrics:
    def __init__(self):
        self.started = time.time()
        self._lock = threading.Lock()
        self._routes = defaultdict(lambda: {"count": 0, "errors": 0, "times": deque(maxlen=500)})

    def record(self, route: str, status: int, ms: float) -> None:
        with self._lock:
            row = self._routes[route]
            row["count"] += 1
            row["errors"] += status >= 500
            row["times"].append(ms)

    def snapshot(self) -> dict:
        with self._lock:
            rows = [(r, v["count"], v["errors"], sorted(v["times"])) for r, v in self._routes.items()]
        def pct(times, p):
            return round(times[min(len(times) - 1, int(len(times) * p))], 1)
        return {"uptime_seconds": int(time.time() - self.started),
                "routes": sorted(({"route": r, "count": c, "errors": e,
                                   "p50_ms": pct(t, .5), "p95_ms": pct(t, .95)}
                                  for r, c, e, t in rows), key=lambda x: -x["count"])}


metrics = Metrics()
