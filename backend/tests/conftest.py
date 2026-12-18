"""Tests never touch the real database, keys, uploads or the internet."""
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ.update({
    # Set TEST_DATABASE_URL to an EMPTY database to run the tests on PostgreSQL.
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or "sqlite:///" + os.path.join(_tmp, "test.db"),
    "APP_ENV": "development",
    "SECRET_KEY": "test-only-secret-key-with-more-than-32-characters",
    "RATE_LIMIT_ENABLED": "false", "EXTERNAL_LOOKUPS": "false",
    "GROQ_API_KEY": "", "LLM_API_KEY": "", "NVIDIA_API_KEY": "", "MISTRAL_API_KEY": "", "GEMINI_API_KEY": "", "XAI_API_KEY": "", "SMTP_HOST": "", "SMTP_FROM": "", "SMTP_USERNAME": "", "SMTP_PASSWORD": "", "PUBLIC_SITE_URL": "", "OPENROUTER_API_KEY": "", "USDA_API_KEY": "", "GOOGLE_MAPS_API_KEY": ""})
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from app.migrate import upgrade_database
from app.main import app
from app.routers import doctors

doctors.UPLOAD_DIR = Path(_tmp) / "uploads"

@pytest.fixture(scope="session", autouse=True)
def create_tables():
    upgrade_database()  # the real migrations, so they are tested on every run
    yield

@pytest.fixture()
def client():
    return TestClient(app)

def register(client, email, password="StrongPass123"):
    return client.post("/auth/register", json={"email": email, "password": password,
                        "display_name": "Test User", "preferred_language": "roman_ur", "consent_prototype": True})

@pytest.fixture(autouse=True)
def fresh_caches():
    """No test sees an answer or a failure count left by another."""
    from app import geo, integrations
    from app.core.http import reset_breakers
    from app.rag import llm
    from app.routers import auth
    for cache in (integrations._cache, llm._answers, geo._places, auth._failures):
        cache.clear()
    reset_breakers()
