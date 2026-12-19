"""One lightweight layer around every request: request id, limits, body size,
security headers, timing, and a safe answer for unexpected errors."""
import hashlib
import logging
import time
import uuid
from urllib.parse import quote

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

from ..config import settings
from .metrics import metrics
from .ratelimit import limiter

log = logging.getLogger("caresphere.http")
ASK_PATHS = {"/ask", "/rag/ask", "/voice/ask"}
AUTH_PATHS = {"/auth/login", "/auth/register", "/auth/password-reset/request",
              "/auth/password-reset/confirm", "/auth/password/change"}
DOCS_PATHS = ("/docs", "/redoc")


class BodyTooLarge(Exception):
    pass


class VercelRequests:
    """Vercel sends the website's /api addresses here unchanged, and gives the
    visitor's address in a header that it always overwrites, so it can be
    trusted there. It must not be used on any other host."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if path == "/api" or path.startswith("/api/"):
                path = path[4:] or "/"
                scope = {**scope, "path": path, "raw_path": quote(path).encode()}
            visitor = Headers(scope=scope).get("x-forwarded-for", "").split(",")[0].strip()
            if visitor:
                scope = {**scope, "client": (visitor, 0)}
        await self.app(scope, receive, send)


class RequestGuard:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = time.perf_counter()
        headers, path = Headers(scope=scope), scope["path"]
        request_id = uuid.uuid4().hex[:16]
        state = {"status": 500, "sent": False}

        async def guarded_send(message):
            if message["type"] == "http.response.start":
                state.update(status=message["status"], sent=True)
                out = MutableHeaders(scope=message)
                out["X-Request-ID"] = request_id
                out["X-Content-Type-Options"] = "nosniff"
                out["X-Frame-Options"] = "DENY"
                out["Referrer-Policy"] = "no-referrer"
                out.setdefault("Cache-Control", "no-store")
                if not path.startswith(DOCS_PATHS):
                    out["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
                if not settings.is_development:
                    out["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
                out["Server-Timing"] = f"app;dur={(time.perf_counter() - started) * 1000:.1f}"
            await send(message)

        async def reply(status: int, detail: str, extra: dict | None = None):
            await JSONResponse({"detail": detail, "request_id": request_id}, status,
                               headers=extra)(scope, receive, guarded_send)

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > settings.max_body_bytes:
                    raise BodyTooLarge
            return message

        try:
            wait = self._limited(scope, headers, path)
            length = headers.get("content-length", "0")
            if wait:
                await reply(429, f"Too many requests. Please wait {wait} seconds and try again.",
                            {"Retry-After": str(wait)})
            elif length.isdigit() and int(length) > settings.max_body_bytes:
                await reply(413, "The request is too large.")
            else:
                await self.app(scope, limited_receive, guarded_send)
        except BodyTooLarge:
            if state["sent"]:
                raise
            await reply(413, "The request is too large.")
        except Exception:
            log.exception("Unhandled error id=%s %s %s", request_id, scope["method"], path)
            if state["sent"]:
                raise
            await reply(500, "Something went wrong. Please try again.")
        finally:
            ms = (time.perf_counter() - started) * 1000
            route = getattr(scope.get("route"), "path", None) or "(unmatched)"
            metrics.record(f"{scope['method']} {route}", state["status"], ms)
            if ms > 2000 and route not in ASK_PATHS:
                log.warning("Slow request id=%s %s %s %.0fms", request_id, scope["method"], route, ms)

    @staticmethod
    def _limited(scope, headers, path) -> int:
        if not settings.rate_limit_enabled or scope["method"] == "OPTIONS":
            return 0
        ip = (scope.get("client") or ("unknown",))[0]
        # The address-wide limit comes first, so inventing tokens cannot avoid it.
        wait = limiter.check(f"ip:{ip}", settings.rate_limit_per_minute)
        if wait:
            return wait
        if path in AUTH_PATHS:
            return limiter.check(f"auth:{ip}", settings.rate_limit_auth_per_minute)
        if path in ASK_PATHS:
            token = headers.get("authorization", "")
            who = hashlib.sha256(token.encode()).hexdigest()[:24] if token else ip
            return limiter.check(f"ask:{who}", settings.rate_limit_ask_per_minute)
        return 0
