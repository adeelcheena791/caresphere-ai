"""Admin overview. Numbers only: no chat text or health data is shown."""
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from .. import integrations
from ..core.http import breaker_status
from ..core.metrics import metrics
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, require_role, user_roles
from ..models import (AuditLog, Conversation, DoctorProfile, Document, MessageFeedback, RagQueryLog, User, UserRole)
from .auth import revoke_sessions

router = APIRouter(prefix="/admin", tags=["admin"])


class StatusIn(ApiModel):
    status: Literal["active", "suspended"]


@router.get("/overview")
def overview(days: int = Query(default=7, ge=1, le=90), user: User = Depends(require_role("admin")),
             db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    recent = RagQueryLog.created_at >= since

    def count(model, *where):
        return db.scalar(select(func.count()).select_from(model).where(*where)) or 0

    def group(column, *where):
        return {k or "none": n for k, n in db.execute(select(column, func.count()).where(recent, *where)
                                                      .group_by(column).order_by(func.count().desc()).limit(15))}
    questions, active, slow = db.execute(select(
        func.count(), func.count(func.distinct(RagQueryLog.user_id)), func.avg(RagQueryLog.latency_ms)).where(recent)).one()
    helpful, rated = db.execute(select(func.sum(case((MessageFeedback.helpful, 1), else_=0)), func.count())
                                .select_from(MessageFeedback).where(MessageFeedback.created_at >= since)).one()
    return {
        "days": days,
        "users": {"total": count(User), "new": count(User, User.created_at >= since), "active": active},
        "questions": {"total": questions, "average_ms": round(float(slow), 1) if slow is not None else None,
                      "emergencies": count(RagQueryLog, recent, RagQueryLog.emergency),
                      "unanswered": count(RagQueryLog, recent, RagQueryLog.mode == "abstained"),
                      "by_language": group(RagQueryLog.language_detected), "by_category": group(RagQueryLog.category),
                      "by_answer_type": group(RagQueryLog.mode),
                      "why_unanswered": group(RagQueryLog.failure_reason, RagQueryLog.mode == "abstained")},
        "feedback": {"ratings": rated, "helpful_rate": round(int(helpful or 0) / rated, 3) if rated else None},
        "conversations": count(Conversation, Conversation.deleted_at.is_(None)),
        "library_documents": count(Document),
        "doctors": {"verified": count(DoctorProfile, DoctorProfile.status == "verified"),
                    "pending": count(DoctorProfile, DoctorProfile.status == "pending")},
        "outside_sources": integrations.integration_status(), "source_failures": breaker_status(),
        "performance": metrics.snapshot()}


@router.get("/users")
def list_users(q: str = Query(default="", max_length=100), limit: int = Query(default=50, ge=1, le=200),
               offset: int = Query(default=0, ge=0), user: User = Depends(require_role("admin")),
               db: Session = Depends(get_db)):
    where = [User.email.icontains(q, autoescape=True) | User.display_name.icontains(q, autoescape=True)] if q else []
    rows = db.scalars(select(User).where(*where).options(selectinload(User.roles).joinedload(UserRole.role))
                      .order_by(User.created_at.desc()).limit(limit).offset(offset))
    return {"total": db.scalar(select(func.count(User.id)).where(*where)),
            "users": [{"id": u.id, "email": u.email, "display_name": u.display_name, "status": u.status,
                       "roles": user_roles(u), "created_at": u.created_at} for u in rows]}


@router.post("/users/{user_id}/status")
def set_user_status(user_id: str, data: StatusIn, user: User = Depends(require_role("admin")),
                    db: Session = Depends(get_db)):
    """Suspending also signs the user out everywhere, at once."""
    if user_id == user.id:
        raise HTTPException(409, "You cannot change your own status")
    row = db.get(User, user_id)
    if not row:
        raise HTTPException(404, "User not found")
    row.status = data.status
    if data.status == "suspended":
        revoke_sessions(db, row.id)
    audit(db, user.id, f"user.{data.status}", "user", row.id)
    db.commit()
    return {"id": row.id, "status": row.status}


@router.get("/audit")
def audit_trail(action: str = Query(default="", max_length=100), limit: int = Query(default=100, ge=1, le=500),
                user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    q = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if action:
        q = q.where(AuditLog.action.startswith(action, autoescape=True))
    return {"events": [{"action": a.action, "actor_user_id": a.actor_user_id, "resource_type": a.resource_type,
                        "resource_id": a.resource_id, "metadata": a.metadata_json, "created_at": a.created_at}
                       for a in db.scalars(q)]}
