"""The pieces every handler uses.

A handler answers one kind of question. To add a feature, create a file in
assistant/handlers with a function like this; it is found automatically:

    @handler(order=55)
    async def sleep_tips(turn: Turn):
        if not has_word(turn.question, ["sleep"]):
            return None                      # not mine, try the next handler
        return turn.reply("...", mode="sleep")

Handlers run from the lowest order to the highest; the first reply wins."""
from dataclasses import dataclass, field
from typing import Awaitable, Callable

from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from ..rag.retrieval import Query

DISCLAIMER = "Research prototype. Synthetic data only. Not medical advice, diagnosis or prescription."


@dataclass
class Turn:
    db: Session
    user_id: str
    question: str
    language: str
    category: str
    query: Query
    mode: str = "hybrid"
    lat: float | None = None
    lon: float | None = None
    city: str = ""
    history: list = field(default_factory=list)  # [{"role", "content"}], oldest first
    state: dict = field(default_factory=dict)    # what the last answer asked to remember
    prefix: str = ""                          # text the final answer should start with
    log: dict = field(default_factory=dict)   # top_score, failure_reason

    def reply(self, answer: str, mode: str, citations: list | None = None, **extra) -> dict:
        return {"answer": " ".join(p for p in (self.prefix, answer) if p), "mode": mode,
                "language": self.language, "category": self.category, "citations": citations or [],
                "abstained": False, "emergency": False, **extra, "disclaimer": DISCLAIMER}

    def abstain(self, answer: str, reason: str, **extra) -> dict:
        self.log["failure_reason"] = reason
        return self.reply(answer, "abstained", abstained=True, **extra)

    async def in_db(self, work: Callable, *args):
        """Run blocking database work without holding up other users."""
        return await run_in_threadpool(work, self.db, *args)


Handler = Callable[[Turn], Awaitable[dict | None]]
_registry: list[tuple[int, str, Handler]] = []


def handler(order: int):
    def register(fn: Handler) -> Handler:
        _registry.append((order, fn.__name__, fn))
        _registry.sort(key=lambda r: r[:2])
        return fn
    return register


def handlers() -> list[tuple[int, str, Handler]]:
    return _registry


def citation(n: int, title: str, source: str, url: str, section: str = "") -> dict:
    return {"n": n, "title": title, "source_name": source, "source_url": url, "section": section,
            "page_number": None, "score": 1.0, "text": ""}
