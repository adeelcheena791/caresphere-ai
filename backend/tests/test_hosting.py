"""The app on hosts without a permanent disk, behind Vercel's addresses."""
import asyncio
import os
import subprocess
import sys

from app.config import BACKEND_DIR, Settings
from app.core.middleware import VercelRequests
from app.database import SessionLocal
from app.models import DoctorPhoto, DoctorProfile
from app.routers import auth, doctors
from app.config import settings

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def test_photo_is_kept_in_the_database(client):
    email = "photo-owner@example.com"
    r = client.post("/auth/register", json={"email": email, "password": "Walnut-River-11"})
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    did = client.post("/doctors/submit", json={"full_name": "Photo Test"}, headers=h).json()["id"]
    urls = [client.post(f"/doctors/{did}/photo", headers=h, files={"file": ("a.png", PNG + x, "image/png")})
            .json()["photo_url"] for x in (b"1", b"2")]
    got = client.get(urls[1])
    assert got.status_code == 200 and got.content == PNG + b"2" and got.headers["content-type"] == "image/png"
    assert client.get(urls[0]).status_code == 404  # the replaced photo is gone
    assert not doctors.UPLOAD_DIR.exists() or not any(doctors.UPLOAD_DIR.iterdir())
    with SessionLocal() as db:
        db.delete(db.get(DoctorProfile, did))
        db.delete(db.get(DoctorPhoto, urls[1].rsplit("/", 1)[1]))
        db.commit()


def test_older_photo_files_still_work(client):
    doctors.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    old = doctors.UPLOAD_DIR / ("a" * 32 + ".png")
    old.write_bytes(PNG)
    try:
        assert client.get(f"/doctor-photos/{old.name}").content == PNG
    finally:
        old.unlink()


def test_database_addresses_from_hosts():
    for given in ("postgres://u:p@h/d?sslmode=require", "postgresql://u:p@h/d?sslmode=require"):
        assert Settings(database_url=given).database_url == "postgresql+psycopg://u:p@h/d?sslmode=require"


def test_vercel_address_and_visitor():
    seen = {}

    async def app(scope, _receive, _send):
        seen.update(scope)

    def ask(path, **headers):
        seen.clear()
        raw = [(k.replace("_", "-").encode(), v.encode()) for k, v in headers.items()]
        asyncio.run(VercelRequests(app)({"type": "http", "path": path, "headers": raw, "client": ("10.0.0.1", 1)},
                                        None, None))
        return seen["path"], seen["client"][0]

    assert ask("/api/auth/login", x_forwarded_for="203.0.113.9") == ("/auth/login", "203.0.113.9")
    assert ask("/api") == ("/", "10.0.0.1")
    assert ask("/apiary") == ("/apiary", "10.0.0.1")


def test_failed_logins_seen_by_other_copies_count(client):
    email = "many-copies@example.com"
    client.post("/auth/register", json={"email": email, "password": "Walnut-River-11"})
    old, settings.login_max_failures = settings.login_max_failures, 1
    try:
        for _ in range(10):
            auth._failures.clear()  # every guess reaches a different copy of the app
            assert client.post("/auth/login", json={"email": email, "password": "wrong-guess"}).status_code == 401
        auth._failures.clear()
        assert client.post("/auth/login", json={"email": email, "password": "Walnut-River-11"}).status_code == 429
    finally:
        settings.login_max_failures = old
        auth._failures.clear()


def _deploy(**env):
    base = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "SECRET_KEY", "APP_ENV")}
    # Empty values win over the owner's .env file, so a real database is never touched here.
    base |= {"DATABASE_URL": "", "SECRET_KEY": "", "VERCEL": "1", "VERCEL_ENV": "production"}
    return subprocess.run([sys.executable, "-m", "app.deploy"], cwd=BACKEND_DIR, env=base | env,
                          capture_output=True, text=True, timeout=120)


def test_deploy_stops_without_settings_and_skips_test_versions():
    stopped = _deploy()
    assert stopped.returncode != 0 and "DATABASE_URL and SECRET_KEY" in stopped.stderr
    skipped = _deploy(VERCEL_ENV="preview")
    assert skipped.returncode == 0 and "left as it is" in skipped.stdout
