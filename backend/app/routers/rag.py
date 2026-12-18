"""Chat endpoint and library management. The answering itself is in app/assistant."""
import hashlib

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..assistant import engine
from ..config import settings
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, current_user, require_role
from ..library import add_document
from ..models import Chunk, Conversation, Document, MedicalSource, Message, MessageFeedback, User
from ..rag.embedding import MODEL_NAME
from ..rag.llm import active_providers

router = APIRouter(tags=["rag"])

class IngestIn(ApiModel):
    source_id: str
    title: str = Field(min_length=1, max_length=300)
    language: str = Field(default="en", pattern="^(en|ur|roman_ur|hi)$")
    text: str = Field(min_length=20, max_length=200000)
    version: str = Field(default="v1", max_length=40)
    source_url: str = Field(default="", max_length=500)
    synthetic: bool = True

class AskIn(ApiModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=36)
    mode: str = Field(default="hybrid", pattern="^(hybrid|semantic|keyword)$")
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    city: str = Field(default="", max_length=120)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Please type a question")
        return value.strip()

class FeedbackIn(ApiModel):
    message_id: str = Field(max_length=36)
    helpful: bool
    comment: str = Field(default="", max_length=500)

@router.post("/ask")
@router.post("/rag/ask")
async def ask(data: AskIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return await engine.answer(db, user.id, **data.model_dump())

@router.post("/rag/feedback", status_code=201)
def feedback(data: FeedbackIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Rate an answer. Sending it again replaces the earlier rating."""
    mine = db.scalar(select(Message.id).join(Conversation, Message.conversation_id == Conversation.id)
                     .where(Message.id == data.message_id, Message.role == "assistant", Conversation.user_id == user.id))
    if not mine:
        raise HTTPException(404, "Message not found")
    row = db.scalar(select(MessageFeedback).where(MessageFeedback.message_id == mine)) \
        or MessageFeedback(message_id=mine, user_id=user.id)
    row.helpful, row.comment = data.helpful, data.comment
    db.add(row); db.commit()
    return {"status": "recorded"}

@router.post("/admin/documents", status_code=201)
def ingest(data: IngestIn, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    source = db.get(MedicalSource, data.source_id)
    if not source:
        raise HTTPException(404, "Source not found")
    if source.approval_status != "approved":
        raise HTTPException(403, "Source is not approved. Licence review required before ingestion.")
    digest = hashlib.sha256(data.text.encode()).hexdigest()
    if db.scalar(select(Document.id).where(Document.content_hash == digest)):
        raise HTTPException(409, "This text is already in the library.")
    doc, count = add_document(db, source.id, data.title, data.text, data.language, digest,
                              synthetic=data.synthetic, source_url=data.source_url, version=data.version)
    audit(db, user.id, "document.ingested", "document", doc.id, {"chunks": count})
    db.commit()
    return {"document_id": doc.id, "chunks": count, "embedding_model": MODEL_NAME}

@router.get("/admin/documents")
def list_documents(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    rows = db.execute(select(Document, MedicalSource.name, func.count(Chunk.id))
                      .join(MedicalSource, Document.source_id == MedicalSource.id)
                      .outerjoin(Chunk, Chunk.document_id == Document.id)
                      .group_by(Document.id, MedicalSource.name).order_by(Document.title)).all()
    return [{"id": d.id, "title": d.title, "language": d.language, "version": d.version, "source": name,
             "source_url": d.source_url, "synthetic": d.synthetic, "chunks": chunks} for d, name, chunks in rows]

@router.delete("/admin/documents/{document_id}")
def delete_document(document_id: str, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    row = db.get(Document, document_id)
    if not row:
        raise HTTPException(404, "Document not found")
    audit(db, user.id, "document.deleted", "document", row.id, {"title": row.title})
    db.delete(row); db.commit()
    return {"status": "deleted"}

@router.get("/rag/status")
def rag_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    active = active_providers()
    names = [n.strip() for n in settings.llm_provider_chain.split(",") if n.strip()]
    return {"documents": db.scalar(select(func.count(Document.id))) or 0,
            "chunks": db.scalar(select(func.count(Chunk.id))) or 0, "embedding_model": MODEL_NAME,
            "llm_chain": [n if n in active else f"{n}(no key)" for n in names] + ["retrieval_only"],
            "monthly_budget_usd": settings.llm_monthly_budget_usd}
