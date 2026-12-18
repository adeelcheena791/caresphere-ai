"""The user's own data: download everything, or delete the account."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, current_user, user_roles
from ..models import (ConsentRecord, DailyCheckin, Conversation, DoctorProfile, FitnessPlan, HealthReading, Medication, MedicationLog, Message,
                      Role, User, UserRole, WorkoutLog)
from ..security import verify_password
from .auth import public_user

router = APIRouter(prefix="/account", tags=["account"])


class DeleteIn(ApiModel):
    password: str = Field(max_length=128)


def _rows(db: Session, query, *hidden: str) -> list[dict]:
    return [{c.key: getattr(r, c.key) for c in r.__table__.columns if c.key not in {"user_id", *hidden}}
            for r in db.scalars(query)]


@router.get("/export")
def export_my_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    chats = _rows(db, select(Conversation).where(Conversation.user_id == user.id, Conversation.deleted_at.is_(None))
                  .order_by(Conversation.created_at), "deleted_at")
    messages: dict[str, list] = {}
    for m in _rows(db, select(Message).join(Conversation, Message.conversation_id == Conversation.id)
                   .where(Conversation.user_id == user.id, Conversation.deleted_at.is_(None))
                   .order_by(Message.created_at)):
        messages.setdefault(m.pop("conversation_id"), []).append(m)
    result = {
        "account": {**public_user(user), "created_at": user.created_at},
        "conversations": [{**c, "messages": messages.get(c["id"], [])} for c in chats],
        "health_readings": _rows(db, select(HealthReading).where(HealthReading.user_id == user.id)
                                 .order_by(HealthReading.measured_at)),
        "medications": _rows(db, select(Medication).where(Medication.user_id == user.id)),
        "medication_log": _rows(db, select(MedicationLog).join(Medication, MedicationLog.medication_id == Medication.id)
                                .where(Medication.user_id == user.id).order_by(MedicationLog.day, MedicationLog.time)),
        "gym_plan": _rows(db, select(FitnessPlan).where(FitnessPlan.user_id == user.id)),
        "daily_checkins": _rows(db, select(DailyCheckin).where(DailyCheckin.user_id == user.id).order_by(DailyCheckin.day)),
        "workouts": _rows(db, select(WorkoutLog).where(WorkoutLog.user_id == user.id).order_by(WorkoutLog.day)),
        "consents": _rows(db, select(ConsentRecord).where(ConsentRecord.user_id == user.id)),
        "doctor_profiles_submitted": _rows(db, select(DoctorProfile).where(DoctorProfile.submitted_by == user.id),
                                           "submitted_by")}
    audit(db, user.id, "account.exported", "user", user.id)
    db.commit()
    return result


@router.delete("")
def delete_my_account(data: DeleteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Permanent. Removes the account with its chats, readings and medicines.
    Verified doctor profiles stay in the directory without a link to the account."""
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(403, "Password is wrong")
    if "admin" in user_roles(user):
        admins = db.scalar(select(func.count(User.id)).join(UserRole, UserRole.user_id == User.id)
                           .join(Role, UserRole.role_id == Role.id).where(Role.name == "admin", User.status == "active"))
        if admins <= 1:
            raise HTTPException(409, "This is the only admin account, so it cannot be deleted.")
    db.execute(update(DoctorProfile).where(DoctorProfile.submitted_by == user.id).values(submitted_by=None))
    audit(db, None, "account.deleted", "user", user.id)
    db.delete(user)  # the database removes everything that belongs to it
    db.commit()
    return {"status": "account_deleted"}
