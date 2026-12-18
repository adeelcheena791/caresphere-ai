"""Seed synthetic demo users. Development only. Passwords are demo-only and labelled."""
import os
from sqlalchemy import select
from .config import settings
from .database import SessionLocal
from .migrate import upgrade_database
from .models import PatientProfile, Role, User, UserRole
from .security import hash_password

DEMO = [
    ("patient@demo.caresphere.ai", "CareSphere Member", "patient"),
    ("researcher@demo.caresphere.ai", "Research Member", "researcher"),
    ("admin@demo.caresphere.ai", "CareSphere Admin", "admin"),
]

def seed():
    if not settings.is_development and not os.getenv("DEMO_USER_PASSWORD"):
        raise SystemExit("Refusing: demo users with a public password are for development only.")
    upgrade_database()
    password = os.getenv("DEMO_USER_PASSWORD", "Demo1234!")
    with SessionLocal() as db:
        for email, name, role_name in DEMO:
            role = db.scalar(select(Role).where(Role.name == role_name)) or Role(name=role_name)
            db.add(role); db.flush()
            user = db.scalar(select(User).where(User.email == email))
            if not user:
                user = User(email=email, password_hash=hash_password(password), display_name=name)
                db.add(user); db.flush()
                db.add(UserRole(user_id=user.id, role_id=role.id))
                if role_name == "patient":
                    db.add(PatientProfile(user_id=user.id, synthetic=True))
        db.commit()
    print("Seeded synthetic demo users (patient/researcher/admin @demo.caresphere.ai). Demo password from DEMO_USER_PASSWORD or default Demo1234! — development only.")

if __name__ == "__main__":
    seed()
