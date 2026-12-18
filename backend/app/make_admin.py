"""Make an existing account an administrator (who approves doctors).

Run: python -m app.make_admin person@example.com
"""
import sys

from sqlalchemy import select

from .database import SessionLocal
from .models import Role, User, UserRole


def make_admin(email: str) -> bool:
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email.strip().lower()))
        if not user:
            return False
        role = db.scalar(select(Role).where(Role.name == "admin")) or Role(name="admin")
        db.add(role)
        db.flush()
        if not db.scalar(select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)):
            db.add(UserRole(user_id=user.id, role_id=role.id))
        db.commit()
    return True


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print("Done. Please sign in again." if make_admin(sys.argv[1]) else "No account has this email. Register it on the website first.")
