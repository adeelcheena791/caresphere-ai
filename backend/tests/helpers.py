"""Small helpers shared by the newer tests."""
import uuid
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Role, User, UserRole
from tests.conftest import register


def new_user(client, role=None):
    """(headers, email, user id) of a fresh account."""
    email = f"{uuid.uuid4().hex[:12]}@example.com"
    data = register(client, email).json()
    if role:
        with SessionLocal() as db:
            row = db.scalar(select(Role).where(Role.name == role)) or Role(name=role)
            db.add(row); db.flush()
            db.add(UserRole(user_id=data["user"]["id"], role_id=row.id)); db.commit()
    return {"Authorization": f"Bearer {data['access_token']}"}, email, data["user"]["id"]


def ask(client, headers, question, **extra):
    r = client.post("/rag/ask", json={"question": question, **extra}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()
