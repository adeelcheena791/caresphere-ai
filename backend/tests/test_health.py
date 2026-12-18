from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_disclaimer():
    r = client.get("/")
    assert r.status_code == 200
    assert "Not for real medical decisions" in r.json()["disclaimer"]


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_config_has_no_secrets():
    r = client.get("/config")
    assert r.status_code == 200
    body = r.text.lower()
    assert "api_key" not in body
    assert "database_url" not in body
    assert r.json()["llm_monthly_budget_usd"] == 0
    assert r.json()["synthetic_data_only"] is True
