"""One question in, one answer out. Chat, voice and any future channel use this."""
import importlib
import logging
import pkgutil
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ..deps import audit
from ..models import Conversation, Message, RagQueryLog
from ..rag.evidence import detect_category
from ..rag.retrieval import parse_query
from ..rag.text import detect_language
from . import handlers as _handlers_package
from .core import Turn, handlers
from .messages import say

log = logging.getLogger("caresphere.assistant")
for _module in pkgutil.iter_modules(_handlers_package.__path__):
    importlib.import_module(f"{_handlers_package.__name__}.{_module.name}")

# Kept with the answer, so an old chat looks the same when it is opened again.
_SAVED = ("state", "places", "doctors", "images", "link", "book_based", "emergency", "urgent")
_SAVED_CITATION = ("n", "title", "source_name", "source_url", "section", "page_number")


def _recent(db: Session, user_id: str, conversation_id: str | None) -> tuple[list[dict], dict]:
    """The last messages of this chat, oldest first, and what the last answer wanted to remember."""
    if not conversation_id:
        return [], {}
    rows = db.execute(
        select(Message.role, Message.content, Message.meta_json)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.id == conversation_id, Conversation.user_id == user_id,
               Conversation.deleted_at.is_(None))
        .order_by(Message.created_at.desc()).limit(10)).all()
    state = (rows[0].meta_json or {}).get("state", {}) if rows else {}
    return [{"role": r.role, "content": r.content} for r in reversed(rows)], state


def _with_context(question: str, earlier: list[str]):
    """ "What are its symptoms?" borrows the topic of the latest earlier question
    that had one. A question with its own topic is never changed."""
    query = parse_query(question)
    if query.concepts and not query.topics:
        for previous in earlier:
            topics = parse_query(previous).topics
            if topics:
                return parse_query(f"{question} {' '.join(c.text for c in topics)}")
    return query


def _rough_center(reply: dict) -> dict:
    """The map centre to about 1 km: the exact position of a person is never saved."""
    c = reply.get("center")
    return {"center": {"lat": round(c["lat"], 2), "lon": round(c["lon"], 2)}} if reply.get("places") and c else {}


def _record(db: Session, turn: Turn, reply: dict, conversation_id: str | None, started: float) -> dict:
    """Save the chat and a usage log (which never holds health text) together."""
    db.add(RagQueryLog(
        user_id=turn.user_id, language_detected=turn.language, mode=reply["mode"],
        category=turn.category, abstained=reply["abstained"], emergency=reply["emergency"],
        top_score=turn.log.get("top_score", 0.0), failure_reason=turn.log.get("failure_reason", "")[:80],
        latency_ms=int((time.perf_counter() - started) * 1000)))
    if reply["emergency"]:
        audit(db, turn.user_id, "rag.emergency_escalation", "user", turn.user_id)
    ids = {}
    if not reply.get("needs_location"):  # the app is about to ask the same question again
        conversation = db.get(Conversation, conversation_id) if conversation_id else None
        if not conversation or conversation.user_id != turn.user_id or conversation.deleted_at:
            conversation = Conversation(user_id=turn.user_id, title=turn.question[:80],
                                        language_detected=turn.language)
            db.add(conversation)
            db.flush()
        now = datetime.now(timezone.utc)
        db.add(Message(conversation_id=conversation.id, role="user", content=turn.question,
                       language=turn.language, created_at=now))
        answer_row = Message(
            conversation_id=conversation.id, role="assistant", content=reply["answer"],
            language=turn.language, created_at=now + timedelta(microseconds=1),
            meta_json={"mode": reply["mode"],
                       **{k: reply[k] for k in _SAVED if reply.get(k)}, **_rough_center(reply),
                       "citations": [{k: c.get(k) for k in _SAVED_CITATION} for c in reply["citations"]]})
        db.add(answer_row)
        db.flush()
        ids = {"conversation_id": conversation.id, "message_id": answer_row.id}
    db.commit()
    return ids


async def answer(db: Session, user_id: str, question: str, *, conversation_id: str | None = None,
                 mode: str = "hybrid", lat: float | None = None, lon: float | None = None,
                 city: str = "") -> dict:
    started = time.perf_counter()
    history, state = await run_in_threadpool(_recent, db, user_id, conversation_id)
    earlier = [m["content"] for m in reversed(history) if m["role"] == "user"]
    turn = Turn(db=db, user_id=user_id, question=question, language=detect_language(question),
                category=detect_category(question), query=_with_context(question, earlier),
                mode=mode, lat=lat, lon=lon, city=city, history=history, state=state)
    reply = None
    for _, name, handle in handlers():
        try:
            reply = await handle(turn)
        except SQLAlchemyError:
            raise
        except Exception as exc:  # one broken feature must not break the assistant
            log.error("Handler %s failed: %s", name, type(exc).__name__, exc_info=True)
            turn.log["failure_reason"] = f"{name}_error"
        if reply:
            break
    reply = reply or turn.abstain(say("no_evidence", turn.language), "no_handler")
    try:
        reply.update(await run_in_threadpool(_record, db, turn, reply, conversation_id, started))
    except SQLAlchemyError as exc:  # the user still gets the answer
        log.error("Could not save the chat: %s", type(exc).__name__)
        await run_in_threadpool(db.rollback)
    reply.pop("state", None)
    return reply
