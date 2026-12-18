import logging
from fastapi.testclient import TestClient
from app.config import Settings, settings
from app.core.ratelimit import limiter
from app.main import app
from app.security import create_access_token
from tests.conftest import register
from tests.helpers import ask, new_user
import pytest


def test_logout_ends_access_immediately(client):
    h, _, _ = new_user(client)
    assert client.get("/auth/me", headers=h).status_code == 200
    r = client.post("/auth/logout", headers={"X-CSRF-Token": client.cookies["csrf_token"]})
    assert r.status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401


def test_password_change_signs_out_other_devices(client):
    h, email, _ = new_user(client)
    other = TestClient(app).post("/auth/login", json={"email": email, "password": "StrongPass123"}).json()
    h2 = {"Authorization": f"Bearer {other['access_token']}"}
    assert len(client.get("/auth/sessions", headers=h).json()) == 2
    body = {"current_password": "wrong", "new_password": "Another-Pass-9"}
    assert client.post("/auth/password/change", json=body, headers=h).status_code == 403
    body["current_password"] = "StrongPass123"
    assert client.post("/auth/password/change", json=body, headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 200
    assert client.get("/auth/me", headers=h2).status_code == 401


def test_password_reset_ends_sessions_and_only_newest_token_works(client):
    h, email, _ = new_user(client)
    from app.routers import auth
    old = client.post("/auth/password-reset/request", json={"email": email}).json()["dev_only_reset_token"]
    auth._reset_mails.clear()  # as if the 2 minutes between emails had passed
    new = client.post("/auth/password-reset/request", json={"email": email}).json()["dev_only_reset_token"]
    def confirm(token): return client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "Fresh-Pass-77"})
    assert confirm(old).status_code == 400
    assert confirm(new).status_code == 200
    assert confirm(new).status_code == 400
    assert client.get("/auth/me", headers=h).status_code == 401


def test_reused_refresh_token_ends_the_session(client):
    h, _, _ = new_user(client)
    stolen, csrf = client.cookies["refresh_token"], client.cookies["csrf_token"]
    r = client.post("/auth/refresh", headers={"X-CSRF-Token": csrf}).json()
    h2 = {"Authorization": f"Bearer {r['access_token']}"}
    assert client.get("/auth/me", headers=h2).status_code == 200
    thief = TestClient(app, cookies={"refresh_token": stolen, "csrf_token": csrf})
    assert thief.post("/auth/refresh", headers={"X-CSRF-Token": csrf}).status_code == 401
    assert client.get("/auth/me", headers=h2).status_code == 401


def test_lockout_after_failed_logins(client):
    _, email, _ = new_user(client)
    for _ in range(settings.login_max_failures):
        assert client.post("/auth/login", json={"email": email, "password": "nope"}).status_code == 401
    assert client.post("/auth/login", json={"email": email, "password": "StrongPass123"}).status_code == 429


def test_easy_password_refused_with_readable_message(client):
    r = register(client, "easy@example.com", "password123")
    assert r.status_code == 422 and "too easy" in r.json()["detail"]


def test_validation_error_never_repeats_the_password(client):
    r = client.post("/auth/register", json={"email": "bad", "password": "my-secret-value"})
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)
    assert "my-secret-value" not in r.text


def test_token_for_unknown_session_refused(client):
    _, _, user_id = new_user(client)
    token = create_access_token(user_id, ["admin"], "not-a-session")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_roles_come_from_the_database_not_the_token(client):
    h, _, user_id = new_user(client)
    sid = client.get("/auth/sessions", headers=h).json()[0]["id"]
    forged = create_access_token(user_id, ["admin"], sid)  # even a validly signed role claim
    assert client.get("/admin/users", headers={"Authorization": f"Bearer {forged}"}).status_code == 403


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(settings, "rate_limit_auth_per_minute", 3)
    limiter.clear()
    codes = [client.post("/auth/login", json={"email": "x@example.com", "password": "n"}).status_code for _ in range(4)]
    blocked = client.post("/auth/login", json={"email": "x@example.com", "password": "n"})
    limiter.clear()
    assert codes[:3] == [401] * 3 and codes[3] == 429
    assert int(blocked.headers["retry-after"]) > 0 and isinstance(blocked.json()["detail"], str)


def test_large_body_refused(client):
    r = client.post("/auth/login", content=b"x" * (settings.max_body_bytes + 1))
    assert r.status_code == 413


def test_security_headers_and_cors(client):
    r = client.get("/health", headers={"Origin": "http://127.0.0.1:3000"})
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-request-id"]
    assert r.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"
    assert "access-control-allow-origin" not in client.get("/health", headers={"Origin": "https://evil.example"}).headers


def test_cors_headers_present_on_errors(client, monkeypatch):
    """Without them the browser hides the message from the app."""
    from app.assistant import engine
    async def broken(*a, **k): raise RuntimeError("private detail")
    h, _, _ = new_user(client)
    monkeypatch.setattr(engine, "answer", broken)
    r = client.post("/rag/ask", json={"question": "hi"}, headers={**h, "Origin": "http://127.0.0.1:3000"})
    assert r.status_code == 500 and "private detail" not in r.text
    assert r.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"


def test_production_refuses_weak_secret():
    with pytest.raises(RuntimeError):
        Settings(app_env="production", secret_key="short", _env_file=None).signing_key


def test_questions_are_not_written_to_logs(client, caplog):
    h, _, _ = new_user(client)
    with caplog.at_level(logging.DEBUG):
        ask(client, h, "zebraword symptoms of diabetes")
    ours = [r.getMessage() for r in caplog.records if r.name.startswith("caresphere")]
    assert not any("zebraword" in m for m in ours)


def test_suspended_user_loses_access(client):
    admin, _, admin_id = new_user(client, "admin")
    h, _, user_id = new_user(client)
    assert client.post(f"/admin/users/{user_id}/status", json={"status": "suspended"}, headers=h).status_code == 403
    assert client.post(f"/admin/users/{user_id}/status", json={"status": "suspended"}, headers=admin).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401
    assert client.post(f"/admin/users/{admin_id}/status", json={"status": "suspended"}, headers=admin).status_code == 409
