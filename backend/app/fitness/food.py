"""A 7-day food plan from everyday foods, scaled to the person's target.

Food values are rounded from common food tables (USDA FoodData Central). To add
a food: one line in FOODS (the unit starts with its amount). To add a meal: one line in MEALS; "a|b|c" means "a,
or b if a is not allowed for this person, or c"."""
import re
from typing import NamedTuple


class Food(NamedTuple):
    name: str
    unit: str        # what one portion is
    kcal: float
    protein: float
    contains: str    # meat fish egg milk nuts wheat soy sweet white
    role: str        # carb | protein | fat | veg | fruit
    most: float      # largest sensible number of portions in one meal
    step: float = 1


F = Food
FOODS = {
    "roti": F("Whole-wheat roti", "1 medium roti (40 g flour)", 136, 5, "wheat", "carb", 4),
    "rice": F("Boiled rice", "0.5 cup", 103, 2, "white", "carb", 5),
    "brown_rice": F("Brown rice", "0.5 cup", 109, 2.5, "", "carb", 5),
    "oats": F("Oats", "40 g dry", 152, 5, "wheat", "carb", 2.5, .5),
    "bread": F("Whole-wheat bread", "1 slice", 81, 4, "wheat", "carb", 4),
    "potato": F("Boiled potato", "1 medium (150 g)", 130, 3, "", "carb", 3, .5),
    "egg": F("Boiled egg", "1 egg", 78, 6, "egg", "protein", 3),
    "chicken": F("Chicken breast, cooked", "50 g", 83, 15, "meat", "protein", 4),
    "beef": F("Lean beef, cooked", "50 g", 108, 14, "meat", "protein", 3),
    "fish": F("Fish, cooked", "50 g", 64, 13, "fish", "protein", 5),
    "daal": F("Cooked daal", "0.5 cup", 115, 9, "", "protein", 3, .5),
    "chickpeas": F("Boiled chickpeas", "0.5 cup", 134, 7, "", "protein", 3, .5),
    "beans": F("Red beans (lobia or rajma)", "0.5 cup", 112, 8, "", "protein", 3, .5),
    "paneer": F("Paneer", "40 g", 120, 8, "milk", "protein", 3),
    "tofu": F("Firm tofu", "75 g", 108, 12, "soy", "protein", 4),
    "soy_chunks": F("Soy chunks", "20 g dry", 69, 10, "soy", "protein", 3),
    "milk": F("Milk", "1 glass (240 ml)", 125, 8, "milk", "protein", 2, .5),
    "soy_milk": F("Soy milk", "1 glass (240 ml)", 100, 7, "soy", "protein", 2, .5),
    "yogurt": F("Plain yogurt", "0.5 cup", 77, 4, "milk", "protein", 3),
    "peanuts": F("Peanuts", "1 small handful (20 g)", 114, 5, "nuts", "fat", 2, .5),
    "almonds": F("Almonds", "10 almonds", 70, 2.5, "nuts", "fat", 2, .5),
    "seeds": F("Pumpkin or sunflower seeds", "1 tablespoon", 56, 2.5, "", "fat", 3),
    "peanut_butter": F("Peanut butter", "1 tablespoon", 95, 4, "nuts", "fat", 2),
    "roasted_chana": F("Roasted chana", "30 g", 115, 6, "", "protein", 3, .5),
    "vegetables": F("Cooked vegetables", "1 cup with 1 tsp oil", 90, 3, "", "veg", 1),
    "salad": F("Fresh salad", "1 bowl", 25, 1, "", "veg", 1),
    "banana": F("Banana", "1 medium", 105, 1, "sweet", "fruit", 2),
    "apple": F("Apple", "1 medium", 95, 0.5, "", "fruit", 1),
    "guava": F("Guava", "2 small", 74, 3, "", "fruit", 1),
    "orange": F("Orange", "1 medium", 62, 1, "", "fruit", 2),
    "dates": F("Dates", "3 small", 66, 0.5, "sweet", "fruit", 2),
}
# Used when a food is not allowed: the first allowed one is taken.
SWAP = {"roti": "roti|brown_rice", "rice": "rice|brown_rice", "bread": "bread|potato", "oats": "oats|potato",
        "chicken": "chicken|paneer|soy_chunks|beans", "beef": "beef|soy_chunks|chickpeas",
        "fish": "fish|chicken|tofu|daal", "egg": "egg|tofu|chickpeas", "milk": "milk|soy_milk|daal", "yogurt": "yogurt|tofu|roasted_chana",
        "peanuts": "peanuts|seeds", "almonds": "almonds|seeds", "peanut_butter": "peanut_butter|seeds", "banana": "banana|guava", "dates": "dates|apple"}
MEALS = {
    "breakfast": [("Oats bowl", "oats milk banana almonds"), ("Eggs and toast", "egg bread orange"), ("Roti, egg and yogurt", "roti egg yogurt"),
                  ("Chana breakfast", "chickpeas roti yogurt"), ("Oats and eggs", "oats egg apple"), ("Toast with peanut butter", "bread peanut_butter milk"), ("Daal and roti", "daal roti guava")],
    "lunch": [("Chicken, roti and salad", "chicken roti vegetables salad"), ("Daal chawal", "daal rice yogurt salad"), ("Beef and vegetables with roti", "beef roti vegetables salad"),
              ("Fish and rice", "fish rice vegetables"), ("Beans and rice", "beans rice salad yogurt"), ("Chicken and rice", "chicken rice salad"), ("Chickpeas and roti", "chickpeas roti vegetables yogurt")],
    "snack": [("Yogurt and fruit", "yogurt apple"), ("Roasted chana and an orange", "roasted_chana orange"), ("Milk and dates", "milk dates"), ("Boiled egg and fruit", "egg guava"),
              ("Peanuts and fruit", "peanuts orange"), ("Yogurt and seeds", "yogurt seeds"), ("Banana and milk", "banana milk")],
    "dinner": [("Daal, roti and vegetables", "daal roti vegetables"), ("Grilled chicken and potato", "chicken potato vegetables"), ("Fish with roti and salad", "fish roti salad vegetables"),
               ("Chicken curry and roti", "chicken roti vegetables"), ("Vegetables with paneer", "paneer|chicken|tofu|beans roti vegetables"), ("Egg curry and rice", "egg rice vegetables"), ("Lean beef and daal", "beef daal roti salad")],
}
SHARE = {"breakfast": .26, "lunch": .32, "snack": .14, "dinner": .28}
_FORBIDDEN = {"everything": set(), "eggs": {"meat", "fish"}, "vegetarian": {"meat", "fish", "egg"}, "vegan": {"meat", "fish", "egg", "milk"}}
_NAMES = {"breakfast": ("Breakfast", "Suhoor"), "lunch": ("Lunch", "Iftar meal"), "snack": ("Snack", "Opening the fast"), "dinner": ("Dinner", "Late meal")}


def _allowed(food: str, forbidden: set) -> bool:
    return not forbidden & set(FOODS[food].contains.split())


def _pick(item: str, forbidden: set) -> str | None:
    choices = item.split("|") if "|" in item else SWAP.get(item, item).split("|")
    return next((c for c in choices if _allowed(c, forbidden)), None)


def _total(portions: dict, field: int) -> float:
    return sum(FOODS[f][field] * n for f, n in portions.items())


def _scale(foods: list[str], kcal: float, protein: float) -> dict:
    """Start with one portion each, then add or remove whatever brings the meal
    closest to its energy and protein."""
    portions = {f: 1.0 for f in foods}

    def miss(p):
        return abs(_total(p, 2) - kcal) / kcal + 0.9 * max(0.0, protein - _total(p, 3)) / protein

    for _ in range(60):
        options = []
        for f, n in portions.items():
            food = FOODS[f]
            for new in (n + food.step, n - food.step):
                if min(food.step, 1) <= new <= food.most:
                    options.append({**portions, f: new})
        best = min(options, key=miss, default=portions)
        if miss(best) >= miss(portions) - 1e-6:
            return portions
        portions = best
    return portions


def _amount(food: Food, portions: float) -> str:
    number, _, unit = food.unit.partition(" ")
    total = float(number) * portions
    if total > 1:
        unit = re.sub(r"^(cup|tablespoon|egg|slice)\b", r"\1s", unit).replace("glass ", "glasses ")
    return f"{total:g} {unit}"


def _amounts(portions: dict) -> list[dict]:
    return [{"food": FOODS[f].name, "amount": _amount(FOODS[f], n)} for f, n in portions.items()]


def food_plan(kcal: int, protein: int, diet: str, allergies: list[str], conditions: list[str], ramadan: bool) -> dict:
    forbidden = _FORBIDDEN[diet] | set(allergies)
    if {"diabetes", "pcos", "fatty_liver"} & set(conditions):
        forbidden |= {"sweet", "white"}
    week, shopping = [], {}
    for day in range(7):
        meals, left_kcal, left_protein, share = [], kcal, protein, 1.0
        for slot in (("snack", "lunch", "dinner", "breakfast") if ramadan else ("breakfast", "lunch", "snack", "dinner")):
            title, items = MEALS[slot][day]
            foods = list(dict.fromkeys(f for f in (_pick(i, forbidden) for i in items.split()) if f))
            part = SHARE[slot] / share  # what earlier meals missed is made up later
            portions = _scale(foods, max(left_kcal * part, 50), max(left_protein * part, 1))
            left_kcal, left_protein, share = left_kcal - _total(portions, 2), left_protein - _total(portions, 3), share - SHARE[slot]
            as_written = foods == [i.split("|")[0] for i in items.split()]
            meals.append({"slot": slot, "meal": _NAMES[slot][ramadan],
                          "title": title if as_written else ", ".join(FOODS[f].name.split(",")[0] for f in foods[:3]).capitalize(),
                          "kcal": round(_total(portions, 2)), "protein": round(_total(portions, 3)), "items": _amounts(portions)})
            for f, n in portions.items():
                shopping[f] = shopping.get(f, 0) + n
        week.append({"day": day, "meals": meals, "kcal": sum(m["kcal"] for m in meals), "protein": sum(m["protein"] for m in meals)})
    ordered = dict(sorted(shopping.items(), key=lambda x: (FOODS[x[0]].role, FOODS[x[0]].name)))
    return {"week": week, "shopping": _amounts(ordered), "source": "Food values are rounded from USDA FoodData Central."}
