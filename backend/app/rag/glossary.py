"""Medical words in Urdu, Hindi and Roman Urdu mapped to the English words used
in the library, so a question in any supported language finds the same books.

To add a word: put it in the list of its English meaning. Nothing else changes."""
from functools import lru_cache

from .text import normalize, stem

TERMS: dict[str, list[str]] = {
    # Conditions
    "diabetes": ["ذیابیطس", "ذیابطیس", "شوگر", "मधुमेह", "डायबिटीज", "शुगर", "ziabetes", "zayabetes", "sugar ki bimari", "sugar ka mareez", "sugar ke mareez", "blood sugar", "شوگر کی بیماری"],
    "hypertension": ["high blood pressure", "blood pressure", "bp", "بلڈ پریشر", "فشار خون", "ब्लड प्रेशर", "रक्तचाप", "उच्च रक्तचाप"],
    "malaria": ["ملیریا", "मलेरिया"],
    "dengue": ["ڈینگی", "डेंगू", "dengi"],
    "tuberculosis": ["tb", "t b", "ٹی بی", "تپ دق", "टीबी", "टी बी", "क्षय रोग", "tap e diq"],
    "asthma inhaler": ["asthma", "inhaler", "inhalers", "puffer", "انہیلر", "इनहेलर", "دمہ", "दमा", "अस्थमा", "dama", "damma"],
    "cancer": ["کینسر", "سرطان", "कैंसर", "sartan", "tumour", "tumor"],
    "depression depressive": ["ڈپریشن", "افسردگی", "अवसाद", "डिप्रेशन", "udasi", "اداسی", "उदासी", "depressed"],
    "diarrhoea diarrhea diarrhoeal": ["diarrhoea", "diarrhea", "diarrhea", "اسہال", "دست", "پیچش", "दस्त", "अतिसार", "dast", "loose motion", "loose motions", "pechish"],
    "anaemia anemia": ["anaemia", "iron poor blood", "anemia", "خون کی کمی", "एनीमिया", "खून की कमी", "khoon ki kami", "iron deficiency", "low iron"],
    "hepatitis": ["ہیپاٹائٹس", "یرقان", "हेपेटाइटिस", "पीलिया", "yarqan", "peelia", "kala yarqan", "jaundice"],
    "cholera": ["ہیضہ", "हैजा", "haiza"],
    "measles": ["خسرہ", "खसरा", "khasra"],
    "influenza flu": ["influenza", "flu", "فلو", "انفلوئنزا", "फ्लू", "इन्फ्लूएंजा", "nazla", "نزلہ", "zukam", "زکام", "जुकाम", "common cold"],
    "pneumonia": ["نمونیا", "निमोनिया", "namonia", "nimonia"],
    "covid": ["covid 19", "corona", "coronavirus", "کورونا", "کووڈ", "कोरोना", "कोविड"],
    "epilepsy": ["مرگی", "मिर्गी", "mirgi", "seizure", "seizures"],
    "dementia": ["alzheimer", "alzheimers", "alzheimer s", "بھولنے کی بیماری", "डिमेंशिया", "bhoolne ki bimari", "memory loss", "forgets", "forgetting", "forgetful"],
    "stroke": ["فالج", "लकवा", "falij", "faalij", "laqwa", "paralysis"],
    "heart": ["دل", "दिल", "हृदय", "dil", "cardiac", "cardiovascular"],
    "obesity overweight": ["موٹاپا", "मोटापा", "motapa"],
    "copd": ["chronic obstructive pulmonary", "emphysema", "chronic bronchitis"],
    "hiv aids": ["ایڈز", "एड्स", "एचआईवी"],
    "burns": ["burnt", "burned", "scald", "جلنا", "جل گیا", "جل جانا", "जलना", "जल गया", "jal gaya", "jal gayi", "jal jaye", "jal jana", "jalna"],
    "falls": ["fall", "گرنا", "गिरना", "girna", "girne", "gir jana", "گرنے", "गिरने"],
    "oral": ["teeth", "tooth", "dental", "gum", "gums", "cavity", "cavities", "دانت", "दांत", "daant", "dant", "مسوڑھے", "मसूड़े", "masoore"],
    "hearing": ["deafness", "ear", "ears", "کان", "سماعت", "कान", "बहरापन", "kaan", "behrapan"],
    "vision eye": ["eyes", "eyesight", "sight", "blindness", "آنکھ", "آنکھیں", "نظر", "आंख", "आंखें", "नजर", "ankh", "aankh", "ankhen", "aankhen", "ankhon", "aankhon", "nazar"],
    "mental": ["ذہنی", "मानसिक", "zehni", "dimaghi", "anxiety", "ghabrahat", "گھبراہٹ", "घबराहट", "stress"],
    "kidney stones": ["kidney stone", "gurde ki pathri", "gurday ki pathri", "pathri", "گردے کی پتھری", "پتھری", "गुर्दे की पथरी", "पथरी"],
    "kidney": ["gurda", "gurde", "gurday", "گردہ", "گردے", "गुर्दा", "गुर्दे", "किडनी"],
    "insomnia": ["sleeplessness", "cant sleep", "can not sleep", "cannot sleep", "neend nahi", "neend na", "نیند نہیں", "नींद नहीं", "be khwabi"],
    "constipation": ["qabz", "kabz", "قبض", "कब्ज"],
    "arthritis": ["joint pain", "jor ka dard", "joron ka dard", "joron mein dard", "jodon ka dard", "گٹھیا", "جوڑوں کا درد", "جوڑوں میں درد", "जोड़ों का दर्द", "जोड़ों में दर्द", "गठिया", "gathiya"],
    "hair loss": ["hair fall", "baal girna", "baal gir", "bal girna", "بال گرنا", "بال گر", "बाल झड़ना", "बाल झड़", "baldness", "ganjapan"],
    "thyroid": ["تھائیرائیڈ", "تھائرائیڈ", "थायराइड", "थायरॉइड"],
    "urinary tract infection": ["urine infection", "uti", "bladder infection", "peshaab mein jalan", "peshaab ka infection", "پیشاب میں جلن", "पेशाब में जलन"],
    "hemorrhoids": ["piles", "bawaseer", "bawasir", "بواسیر", "बवासीर"],
    "cholesterol": ["کولیسٹرول", "कोलेस्ट्रॉल"],
    "acne": ["pimple", "pimples", "muhase", "mohase", "keel muhase", "مہاسے", "मुंहासे"],
    "migraine": ["aadhe sar ka dard", "adhe sar ka dard", "درد شقیقہ", "आधे सिर का दर्द", "माइग्रेन", "مائیگرین"],
    "allergy": ["allergies", "allergic", "الرجی", "एलर्जी"],
    "gerd heartburn": ["acidity", "acid reflux", "seene ki jalan", "tezabiyat", "تیزابیت", "سینے کی جلن", "एसिडिटी", "सीने की जलन"],
    "peptic ulcer": ["stomach ulcer", "maide ka ulcer", "معدے کا السر", "पेट का अल्सर"],
    "chickenpox": ["chicken pox", "laakra kakra", "lakra kakra", "لاکڑا کاکڑا", "चेचक", "छोटी माता"],
    "typhoid": ["ٹائیفائیڈ", "टाइफाइड", "miyadi bukhaar"],
    "foodborne illness": ["food poisoning", "فوڈ پوائزننگ", "फूड पॉइजनिंग"],
    "dizziness": ["dizzy", "vertigo", "chakkar", "چکر", "चक्कर"],
    "sore throat": ["gale mein dard", "gala kharab", "gale ki kharash", "گلے میں درد", "گلا خراب", "गले में दर्द", "गला खराब"],
    "gas": ["pet mein gas", "bloating", "گیس", "गैस", "aphara"],
    "pcos": ["polycystic ovary", "polycystic ovaries"],
    "exercise muscle": ["muscle building", "build muscle", "body building", "bodybuilding"],
    # Symptoms and body
    "fever": ["بخار", "बुखार", "bukhaar"],
    "cough": ["کھانسی", "खांसी", "khaansi"],
    "headache": ["سر درد", "سر میں درد", "सिरदर्द", "सिर दर्द", "सिर में दर्द", "sar dard", "sar mein dard"],
    "back backache": ["low back pain", "lower back pain", "back pain", "backache", "کمر درد", "کمر میں درد", "कमर दर्द", "पीठ दर्द", "कमर में दर्द", "kamar dard", "kamar mein dard", "kamar ka dard"],
    "abdominal stomach": ["پیٹ", "पेट", "pet", "maida", "معدہ"],
    "pain": ["درد", "दर्द", "dard"],
    "vomiting": ["الٹی", "قے", "उल्टी", "ulti", "vomit", "matli", "متلی"],
    "thirst": ["پیاس", "प्यास", "pyaas"],
    "tired tiredness": ["تھکاوٹ", "تھکن", "थकान", "thakan", "fatigue"],
    "weakness": ["کمزوری", "कमजोरी", "kamzori"],
    "breathing breath": ["سانس", "सांस", "saans"],
    "blood": ["خون", "खून", "रक्त", "khoon"],
    "skin": ["جلد", "त्वचा", "jild", "kharish", "خارش", "खुजली", "rash"],
    "bleeding": ["خون بہنا", "खून बहना", "khoon behna"],
    "itching": ["itch", "itchy"],
    # Life stages, living, prevention
    "pregnancy maternal": ["pregnant", "حمل", "حاملہ", "गर्भावस्था", "गर्भवती", "hamal", "hamla", "haamla", "childbirth", "delivery"],
    "tobacco smoking": ["smoke", "cigarette", "cigarettes", "nicotine", "تمباکو", "سگریٹ", "तंबाकू", "सिगरेट", "धूम्रपान", "cigrate", "naswar", "gutka"],
    "physical activity": ["exercise", "exercising", "workout", "walking", "fitness", "ورزش", "व्यायाम", "कसरत", "warzish", "warjish"],
    "diet": ["nutrition", "eating", "غذا", "خوراک", "आहार", "भोजन", "ghiza", "khuraak", "khorak"],
    "food": ["کھائیں", "खाएं", "khayen", "khaye", "کھانا", "खाना", "khana", "khane"],
    "safety safe": ["محفوظ", "सुरक्षित", "mehfooz"],
    "salt sodium": ["نمک", "नमक", "namak"],
    "water": ["پانی", "पानी", "pani"],
    "mosquito": ["مچھر", "मच्छर", "machhar", "machar"],
    "vaccine vaccination": ["immunization", "immunisation", "ویکسین", "ٹیکہ", "टीका", "वैक्सीन", "teeka"],
    "medicines treatment": ["medicines", "medicine", "medication", "دوا", "دوائی", "ادویات", "दवा", "दवाई", "dawa"],
    "road traffic": ["road accident", "car accident", "ٹریفک حادثہ", "सड़क दुर्घटना", "helmet", "seat belt", "seatbelt"],
    "weight": ["وزن", "वजन", "wazan"],
    # Question words that carry some meaning (low weight, see GENERIC)
    "symptoms signs": ["symptom", "sign", "alamat", "alamaat", "nishani", "علامات", "علامت", "نشانیاں", "लक्षण", "संकेत"],
    "treatment": ["ilaaj", "علاج", "इलाज", "उपचार", "treated", "therapy", "cure", "relief", "remedy", "ilaj", "cured", "curable"],
    "prevention": ["prevent", "prevented", "bachao", "bachaao", "بچاؤ", "بچیں", "احتیاط", "بچنا", "बचाव", "रोकथाम", "बचें", "bachen", "ehtiyat", "avoid"],
    "causes": ["cause", "caused", "wajah", "wajuhat", "وجہ", "وجوہات", "कारण", "وجوہ"],
    "spread transmission": ["transmitted", "contagious", "phailta", "پھیلتا", "फैलता", "phailti", "پھیلتی", "फैलती"],
    "children": ["child", "kids", "baby", "bacha", "bachay", "bache", "bachon", "بچہ", "بچے", "بچوں", "बच्चा", "बच्चे", "बच्चों"],
    "patient": ["mareez", "mariz", "مریض", "मरीज"],
    "harmful": ["nuqsan", "nuqsanat", "nuksan", "نقصان", "نقصانات", "नुकसान"],
    "attack": ["dora", "daura", "دورہ", "दौरा"],
    "bite": ["bites", "katna", "katne", "کاٹنے", "काटने"],
    "disease": ["bimari", "بیماری", "مرض", "बीमारी", "रोग", "marz", "illness"],
}

# Words that appear in questions about any topic. They help choose the best
# paragraph but can never, on their own, prove that a book is about the question.
GENERIC = {stem(w) for w in (
    "symptom sign cause treatment treat prevention prevent spread transmission children child disease "
    "condition health healthy medical information common severe risk factor people person adult older old "
    "elderly woman women man men good best bad harmful normal daily body patient doctor take make reduce "
    "lower manage control test need know explain mean meaning work happen effect type long time day home "
    "help helps use used using safe safety important problem issue early high low much often advice tip "
    "recover recovery surgery today serious dangerous different difference main tell question guide way "
    "fast quickly naturally feel feeling give live living lead increase start stop things thing food blood "
    "pain care first aid weak weakness year years attack warning importance see visit hand technique level patients month months week weeks").split()}

_PHRASES: dict[str, tuple[str, ...]] = {}
for _english, _variants in TERMS.items():
    for _v in [*_variants, *([_english] if " " in _english else _english.split())]:
        _key = normalize(_v)
        _PHRASES.setdefault(_key, tuple(_english.split()))
_MAX_WORDS = max(len(p.split()) for p in _PHRASES)


# Long condition names, matched even with a small spelling mistake.
_SPELLING = [w for w in (
    "diabetes hypertension malaria tuberculosis depression diarrhoea anaemia hepatitis cholera influenza "
    "pneumonia epilepsy dementia obesity coronavirus alzheimer pregnancy vaccination").split()]


def _edits(a: str, b: str, limit: int) -> int:
    """Number of letters to change, stopping once it is above the limit."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(previous[j] + 1, row[-1] + 1, previous[j - 1] + (x != y)))
        if min(row) > limit:
            return limit + 1
    return row[-1]


@lru_cache(maxsize=5000)
def _corrected(word: str) -> str | None:
    if len(word) < 7 or not word.isascii() or not word.isalpha():
        return None
    for name in _SPELLING:
        limit = 2 if len(name) >= 9 else 1
        if word[0] == name[0] and abs(len(word) - len(name)) <= limit and _edits(word, name, limit) <= limit:
            return name
    return None


def match_phrases(words: list[str]) -> list[tuple[str, tuple[str, ...]]]:
    """Split words into (original phrase, English equivalents). Longest match
    wins; words without an entry are returned with no equivalents."""
    out, i = [], 0
    while i < len(words):
        for size in range(min(_MAX_WORDS, len(words) - i), 0, -1):
            phrase = " ".join(words[i:i + size])
            if phrase in _PHRASES:
                out.append((phrase, _PHRASES[phrase]))
                i += size
                break
        else:
            fixed = _corrected(words[i])
            out.append((fixed, _PHRASES.get(fixed, (fixed,))) if fixed else (words[i], ()))
            i += 1
    return out
