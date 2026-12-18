from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from app import integrations
from tests.helpers import ask, new_user


def test_readings_api(client):
    h, _, _ = new_user(client)
    def add(**body): return client.post("/wellbeing/readings", json=body, headers=h)
    assert add(kind="blood_sugar", value=10, unit="mmol/L").json()["value"] == 180
    assert add(kind="blood_pressure", value=120).status_code == 422
    assert add(kind="weight", value=5000).status_code == 422
    future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    assert add(kind="weight", value=70, measured_at=future).status_code == 422
    for days, w in ((4, 80), (3, 79), (2, 74), (1, 72)):
        add(kind="weight", value=w, measured_at=(datetime.now(timezone.utc) - timedelta(days=days)).isoformat())
    trend = client.get("/wellbeing/readings/weight/trend", headers=h).json()
    assert trend["summary"]["direction"] == "falling" and trend["summary"]["latest"] == 72
    other, _, _ = new_user(client)
    rid = trend["points"][0]["id"]
    assert client.delete(f"/wellbeing/readings/{rid}", headers=other).status_code == 404
    assert client.delete(f"/wellbeing/readings/{rid}", headers=h).status_code == 200


def test_medicine_schedule(client):
    h, _, _ = new_user(client)
    bad = client.post("/wellbeing/medications", json={"name": "A", "times": ["25:00"]}, headers=h)
    assert bad.status_code == 422
    m = client.post("/wellbeing/medications", json={"name": "Metformin", "times": ["20:00", "08:00", "08:00"]}, headers=h).json()
    assert m["times"] == ["08:00", "20:00"]
    client.post("/wellbeing/medications", json={"name": "Old", "times": ["09:00"], "end_date": "2020-01-01"}, headers=h)
    day = datetime.now(ZoneInfo("Asia/Karachi")).date().isoformat()
    log = {"day": day, "time": "08:00"}
    for _ in range(2):  # tapping twice is harmless
        assert client.post(f"/wellbeing/medications/{m['id']}/log", json=log, headers=h).status_code == 200
    today = client.get("/wellbeing/medications/today", headers=h).json()
    assert (today["total"], today["taken"], today["doses"][0]["status"]) == (2, 1, "taken")
    other, _, _ = new_user(client)
    assert client.post(f"/wellbeing/medications/{m['id']}/log", json=log, headers=other).status_code == 404
    assert client.get("/wellbeing/medications/today?tz=Nowhere", headers=h).status_code == 422


def test_labs_calculator_summary(client):
    h, _, _ = new_user(client)
    labs = client.post("/wellbeing/labs/explain", json={"text": "TSH 9.1 mIU/L (0.4 - 4.0)"}, headers=h).json()
    assert labs["outside_range"] == ["TSH"] and labs["values"][0]["range_source"].startswith("range printed")
    body = {"weight_kg": 70, "height_cm": 170, "age": 30, "sex": "male"}
    assert client.post("/wellbeing/calculators/body", json=body, headers=h).json()["energy"]["resting_kcal"] == 1618
    assert client.post("/wellbeing/calculators/body", json={**body, "age": 9}, headers=h).status_code == 422
    ask(client, h, "save my bp 130/85")
    assert "130/85" in client.get("/wellbeing/summary", headers=h).json()["text"]


def test_interactions_api(client, monkeypatch):
    h, _, _ = new_user(client)
    assert client.post("/wellbeing/interactions", json={"medicines": ["Panadol", "paracetamol"]}, headers=h).status_code == 422
    async def down(a, b): raise RuntimeError
    monkeypatch.setattr(integrations, "label_interaction", down)
    assert client.post("/wellbeing/interactions", json={"medicines": ["brufen", "warfarin"]}, headers=h).status_code == 503


def test_feedback_and_admin_overview(client):
    h, _, _ = new_user(client)
    mid = ask(client, h, "hello")["message_id"]
    for helpful in (False, True):
        assert client.post("/rag/feedback", json={"message_id": mid, "helpful": helpful}, headers=h).status_code == 201
    other, _, _ = new_user(client)
    assert client.post("/rag/feedback", json={"message_id": mid, "helpful": True}, headers=other).status_code == 404
    assert client.get("/admin/overview", headers=h).status_code == 403
    admin, _, _ = new_user(client, "admin")
    data = client.get("/admin/overview", headers=admin).json()
    assert data["questions"]["total"] >= 1 and data["feedback"]["ratings"] >= 1 and data["performance"]["routes"]
    assert client.get("/admin/audit", headers=admin).json()["events"]


def test_export_and_delete_account(client):
    h, email, _ = new_user(client)
    cid = ask(client, h, "save my bp 130/85")["conversation_id"]
    export = client.get("/account/export", headers=h)
    assert export.json()["health_readings"] and export.json()["conversations"][0]["messages"]
    assert "password" not in export.text and "hash" not in export.text
    assert client.request("DELETE", "/account", json={"password": "wrong"}, headers=h).status_code == 403
    assert client.request("DELETE", "/account", json={"password": "StrongPass123"}, headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 401
    from app.database import SessionLocal
    from app.models import Conversation
    with SessionLocal() as db:
        assert db.get(Conversation, cid) is None


def test_deleted_chat_is_really_removed(client):
    from sqlalchemy import select
    from app.database import SessionLocal
    from app.models import Message
    h, _, _ = new_user(client)
    cid = ask(client, h, "What is malaria?")["conversation_id"]
    assert client.delete(f"/conversations/{cid}", headers=h).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(Message.id).where(Message.conversation_id == cid)) is None


def test_search_treats_symbols_as_text(client):
    h, _, _ = new_user(client)
    ask(client, h, "What is malaria?")
    def find(q): return client.get("/conversations/search", params={"q": q}, headers=h).json()["conversations"]
    assert len(find("malaria")) == 1 and find("%") == [] and find("_____") == []


def test_doctor_edit_keeps_other_fields_and_needs_review(client):
    h, _, _ = new_user(client)
    admin, _, _ = new_user(client, "admin")
    d = client.post("/doctors/submit", json={"full_name": "Dr Test Person", "specialty": "Cardiologist", "city": "Multan"}, headers=h).json()["id"]
    client.post(f"/admin/doctors/{d}/approve", headers=admin)
    r = client.patch(f"/doctors/{d}", json={"full_name": "Dr Test Person", "clinic": "New Clinic"}, headers=h).json()
    assert r["status"] == "pending"
    mine = client.get("/doctors/mine", headers=h).json()["doctors"][0]
    assert mine["specialty"] == "Cardiologist" and mine["clinic"] == "New Clinic"
    assert client.post("/doctors/submit", json={"full_name": "Dr X", "photo_url": "javascript:alert(1)"}, headers=h).status_code == 422
    fake = {"file": ("a.webp", b"RIFF0000WAVEfmt ", "image/webp")}
    assert client.post(f"/doctors/{d}/photo", files=fake, headers=h).status_code == 422
    assert client.get("/doctor-photos/..%2f..%2f.env").status_code == 404


def test_ready_check(client):
    assert client.get("/health/ready").json()["status"] == "ready"
