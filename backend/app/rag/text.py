"""Language detection, spelling normalisation, stemming and text splitting."""
import re
import unicodedata
from functools import lru_cache

# Attested Roman Urdu spelling variants -> canonical form
ROMAN_VARIANTS = {
    "bukhar": "bukhaar", "bukhaar": "bukhaar", "bukaar": "bukhaar",
    "dard": "dard", "dardh": "dard",
    "sir": "sar", "sar": "sar",
    "pait": "pet", "pet": "pet", "peit": "pet",
    "khansi": "khaansi", "khaansi": "khaansi", "khasi": "khaansi",
    "saans": "saans", "sans": "saans",
    "shugar": "sugar", "shuger": "sugar",
    "bp": "blood pressure",
    "dawai": "dawa", "dawaai": "dawa",
    "ilaj": "ilaaj", "ilaaj": "ilaaj",
    "bemari": "bimari", "bimari": "bimari", "beemari": "bimari",
    "kamzori": "kamzori", "kamzoori": "kamzori",
    "thakan": "thakan", "thakawat": "thakan", "ulti": "ulti", "qay": "ulti",
    "dast": "dast", "paitdard": "pet dard", "sardard": "sar dard",
    "ghabrahat": "ghabrahat", "neend": "neend", "bhook": "bhook", "bhuk": "bhook",
    "pyaas": "pyaas", "pyas": "pyaas", "wazan": "wazan", "motapa": "motapa",
    "shakkar": "sugar", "kharish": "kharish", "sujan": "sujan", "soojan": "sujan",
    "chakkar": "chakkar", "dawaiyan": "dawa", "goli": "goli", "goliyan": "goli",
    "test": "test", "report": "report", "khoon": "khoon", "peshaab": "peshaab",
}
URDU_MAP = str.maketrans({"ي": "ی", "ك": "ک", "ة": "ہ", "ؤ": "و"})
ROMAN_HINTS = {"hai", "hain", "mujhe", "mera", "meri", "mere", "kya", "kyun", "kaise", "nahi", "aur",
               "mein", "se", "ko", "ka", "ki", "ke", "ho", "raha", "rahi", "bahut", "bohat", "zyada",
               "kam", "dard", "bukhaar", "bukhar", "karna", "karein", "karen", "chahiye", "batao",
               "kahan", "kaun", "kon", "qareeb", "ilaaj", "ilaj", "alamat", "dikhao", "dekhao",
               "karo", "tha", "thi", "wali", "wala", "jaye", "liye"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(URDU_MAP).lower()
    text = text.replace("ँ", "ं").replace("़", "")  # Hindi spelling variants
    text = re.sub(r"[؀-؟٪-٭۔।॥]", " ", text)  # Urdu/Hindi punctuation
    text = re.sub(r"[ً-ٰٟ]", "", text)  # optional Urdu vowel marks
    text = re.sub(r"(?<=[a-z])['‘’`](?=[a-z])", "", text)  # can't -> cant
    text = re.sub(r"[^\w\s؀-ۿऀ-ॿ]", " ", text)
    return " ".join(ROMAN_VARIANTS.get(t, t) for t in text.split())

def tokens(text: str) -> list[str]:
    return normalize(text).split()


def detect_language(text: str) -> str:
    if re.search(r"[؀-ۿ]", text):
        return "ur"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    words = set(re.findall(r"[a-z]+", text.lower()))
    if len(words & ROMAN_HINTS) >= 2:
        return "roman_ur"
    return "en"

def split_sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?؟۔।])\s+", text.strip()) if s]

def chunk_text(text: str, max_chars: int = 700) -> list[str]:
    chunks, current = [], ""
    for para in (p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()):
        for sent in split_sentences(para):
            if len(current) + len(sent) + 1 > max_chars and current:
                chunks.append(current.strip())
                current = sent
            else:
                current = f"{current} {sent}".strip()
    if current:
        chunks.append(current.strip())
    return chunks or [text.strip()]

def shorten(text: str, limit: int) -> str:
    """Cut at the end of a sentence where possible, never inside a word."""
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    out = ""
    for sentence in split_sentences(text):
        if len(out) + len(sentence) + 1 > limit:
            break
        out = f"{out} {sentence}".strip()
    return out or text[:limit].rsplit(" ", 1)[0] + "…"


STOPWORDS = set("""
kab dena deni kam karne ke liye karna karen lena leni kitna kitni nahi bohat bahut zyada raha rahi
the a an is are was were be been in on of to for and or with without how what why when where which who
much many can could should would do does did i me my you your it its this that there here about tell please
he she his her they them their we our us am im has have had having if but not no so as at by from than then
will may might any some get got give someone also just very want like dont cant vs dear sir
hai hain kya kyun kaise mein se ko ka ki ke aur mujhe mera meri mere nahi ho raha rahi bhi par wala wali
kis kisi karen karein karna karo kare chahiye hota hoti hote sakta sakti batao bataye batayen bataen baare
bare tez bohat bahut bahot agar jab tak kab kon kaun konsa kaunsa un iska iski uska uski unka liye wo woh ye yeh kaunsi konsi zyada ziada gaya gayi gaye karta karti karte karne karna rakhna rakhne tareeqa tareeka tariqa tarika
کی کیا ہیں ہے میں کے کا اور سے کو پر یہ وہ مجھے میرا میری میرے نہیں ہو رہا رہی ہوتا ہوتی ہوتے کیسے کیوں کب کون
کریں کرنا کرنے چاہیے بتائیں بارے لیے لئے طریقہ سکتا سکتی ہوں گیا گئی تو بھی جائے کرے کم
के की का को से में और क्या है हैं पर यह वह मुझे मेरा मेरी मेरे नहीं हो रहा रही होता होती होते कैसे क्यों कब कौन
करें करना चाहिए बताएं बारे लिए सकता सकती हूं तो भी करे जाए
""".split())

def content_tokens(text: str) -> list[str]:
    """Tokens with stopwords removed, for relevance matching only."""
    return [t for t in tokens(text) if t not in STOPWORDS and len(t) > 1]

_SUFFIXES = ("ational", "ations", "ation", "ments", "ment", "ities", "ity", "ings", "ing", "ness",
             "ical", "ions", "ion", "ated", "ates", "ate", "ies", "ied", "ers", "er", "ed", "es",
             "ic", "al", "ly", "e", "s", "y")

@lru_cache(maxsize=20000)
def stem(word: str) -> str:
    """Light English stemmer: prevent/prevention/preventing share one form, and
    British and American spellings match. Other scripts are left unchanged."""
    if not word.isascii() or not word.isalpha():
        return word
    word = word.replace("ae", "e").replace("oe", "e")
    if len(word) > 5:
        word = word.replace("our", "or")
    if word.endswith("ss"):
        return word
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= (3 if suffix == "s" else 4):
            return word[:-len(suffix)]
    return word

_HEADER_PATTERNS = [re.compile(p) for p in (
    r"^adaptation of an original work.*$", r"^source:\s*https?://\S+.*$", r"^licen[cs]e:.*$",
    r"^this adaptation is not endorsed.*$", r"^.*not medical advice; consult.*$",
    r"^.*non-commercial research prototype use.*$", r"^.*\(adapted\)\s*$")]

def strip_source_header(text: str) -> str:
    """Remove licence/attribution header lines from a book excerpt.
    The citation line already shows the source to the user."""
    flat = " ".join((text or "").split())
    # Headers merged into one chunk: cut everything up to the end of the
    # last header sentence when header markers are present near the start.
    head = flat[:600].lower()
    if "licence:" in head or "license:" in head or "adaptation of an original work" in head:
        for marker in ("healthcare professional.", "not endorsed by who.", "research prototype use."):
            idx = flat.lower().find(marker)
            if idx != -1:
                flat = flat[idx + len(marker):].strip()
                break
    return ". ".join(ln for ln in flat.split(". ")
                     if not any(p.match(ln.strip().lower()) for p in _HEADER_PATTERNS)).strip()
