"""CareSphere AI backend. To add a feature, see docs/BACKEND_GUIDE.md."""
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import delete, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.concurrency import run_in_threadpool

from .config import ON_VERCEL, settings
from .core.http import close_client
from .core.middleware import RequestGuard, VercelRequests
from .database import SessionLocal, engine
from .migrate import upgrade_database, versions
from .models import PasswordResetToken, RefreshToken
from .rag.llm import active_providers
from .rag.retrieval import get_index
from .routers import account, admin, auth, doctors, fitness, library, rag, resources, system, voice, wellbeing

logging.basicConfig(level=settings.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
# These log full addresses, which can contain API keys.
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)
logging.getLogger("alembic").setLevel(logging.WARNING)
log = logging.getLogger("caresphere")


def _prepare() -> None:
    if settings.is_development and settings.auto_migrate:
        upgrade_database()
    with SessionLocal() as db:
        index = get_index(db)
    log.info("Library ready: %s passages", len(index.entries))


def _remove_expired_tokens() -> None:
    old = datetime.now(timezone.utc) - timedelta(days=1)
    with SessionLocal() as db:
        for table in (RefreshToken, PasswordResetToken):
            db.execute(delete(table).where(table.expires_at < old))
        db.commit()


async def _housekeeping() -> None:
    while True:
        try:
            await run_in_threadpool(_remove_expired_tokens)
        except Exception as exc:
            log.warning("Housekeeping skipped: %s", type(exc).__name__)
        await asyncio.sleep(86400)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.signing_key  # stop now, with a clear message, if SECRET_KEY is unsafe
    log.info("LLM=%s | USDA=%s | Maps=%s", ", ".join(active_providers()) or "none (book answers)",
             "key set" if settings.usda_api_key else "no key",
             "Google" if settings.google_maps_api_key else "OpenStreetMap")
    try:
        await run_in_threadpool(_prepare)
    except OperationalError:
        log.error("The database is not reachable. Start it with: docker compose up -d. "
                  "The app will connect as soon as it is running.")
    except Exception as exc:
        log.error("The database could not be prepared: %s", exc)
    housekeeping = asyncio.create_task(_housekeeping())
    yield
    housekeeping.cancel()
    await close_client()
    engine.dispose()


_docs = {} if settings.is_development else {"docs_url": None, "redoc_url": None, "openapi_url": None}
app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan, **_docs)
# The last one added runs first.
app.add_middleware(RequestGuard)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
                   expose_headers=["X-Request-ID", "Retry-After"], max_age=600)
if ON_VERCEL:
    app.add_middleware(VercelRequests)
for _router in (auth, account, resources, rag, system, voice, doctors, wellbeing, fitness, library, admin):
    app.include_router(_router.router)


@app.exception_handler(RequestValidationError)
async def invalid_input(_request: Request, exc: RequestValidationError):
    """A readable message. The submitted values are never sent back, because
    they can contain a password."""
    errors = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"].removeprefix("Value error, ")}
              for e in exc.errors()]
    detail = "; ".join(f"{e['field']}: {e['message']}" if e["field"] else e["message"] for e in errors[:3])
    return JSONResponse({"detail": detail or "Invalid input", "errors": errors}, 422)


@app.exception_handler(OperationalError)
@app.exception_handler(PoolTimeout)
async def database_down(_request: Request, exc: Exception):
    log.error("Database problem: %s", type(exc).__name__)
    return JSONResponse({"detail": "The service is starting or busy. Please try again in a moment."}, 503,
                        headers={"Retry-After": "5"})


@app.get("/", tags=["status"])
def root() -> dict:
    return {"name": settings.app_name, "status": "prototype",
            "disclaimer": "Research prototype. Synthetic data only. Not for real medical decisions."}


@app.get("/health", tags=["status"])
def health() -> dict:
    """The process is running."""
    return {"status": "ok", "environment": settings.app_env, "phase": 4}


@app.get("/health/ready", tags=["status"])
def ready():
    """The app can serve users: database reachable and up to date."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        current, newest = versions()
    except Exception:
        return JSONResponse({"status": "not_ready", "database": "unreachable"}, 503)
    if current != newest:
        return JSONResponse({"status": "not_ready", "database": "needs_upgrade"}, 503)
    return {"status": "ready", "database": "ok"}


@app.get("/config", tags=["status"])
def public_config() -> dict:
    return {"app_name": settings.app_name, "environment": settings.app_env,
            "languages": ["en", "ur", "roman_ur", "hi"],
            "llm_provider_chain": [p.strip() for p in settings.llm_provider_chain.split(",") if p.strip()],
            "llm_monthly_budget_usd": settings.llm_monthly_budget_usd, "synthetic_data_only": True}
