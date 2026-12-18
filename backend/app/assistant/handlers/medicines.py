"""Medicine information and interaction checks from official labels.
Never a personal dose, and never advice to start, stop or change a medicine."""
import asyncio
import re

from ... import integrations
from ...rag.evidence import has_word, is_relevant
from ...rag.glossary import GENERIC
from ...rag.retrieval import get_index
from ...rag.text import content_tokens, normalize, shorten, stem
from ...wellbeing.medicines import fda_name, find_medicines
from ..core import Turn, citation, handler
from ..messages import say

TOGETHER = ["with", "together", "interaction", "interact", "mix", "combine", "and", "saath", "sath", "aur",
            "ساتھ", "اور", "साथ", "और"]
DOSE = re.compile(r"\b(doses?|dosage|how much|how many|kitni|kitna|mg)\b|خوراک|کتنی|کتنا|खुराक|कितनी|कितना")
NOT_A_NAME = GENERIC | {stem(w) for w in (
    "medicine medication tablet drug dawa information info side used dose dosage name brand capsule syrup "
    "goli injection antibiotic").split()}
_MEDICINE = stem("medicines")


def _title(text: str) -> str:
    return text[:1].upper() + text[1:]


@handler(order=60)
async def interaction(turn: Turn):
    names = find_medicines(turn.question)
    if len(names) < 2 or not has_word(turn.question, TOGETHER):
        return None
    lang, (a, b) = turn.language, names[:2]
    try:
        result = await integrations.label_interaction(a, b)
    except Exception:
        return turn.abstain(say("source_down", lang), "interaction_unavailable")
    findings = result["findings"]
    if findings:
        first = findings[0]
        cites = [citation(i, f"{f['label']} label", f["source"], f["url"]) for i, f in enumerate(findings, 1)]
        return turn.reply(say("interaction_found", lang, label=first["label"], other=first["about"],
                              text=first["text"]), "medicine_interaction", cites, interaction=result)
    if not all(result["labels_found"]):  # half the evidence must not look like "no interaction"
        return turn.abstain(say("medicine_unknown", lang), "medicine_not_found")
    return turn.reply(say("interaction_none", lang, a=_title(a), b=_title(b)),
                      "medicine_interaction", interaction=result)


def _unknown_name(turn: Turn, title_words: set) -> str:
    """The word most likely to be a medicine name, or "" for questions such as
    "medicine for dengue", which the library answers better."""
    if any(c.forms & title_words for c in turn.query.topics if _MEDICINE not in c.forms):
        return ""
    words = [w for w in content_tokens(turn.question) if w.isascii() and stem(w) not in NOT_A_NAME]
    return max(words, key=len, default="")


@handler(order=62)
async def medicine_information(turn: Turn):
    known = find_medicines(turn.question)
    if not known and turn.category != "medicine":
        return None
    generic = known[0] if known else _unknown_name(turn, (await turn.in_db(get_index)).title_words)
    if not generic:
        return None
    lang, name = turn.language, fda_name(generic)
    drug, topics = await asyncio.gather(integrations.openfda_drug(name),
                                        integrations.medlineplus_search(name), return_exceptions=True)
    if isinstance(drug, Exception) and isinstance(topics, Exception):
        return turn.abstain(say("source_down", lang), "medicine_sources_unavailable")
    drug = None if isinstance(drug, Exception) else drug
    topics = [] if isinstance(topics, Exception) else topics
    if drug and not is_relevant(name, drug["name"], 0.5):
        drug = None  # label is for a different medicine: never show it
    topics = [t for t in topics if is_relevant(name, f"{t['title']} {t['summary']}", 0.5)]
    if not drug and not topics:
        return turn.abstain(say("medicine_unknown", lang), "medicine_not_found")
    parts = [say("no_dose", lang)] if DOSE.search(normalize(turn.question)) else []
    if drug:
        local = "" if normalize(generic) in normalize(drug["name"]) else f" ({generic})"
        if drug["purpose"]:
            parts.append(f"{drug['name']}{local}: {shorten(drug['purpose'], 260)}")
        if drug["warnings"]:
            parts.append(f"Warnings: {shorten(drug['warnings'], 220)}")
    if topics and not (drug and drug["purpose"]):
        parts.append(shorten(topics[0]["summary"], 350))
    source, title = (drug, f"{drug['name']} label") if drug else (topics[0], topics[0]["title"])
    return turn.reply(" ".join([*parts, say("medicine_note", lang)]), "trusted_source",
                      [citation(1, title, source["source"], source["url"])])
