"""Home readings (blood pressure, sugar, weight...) found in free text or sent
by the API. Compares with general adult ranges; it never diagnoses."""
import re
from dataclasses import dataclass

from ..rag.text import normalize


@dataclass(frozen=True)
class Kind:
    name: str
    unit: str
    low: float
    high: float
    names: dict  # language -> display name


KINDS = {k.name: k for k in (
    Kind("blood_pressure", "mmHg", 50, 300, {"en": "blood pressure", "ur": "بلڈ پریشر", "hi": "ब्लड प्रेशर", "roman_ur": "blood pressure"}),
    Kind("blood_sugar", "mg/dL", 10, 1000, {"en": "blood sugar", "ur": "بلڈ شوگر", "hi": "ब्लड शुगर", "roman_ur": "blood sugar"}),
    Kind("weight", "kg", 1, 400, {"en": "weight", "ur": "وزن", "hi": "वजन", "roman_ur": "wazan"}),
    Kind("heart_rate", "bpm", 20, 250, {"en": "heart rate", "ur": "دل کی دھڑکن", "hi": "दिल की धड़कन", "roman_ur": "dil ki dharkan"}),
    Kind("temperature", "°C", 30, 45, {"en": "temperature", "ur": "درجہ حرارت", "hi": "तापमान", "roman_ur": "temperature"}),
    Kind("oxygen", "%", 50, 100, {"en": "oxygen level", "ur": "آکسیجن", "hi": "ऑक्सीजन", "roman_ur": "oxygen"}),
)}

_WORDS = {
    "blood_pressure": r"blood pressure|بلڈ پریشر|ब्लड प्रेशर",
    "blood_sugar": r"(?:blood |fasting |random )*(?:sugar|glucose)|شوگر|शुगर",
    "weight": r"weight|weigh|wazan|وزن|वजन",
    "heart_rate": r"heart ?rate|pulse(?: rate)?|dharkan|دھڑکن|धडकन",
    "temperature": r"temperature|temp|fever|bukhaar|بخار|बुखार",
    "oxygen": r"oxygen(?: level)?|spo2|o2 sat\w*|آکسیجن|ऑक्सीजन",
}


def word_pattern(kind: str) -> str:
    return _WORDS[kind]


def mentioned_kind(text: str) -> str | None:
    norm = normalize(text)
    return next((k for k, w in _WORDS.items() if re.search(rf"(?<!\w)(?:{w})(?!\w)", norm)), None)


def find_readings(text: str) -> list[dict]:
    """Readings written in a sentence, for example "my BP is 150/95"."""
    low = re.sub(r"\bbp\b", "blood pressure", text.lower())
    low = low.replace("ड़", "ड").replace("ड़", "ड")
    out = []
    m = re.search(r"(?<![\d/])(\d{2,3})\s*(?:/|over|by)\s*(\d{2,3})(?![\d/])", low)
    if m and (re.search(_WORDS["blood_pressure"], low) or "mmhg" in low.replace(" ", "")):
        out.append(make_reading("blood_pressure", float(m[1]), float(m[2])))
    for kind in ("blood_sugar", "weight", "heart_rate", "temperature", "oxygen"):
        m = re.search(rf"(?<!\w)(?:{_WORDS[kind]})(?!\w)[^\d.;\n]{{0,25}}?(\d{{1,4}}(?:\.\d+)?)\s*"
                      r"(mg/dl|mmol/l|mmol|kgs?|kilos?|lbs?|pounds?|°?\s?[cf]\b|%|bpm)?([^\s,.;]*)", low)
        if not m or re.match(r"[/:-]?\d|[-/]", m[3]):
            continue
        value, unit = float(m[1]), (m[2] or "").replace("°", "").strip()
        following = low[m.end():].strip().split(" ")[0]
        if not unit and following in {"days", "day", "weeks", "week", "months", "month", "years", "hours", "minutes", "times", "din", "دن", "दिन"}:
            continue  # "fever for 3 days" is a duration, not a temperature
        if kind == "blood_sugar" and (unit.startswith("mmol") or (not unit and value < 25)):
            value = round(value * 18.016, 0)
        elif kind == "weight" and unit.startswith(("lb", "pound")):
            value = round(value * 0.4536, 1)
        elif kind == "temperature" and (unit == "f" or (not unit and value > 45)):
            value = round((value - 32) * 5 / 9, 1)
        try:
            out.append(make_reading(kind, value))
        except ValueError:
            continue
    return out


def make_reading(kind: str, value: float, value2: float | None = None) -> dict:
    """Checked reading in the standard unit. Raises ValueError when impossible."""
    spec = KINDS.get(kind)
    if not spec:
        raise ValueError("Unknown reading type")
    if not spec.low <= value <= spec.high:
        raise ValueError(f"{spec.names['en'].capitalize()} must be between {spec.low:g} and {spec.high:g} {spec.unit}")
    if kind == "blood_pressure":
        if value2 is None or not 20 <= value2 < value:
            raise ValueError("Blood pressure needs two numbers, for example 120/80")
    else:
        value2 = None
    return {"kind": kind, "value": value, "value2": value2, "unit": spec.unit}


def level(reading: dict) -> str:
    """'urgent_low', 'low', 'typical', 'raised', 'high', 'urgent_high' or 'recorded'."""
    v, d = reading["value"], reading.get("value2") or 0
    match reading["kind"]:
        case "blood_pressure":
            if v >= 180 or d >= 120: return "urgent_high"
            if v >= 140 or d >= 90: return "high"
            if v < 90 or d < 60: return "low"
            return "raised" if v >= 120 or d >= 80 else "typical"
        case "blood_sugar":
            if v < 54: return "urgent_low"
            if v < 70: return "low"
            if v >= 300: return "urgent_high"
            return "high" if v >= 200 else "raised" if v > 140 else "typical"
        case "heart_rate":
            if v < 40: return "urgent_low"
            if v > 150: return "urgent_high"
            return "low" if v < 60 else "high" if v > 100 else "typical"
        case "temperature":
            if v < 35: return "urgent_low"
            if v >= 40: return "urgent_high"
            return "high" if v >= 38 else "raised" if v > 37.5 else "typical"
        case "oxygen":
            return "urgent_low" if v < 90 else "low" if v < 95 else "typical"
    return "recorded"


def show(reading: dict) -> str:
    value = f"{reading['value']:g}"
    if reading.get("value2") is not None:
        value += f"/{reading['value2']:g}"
    return f"{value}{'' if reading['unit'] == '%' else ' '}{reading['unit']}"


def trend(values: list[float]) -> dict | None:
    """Simple summary, oldest first. Direction compares the two halves."""
    if not values:
        return None
    half = len(values) // 2
    direction = "not_enough_readings"
    if len(values) >= 4:
        before, after = sum(values[:half]) / half, sum(values[-half:]) / half
        change = (after - before) / before if before else 0
        direction = "rising" if change > 0.03 else "falling" if change < -0.03 else "steady"
    return {"count": len(values), "latest": values[-1], "average": round(sum(values) / len(values), 1),
            "lowest": min(values), "highest": max(values), "direction": direction}


def bmi(weight_kg: float, height_cm: float) -> dict:
    value = round(weight_kg / (height_cm / 100) ** 2, 1)
    category = ("underweight" if value < 18.5 else "healthy" if value < 25
                else "overweight" if value < 30 else "obesity")
    low, high = (round(n * (height_cm / 100) ** 2, 1) for n in (18.5, 24.9))
    return {"bmi": value, "category": category, "healthy_weight_kg": [low, high]}


def find_height_cm(text: str) -> float | None:
    low = text.lower()
    m = re.search(r"\b(\d)\s*(?:'|’|feet|foot|ft)\s*(\d{1,2})?", low)
    if m:
        return round(int(m[1]) * 30.48 + int(m[2] or 0) * 2.54, 1)
    m = re.search(r"\b(\d{2,3}(?:\.\d+)?)\s*(?:cm|centimet)", low)
    if m:
        return float(m[1])
    m = re.search(r"\b([12]\.\d{1,2})\s*(?:m\b|met)", low)
    return round(float(m[1]) * 100, 1) if m else None


def find_weight_kg(text: str) -> float | None:
    m = re.search(r"\b(\d{1,3}(?:\.\d+)?)\s*(kgs?|kilos?|kilograms?|lbs?|pounds?)\b", text.lower())
    if not m:
        return None
    value = float(m[1])
    return round(value * 0.4536, 1) if m[2].startswith(("lb", "pound")) else value


def daily_energy(weight_kg: float, height_cm: float, age: int, sex: str, activity: str) -> dict:
    """Mifflin-St Jeor estimate with standard activity factors."""
    resting = 10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)
    factor = {"low": 1.2, "light": 1.375, "moderate": 1.55, "high": 1.725}[activity]
    return {"resting_kcal": round(resting), "daily_kcal": round(resting * factor),
            "method": "Mifflin-St Jeor estimate"}
