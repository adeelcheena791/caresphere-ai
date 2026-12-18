"""Saved readings, BMI and laboratory values, all inside the normal chat."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...models import HealthReading
from ...rag.evidence import has_word
from ...rag.text import normalize
from ...wellbeing import labs, readings
from ...wellbeing.advice import next_steps
from ..core import Turn, handler
from ..messages import say, word

SAVE = ["save", "log", "record", "store", "add my", "track my", "note my", "mehfooz", "likh lo",
        "محفوظ", "سیو", "सेव", "सहेज"]
HISTORY = ["history", "readings", "record", "records", "trend", "trends", "previous", "saved",
           "ہسٹری", "ریکارڈ", "हिस्ट्री", "रिकॉर्ड"]
MINE = ["my", "show", "meri", "mera", "mere", "dikhao", "dekhao", "میری", "میرا", "دکھاؤ",
        "मेरी", "मेरा", "दिखाओ"]
ADVICE = re.compile(r"\b(how|what (should|can|to)|reduce|lower|control|treat\w*|manage|causes?|why|"
                    r"kaise|kya kar\w*|ilaaj)\b|کیسے|کیا کر|علاج|कैसे|क्या कर|इलाज")
WHAT_NOW = re.compile(r"\b(what (should|can|do|to)\b|kya kar\w*)|کیا کر|क्या कर")
CONCERN = ("urgent_low", "urgent_high")


def _name(kind: str, lang: str) -> str:
    names = readings.KINDS[kind].names
    return names.get(lang, names["en"])


def _describe(reading: dict, lang: str) -> str:
    name, status = _name(reading["kind"], lang), word(readings.level(reading), lang)
    text = f"{name[:1].upper()}{name[1:]} {readings.show(reading)}"
    return f"{text} ({status})" if status else text


def _urgent(found: list[dict], lang: str) -> str:
    names = [_name(r["kind"], lang) for r in found if readings.level(r) in CONCERN]
    return say("urgent_value", lang, name=", ".join(names)) if names else ""


def _save(db: Session, user_id: str, found: list[dict]) -> None:
    db.add_all(HealthReading(user_id=user_id, **r) for r in found)
    db.commit()


def recent_readings(db: Session, user_id: str, kind: str, limit: int = 30) -> list[HealthReading]:
    """Oldest first, so it can be drawn or summarised directly."""
    rows = db.scalars(select(HealthReading)
                      .where(HealthReading.user_id == user_id, HealthReading.kind == kind)
                      .order_by(HealthReading.measured_at.desc()).limit(limit)).all()
    return list(reversed(rows))


@handler(order=20)
async def saved_readings(turn: Turn):
    lang, found = turn.language, readings.find_readings(turn.question)
    if found and has_word(turn.question, SAVE):
        await turn.in_db(_save, turn.user_id, found)
        parts = [_urgent(found, lang),
                 say("saved", lang, items=", ".join(_describe(r, lang) for r in found)),
                 say("saved_how", lang, name=_name(found[0]["kind"], lang)), say("reading_note", lang)]
        return turn.reply(" ".join(p for p in parts if p), "reading_saved", readings=found)
    kind = readings.mentioned_kind(turn.question)
    if not kind or found or not has_word(turn.question, HISTORY) or not has_word(turn.question, MINE):
        return None
    rows, name = await turn.in_db(recent_readings, turn.user_id, kind), _name(kind, lang)
    if not rows:
        return turn.reply(say("history_empty", lang, name=name), "reading_history", readings=[])
    unit, stats = rows[-1].unit, [readings.trend([r.value for r in rows])]
    if kind == "blood_pressure":
        stats.append(readings.trend([r.value2 for r in rows]))
    values = {k: "/".join(f"{s[k]:g}" for s in stats) + f" {unit}" for k in ("average", "lowest", "highest")}
    latest = readings.show({"value": rows[-1].value, "value2": rows[-1].value2, "unit": unit})
    parts = [say("history", lang, name=name, count=len(rows), latest=latest, **values)]
    if stats[0]["direction"] != "not_enough_readings":
        parts.append(say(f"trend_{stats[0]['direction']}", lang))
    return turn.reply(" ".join(parts), "reading_history", readings=[
        {"kind": kind, "value": r.value, "value2": r.value2, "unit": r.unit,
         "measured_at": r.measured_at.isoformat()} for r in rows])


@handler(order=22)
async def body_mass_index(turn: Turn):
    weight, height = readings.find_weight_kg(turn.question), readings.find_height_cm(turn.question)
    asked = has_word(turn.question, ["bmi", "body mass index", "بی ایم آئی", "बीएमआई"])
    about_weight = asked or has_word(turn.question, ["weight", "weigh", "overweight", "wazan", "وزن", "वजन"])
    if weight and height and about_weight and 10 <= weight <= 400 and 80 <= height <= 250:
        r = readings.bmi(weight, height)
        low, high = r["healthy_weight_kg"]
        return turn.reply(say("bmi", turn.language, bmi=r["bmi"], low=low, high=high,
                              category=word(r["category"], turn.language)), "calculator", result=r)
    if asked and re.search(r"\b(my|calculate|check|mera|meri|nikal\w*)\b|میرا|मेरा", normalize(turn.question)):
        return turn.reply(say("bmi_need", turn.language), "calculator")
    return None


@handler(order=24)
async def explain_values(turn: Turn):
    """Laboratory values and home readings written in the question."""
    lang, items = turn.language, labs.read_report(turn.question)
    home = [r for r in readings.find_readings(turn.question) if readings.level(r) != "recorded"]
    if any(i["test"] in ("Glucose", "Fasting glucose") for i in items):
        home = [r for r in home if r["kind"] != "blood_sugar"]
    if not items and not home:
        return None
    lines = [f"{i['test']} {i['value']:g} {i['unit']}: {word(i['status'], lang)} ({labs.range_text(i)})."
             for i in items] + [f"{_describe(r, lang)}." for r in home]
    urgent = [i["test"] for i in items if i["status"] in CONCERN]
    warning = say("urgent_value", lang, name=", ".join(urgent)) if urgent else _urgent(home, lang)
    if len(lines) == 1:
        text = normalize(turn.question)
        if items and items[0]["test"] in ("Glucose", "Fasting glucose"):
            sugar = items[0]["value"] * (18 if items[0]["unit"].lower() == "mmol/l" else 1)
            kind, level = "blood_sugar", readings.level({"kind": "blood_sugar", "value": sugar})
        else:
            kind, level = (home[0]["kind"], readings.level(home[0])) if home else ("", "")
        steps = next_steps(kind, level, lang)
        # "What should I do?" or only the number: what to do now. "How do I lower it?": the books.
        if steps and (warning or WHAT_NOW.search(text) or not ADVICE.search(text)):
            return turn.reply("\n\n".join(p for p in (warning, lines[0], steps) if p), "report_values",
                              values=items, readings=home, urgent=bool(warning))
    if not warning and len(lines) == 1 and ADVICE.search(normalize(turn.question)):
        turn.prefix = lines[0]  # "my BP is 150/95, how do I lower it": the value, then the books
        return None
    parts = [warning, say("report_intro", lang), *lines, say("report_note" if items else "reading_note", lang)]
    return turn.reply(" ".join(p for p in parts if p), "report_values",
                      values=items, readings=home, urgent=bool(warning))
