"""Password reset by email: the link, the email, flood limits and privacy."""
import logging
import re
from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app import mailer
from app.config import settings
from app.database import SessionLocal
from app.models import PasswordResetToken, User
from tests.helpers import new_user

SENT = []


class FakeSMTP:
    """Stands in for the email service: keeps messages instead of sending them."""
    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port, self.tls = host, port, False
    def starttls(self, context=None): self.tls = True
    def login(self, user, password): self.user = user
    def send_message(self, msg):
        assert self.tls or self.port == 465, "never send without encryption"
        SENT.append(msg)
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def email_on(monkeypatch):
    SENT.clear()
    for k, v in {"smtp_host": "smtp.example.com", "smtp_port": 587, "smtp_username": "u", "smtp_password": "p",
                 "smtp_from": "CareSphere AI <no-reply@example.com>", "public_site_url": "https://care.example.com"}.items():
        monkeypatch.setattr(settings, k, v)
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)
    return SENT


def body(msg):
    return msg.get_body(("plain",)).get_content()


def test_reset_email_link_works_once_and_warns_after(client, email_on):
    _, email, _ = new_user(client)
    r = client.post("/auth/password-reset/request", json={"email": email.upper()})
    assert r.status_code == 200 and "dev_only_reset_token" not in r.json()  # email is set up: never shown on screen
    assert len(email_on) == 1 and email_on[0]["To"] == email and "Reset" in email_on[0]["Subject"]
    link = re.search(r"https://care\.example\.com/reset-password#token=(\S+)", body(email_on[0]))
    assert link, body(email_on[0])
    token = link.group(1)
    assert "30 minutes" in body(email_on[0]) and token in email_on[0].get_body(("html",)).get_content()
    ok = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "Lantern-Field-42"})
    assert ok.status_code == 200
    assert len(email_on) == 2 and "changed" in email_on[1]["Subject"]  # a warning to the owner of the account
    again = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "Other-Field-42"})
    assert again.status_code == 400 and "new one" in again.json()["detail"]
    assert client.post("/auth/login", json={"email": email, "password": "Lantern-Field-42"}).status_code == 200


def test_same_answer_for_unknown_address_and_no_email(client, email_on):
    _, email, _ = new_user(client)
    known = client.post("/auth/password-reset/request", json={"email": email}).json()
    unknown = client.post("/auth/password-reset/request", json={"email": "nobody-here@example.com"}).json()
    assert known == unknown and len(email_on) == 1


def test_an_inbox_cannot_be_flooded(client, email_on):
    _, email, user_id = new_user(client)
    for _ in range(4):
        assert client.post("/auth/password-reset/request", json={"email": email}).status_code == 200
    assert len(email_on) == 1  # one email every 2 minutes at most
    with SessionLocal() as db:
        assert len(db.scalars(select(PasswordResetToken).where(PasswordResetToken.user_id == user_id)).all()) == 1


def test_only_the_newest_link_works_and_old_links_expire(client, email_on, monkeypatch):
    from app.routers import auth
    _, email, user_id = new_user(client)
    client.post("/auth/password-reset/request", json={"email": email})
    first = re.search(r"#token=(\S+)", body(email_on[-1])).group(1)
    auth._reset_mails.clear()  # as if 2 minutes had passed
    client.post("/auth/password-reset/request", json={"email": email})
    second = re.search(r"#token=(\S+)", body(email_on[-1])).group(1)
    assert client.post("/auth/password-reset/confirm", json={"token": first, "new_password": "Lantern-Field-42"}).status_code == 400
    with SessionLocal() as db:
        db.execute(update(PasswordResetToken).where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
                   .values(expires_at=auth._now() - timedelta(minutes=1)))
        db.commit()
    late = client.post("/auth/password-reset/confirm", json={"token": second, "new_password": "Lantern-Field-42"})
    assert late.status_code == 400 and "expired" in late.json()["detail"]


def test_reset_signs_out_every_device(client, email_on):
    headers, email, _ = new_user(client)
    assert client.get("/auth/me", headers=headers).status_code == 200
    client.post("/auth/password-reset/request", json={"email": email})
    token = re.search(r"#token=(\S+)", body(email_on[-1])).group(1)
    client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "Lantern-Field-42"})
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_a_failed_email_never_logs_the_address_or_link(client, email_on, monkeypatch, caplog):
    class Down(FakeSMTP):
        def send_message(self, msg): raise OSError("connection refused")
    monkeypatch.setattr(mailer.smtplib, "SMTP", Down)
    _, email, _ = new_user(client)
    with caplog.at_level(logging.WARNING, logger="caresphere.mail"):
        r = client.post("/auth/password-reset/request", json={"email": email})
    assert r.status_code == 200
    assert "could not be sent" in caplog.text and email not in caplog.text and "token=" not in caplog.text


def test_without_email_service_production_shows_nothing(client, monkeypatch, caplog):
    monkeypatch.setattr(settings, "app_env", "production")
    _, email, _ = new_user(client)
    with caplog.at_level(logging.WARNING, logger="caresphere.mail"):
        r = client.post("/auth/password-reset/request", json={"email": email})
    assert r.status_code == 200 and "dev_only_reset_token" not in r.json()
    assert "not set up" in caplog.text and "token=" not in caplog.text


def test_port_465_uses_encryption_from_the_start(client, email_on, monkeypatch):
    used = []

    class SSL(FakeSMTP):
        def __init__(self, host, port, timeout=None, context=None):
            super().__init__(host, port); used.append(port)
    monkeypatch.setattr(settings, "smtp_port", 465)
    monkeypatch.setattr(mailer.smtplib, "SMTP_SSL", SSL)
    _, email, _ = new_user(client)
    client.post("/auth/password-reset/request", json={"email": email})
    assert used == [465] and len(email_on) == 1
