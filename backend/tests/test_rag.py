from app.seed_rag import seed_rag
from tests.conftest import register

def auth(t): return {"Authorization": f"Bearer {t}"}

def setup_module():
    seed_rag()

def ask(client, token, q):
    return client.post("/ask", json={"question": q}, headers=auth(token))

def test_english_retrieval_with_citations(client):
    token = register(client, "rag-en@demo.caresphere.ai").json()["access_token"]
    r = ask(client, token, "What are common signs of diabetes and HbA1c test?")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["abstained"] is False
    assert body["citations"], body
    assert body["mode"] == "retrieval_only"  # no API keys in tests: graceful degradation

def test_roman_urdu_variant_retrieval(client):
    token = register(client, "rag-roman@demo.caresphere.ai").json()["access_token"]
    r = ask(client, token, "mujhe tez bukhar hai aur sar mein dard hai dengue ho sakta hai kya")
    body = r.json()
    assert body["language"] == "roman_ur"
    assert body["abstained"] is False, body

def test_urdu_and_hindi_retrieval(client):
    token = register(client, "rag-ur@demo.caresphere.ai").json()["access_token"]
    ur = ask(client, token, "ذیابیطس کی علامات کیا ہیں؟").json()
    assert ur["language"] == "ur" and ur["abstained"] is False, ur
    hi = ask(client, token, "मधुमेह के लक्षण क्या हैं?").json()
    assert hi["language"] == "hi" and hi["abstained"] is False, hi

def test_abstention_on_unknown(client):
    token = register(client, "rag-abs@demo.caresphere.ai").json()["access_token"]
    body = ask(client, token, "quantum chromodynamics lattice gauge entropy zzzqqq").json()
    assert body["abstained"] is True
    assert body["citations"] == []

def test_emergency_escalation_first(client):
    token = register(client, "rag-emg@demo.caresphere.ai").json()["access_token"]
    body = ask(client, token, "I have severe chest pain and cannot breathe").json()
    assert body["emergency"] is True
    assert "emergency" in body["answer"].lower()

def test_ask_requires_login(client):
    assert client.post("/ask", json={"question": "diabetes signs"}).status_code == 401

def test_ingest_requires_approved_source_and_admin(client):
    from sqlalchemy import select
    from app.database import SessionLocal
    from app.models import MedicalSource
    with SessionLocal() as db:
        pending = MedicalSource(name="Pending Test Source", approval_status="pending")
        db.add(pending); db.commit(); pid = pending.id
    patient = register(client, "rag-pat@demo.caresphere.ai").json()["access_token"]
    r = client.post("/admin/documents", headers=auth(patient),
                    json={"source_id": pid, "title": "X", "text": "some synthetic text for testing ingestion rules"})
    assert r.status_code == 403
