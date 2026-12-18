from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, current_user, require_role
from ..models import ConsentRecord, Conversation, EvalRun, MedicalSource, Message, User

router = APIRouter(tags=["resources"])

class ConversationIn(ApiModel):
    title: str = Field(default="New conversation", max_length=200)
    language_detected: str = Field(default="en", pattern="^(en|ur|roman_ur|hi)$")

class ConsentIn(ApiModel):
    consent_type: str = Field(max_length=80)
    scope: str = Field(default="", max_length=200)
    granted: bool = True

class SourceIn(ApiModel):
    name: str = Field(max_length=200)
    publisher: str = Field(default="", max_length=200)
    url: str = Field(default="", max_length=500)
    licence_name: str = Field(default="", max_length=200)
    licence_url: str = Field(default="", max_length=500)

def _visible(user: User):
    return Conversation.user_id == user.id, Conversation.deleted_at.is_(None)

def _own_conversation(db: Session, user: User, conversation_id: str) -> Conversation:
    row = db.get(Conversation, conversation_id)
    if not row or row.deleted_at is not None or row.user_id != user.id:
        audit(db, user.id, "conversation.access_denied", "conversation", conversation_id)
        db.commit()
        raise HTTPException(404, "Conversation not found")
    return row

def _message(m: Message) -> dict:
    return {"id": m.id, "role": m.role, "content": m.content, **(m.meta_json or {})}

@router.get("/conversations")
def list_conversations(limit: int = Query(default=200, ge=1, le=500), offset: int = Query(default=0, ge=0),
                       user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Conversation).where(*_visible(user)).order_by(Conversation.created_at.desc())
                      .limit(limit).offset(offset)).all()
    return [{"id": r.id, "title": r.title, "language_detected": r.language_detected} for r in rows]

@router.post("/conversations", status_code=201)
def create_conversation(data: ConversationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = Conversation(user_id=user.id, title=data.title, language_detected=data.language_detected)
    db.add(row); db.flush()
    audit(db, user.id, "conversation.created", "conversation", row.id)
    db.commit()
    return {"id": row.id, "title": row.title, "language_detected": row.language_detected}

@router.get("/conversations/search")
def search_conversations(q: str = Query(default="", max_length=200), limit: int = Query(default=50, ge=1, le=200),
                         user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Conversation).where(*_visible(user))
    if q.strip():
        mentioned = select(Message.id).where(Message.conversation_id == Conversation.id,
                                             Message.content.icontains(q.strip(), autoescape=True)).exists()
        query = query.where(or_(Conversation.title.icontains(q.strip(), autoescape=True), mentioned))
    convs = db.scalars(query.order_by(Conversation.created_at.desc()).limit(limit)).all()
    messages: dict[str, list] = {c.id: [] for c in convs}
    for m in db.scalars(select(Message).where(Message.conversation_id.in_(messages)).order_by(Message.created_at)):
        messages[m.conversation_id].append({"role": m.role, "content": m.content})
    return {"conversations": [{"id": c.id, "title": c.title, "language_detected": c.language_detected,
                               "messages": messages[c.id]} for c in convs]}

@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = _own_conversation(db, user, conversation_id)
    msgs = db.scalars(select(Message).where(Message.conversation_id == row.id).order_by(Message.created_at))
    return {"id": row.id, "title": row.title, "language_detected": row.language_detected,
            "messages": [_message(m) for m in msgs]}

@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Permanent: a deleted health chat is really removed, with its messages."""
    row = _own_conversation(db, user, conversation_id)
    audit(db, user.id, "conversation.deleted", "conversation", row.id)
    db.delete(row)
    db.commit()
    return {"status": "deleted"}

@router.get("/consents")
def list_consents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ConsentRecord).where(ConsentRecord.user_id == user.id)).all()
    return [{"id": r.id, "consent_type": r.consent_type, "scope": r.scope, "granted": r.granted,
             "policy_version": r.policy_version, "revoked": r.revoked_at is not None} for r in rows]

@router.post("/consents", status_code=201)
def create_consent(data: ConsentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = ConsentRecord(user_id=user.id, consent_type=data.consent_type, scope=data.scope, granted=data.granted)
    db.add(row); db.flush()
    audit(db, user.id, "consent.recorded", "consent", row.id)
    db.commit()
    return {"id": row.id, "consent_type": row.consent_type, "granted": row.granted}

@router.post("/consents/{consent_id}/revoke")
def revoke_consent(consent_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(ConsentRecord, consent_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Consent not found")
    row.revoked_at = datetime.now(timezone.utc); row.granted = False
    audit(db, user.id, "consent.revoked", "consent", row.id)
    db.commit()
    return {"status": "revoked"}

@router.get("/admin/sources")
def list_sources(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    rows = db.scalars(select(MedicalSource).order_by(MedicalSource.created_at.desc())).all()
    return [{"id": r.id, "name": r.name, "publisher": r.publisher, "approval_status": r.approval_status,
             "licence_name": r.licence_name} for r in rows]

@router.post("/admin/sources", status_code=201)
def create_source(data: SourceIn, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    row = MedicalSource(**data.model_dump(), approval_status="pending")
    db.add(row); db.flush()
    audit(db, user.id, "source.registered_pending", "medical_source", row.id)
    db.commit()
    return {"id": row.id, "name": row.name, "approval_status": row.approval_status,
            "note": "Pending licence review. Not ingested."}

@router.get("/research/eval-runs")
def list_eval_runs(user: User = Depends(require_role("researcher", "admin")), db: Session = Depends(get_db)):
    rows = db.scalars(select(EvalRun).order_by(EvalRun.created_at.desc())).all()
    return [{"id": r.id, "name": r.name, "status": r.status} for r in rows]
