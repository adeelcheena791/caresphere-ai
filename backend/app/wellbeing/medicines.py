"""Medicine names used in South Asia mapped to generic names.
To support another brand, add it to the list of its generic name."""
from ..rag.text import normalize

GENERICS: dict[str, list[str]] = {
    "paracetamol": ["acetaminophen", "panadol", "calpol", "tylenol", "crocin", "disprol",
                    "پیناڈول", "پیراسیٹامول", "पैरासिटामोल", "क्रोसिन"],
    "ibuprofen": ["brufen", "advil", "motrin", "بروفن", "ब्रूफेन", "आइबुप्रोफेन"],
    "aspirin": ["disprin", "loprin", "ascard", "ڈسپرین", "डिस्प्रिन", "एस्पिरिन"],
    "diclofenac": ["voltaren", "voltral", "voveran"], "naproxen": ["synflex", "aleve"],
    "mefenamic acid": ["ponstan", "meftal"],
    "amoxicillin": ["amoxil"],
    "amoxicillin and clavulanate potassium": ["augmentin", "co amoxiclav", "amoxiclav"],
    "azithromycin": ["zithromax", "azomax", "azithral"],
    "ciprofloxacin": ["cipro", "novidat", "ciproxin"],
    "metronidazole": ["flagyl", "فلیجل"], "cefixime": ["cefspan"], "doxycycline": ["vibramycin"],
    "levofloxacin": [], "clarithromycin": ["klaricid"],
    "metformin": ["glucophage", "گلوکوفیج", "मेटफॉर्मिन"], "glimepiride": ["amaryl", "getryl"],
    "sitagliptin": ["januvia"], "insulin": ["انسولین", "इंसुलिन"], "empagliflozin": ["jardiance"],
    "amlodipine": ["norvasc"], "losartan": ["cozaar"], "valsartan": ["diovan"],
    "lisinopril": ["zestril"], "atenolol": ["tenormin"], "metoprolol": [], "bisoprolol": ["concor"],
    "propranolol": ["inderal"], "furosemide": ["lasix"], "spironolactone": ["aldactone"],
    "hydrochlorothiazide": [], "atorvastatin": ["lipitor", "lipiget"], "rosuvastatin": ["crestor"],
    "simvastatin": [], "clopidogrel": ["plavix", "lowplat"], "warfarin": ["coumadin"],
    "rivaroxaban": ["xarelto"], "omeprazole": ["risek", "losec"],
    "esomeprazole": ["nexum", "nexium"], "pantoprazole": [], "famotidine": ["pepcid"],
    "salbutamol": ["albuterol", "ventolin", "asthalin"], "montelukast": ["singulair", "montika"],
    "prednisone": [], "prednisolone": [], "cetirizine": ["zyrtec"], "loratadine": ["claritin", "softin"],
    "fexofenadine": ["telfast"], "levothyroxine": ["thyroxine", "eltroxin"],
    "sertraline": ["zoloft"], "fluoxetine": ["prozac"], "escitalopram": ["cipralex"],
    "alprazolam": ["xanax"], "diazepam": ["valium"], "gabapentin": [],
    "pregabalin": ["lyrica", "gabica"], "tramadol": ["tramal"], "loperamide": ["imodium"],
    "ondansetron": ["zofran"], "folic acid": [],
}
# openFDA is a United States source and uses these names instead.
FDA_NAMES = {"paracetamol": "acetaminophen", "salbutamol": "albuterol"}

_NSAID = ("nsaid", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory")
_SSRI = ("ssri", "serotonin reuptake", "serotonergic")
# Group names that a label may use instead of the medicine itself.
CLASSES: dict[str, tuple[str, ...]] = {
    "ibuprofen": _NSAID, "diclofenac": _NSAID, "naproxen": _NSAID, "mefenamic acid": _NSAID,
    "aspirin": (*_NSAID, "salicylate", "antiplatelet"),
    "warfarin": ("anticoagulant", "blood thinn"), "rivaroxaban": ("anticoagulant", "blood thinn"),
    "clopidogrel": ("antiplatelet", "blood thinn"),
    "sertraline": _SSRI, "fluoxetine": _SSRI, "escitalopram": _SSRI,
    "lisinopril": ("ace inhibitor", "angiotensin converting enzyme"),
    "losartan": ("angiotensin receptor", "angiotensin ii receptor"),
    "valsartan": ("angiotensin receptor", "angiotensin ii receptor"),
    "furosemide": ("diuretic",), "hydrochlorothiazide": ("diuretic", "thiazide"),
    "spironolactone": ("diuretic",), "omeprazole": ("proton pump inhibitor",),
    "esomeprazole": ("proton pump inhibitor",), "pantoprazole": ("proton pump inhibitor",),
    "alprazolam": ("benzodiazepine",), "diazepam": ("benzodiazepine",), "tramadol": ("opioid",),
    "prednisone": ("corticosteroid", "steroid"), "prednisolone": ("corticosteroid", "steroid"),
}
_NAMES = {normalize(n): generic for generic, brands in GENERICS.items() for n in (generic, *brands)}
_LONGEST_FIRST = sorted(_NAMES, key=len, reverse=True)


def find_medicines(text: str) -> list[str]:
    """Generic names of known medicines in the order they are mentioned."""
    norm, hits = f" {normalize(text)} ", {}
    for name in _LONGEST_FIRST:
        at = norm.find(f" {name} ")
        if at >= 0:
            hits.setdefault(_NAMES[name], at)
            norm = norm.replace(f" {name} ", f" {'.' * len(name)} ")
    return sorted(hits, key=hits.get)


def canonical(name: str) -> str:
    return _NAMES.get(normalize(name), normalize(name))


def fda_name(generic: str) -> str:
    return FDA_NAMES.get(generic, generic)


def local_ingredients(name: str) -> list[str]:
    """Generic names inside a medicine we know without asking anyone."""
    found = find_medicines(name) or ([canonical(name)] if normalize(name) in _NAMES else [])
    return sorted({part for g in found for part in g.split(" and ")})


def local_suggestions(start: str, most: int = 6) -> list[str]:
    start = normalize(start)
    if len(start) < 2:
        return []
    return sorted({n for n in _NAMES if n.startswith(start) and n.isascii()}, key=len)[:most]


def shared_ingredients(medicines: list[tuple[str, list[str]]]) -> list[dict]:
    """Ingredients found in two or more of the user's medicines ("panadol" and "panadol extra")."""
    holders: dict[str, list[str]] = {}
    for name, parts in medicines:
        for part in set(parts):
            holders.setdefault(part, []).append(name)
    return [{"ingredient": part, "medicines": names} for part, names in sorted(holders.items()) if len(names) > 1]
