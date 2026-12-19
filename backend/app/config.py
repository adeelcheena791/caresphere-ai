"""All settings in one place. Every value can be overridden in backend/.env."""
import os
import secrets
from functools import cached_property
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Some environments set NO_PROXY with bracketed IPv6 entries that httpx cannot
# parse (InvalidURL), which would break every external adapter. Drop those.
for _v in ("NO_PROXY", "no_proxy"):
    if os.environ.get(_v):
        os.environ[_v] = ",".join(x for x in os.environ[_v].split(",")
                                  if "[" not in x and "]" not in x)

# On Vercel (docs/DEPLOY.md) the safe choices are the default, so only the
# database address, SECRET_KEY and the optional keys have to be filled in.
ON_VERCEL = bool(os.environ.get("VERCEL"))
if ON_VERCEL:
    os.environ.setdefault("APP_ENV", "production")
    os.environ.setdefault("DB_POOL_SIZE", "3")      # each copy of the app has its own connections
    os.environ.setdefault("DB_MAX_OVERFLOW", "7")
    if os.environ.get("VERCEL_PROJECT_PRODUCTION_URL"):
        os.environ.setdefault("FRONTEND_ORIGIN", "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"])

BACKEND_DIR = Path(__file__).resolve().parent.parent
# Keys may live in backend/.env or the project-root .env. backend/.env wins.
_ENV_FILES = (str(BACKEND_DIR.parent / ".env"), str(BACKEND_DIR / ".env"))

PLACEHOLDER_SECRETS = {"", "change-me-long-random-secret", "dev-only-change-me-in-env-please-32chars"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILES, extra="ignore")

    # --- App ---
    app_env: str = "development"
    app_name: str = "CareSphere AI"
    frontend_origin: str = "http://127.0.0.1:3000"  # comma-separated list allowed
    log_level: str = "INFO"

    # --- Database ---
    database_url: str = "postgresql+psycopg://caresphere:caresphere@127.0.0.1:5432/caresphere"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    auto_migrate: bool = True  # development only: apply pending migrations on startup

    # --- Login and sessions ---
    secret_key: str = "dev-only-change-me-in-env-please-32chars"
    # Every request also checks that the session is still active, so logout and
    # password changes end access at once despite this longer lifetime.
    access_token_minutes: int = 480
    refresh_token_days: int = 7
    login_max_failures: int = 5
    login_lockout_minutes: int = 15

    # --- Abuse protection ---
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 300
    rate_limit_ask_per_minute: int = 30
    rate_limit_auth_per_minute: int = 20
    max_body_bytes: int = 4 * 1024 * 1024

    # --- Language models (optional) ---
    llm_provider_chain: str = "xai,groq,openrouter,nvidia,mistral,gemini"
    llm_monthly_budget_usd: float = 0.0
    llm_timeout_seconds: float = 20.0
    llm_max_tokens: int = 1500
    llm_base_url: str = ""    # your own or paid service (OpenAI-compatible); used first when set
    llm_api_key: str = ""
    llm_model: str = ""
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemma-4-31b-it:free"
    nvidia_api_key: str = ""
    nvidia_model: str = "nvidia/nemotron-3-ultra-550b-a55b"
    mistral_api_key: str = ""
    mistral_model: str = "mistral-small-latest"
    gemini_api_key: str = ""
    xai_api_key: str = ""     # Grok by xAI (paid)
    xai_model: str = "grok-4.20-0309-non-reasoning"
    gemini_model: str = "gemini-3.8-flash"

    # --- Evidence search ---
    rag_min_score: float = 0.08
    rag_min_relevance: float = 0.45
    rag_top_k: int = 5
    rag_index_refresh_seconds: int = 15

    # --- Account emails (password reset). Any service with SMTP works. ---
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""          # for example: CareSphere AI <no-reply@your-domain.com>
    public_site_url: str = ""    # used in email links; defaults to FRONTEND_ORIGIN
    reset_link_minutes: int = 30

    # --- External sources ---
    external_lookups: bool = True
    external_timeout_seconds: float = 8.0
    external_cache_seconds: int = 3600
    usda_api_key: str = ""
    google_maps_api_key: str = ""
    ncbi_api_key: str = ""
    openfda_api_key: str = ""

    @field_validator("database_url")
    @classmethod
    def _use_our_driver(cls, url: str) -> str:
        """Hosts give postgres:// or postgresql:// addresses."""
        url = url.strip()
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() == "development"

    @property
    def cors_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip()]
        if self.is_development:  # localhost and 127.0.0.1 are the same machine
            twins = [o.replace("127.0.0.1", "localhost") if "127.0.0.1" in o
                     else o.replace("localhost", "127.0.0.1") for o in origins]
            origins += [t for t in twins if t not in origins]
        return origins

    @cached_property
    def signing_key(self) -> bytes:
        """Key that signs login tokens. Production must set a strong SECRET_KEY.
        In development a placeholder is replaced by a random key kept in a local
        git-ignored file, so a well-known key is never used to sign logins."""
        if self.secret_key not in PLACEHOLDER_SECRETS and len(self.secret_key) >= 32:
            return self.secret_key.encode()
        if not self.is_development:
            raise RuntimeError("SECRET_KEY must be a random value of at least 32 characters "
                               "when APP_ENV is not 'development'.")
        path = BACKEND_DIR / ".dev_secret_key"
        try:
            with open(path, "x", encoding="ascii") as fh:  # atomic: one process wins
                fh.write(secrets.token_urlsafe(48))
        except FileExistsError:
            pass
        key = path.read_text(encoding="ascii").strip()
        if len(key) < 32:
            raise RuntimeError(f"{path} is damaged. Delete it and restart.")
        return key.encode()


settings = Settings()
