"""Food facts, research papers, and the main evidence answer."""
import re

from ... import integrations
from ...config import settings
from ...rag.evidence import CATEGORIES, confidence, has_word, is_relevant, relevance, validate_answer
from ...rag.llm import converse, generate
from ...rag.retrieval import best_excerpt, covers_intent, is_library_topic, is_strong, order_for_answer, retrieve
from ...rag.safety import mentions_emergency_topic
from ...rag.text import stem, tokens
from ..core import Turn, citation, handler
from ..messages import say

NUTRIENTS = ["protein", "calorie", "kcal", "carbohydrate", "carbs", "fibre", "fiber", "fat content", "fat in",
             "sugar in", "sugar content", "nutrient", "nutrition facts", "nutrition in", "nutritional value",
             "salt in", "sodium in", "کیلوریز", "پروٹین", "कैलोरी", "प्रोटीन"]
FOODS = {
    "anda": "egg", "ande": "egg", "anday": "egg", "andey": "egg", "doodh": "milk", "chawal": "rice", "gosht": "beef", "machli": "fish",
    "murghi": "chicken", "kela": "banana", "seb": "apple", "aloo": "potato", "dahi": "yogurt",
    "badam": "almonds", "shahad": "honey", "daal": "lentils", "dal": "lentils", "roti": "bread",
    "aam": "mango", "khajoor": "dates", "palak": "spinach", "chana": "chickpeas",
    "انڈا": "egg", "انڈے": "egg", "دودھ": "milk", "چاول": "rice", "کیلا": "banana", "کیلے": "banana",
    "سیب": "apple", "مرغی": "chicken", "अंडा": "egg", "अंडे": "egg", "दूध": "milk", "चावल": "rice",
    "केला": "banana", "केले": "banana", "सेब": "apple", "चिकन": "chicken"}
_NOT_FOOD = set("""how much many protein calorie calories kcal carbohydrate carbohydrates carbs fibre fiber fat sugar
salt sodium vitamin vitamins nutrient nutrients nutrition nutritional value facts content gram grams in of the a an is
are there per 100g food what whats does do have has tell me about and please kitni kitna kitne hai hain hoti hota hote
mein ki ka ke one g""".split())


_PROCESSED = {stem(w) for w in ("dried powder powdered dehydrated crackers substitute flour chips snack canned sweetened "
                                "bread cake pudding soup sauce juice oil babyfood fried").split()}


def _plain_food(asked: str, name: str) -> tuple:
    """Sort key: the ordinary food first. "Egg, Whole, Raw" beats "Egg, Whole,
    Dried" and "Rice, White, Cooked" beats "Rice Crackers", unless asked for."""
    wanted, words = {stem(w) for w in tokens(asked)}, [stem(w) for w in tokens(name)]
    first = {stem(w) for w in tokens(name.split(",")[0])}
    return (first <= wanted, not (_PROCESSED & set(words)) - wanted, relevance(asked, name),
            bool({"raw", stem("cooked")} & set(words)), "whole" in name.lower(), -len(name))


@handler(order=70)
async def food_facts(turn: Turn):
    if not has_word(turn.question, NUTRIENTS):
        return None
    words = [FOODS.get(w, w) for w in tokens(turn.question)]
    food = " ".join(w for w in words if w.isascii() and w.isalpha() and w not in _NOT_FOOD)[:60]
    if not food or (not has_word(food, CATEGORIES["nutrition"])
                    and await turn.in_db(is_library_topic, turn.query)):
        return None  # "does protein help diabetes" belongs to the books
    try:
        foods = await integrations.usda_food(food)
    except Exception:
        foods = []
    foods = [f for f in foods if f["nutrients"] and is_relevant(food, f["name"], 0.5)]
    if not foods:
        return turn.abstain(say("food_unknown", turn.language), "nutrition_no_usda_data")
    best = max(foods, key=lambda f: ("Energy" in f["nutrients"], *_plain_food(food, f["name"])))
    facts = ", ".join(f"{k}: {v}" for k, v in best["nutrients"].items())
    return turn.reply(f"{best['name']}, per 100 g: {facts}. {say('food_note', turn.language)}",
                      "trusted_source", [citation(1, best["name"], best["source"], best["url"])])


_RESEARCH_WORDS = {stem(w) for phrase in CATEGORIES["literature"] for w in phrase.split()} | {
    stem(w) for w in ("latest", "recent", "new", "find")}


@handler(order=80)
async def research_papers(turn: Turn):
    if turn.category != "literature":
        return None
    concepts = [c for c in turn.query.concepts if not c.forms & _RESEARCH_WORDS]
    if all(c.generic for c in concepts):
        return None
    term = " ".join(dict.fromkeys(" ".join(c.text for c in concepts).split()))[:100]
    try:
        papers = await integrations.pubmed_search(term)
    except Exception:
        return None  # PubMed is down: the books may still help
    papers = [p for p in papers if is_relevant(term, p["title"])][:3]
    if not papers:
        return turn.abstain(say("papers_none", turn.language), "literature_not_relevant")
    items = " ".join(f"{i}. {p['title'].rstrip('.')} ({p['journal']}, {p['date']})."
                     for i, p in enumerate(papers, 1))
    return turn.reply(say("papers_found", turn.language, items=items), "trusted_source",
                      [citation(i, p["title"], p["source"], p["url"], p["journal"])
                       for i, p in enumerate(papers, 1)])


async def _medlineplus(turn: Turn) -> list[dict]:
    """Health topics outside the local library, from the U.S. National Library of
    Medicine. Accepted only when the title is about the question."""
    topics = turn.query.topics
    if not topics or len(topics) > 6:
        return []
    try:
        found = await integrations.medlineplus_search(turn.query.english(topics_only=True))
    except Exception:
        return []
    out = []
    for item in found:
        main = {stem(t) for t in tokens(item["title"])}
        title = main | {stem(t) for a in item.get("aliases", []) for t in tokens(a)}
        everything = title | {stem(t) for t in tokens(item["summary"])}
        in_title = sum(bool(c.forms & title) for c in topics) / len(topics)
        covered = sum(bool(c.forms & everything) for c in topics) / len(topics)
        # A page called exactly "Fever" beats "Dengue fever" for a fever question.
        exact = len([w for w in main if any(w in c.forms for c in topics)]) / (len(main) or 1)
        if in_title >= 0.5 and covered >= 0.6 and item["summary"]:
            out.append({"title": item["title"], "text": item["summary"], "language": "en",
                        "source_name": item["source"], "source_url": item["url"],
                        "score": round((in_title + covered + exact) / 3, 4)})
    out.sort(key=lambda p: -p["score"])
    return out[:2]


_CITATION = ("chunk_id", "title", "source_name", "score", "section", "source_url", "source_version",
             "page_number", "text")


@handler(order=100)
async def evidence_answer(turn: Turn):
    lang = turn.language
    passages = await turn.in_db(retrieve, turn.query, settings.rag_top_k, turn.mode)
    top = turn.log["top_score"] = passages[0]["score"] if passages else 0.0
    passages, from_books = [p for p in passages if is_strong(p)], True
    passages = order_for_answer(passages, turn.query)
    if not passages or not covers_intent(passages[0], turn.query):
        outside = await _medlineplus(turn)
        if outside and (not passages or covers_intent(outside[0], turn.query)):
            passages, from_books = outside, False
    if not passages:
        if turn.prefix:  # the user's own value was explained, only advice is missing
            return turn.reply(say("report_note", lang), "report_values")
        text, provider = await converse(turn.question, lang, turn.history)
        if text:
            return turn.reply(text, provider)
        return turn.abstain(say("no_evidence", lang), "weak_evidence", top_score=top)
    top = passages[0]["score"]
    text, provider = await generate(turn.question, passages, lang, turn.history,
                                    lambda answer: validate_answer(answer, passages)["ok"])
    cited = []
    if text:
        check = validate_answer(text, passages)
        cited = check["cited"]
        if not check["ok"]:  # unsupported claim or citation: use the exact passage
            turn.log["failure_reason"], text = check["reason"], None
    if not text:
        note = say("english_source", lang) if passages[0]["language"] == "en" else ""
        text = f"{note} {best_excerpt(passages[0], turn.query)} [1]".strip()
        cited, provider = [1], "retrieval_only" if from_books else "trusted_source"
    if mentions_emergency_topic(turn.question):
        text = f"{say('topic_warning', lang)} {text}"
    return turn.reply(text, provider, [{"n": n, **{k: passages[n - 1].get(k) for k in _CITATION}} for n in cited],
                      book_based=provider == "retrieval_only", top_score=top, confidence=confidence(top))
