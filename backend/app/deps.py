from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from .database import get_db
from .models import AuditLog, RefreshToken, User, UserRole
from .security import decode_access_token


def user_roles(user: User) -> list[str]:
    return sorted({ur.role.name for ur in user.roles})


def token_payload(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Login required")
    payload = decode_access_token(authorization[7:])
    if not payload or not payload.get("sid"):
        raise HTTPException(401, "Invalid or expired token")
    return payload


def current_user(payload: dict = Depends(token_payload), db: Session = Depends(get_db)) -> User:
    """The signed-in user. The session must still be active, so logging out or
    changing the password ends access immediately."""
    active = select(RefreshToken.id).where(
        RefreshToken.family_id == payload["sid"], RefreshToken.user_id == User.id,
        RefreshToken.revoked_at.is_(None)).exists()
    user = db.scalar(select(User).where(User.id == payload["sub"], User.status == "active", active)
                     .options(selectinload(User.roles).joinedload(UserRole.role)))
    if not user:
        raise HTTPException(401, "Session ended. Login again.")
    return user


def require_role(*allowed: str):
    def checker(user: User = Depends(current_user)) -> User:
        if not set(user_roles(user)) & set(allowed):
            raise HTTPException(403, "You do not have permission for this")
        return user
    return checker


def audit(db: Session, actor_id, action: str, resource_type: str = "", resource_id=None, metadata=None):
    db.add(AuditLog(actor_user_id=actor_id, action=action, resource_type=resource_type,
                    resource_id=str(resource_id)[:36] if resource_id else None, metadata_json=metadata or {}))
