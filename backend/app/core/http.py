"""One shared, pooled HTTP client for every external service.

Adds what each adapter would otherwise repeat: connection reuse, a retry for
temporary faults, and a circuit breaker that skips a service that keeps failing
so users are not kept waiting for it."""
import asyncio
import time
import weakref
from urllib.parse import urlsplit

import httpx

from ..config import settings

HEADERS = {"User-Agent": "CareSphereAI/1.0 (health information prototype)"}
FAILURES_TO_OPEN = 4
OPEN_SECONDS = 30
_RETRYABLE = {429, 500, 502, 503, 504}

_clients: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()
_breakers: dict[str, dict] = {}


class ExternalServiceError(Exception):
    """An external service is unavailable. Messages never contain URLs, because
    some services take the API key in the URL."""


def _client() -> httpx.AsyncClient:
    loop = asyncio.get_running_loop()
    client = _clients.get(loop)
    if client is None:
        client = httpx.AsyncClient(
            headers=HEADERS,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20))
        _clients[loop] = client
    return client


async def close_client() -> None:
    client = _clients.pop(asyncio.get_running_loop(), None)
    if client is not None:
        await client.aclose()


async def request(method: str, url: str, *, retries: int = 1, timeout: float | None = None,
                  **kwargs) -> httpx.Response:
    """Returns the response for any final status below 500 (except 429)."""
    host = urlsplit(url).hostname or ""
    breaker = _breakers.setdefault(host, {"failures": 0, "open_until": 0.0})
    if breaker["open_until"] > time.monotonic():
        raise ExternalServiceError(f"{host} is temporarily skipped after repeated failures")
    reason = "unavailable"
    for attempt in range(retries + 1):
        if attempt:
            await asyncio.sleep(0.25 * attempt)
        try:
            response = await _client().request(
                method, url, timeout=timeout or settings.external_timeout_seconds, **kwargs)
        except httpx.HTTPError as exc:
            reason = type(exc).__name__
            continue
        if response.status_code not in _RETRYABLE:
            breaker["failures"] = 0
            return response
        reason = f"HTTP {response.status_code}"
    breaker["failures"] += 1
    if breaker["failures"] >= FAILURES_TO_OPEN:
        breaker.update(failures=0, open_until=time.monotonic() + OPEN_SECONDS)
    raise ExternalServiceError(f"{host}: {reason}")


def ensure_ok(response: httpx.Response) -> httpx.Response:
    if response.status_code >= 400:
        raise ExternalServiceError(f"HTTP {response.status_code}")
    return response


def breaker_status() -> dict:
    now = time.monotonic()
    return {host: "paused" if b["open_until"] > now else "ok" for host, b in _breakers.items()}


def reset_breakers() -> None:
    _breakers.clear()
