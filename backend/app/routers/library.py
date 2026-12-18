"""The health library: every topic the answers come from, open to read."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Chunk, Document, MedicalSource, User

router = APIRouter(prefix="/library", tags=["library"])
_READABLE = (Document.synthetic.is_(False), Document.title.not_ilike("manifest%"))


def _join(pieces: list[str]) -> str:
    """Put the saved pieces back together without the words they share."""
    text = ""
    for piece in pieces:
        size = next((n for n in range(min(len(text), len(piece), 600), 14, -1) if text.endswith(piece[:n])), 0)
        text = text + piece[size:] if size else f"{text}\n{piece}" if text else piece
    return text


@router.get("")
def topics(q: str = Query(default="", max_length=100), letter: str = Query(default="", max_length=1), source: str = Query(default="", max_length=200),
           offset: int = Query(default=0, ge=0), limit: int = Query(default=48, ge=1, le=100),
           _: User = Depends(current_user), db: Session = Depends(get_db)):
    where = [*_READABLE]
    if q.strip():
        where.append(Document.title.icontains(q.strip(), autoescape=True))
    if letter:
        where.append(Document.title.istartswith(letter, autoescape=True))
    if source:
        where.append(MedicalSource.name == source)
    base = select(Document, MedicalSource.name).join(MedicalSource, Document.source_id == MedicalSource.id).where(*where)
    rows = db.execute(base.order_by(func.lower(Document.title)).limit(limit).offset(offset)).all()
    total = db.scalar(select(func.count()).select_from(base.subquery()))
    sources = db.execute(select(MedicalSource.name, func.count()).join(Document, Document.source_id == MedicalSource.id)
                         .where(*_READABLE).group_by(MedicalSource.name).order_by(func.count().desc())).all()
    return {"total": total, "topics": [{"id": d.id, "title": d.title, "source": name, "language": d.language} for d, name in rows],
            "sources": [{"name": n, "count": c} for n, c in sources]}


@router.get("/{document_id}")
def topic(document_id: str, _: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.execute(select(Document, MedicalSource).join(MedicalSource, Document.source_id == MedicalSource.id)
                     .where(Document.id == document_id, *_READABLE)).first()
    if not row:
        raise HTTPException(404, "Topic not found")
    doc, source = row
    pieces = db.scalars(select(Chunk.text).where(Chunk.document_id == doc.id).order_by(Chunk.chunk_index).limit(60)).all()
    return {"id": doc.id, "title": doc.title, "language": doc.language, "text": _join(list(pieces)), "source": source.name,
            "source_url": doc.source_url or source.url, "licence": source.licence_name, "published_date": doc.published_date}
