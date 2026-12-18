"""Verified doctors, and which kind of doctor treats a problem."""
import re
from typing import NamedTuple

from ...directory import verified_doctors
from ...rag.evidence import CATEGORIES, has_word
from ...rag.text import normalize
from ..core import Turn, handler
from ..messages import say

ASK = ["available", "contact", "which", "what kind", "what type", "show", "find", "list", "specialist",
       "whatsapp", "call", "number", "qualification", "qualified", "need a", "i see", "in", "kon", "kaun",
       "konsa", "kaunsa", "dikhao", "batao", "chahiye", "کون", "کونسا", "دکھاؤ", "بتائیں", "چاہیے",
       "कौन", "कौनसा", "दिखाओ", "बताएं", "चाहिए"]


class Specialty(NamedTuple):
    name: str
    asked: list      # words that ask for this kind of doctor
    matches: list    # parts of a listed doctor's specialty that satisfy it
    problems: list   # problems people take to this kind of doctor


SPECIALTIES = [Specialty(*s) for s in (
    ("cardiologist", ["cardiologist", "heart doctor", "heart specialist", "dil ka doctor"], ["cardio", "heart"],
     ["heart", "palpitation", "dil", "دل", "दिल"]),
    ("dermatologist", ["dermatologist", "skin doctor", "skin specialist"], ["dermat", "skin"],
     ["skin", "rash", "acne", "eczema", "itching", "jild", "kharish", "جلد", "خارش", "त्वचा", "खुजली"]),
    ("dentist", ["dentist", "dental", "teeth doctor"], ["dent"],
     ["tooth", "teeth", "toothache", "gum", "daant", "دانت", "दांत"]),
    ("eye doctor", ["eye doctor", "eye specialist", "ophthalmologist"], ["eye", "ophthal"],
     ["eye", "vision", "aankh", "ankh", "آنکھ", "आंख"]),
    ("ear, nose and throat (ENT) specialist", ["ent specialist", "ent doctor"], ["ent ", "ear", "otolaryng"],
     ["ear", "nose", "throat", "sinus", "kaan", "کان", "कान"]),
    ("neurologist", ["neurologist"], ["neuro"], ["migraine", "epilepsy", "numbness", "nerve", "mirgi", "مرگی", "मिर्गी"]),
    ("orthopaedic doctor", ["orthopedic", "orthopaedic", "bone doctor", "bone specialist"], ["orthop", "bone"],
     ["bone", "joint", "fracture", "knee", "shoulder", "haddi", "ghutna", "ہڈی", "گھٹنا", "हड्डी", "घुटना"]),
    ("gynaecologist", ["gynaecologist", "gynecologist", "lady doctor"], ["gyn", "obstet"],
     ["pregnancy", "pregnant", "period", "menstrual", "hamal", "حمل", "गर्भावस्था"]),
    ("psychiatrist", ["psychiatrist", "psychologist"], ["psych"],
     ["depression", "anxiety", "mental", "ڈپریشن", "अवसाद"]),
    ("urologist", ["urologist"], ["urolog"], ["urine", "kidney stone", "prostate", "peshab", "peshaab", "پیشاب", "पेशाब"]),
    ("kidney specialist", ["nephrologist", "kidney doctor", "kidney specialist"], ["nephro", "kidney"],
     ["kidney", "gurda", "gurde", "گردے", "गुर्दे"]),
    ("stomach and liver specialist", ["gastroenterologist", "stomach doctor", "stomach specialist"], ["gastro"],
     ["stomach", "liver", "acidity", "ulcer", "maida", "jigar", "معدہ", "جگر", "पेट", "जिगर"]),
    ("chest specialist", ["pulmonologist", "chest specialist"], ["pulmo", "chest"],
     ["asthma", "lung", "copd", "dama", "دمہ", "दमा"]),
    ("diabetes and hormone specialist", ["endocrinologist", "diabetologist"], ["endocrin", "diabet"],
     ["diabetes", "thyroid", "sugar", "ذیابیطس", "شوگر", "मधुमेह", "शुगर"]),
    ("child doctor", ["paediatrician", "pediatrician", "child doctor", "child specialist", "children doctor",
                      "bachon ka doctor", "بچوں کا ڈاکٹر", "बच्चों का डॉक्टर"], ["child", "paed", "pediat"], []),
    ("surgeon", ["surgeon"], ["surg"], ["hernia", "appendix", "gallstone"]),
)]
CITIES = [c.replace("-", " ").title() for c in (
    "karachi lahore islamabad rawalpindi faisalabad multan peshawar quetta hyderabad sialkot gujranwala "
    "bahawalpur sargodha sukkur larkana mardan abbottabad gujrat jhang okara sahiwal rahim-yar-khan "
    "dera-ghazi-khan delhi mumbai kolkata chennai bangalore pune jaipur lucknow ahmedabad kanpur patna "
    "bhopal dubai london").split()]


def _city(question: str, doctors: list[dict]) -> str:
    known = [*(d["city"] for d in doctors if d["city"]), *CITIES]
    hit = next((c for c in known if has_word(question, [c])), "")
    if hit:
        return hit
    # "... doctor in Sometown": only a capitalised name that ends the question
    m = re.search(r"\bin ([A-Z][a-z]+(?: [A-Z][a-z]+)?)\s*[?.!]*$", question.strip())
    return m[1] if m else ""


def _summary(d: dict) -> str:
    years = f"{d['experience_years']} years experience" if d["experience_years"] else ""
    return ", ".join(x for x in (d["full_name"], d["specialty"], d["qualifications"], years, d["city"]) if x) + "."


@handler(order=40)
async def find_doctor(turn: Turn):
    question = turn.question
    named = next((s for s in SPECIALTIES if has_word(question, s.asked)), None)
    if not named and not (has_word(question, CATEGORIES["doctors"]) and has_word(question, ASK)):
        return None
    if has_word(question, ["when", "kab", "کب", "कब"]):
        return None  # "when should I see a doctor for fever" is a health question
    lang, doctors = turn.language, await turn.in_db(verified_doctors)
    problem = None if named else next((s for s in SPECIALTIES if has_word(question, s.problems)), None)
    wanted, shown = named or problem, doctors
    if wanted:
        shown = [d for d in doctors if any(w in f"{d['specialty'].lower()} " for w in wanted.matches)]
        if not shown and problem:
            return turn.reply(say("which_specialist", lang, wanted=wanted.name), "doctors", doctors=[])
        if not shown:  # honest: never present another doctor as a match
            available = ", ".join(sorted({d["specialty"] for d in doctors if d["specialty"]}))
            return turn.reply(say("doctors_no_specialty", lang, wanted=wanted.name, available=available),
                              "doctors", doctors=[])
    city = _city(question, doctors)
    if city:
        shown = [d for d in shown if d["city"].lower() == city.lower()]
        if not shown:
            return turn.reply(say("doctors_no_city", lang, city=city), "doctors", doctors=[])
    shown = shown[:8]
    items = " ".join(_summary(d) for d in shown)
    return turn.reply(say("doctors_found", lang, items=items), "doctors", doctors=shown)
