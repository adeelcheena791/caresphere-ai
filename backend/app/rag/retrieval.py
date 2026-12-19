"""Evidence search over the approved library.

The library is held in memory as an inverted index, so a question only looks at
passages that share a word with it. The index rebuilds itself when documents or
source approvals change."""
import logging
import math
import re
import threading
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import cached_property

from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Chunk, Document, MedicalSource
from .embedding import embed
from .glossary import GENERIC, match_phrases
from .text import STOPWORDS, detect_language, normalize, split_sentences, stem, strip_source_header, tokens

log = logging.getLogger("caresphere.rag")
INTENT = {stem(w) for w in "symptoms signs treatment medicines prevention causes spread transmission diet".split()}
_TITLE_NOISE = {stem(w) for w in "who fact sheet adapted synthetic demo en and the of basics".split()}


# ---------- Question ----------
@dataclass(frozen=True)
class Concept:
    """One idea in the question with every word that can express it."""
    text: str
    forms: frozenset
    generic: bool
    known: bool = False   # the word is in the glossary


@dataclass(frozen=True)
class Query:
    text: str
    concepts: tuple

    @property
    def topics(self) -> tuple:
        return tuple(c for c in self.concepts if not c.generic)

    def english(self, topics_only: bool = False) -> str:
        """English search words for external sources."""
        words = []
        for c in (self.topics if topics_only else self.concepts):
            words += [w for w in c.text.split() if w not in words]
        return " ".join(words)


# "Sugar" is the everyday word for diabetes in Urdu and Hindi speech.
_SUGAR_IS_DIABETES = {"symptoms", "symptom", "signs", "patient", "patients", "level", "levels", "high", "low",
                      "control", "disease", "test", "treatment", "medicine"}


def _words(text: str) -> list[str]:
    words = normalize(text).split()
    if "sugar" in words and (detect_language(text) == "roman_ur" or _SUGAR_IS_DIABETES & set(words)):
        words = ["diabetes" if w == "sugar" else w for w in words if w != "blood"]
    return words


def parse_query(text: str) -> Query:
    concepts, seen = [], set()
    for phrase, english in match_phrases(_words(text)):
        if not english and (phrase in STOPWORDS or len(phrase) < 2 or phrase.isdigit()):
            continue
        forms = frozenset({stem(w) for w in english} | {stem(w) for w in phrase.split()
                                                        if len(phrase.split()) == 1})
        if not forms or forms in seen:
            continue
        seen.add(forms)
        wanted = {stem(w) for w in english} or forms
        display = " ".join(english) if english and not phrase.isascii() else phrase
        if english and phrase.isascii() and not (set(phrase.split()) & set(english)):
            display = " ".join(english)
        concepts.append(Concept(display, forms, wanted <= GENERIC, bool(english)))
    return Query(text, tuple(concepts))


# ---------- Index ----------
@dataclass
class Entry:
    data: dict
    counts: Counter
    length: int
    raw: str
    title: set
    names: list     # the title and each other name of the topic, as word sets

    @cached_property
    def vector(self) -> list:
        """Made when first needed, which is faster than loading it from the database."""
        return embed(self.raw)


@dataclass
class Index:
    entries: list = field(default_factory=list)
    postings: dict = field(default_factory=dict)
    title_words: set = field(default_factory=set)
    signature: tuple = ()
    checked: float = 0.0

    def weight(self, concept: Concept) -> float:
        found = set().union(*(self.postings.get(f, ()) for f in concept.forms))
        n, df = len(self.entries), len(found)
        weight = max(0.3, math.log(1 + (n - df + 0.5) / (df + 0.5)))
        return weight * (0.25 if concept.generic else 1.0)


_index = Index()
_stale = True
_lock = threading.Lock()


def invalidate() -> None:
    global _stale
    _stale = True


@event.listens_for(Session, "after_flush")
def _library_changed(session, _ctx):
    if any(isinstance(o, (Document, Chunk, MedicalSource))
           for o in (*session.new, *session.dirty, *session.deleted)):
        session.info["library_changed"] = True


@event.listens_for(Session, "after_commit")
def _library_committed(session):
    if session.info.pop("library_changed", False):
        invalidate()


def _signature(db: Session) -> tuple:
    return (tuple(db.execute(select(func.count(Document.id), func.max(Document.created_at))).one())
            + (db.scalar(select(func.count(MedicalSource.id))
                         .where(MedicalSource.approval_status == "approved")),))


def _readable(title: str) -> str:
    """Older imports used the file name: "who diabetes" -> "Diabetes - WHO Fact Sheet"."""
    m = re.match(r"who ([a-z].*)$", title)
    return f"{m[1].capitalize()} - WHO Fact Sheet" if m else title


def _names(title: str) -> list[set]:
    """ "Anemia (Iron poor blood)" -> [{anemia}, {iron, poor, blood}]"""
    main, _, others = title.partition("(")
    names = [{stem(t) for t in tokens(n)} - _TITLE_NOISE for n in (main, *others.rstrip(")").split(","))]
    return [n - GENERIC or n for n in names if n]


def _build(db: Session, signature: tuple) -> Index:
    started = time.perf_counter()
    rows = db.execute(
        select(Chunk.id, Chunk.document_id, Chunk.section, Chunk.page_number, Chunk.text,
               Chunk.language, Document.title, Document.source_url,
               Document.published_date, Document.synthetic, Chunk.chunk_index,
               MedicalSource.name, MedicalSource.version)
        .join(Document, Chunk.document_id == Document.id)
        .join(MedicalSource, Document.source_id == MedicalSource.id)
        .where(MedicalSource.approval_status == "approved")
        .order_by(Document.created_at, Document.id, Chunk.chunk_index)).all()
    entries, seen, postings, title_words = [], set(), defaultdict(set), set()
    for r in rows:
        if r.title.lower().startswith("manifest"):  # a list of files and licences, not medical text
            continue
        text = strip_source_header(r.text)
        key = " ".join(text.lower().split())[:160]
        if not key or key in seen:  # licence-only or duplicate passage
            continue
        seen.add(key)
        title = {stem(t) for t in tokens(r.title)} - _TITLE_NOISE
        title_words |= title
        counts = Counter(stem(t) for t in tokens(text))
        for word in counts.keys() | title:
            postings[word].add(len(entries))
        entries.append(Entry(
            {"chunk_id": r.id, "document_id": r.document_id, "title": _readable(r.title), "section": r.section,
             "page_number": r.page_number, "text": text, "language": r.language,
             "source_name": r.name, "source_version": r.version, "source_url": r.source_url,
             "published_date": r.published_date, "synthetic": r.synthetic, "position": r.chunk_index},
            counts, sum(counts.values()), r.text, title, _names(r.title)))
    log.info("Evidence index ready: %d passages in %.0f ms", len(entries),
             (time.perf_counter() - started) * 1000)
    return Index(entries, dict(postings), title_words, signature, time.monotonic())


def get_index(db: Session) -> Index:
    global _index, _stale
    if not _stale and time.monotonic() - _index.checked < settings.rag_index_refresh_seconds:
        return _index
    with _lock:
        if _stale or time.monotonic() - _index.checked >= settings.rag_index_refresh_seconds:
            was_stale, _stale = _stale, False
            try:
                signature = _signature(db)
                if was_stale or signature != _index.signature:
                    _index = _build(db, signature)
                else:
                    _index.checked = time.monotonic()
            except Exception:
                _stale = True
                raise
    return _index


# ---------- Search ----------
def retrieve(db: Session, query: str | Query, top_k: int = 5, mode: str = "hybrid") -> list[dict]:
    """Best passages from approved sources. `relevance` is the weighted share of
    the question that a passage covers; `topic_match` says whether it covers at
    least one real topic word rather than only words like "symptoms"."""
    q = parse_query(query) if isinstance(query, str) else query
    index = get_index(db)
    weights = [(c, index.weight(c)) for c in q.concepts]
    total = sum(w for _, w in weights) or 1.0
    topic_total = sum(w for c, w in weights if not c.generic) or 1.0
    candidates = set()
    for c, w in weights:
        found = set().union(*(index.postings.get(f, ()) for f in c.forms))
        candidates |= found
    if mode == "semantic":
        candidates = set(range(len(index.entries)))
    q_vec = embed(" ".join([q.text, *(c.text for c in q.concepts)]))
    scored = []
    for i in candidates:
        e = index.entries[i]
        keyword = covered = title = 0.0
        hits = topics = 0
        about_condition, aside, asked, known = False, 0.0, set(), 0
        for c, w in weights:
            tf = sum(e.counts.get(f, 0) for f in c.forms)
            in_title = bool(c.forms & e.title)
            if tf or in_title:
                covered += w
                hits += 1
                topics += not c.generic
                keyword += w * (tf + 0.5) / (tf + 1)
                asked |= c.forms
                known += c.known and not c.generic
            elif not c.known:
                aside += w
            if in_title and not c.generic:
                title += w
                about_condition |= c.known
        # When the passage is about a condition named in the question, the other
        # words ("my father", misspellings) count much less against it.
        whole = total - 0.7 * aside if about_condition else total
        # "Anemia" answers a question about anaemia better than "Aplastic Anemia".
        exact = max((len(n & asked) / len(n) for n in e.names), default=0.0)
        # Outside its own subject a passage only counts when it covers nearly
        # everything asked; one shared word such as "car" proves nothing.
        off_topic = not about_condition and covered < (0.6 if title or known else 0.75) * total
        keyword /= total
        semantic = max(0.0, math.sumprod(q_vec, e.vector))
        score = semantic if mode == "semantic" else keyword if mode == "keyword" \
            else 0.35 * semantic + 0.65 * keyword
        score += 0.45 * title / topic_total * (0.3 + 0.7 * exact)
        score += 0.03 * max((len(n & asked) for n in e.names), default=0)  # "Hair Loss" before "Hair Problems"
        scored.append((score, i, semantic, keyword, covered / whole, hits, 0 if off_topic else topics))
    scored.sort(key=lambda s: (-s[0], s[1]))
    found = [{**index.entries[i].data, "score": round(min(score, 1.0), 4),
              "semantic_score": round(sem, 4), "keyword_score": round(kw, 4),
              "relevance": round(rel, 4), "keyword_overlap": hits, "topic_match": topics > 0}
             for score, i, sem, kw, rel, hits, topics in scored[:top_k * 3]]
    # Demo text is only a stand-in: it is never used when a real source fits.
    if any(is_strong(p) and not p["synthetic"] for p in found):
        found = [p for p in found if not p["synthetic"]]
    return found[:top_k]


def is_strong(passage: dict | None) -> bool:
    """Honest-answer rule: weak or off-topic evidence is never shown."""
    return bool(passage and passage["topic_match"]
                and passage["score"] >= settings.rag_min_score
                and passage["relevance"] >= settings.rag_min_relevance)


def is_library_topic(db: Session, query: Query) -> bool:
    words = get_index(db).title_words
    return any(c.forms & words for c in query.topics)


def covers_intent(passage: dict, query: Query) -> bool:
    """Whether the passage speaks about what was asked: symptoms, treatment,
    prevention, causes or spread. True when the question names none of them."""
    asked = [c for c in query.concepts if c.forms & INTENT]
    words = {stem(t) for t in tokens(passage["text"])}
    return all(c.forms & words for c in asked)


def order_for_answer(passages: list[dict], query: Query) -> list[dict]:
    """Put first the passage of the best-matching book that answers what was
    asked: one sentence naming both the topic and, say, its symptoms. Between
    equal passages the earlier one in the book comes first."""
    if not passages:
        return []
    def subject(p):
        return next(iter(_names(p["title"])), set())
    def focus(p):
        return max((sum(bool(c.forms & {stem(t) for t in tokens(s)}) for c in query.concepts)
                    for s in split_sentences(p["text"])), default=0)
    best = subject(passages[0])
    return sorted(passages, key=lambda p: (subject(p) != best, not covers_intent(p, query),
                                           -focus(p), p["position"]))


def best_excerpt(passage: dict, query: Query, limit: int = 600) -> str:
    """The run of neighbouring sentences that covers most of the question, and
    starts with the sentence that answers it. Never reordered or joined across a gap."""
    sentences = split_sentences(" ".join(passage["text"].split()))
    words = [{stem(t) for t in tokens(s)} for s in sentences]
    best, best_score = (0, 1), -1.0
    for start in range(len(sentences)):
        length, found, end = 0, set(), start
        while end < len(sentences) and (end == start or length + len(sentences[end]) < limit):
            length += len(sentences[end]) + 1
            found |= {c for c in query.concepts if c.forms & words[end]}
            end += 1
        first = sum(1.5 if c.forms & INTENT else 1.0 for c in query.concepts if c.forms & words[start])
        score = len(found) + 0.3 * first - 0.01 * start
        if score > best_score + 1e-9:
            best, best_score = (start, end), score
    return " ".join(sentences[best[0]:best[1]])
