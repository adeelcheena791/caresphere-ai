"""Deterministic emergency detection. Runs before everything else.

ALWAYS patterns escalate whatever the wording. TOPIC patterns (stroke, seizure,
heart attack...) are also subjects people read about, so a plainly informational
question such as "how can I prevent a stroke" is answered, unless it also says
that something is happening now. When in doubt, the question is escalated."""
import re
import unicodedata

from .text import URDU_MAP, normalize


def _compile(patterns):
    """Give Hindi/Urdu letters the same form that normalize() gives user text."""
    def form(p):
        return (unicodedata.normalize("NFKC", p).translate(URDU_MAP)
                .replace("ँ", "ं").replace("़", ""))
    return [re.compile(form(p)) for p in patterns]


SELF_HARM = _compile([
    r"suicid", r"\bkill(ing)? my ?self\b", r"\b(end|ending|take|taking) my (own )?life\b",
    r"\b(want|wanna|going|wish) to die\b", r"\bwish i (was|were) dead\b", r"\bself harm",
    r"\b(hurt|hurting|harm|harming|cut|cutting) my ?self on purpose\b",
    r"\b(want to|going to|will) (hurt|harm|cut) my ?self\b",
    r"\bno reason to live\b", r"\bdont want to live\b",
    r"khud ?kushi", r"khud ?kashi", r"\bmarna chaht", r"\bmar jana chaht", r"\bjeena nahi chaht",
    r"\bapni jaan le",
    r"خود ?کشی", r"مرنا چاہت", r"مر جانا چاہت", r"جینا نہیں چاہت", r"اپنی جان لے",
    r"आत्महत्या", r"खुदकुशी", r"मरना चाहत", r"मर जाना चाहत", r"जीना नहीं चाहत", r"अपनी जान ले",
])
ALWAYS = _compile([
    r"\bchest (pain|pressure|tightness)\b",
    r"\b(pain|pressure|tightness) in (my |the |his |her )?chest\b",
    r"\bse+ne (mein|me|main|ma) (\w+ ){0,2}dard", r"سینے میں (\S+ ){0,2}درد",
    r"(छाती|सीने) में (\S+ ){0,2}दर्द",
    r"\b(cannot|cant|can not|can t|unable to|not able to|couldnt) (breathe|breath)\b",
    r"\b(not|isnt|stopped|stops) breathing\b", r"\bstruggling to breathe\b", r"\bgasping\b",
    r"\bsaans (nahi|ruk|band)", r"سانس (نہیں|رک|بند)", r"(सांस|सास) (नहीं|रुक|बंद)",
    r"\bunconscious\b", r"\bnot waking up\b", r"\bwont wake up\b", r"\bunresponsive\b",
    r"\bpassed out\b", r"\bbe ?hosh\b", r"بے ?ہوش", r"बेहोश",
    r"\b(heavy|severe|uncontrolled|massive) bleeding\b",
    r"\bbleeding (a lot|heavily|badly|wont stop|is not stopping|not stopping|will not stop)\b",
    r"\b(vomit|vomiting|cough|coughing|throwing) (up )?blood\b",
    r"\b(bahut|bohat|bahot) khoon\b", r"\bkhoon (nahi ruk|band nahi)", r"\bkhoon ki ulti",
    r"بہت خون", r"خون (نہیں رک|بند نہیں|کی الٹی)", r"बहुत खून", r"खून (नहीं रुक|बंद नहीं|की उल्टी)",
    r"\bface (is )?droop", r"\bmunh tedha", r"منہ ٹیڑھا", r"मुंह टेढ़ा",
    r"\b(took|taken|swallowed|drank|ate|eaten) (an? |some |the |too many |too much |all |my |his |her )*"
    r"(overdose|poison|bleach|acid|pesticide|pills|tablets|kerosene)\b",
    r"\bzehe?r (kha|pee|pi)", r"زہر (کھا|پی)", r"ज़हर (खा|पी)",
    r"\bsnake ?bite", r"\bbitten by a snake\b", r"\bsaa?np ne (kaat|kat)", r"سانپ نے کاٹ",
    r"(सांप|साप) ने काट",
    r"\b(is|am|are|hes|shes|child|baby) choking\b", r"\bchoking on\b",
    r"\bthroat (is )?(closing|swelling)\b",
    r"\belectric shock\b", r"\bdrown(ed|ing)\b",
    r"\b(turn(s|ed|ing)?|going|gone|went) blue\b", r"\bblue lips\b", r"\blips (are |is )?blue\b",
    r"\bneel[aie] (pad|par|ho)", r"نیل[اےی] (پڑ|ہو)", r"नील[ाेी] (पड|हो)",
    # Ten or more tablets at once
    r"\b(took|taken|swallowed|ate|eaten) (\w+ ){0,2}[1-9]\d+ (?!mg|ml|mcg|g\b)(\w+ ){0,3}(tablets?|pills?|capsules?)\b",
    r"\b[1-9]\d+ (\w+ ){0,2}go+li\w* (kha|nigal)", r"[1-9]\d+ (\S+ ){0,2}گولیاں (کھا|نگل)",
    r"[1-9]\d+ (\S+ ){0,2}गोलियां (खा|निगल)",
])
TOPIC = _compile([
    r"\bheart attack\b", r"\bcardiac arrest\b", r"\bdil ka (daura|dora|daora)\b",
    r"دل کا دورہ", r"दिल का दौरा", r"हार्ट अटैक", r"ہارٹ اٹیک",
    r"\bstrokes?\b", r"\bfaa?lij\b", r"فالج", r"लकवा",
    r"\bseizures?\b", r"\bconvulsions?\b", r"\bmirgi ka (daura|dora)\b", r"مرگی کا دورہ",
    r"دورہ (پڑ|پڑا)", r"मिर्गी का दौरा", r"दौरा पड़",
    r"\boverdos", r"\bpoisoning\b", r"\banaphyla", r"\bsevere allergic reaction\b",
    r"\b(trouble|difficulty|difficult|problem|problems|hard) (in |with |to )?breath",
    r"\bshort(ness)? of breath\b",
    r"\bsaans lene (mein|me|main) ", r"سانس لینے میں", r"(सांस|सास) लेने में",
    r"\bsudden(ly)? (numb|weak|paraly|vision loss|confus)",
])
_INFORMATION = _compile([
    r"\b(prevent|avoid|risk factors?|causes?|what (is|are|does)|meaning|means|defin\w*|differen\w*|"
    r"(signs?|symptoms?|treatment|types?|stages?) of|tell me about|information|learn about|"
    r"recover\w* (from|after)|kya (hai|hota|hoti)|kise kehte|kyun hota|alamat|bachao|bachen|"
    r"ke baa?re|wajah|wajuhat)\b",
    r"کیا (ہے|ہوتا|ہوتی)|علامات|بچاؤ|بچنے|وجوہات|کے بارے",
    r"क्या (है|होता|होती)|लक्षण|बचाव|कारण|के बारे"])
_HAPPENING = _compile([
    r"\b(having|i have|i am|im|i think|i feel|right now|now|just|has|had|took|feeling|suddenly|help me|"
    r"my (father|mother|dad|mom|mum|wife|husband|son|daughter|child|baby|brother|sister|friend|chest|arm|face)|"
    r"mujhe|mujhko|abhi|achanak|ho raha|ho rahi|aa raha|aa rahi|par raha|pad raha|"
    r"mer[aei] (walid|walida|abbu|ammi|baap|maa|bhai|behan|beta|beti|bacha|shohar|biwi))\b",
    r"مجھے|ابھی|اچانک|(ہو|آ|پڑ) (رہا|رہی)|(میرے|میری) (والد|والدہ|ابو|امی|بھائی|بہن|بیٹ|بچ|شوہر|بیوی)",
    r"मुझे|अभी|अचानक|(हो|आ|पड़) (रहा|रही)|(मेरे|मेरी) (पिता|माता|मां|भाई|बहन|बेट|बच्च|पति|पत्नी)"])

# English text for older callers; localised text lives in assistant/messages.py
EMERGENCY_MESSAGE = (
    "This may be an emergency. Please contact your local emergency service or go to the "
    "nearest emergency department now. Do not wait for an AI answer. "
    "CareSphere is a research prototype and cannot help in an emergency."
)


def _any(patterns, text: str) -> bool:
    return any(p.search(text) for p in patterns)


def emergency_kind(text: str) -> str | None:
    """'self_harm', 'urgent' or None."""
    norm = normalize(text)
    if _any(SELF_HARM, norm):
        return "self_harm"
    if _any(ALWAYS, norm):
        return "urgent"
    if _any(TOPIC, norm) and not (_any(_INFORMATION, norm) and not _any(_HAPPENING, norm)):
        return "urgent"
    return None


def is_emergency(text: str) -> bool:
    return emergency_kind(text) is not None


def mentions_emergency_topic(text: str) -> bool:
    """An informational question about a condition that can become an emergency."""
    return _any(TOPIC, normalize(text))
