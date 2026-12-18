"""Talking like a careful doctor: asks first, then explains.

With a language model the conversation is free. Without one, a fixed interview
asks how long, how strong, and about warning signs, then answers from the books."""
import re

from ...config import settings
from ...rag.evidence import has_word
from ...rag.llm import active_providers, converse
from ...rag.retrieval import best_excerpt, is_strong, order_for_answer, parse_query, retrieve
from ...rag.text import STOPWORDS, normalize, stem, tokens
from ..consult_data import BY_KEY, COMPLAINTS, Complaint, IDENTITY, SMALL_TALK, TEXT
from ..core import Turn, citation, handler
from ..messages import say

PERSONAL = re.compile(
    r"\b(i have|ive|i am|im|i feel|i got|i get|i keep|i was|i cant|suffering|my|mine|having|mujhe|mujh|mera|meri|mere|hamein|"
    r"ho raha|ho rahi|ho gaya|ho gayi|lag raha)\b|مجھے|میرا|میری|میرے|ہو رہا|मुझे|मेरा|मेरी|मेरे|हो रहा")
YES = ["yes", "yeah", "yep", "yup", "haan", "han", "ha", "jee", "ji haan", "ہاں", "جی ہاں", "हां", "हाँ", "जी हां"]
UNSURE = ["not sure", "maybe", "dont know", "i think so", "shayad", "pata nahi", "شاید", "پتا نہیں", "शायद", "पता नहीं"]
NO = ["no", "nope", "none", "nothing", "nahi", "nahin", "nai", "koi nahi", "نہیں", "کوئی نہیں", "नहीं", "कोई नहीं"]
BUT = ["but", "except", "only", "lekin", "magar", "sirf", "لیکن", "مگر", "صرف", "लेकिन", "मगर", "सिर्फ"]
# Words in the lists of signs that prove nothing on their own
COMMON = """a an or and the of to is in on with without side one under recent very not any being person trouble strong
severe possible high little less day days month months pain dard mein ki ka ke ko se ho hona ya na jana aana taraf par bohat
haal hi tez shadeed wala pani bhi ek do kam درد میں کا کی کے کو سے ہو ہونا یا نہ جانا آنا ایک طرف بہت حال ہی تیز شدید والا پانی بھی کم جو
दर्द में का की के को से हो होना या न जाना आना एक तरफ बहुत हाल तेज वाला पानी भी कम जो मरीज mareez مریض है hai ہے bacha 3""".split()
_UNITS = [(1, r"days?|din|dino|دن|दिन"), (7, r"weeks?|hafte|hafta|haftay|ہفتے|ہفتہ|हफ्ते|हफ्ता"),
          (30, r"months?|mahine|mahina|maheene|مہینے|مہینہ|महीने|महीना"), (365, r"years?|saal|سال|साल"),
          (0, r"hours?|ghante|ghanta|گھنٹے|گھنٹہ|घंटे|घंटा|today|aaj|آج|आज")]
_WORD_NUMBERS = {"a": 1, "one": 1, "ek": 1, "two": 2, "do": 2, "three": 3, "teen": 3, "four": 4, "char": 4, "five": 5, "paanch": 5}


def _text(key: str, lang: str, **values) -> str:
    return TEXT[key].get(lang, TEXT[key]["en"]).format(**values)


def _scripted(talk: list, turn: Turn) -> dict | None:
    for phrases, answers in talk:
        if has_word(turn.question, phrases):
            return turn.reply(answers.get(turn.language, answers["en"]), "greeting")
    return None


@handler(order=8)
async def identity(turn: Turn):
    """Facts about the assistant are never left to a language model."""
    return _scripted(IDENTITY, turn)


def duration_days(text: str) -> int | None:
    low = normalize(text)
    for size, words in _UNITS:
        m = re.search(rf"(?:(\d+|{'|'.join(_WORD_NUMBERS)})\s*)?(?:{words})(?!\w)", low)
        if m:
            n = m[1] or "1"
            return size * (int(n) if n.isdigit() else _WORD_NUMBERS[n])
    return None


def severity(text: str) -> int | None:
    m = re.search(r"(\d+)\s*(?:/|out of|of)\s*10\b", text.lower()) or \
        re.search(r"10\s*(?:mein se|me se|میں سے|में से)\s*(\d+)", text.lower())
    if m and 0 <= int(m[1]) <= 10:
        return int(m[1])
    if has_word(text, ["severe", "unbearable", "very bad", "shadeed", "bohat tez", "شدید", "तेज", "असहनीय"]):
        return 8
    return None


def warning_signs(text: str, complaint: Complaint) -> bool | None:
    """True when a sign is present, or the answer is mixed or unsure. False only
    for a clear "no". None when the question was not answered."""
    if has_word(text, YES) or has_word(text, UNSURE):
        return True
    low = normalize(text)
    said = {stem(w) for w in re.sub(r"\b(no|without|not any|any)\s+\w+(\s+or\s+\w+)*", " ", low).split()}
    signs = {stem(w) for sign in complaint.signs.values() for w in tokens(sign)}
    known = {stem(w) for name in complaint.names.values() for w in tokens(name)} | {stem(w) for w in COMMON}
    if said & (signs - known - STOPWORDS):
        return True
    parts = [p.strip() for p in re.split(r"[,.;،۔।\n]| and | aur ", text.lower()) if p.strip()]
    no = any(normalize(p).startswith(tuple(f"{n} " for n in NO)) or normalize(p) in NO for p in parts) \
        or low.endswith(tuple(f" {n}" for n in NO))
    if no and has_word(text, BUT):
        return True
    return False if no else None


@handler(order=12)
async def interview_answer(turn: Turn):
    complaint = BY_KEY.get(turn.state.get("complaint", ""))
    if not complaint:
        return None
    lang, signs = turn.language, warning_signs(turn.question, complaint)
    if lang == "en" and turn.state.get("lang"):  # "2 din, 5/10" has no language of its own
        lang = turn.language = turn.state["lang"]
    days, strong = duration_days(turn.question), severity(turn.question)
    if signs is None and days is None and strong is None:
        return None  # the user moved on to something else
    days = days if days is not None else turn.state.get("days")
    strong = strong if strong is not None else turn.state.get("severity")
    if signs is None:
        return turn.reply(_text("ask_signs", lang, signs=complaint.signs[lang]), "consultation",
                          state={**turn.state, "days": days, "severity": strong})
    if signs:
        return turn.reply(_text("urgent", lang), "consultation", urgent=True)
    soon = (strong or 0) >= 8 or (days or 0) > complaint.days
    advice = _text("see_soon" if soon else "watch", lang, doctor=complaint.doctor, days=complaint.days)
    query = parse_query(complaint.search)
    passages = order_for_answer([p for p in await turn.in_db(retrieve, query, settings.rag_top_k) if is_strong(p)], query)
    if not passages:
        return turn.reply(f"{_text('calm', lang)} {advice}", "consultation")
    p = passages[0]
    info = f"{say('english_source', lang)} {best_excerpt(p, query, 350)} [1]".strip()
    return turn.reply(f"{_text('calm', lang)} {info} {advice}", "consultation",
                      [citation(1, p["title"], p["source_name"], p["source_url"], p["section"])])


@handler(order=14)
async def friendly_talk(turn: Turn):
    if active_providers():
        return None
    return _scripted(SMALL_TALK, turn)


@handler(order=64)
async def describe_problem(turn: Turn):
    """ "I have a headache", "mujhe bukhar hai"."""
    if not PERSONAL.search(normalize(turn.question)):
        return None
    complaint = next((c for c in COMPLAINTS if has_word(turn.question, c.words)), None)
    if active_providers():
        found = await turn.in_db(retrieve, turn.query, settings.rag_top_k)
        text, provider = await converse(turn.question, turn.language, turn.history,
                                        [p for p in found if is_strong(p)])
        if text:
            return turn.reply(text, provider)
    if not complaint:
        return None
    lang = turn.language
    state = {"complaint": complaint.key, "lang": lang, "days": duration_days(turn.question),
             "severity": severity(turn.question)}
    return turn.reply(_text("ask", lang, name=complaint.names[lang], signs=complaint.signs[lang]),
                      "consultation", state=state)
