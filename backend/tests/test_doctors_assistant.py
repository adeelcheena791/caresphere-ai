from tests.conftest import register
import uuid

def auth(client):
    email = f"u{uuid.uuid4().hex[:8]}@example.com"
    r = register(client, email)
    assert r.status_code in (200, 201), r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_doctor_directory_and_submit_pending(client):
    h = auth(client)
    r = client.get("/doctors", headers=h); assert r.status_code == 200
    doctors = r.json()["doctors"]
    assert doctors[0]["full_name"] == "Dr. SHOAIB AKHTAR"
    assert doctors[0]["status"] == "verified"
    r = client.post("/doctors/submit", headers=h, json={
        "full_name": "Dr. Test Pending", "specialty": "General", "mobile": "03000000000",
        "whatsapp": "923000000000", "registration": "TEST-1"})
    assert r.status_code == 201 and r.json()["status"] == "pending"
    names = [d["full_name"] for d in client.get("/doctors", headers=h).json()["doctors"]]
    assert "Dr. Test Pending" not in names  # pending never public

def test_assistant_doctor_and_app_intents(client):
    h = auth(client)
    r = client.post("/rag/ask", headers=h, json={"question": "Which doctors are available?"})
    assert r.status_code == 200 and "SHOAIB" in r.json()["answer"]
    assert r.json()["doctors"][0]["whatsapp"] == "923156772735"
    r = client.post("/ask", headers=h, json={"question": "What can CareSphere do?"})
    assert "English, Urdu, Roman Urdu and Hindi" in r.json()["answer"]

def test_nearby_needs_location_and_emergency_first(client):
    h = auth(client)
    r = client.post("/ask", headers=h, json={"question": "Find nearest medical store"})
    assert r.json()["needs_location"] is True
    r = client.post("/ask", headers=h, json={"question": "I have chest pain, find nearest hospital"})
    assert r.json()["emergency"] is True

def test_voice_accepts_question_field(client):
    h = auth(client)
    r = client.post("/voice/ask", headers=h, json={"question": "Which doctors are available?"})
    assert r.status_code == 200 and r.json()["speak_text"]

def test_conversation_history_search(client):
    h = auth(client)
    r = client.post("/conversations", headers=h, json={"title": "Diabetes talk"})
    cid = r.json()["id"]
    r = client.get("/conversations/search", headers=h, params={"q": "diabetes"})
    assert any(c["id"] == cid for c in r.json()["conversations"])
