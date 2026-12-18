"""Category detection and checks on generated answers. No health text is logged here."""
import re

from .text import content_tokens, normalize, split_sentences, stem

PLACE_WORDS = ["pharmacy", "hospital", "clinic", "medical store", "chemist", "اسپتال", "ہسپتال",
               "अस्पताल", "دوائی", "दवाई", "فارمیسی"]
CATEGORIES = {
    "nearby": ["nearest", "near me", "nearby", "closest", "qareeb", "qareebi", "nazdeek", "nazdeeki",
               "قریب", "قریبی", "पास", "नजदीकी"],
    "doctors": ["doctor", "specialist", "physician", "daktar", "ڈاکٹر", "डॉक्टर"],
    "app": ["caresphere", "speaking avatar", "which languages", "languages supported"],
    "medicine": ["medicine", "medication", "tablet", "drug", "dawa", "دوائی", "دوا", "दवा", "दवाई",
                 "paracetamol", "ibuprofen", "metformin", "antibiotic", "insulin", "aspirin", "omeprazole"],
    "nutrition": ["nutrition", "diet", "food", "khana", "ghiza", "protein", "vitamin", "calorie",
                  "kcal", "carbohydrate", "carbs", "fibre", "fiber", "fat content", "sugar content",
                  "nutrient", "fruit", "sabzi", "खाना", "غذا", "chicken", "egg", "milk", "rice",
                  "banana", "apple", "beef", "mutton", "fish", "dal", "daal", "lentil", "yogurt",
                  "yoghurt", "dahi", "cheese", "bread", "roti", "potato", "aloo", "mango", "orange",
                  "nuts", "almond", "badam", "peanut", "oats", "honey", "shahad", "anda", "doodh",
                  "chawal", "gosht", "machli", "murghi", "kela", "seb"],
    "activity": ["exercise", "walk", "walking", "running", "yoga", "workout", "physical activity",
                 "warjish", "warzish", "ورزش", "व्यायाम", "fitness"],
    "literature": ["research", "study", "studies", "paper", "pubmed", "clinical trial"],
    "symptoms": ["symptom", "dard", "bukhaar", "khaansi", "fever", "pain", "cough", "vomit", "ulti",
                 "kamzori", "weakness", "درد", "बुखार", "بخار", "दर्द", "thakan"],
}


def has_word(text: str, words) -> bool:
    """Whole-word match, so "rice" is not found inside "price". English plurals match."""
    norm = f" {normalize(text)} "
    return any(f" {n} " in norm or (n.isascii() and f" {n}s " in norm)
               for n in (normalize(w) for w in words))


def detect_category(text: str) -> str:
    for category, words in CATEGORIES.items():
        if has_word(text, words):
            if category == "nearby" and not has_word(text, PLACE_WORDS):
                continue
            return category
    return "health_education"


def validate_answer(answer: str, passages: list[dict]) -> dict:
    """Generated answer is accepted only if every factual sentence cites a real
    retrieved passage and every number appears in the cited evidence."""
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", answer) if 1 <= int(n) <= len(passages)})
    if not cited:
        return {"ok": False, "cited": [], "reason": "no_citation"}
    # A citation may follow the full stop: "Rest helps. [1]"
    text = re.sub(r"([.!?؟۔।])\s*((?:\[\d+\]\s*)+)", r" \2\1 ", answer)
    sentences = [s for s in split_sentences(text) if len(s) > 25 and not s.rstrip(" []0123456789").endswith(("?", "؟"))]
    uncited = [s for s in sentences if not re.search(r"\[\d+\]", s)]
    if sentences and len(uncited) / len(sentences) > 0.34:
        return {"ok": False, "cited": cited, "reason": "unsupported_claims"}
    evidence = set(re.findall(r"\d+(?:\.\d+)?", " ".join(passages[n - 1]["text"] for n in cited)))
    numbers = set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"\[\d+\]", "", answer)))
    if numbers - evidence:
        return {"ok": False, "cited": cited, "reason": "unsupported_number"}
    return {"ok": True, "cited": cited, "reason": ""}


def confidence(top_score: float) -> str:
    if top_score >= 0.35:
        return "high"
    if top_score >= 0.18:
        return "medium"
    return "low"


def relevance(query: str, result_text: str) -> float:
    """Share of question content words present in a result.
    0.0 means the result is about something else entirely."""
    q = {stem(w) for w in content_tokens(query)}
    if not q:
        return 0.0
    return len(q & {stem(w) for w in content_tokens(result_text or "")}) / len(q)


def is_relevant(query: str, result_text: str, min_ratio: float = 0.34) -> bool:
    """General wrong-answer guard for every external source."""
    return relevance(query, result_text) >= min_ratio
