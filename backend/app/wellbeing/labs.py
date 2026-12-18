"""Reads values from pasted laboratory report text and compares them with the
range printed on the report, or with a typical adult range when none is printed.

To support another test, add one Test line. Values far outside the range are
marked urgent. This explains a report; it never diagnoses."""
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Test:
    name: str
    aliases: str                      # regular expression
    ranges: dict                      # unit -> (low, high); None means no limit
    about: str
    urgent: tuple = (None, None)      # limits in the first unit


TESTS = (
    Test("HbA1c", r"hb\s?a1c|a1c|glycated ha?emoglobin|glycosylated ha?emoglobin", {"%": (None, 5.6)},
         "average blood sugar over about three months", (None, 14)),
    Test("Fasting glucose", r"fasting (?:blood |plasma )?(?:glucose|sugar)|fbs|fpg|bsf",
         {"mg/dl": (70, 99), "mmol/l": (3.9, 5.5)}, "blood sugar after not eating overnight", (54, 300)),
    Test("Glucose", r"(?:random |blood |plasma |serum )*(?:glucose|sugar)(?: random| level)?|rbs|bsr",
         {"mg/dl": (70, 140), "mmol/l": (3.9, 7.8)}, "sugar in the blood", (54, 300)),
    Test("LDL cholesterol", r"ldl(?:[- ]?c)?(?: cholesterol)?", {"mg/dl": (None, 130), "mmol/l": (None, 3.4)},
         "often called bad cholesterol"),
    Test("HDL cholesterol", r"hdl(?:[- ]?c)?(?: cholesterol)?", {"mg/dl": (40, None), "mmol/l": (1.0, None)},
         "often called good cholesterol"),
    Test("Total cholesterol", r"(?:total |serum )?cholesterol(?: total)?", {"mg/dl": (None, 200), "mmol/l": (None, 5.2)},
         "fat carried in the blood"),
    Test("Triglycerides", r"triglycerides?|tg", {"mg/dl": (None, 150), "mmol/l": (None, 1.7)},
         "a type of fat in the blood", (None, 1000)),
    Test("Haemoglobin", r"ha?emoglobin|hgb|hb", {"g/dl": (12, 17.5), "g/l": (120, 175)},
         "carries oxygen in the blood", (7, 20)),
    Test("White blood cells", r"(?:total )?(?:wbc|tlc|white (?:blood )?cells?)(?: count)?", {"x10^3/ul": (4, 11)},
         "cells that fight infection", (1.5, 30)),
    Test("Platelets", r"platelets?(?: count)?|plt", {"x10^3/ul": (150, 450)}, "help blood to clot", (30, 1000)),
    Test("Creatinine", r"(?:serum )?creatinine", {"mg/dl": (0.5, 1.3), "umol/l": (45, 115)},
         "shows how the kidneys are working", (None, 5)),
    Test("Urea nitrogen (BUN)", r"blood urea nitrogen|bun", {"mg/dl": (7, 20)}, "shows how the kidneys are working", (None, 100)),
    Test("Uric acid", r"uric acid", {"mg/dl": (2.6, 7.2), "umol/l": (155, 428)}, "linked with gout when high"),
    Test("ALT (SGPT)", r"alt|sgpt", {"u/l": (None, 55)}, "a liver enzyme", (None, 1000)),
    Test("AST (SGOT)", r"ast|sgot", {"u/l": (None, 48)}, "a liver enzyme", (None, 1000)),
    Test("Total bilirubin", r"(?:total |serum )?bilirubin(?: total)?", {"mg/dl": (None, 1.2), "umol/l": (None, 21)},
         "linked with jaundice when high", (None, 15)),
    Test("TSH", r"tsh|thyroid stimulating hormone", {"miu/l": (0.4, 4.5)}, "shows how the thyroid is working"),
    Test("Sodium", r"(?:serum )?sodium", {"mmol/l": (135, 145)}, "a salt that balances body water", (120, 160)),
    Test("Potassium", r"(?:serum )?potassium", {"mmol/l": (3.5, 5.1)}, "important for the heart and muscles", (2.5, 6.5)),
    Test("Vitamin D", r"vitamin d3?|25[- ]?oh[- ]?(?:vitamin )?d", {"ng/ml": (20, 100), "nmol/l": (50, 250)}, "helps keep bones strong"),
    Test("Vitamin B12", r"vitamin b[- ]?12|b12", {"pg/ml": (200, 900), "pmol/l": (148, 665)}, "needed for nerves and blood"),
    Test("Ferritin", r"(?:serum )?ferritin", {"ng/ml": (15, 300)}, "shows how much iron is stored"),
)
_UNITS = {
    "%": "%", "mg/dl": "mg/dl", "mgdl": "mg/dl", "mg%": "mg/dl", "mmol/l": "mmol/l", "meq/l": "mmol/l",
    "g/dl": "g/dl", "gm/dl": "g/dl", "g%": "g/dl", "g/l": "g/l", "umol/l": "umol/l", "µmol/l": "umol/l", "μmol/l": "umol/l",
    "u/l": "u/l", "iu/l": "u/l", "miu/l": "miu/l", "uiu/ml": "miu/l", "µiu/ml": "miu/l", "μiu/ml": "miu/l", "mu/l": "miu/l",
    "ng/ml": "ng/ml", "ug/l": "ng/ml", "nmol/l": "nmol/l", "pg/ml": "pg/ml", "ng/l": "pg/ml", "pmol/l": "pmol/l",
}
_SHOW = {"mg/dl": "mg/dL", "mmol/l": "mmol/L", "g/dl": "g/dL", "g/l": "g/L", "umol/l": "µmol/L", "u/l": "U/L",
         "miu/l": "mIU/L", "ng/ml": "ng/mL", "nmol/l": "nmol/L", "pg/ml": "pg/mL", "pmol/l": "pmol/L",
         "x10^3/ul": "thousand/µL", "%": "%"}
_COUNT_UNIT = re.compile(r"^(?:x?\s?10\s?[\^*e]?\s?[39]\s?/?\s?[uµμ]?l?|k/[uµμ]l|thousand(?:/[uµμ]l)?|/?\s?(?:[uµμ]l|cumm|mm3|cmm)|cells/\S+|lakhs?|lacs?)", re.I)
_OK_AFTER = re.compile(r"^\s*(?:$|[,;.)\n(|]|\b(?:and|is|hai|aur|or|but|high|low|normal|what|h|l)\b|اور|ہے|और|है)", re.I)
_NUM = r"\d+(?:,\d{3})+|\d+(?:\.\d+)?"


def _unit_after(text: str, test: Test) -> tuple[str | None, str, bool]:
    """(unit, remaining text, whether the value may be used)."""
    rest = text.lstrip(" \t")
    if "x10^3/ul" in test.ranges:
        m = _COUNT_UNIT.match(rest)
        if m:
            return m[0].lower(), rest[m.end():], True
        return None, text, bool(_OK_AFTER.match(text))
    m = re.match(r"[a-zµμ%][a-z0-9µμ/%]*", rest, re.I)
    if m:
        unit = _UNITS.get(m[0].lower())
        if unit in test.ranges:
            return unit, rest[m.end():], True
    return None, text, bool(_OK_AFTER.match(text))


def _number(text: str) -> float:
    return float(text.replace(",", ""))


def _status(value, low, high, urgent) -> str:
    if urgent[0] is not None and value < urgent[0]:
        return "urgent_low"
    if urgent[1] is not None and value > urgent[1]:
        return "urgent_high"
    if low is not None and value < low:
        return "low"
    if high is not None and value > high:
        return "high"
    return "typical"


def read_report(text: str) -> list[dict]:
    found, used = [], []
    for test in TESTS:
        for m in re.finditer(rf"(?<![\w-])(?:{test.aliases})(?![\w-])(?:\s*\([^)\d]{{0,20}}\))?[^\d\n;]{{0,20}}?({_NUM})",
                             text, re.I):
            if any(m.start() < end and start < m.end() for start, end in used):
                continue
            value = _number(m[1])
            unit, rest, usable = _unit_after(text[m.end():m.end() + 80], test)
            if not usable:
                continue
            urgent = test.urgent
            first = next(iter(test.ranges))
            if first == "x10^3/ul":
                if unit and unit.startswith(("lakh", "lac")):
                    value *= 100
                elif value >= 1000:
                    value /= 1000
                unit = first
            elif unit is None:  # no unit written: choose the one where the number makes sense
                unit = first
                if "mmol/l" in test.ranges and first == "mg/dl" and value < 20:
                    unit = "mmol/l"
                elif "g/l" in test.ranges and value > 30:
                    unit = "g/l"
            if urgent != (None, None) and unit != first:  # scale urgent limits to this unit
                a = next(x for x in test.ranges[first] if x)
                b = test.ranges[unit][test.ranges[first].index(a)]
                urgent = tuple(None if u is None else u * b / a for u in urgent)
            low, high = test.ranges[unit]
            source = "typical adult range"
            r = re.match(rf"[^\d\n]{{0,25}}?({_NUM})\s*(?:-|–|—|to)\s*({_NUM})", rest)
            if r:
                a, b = _number(r[1]), _number(r[2])
                if first == "x10^3/ul" and b >= 1000:
                    a, b = a / 1000, b / 1000
                if a < b:
                    low, high, source = a, b, "range printed on your report"
            used.append((m.start(), m.end()))
            found.append({"test": test.name, "value": round(value, 2), "unit": _SHOW[unit], "low": low, "high": high,
                          "range_source": source, "status": _status(value, low, high, urgent),
                          "about": test.about, "position": m.start()})
            break
    return sorted(found, key=lambda f: f.pop("position"))


def range_text(item: dict) -> str:
    low, high = item["low"], item["high"]
    if low is None:
        return f"≤ {high:g}"
    if high is None:
        return f"≥ {low:g}"
    return f"{low:g}–{high:g}"
