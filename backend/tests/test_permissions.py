from sqlalchemy import select
from app.database import SessionLocal
from app.models import Role, User, UserRole
from tests.conftest import register

def auth(token): return {"Authorization": f"Bearer {token}"}

def make_role(email, role_name):
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        role = db.scalar(select(Role).where(Role.name == role_name)) or Role(name=role_name)
        db.add(role); db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()

def test_conversation_ownership(client):
    a = register(client, "owner@demo.caresphere.ai").json()["access_token"]
    b = register(client, "other@demo.caresphere.ai").json()["access_token"]
    created = client.post("/conversations", json={"title": "Synthetic test"}, headers=auth(a))
    assert created.status_code == 201
    cid = created.json()["id"]
    assert client.get(f"/conversations/{cid}", headers=auth(a)).status_code == 200
    assert client.get(f"/conversations/{cid}", headers=auth(b)).status_code == 404
    assert client.get("/conversations").status_code == 401

def test_admin_and_researcher_gates(client):
    patient = register(client, "plain@demo.caresphere.ai").json()["access_token"]
    assert client.get("/admin/sources", headers=auth(patient)).status_code == 403
    assert client.get("/research/eval-runs", headers=auth(patient)).status_code == 403
    register(client, "boss@demo.caresphere.ai"); make_role("boss@demo.caresphere.ai", "admin")
    admin = client.post("/auth/login", json={"email": "boss@demo.caresphere.ai", "password": "StrongPass123"}).json()["access_token"]
    assert client.get("/admin/sources", headers=auth(admin)).status_code == 200
    created = client.post("/admin/sources", json={"name": "Candidate Source", "licence_name": "TBD"}, headers=auth(admin))
    assert created.status_code == 201 and created.json()["approval_status"] == "pending"
    register(client, "sci@demo.caresphere.ai"); make_role("sci@demo.caresphere.ai", "researcher")
    sci = client.post("/auth/login", json={"email": "sci@demo.caresphere.ai", "password": "StrongPass123"}).json()["access_token"]
    assert client.get("/research/eval-runs", headers=auth(sci)).status_code == 200
    assert client.get("/admin/sources", headers=auth(sci)).status_code == 403

def test_consent_revoke(client):
    token = register(client, "consent@demo.caresphere.ai").json()["access_token"]
    rows = client.get("/consents", headers=auth(token)).json()
    assert len(rows) >= 1
    cid = rows[0]["id"]
    assert client.post(f"/consents/{cid}/revoke", headers=auth(token)).status_code == 200
    rows2 = client.get("/consents", headers=auth(token)).json()
    assert rows2[0]["revoked"] is True
