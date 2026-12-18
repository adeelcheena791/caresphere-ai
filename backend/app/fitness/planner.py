"""Turns the interview into an analysis and a weekly plan. Same answers, same
plan: nothing here is random and nothing is written by a language model."""
from ..wellbeing.readings import bmi as body_mass
from .exercises import PER_SIDE, POOL, STRETCHES, TIMED, WARMUPS, library
from .food import food_plan
from .rules import ACTIVITY, CONDITIONS, DAYS, GOALS, LEVELS, SCREENING

# The two muscle groups trained together on a day, and their movements in order.
GROUPS = {
    "Chest": ["chest_press", "chest_incline", "chest_fly", "chest_press"], "Back": ["pull_down", "row", "row", "pull_down"],
    "Legs": ["squat", "leg_curl", "lunge", "knee_extension", "hip"], "Shoulders": ["shoulder_press", "shoulder_side", "shoulder_rear", "shoulder_side"],
    "Triceps": ["triceps", "triceps", "triceps"], "Biceps": ["biceps", "biceps", "biceps"], "Calves": ["calves", "calves"], "Abs": ["abs", "abs", "lower_back"],
    "Full body A": ["squat", "chest_press", "row", "shoulder_side", "abs", "biceps", "calves"],
    "Full body B": ["leg_curl", "pull_down", "chest_incline", "shoulder_press", "abs", "triceps", "hip"]}
SPLITS = {
    2: [("Full body A",), ("Full body B",)],
    3: [("Chest", "Triceps"), ("Back", "Biceps"), ("Legs", "Shoulders")],
    4: [("Chest", "Triceps"), ("Back", "Biceps"), ("Legs", "Calves"), ("Shoulders", "Abs")],
    5: [("Chest", "Triceps"), ("Back", "Biceps"), ("Legs", "Calves"), ("Shoulders", "Abs"), ("Biceps", "Triceps")],
    6: [("Chest", "Triceps"), ("Back", "Biceps"), ("Legs", "Shoulders"), ("Chest", "Triceps"), ("Back", "Biceps"), ("Legs", "Abs")]}
FULL_BODY = [("Full body A",), ("Full body B",), ("Full body A",)]
HEAVY = {"squat", "chest_press", "row", "pull_down", "shoulder_press"}
LOWER = {"squat", "leg_curl", "lunge", "knee_extension", "hip", "calves"}
# Filled in when pain or missing equipment leaves too little for a day.
FILL = {True: ["hip", "leg_curl", "calves", "abs", "lunge", "lower_back"], False: ["shoulder_side", "shoulder_rear", "pull_down", "row", "chest_press", "abs", "lower_back"]}
PLACE_ORDER = {"gym": ("gym", "dumbbells", "bodyweight"), "dumbbells": ("dumbbells", "bodyweight"), "bodyweight": ("bodyweight",)}
COUNT = {30: 4, 45: 5, 60: 6, 75: 7}
STRAIN = {"spine": "loads the lower back", "overhead": "needs pressing overhead", "knee": "puts load on the knee", "supine": "is done lying on the back",
          "prone": "is done lying on the front", "impact": "has hard landings", "brace": "needs straining or holding the breath", "shoulder": "stretches the shoulder under load",
          "wrist": "puts weight on the wrists", "balance": "needs good balance"}
FOCUS = {"Chest": "chest", "Back": "back", "Legs": "legs", "Shoulders": "shoulders", "Biceps": "arms"}


def needs_doctor(a: dict) -> list[str]:
    """Reasons to see a doctor before real training. Empty when cleared."""
    reasons = [SCREENING[s] for s in a["screening"]] + [CONDITIONS[c].label for c in a["conditions"] if CONDITIONS[c].needs_doctor]
    if a["doctor_agreed"] and "told_no" not in a["screening"]:
        reasons = []  # the doctor knows about it and agreed
    if a.get("blood_pressure_high"):
        reasons.append("Your last saved blood pressure is very high")
    return reasons


def analyse(a: dict, stop: list[str]) -> dict:
    weight, height, age = a["weight_kg"], a["height_cm"], a["age"]
    goal_key, notes = a["goal"], []
    body = body_mass(weight, height)
    low, high = body["healthy_weight_kg"]
    adult, pregnant = age >= 18, "pregnancy" in a["conditions"]
    if not adult:
        notes.append("You are still growing, so this plan has light weights, good technique and no calorie counting. Train with an adult or a trainer nearby.")
        if goal_key in ("lose", "gain", "strength"):
            goal_key = "fit"
    elif goal_key == "lose" and (body["bmi"] < 20 or pregnant):
        notes.append("Losing weight would not be healthy for you now, so your plan builds fitness without eating less.")
        goal_key = "fit"
    elif goal_key == "gain" and body["bmi"] >= 27:
        notes.append("You already carry enough weight, so your plan builds muscle instead of adding more weight.")
        goal_key = "fit" if body["bmi"] >= 30 else "muscle"
    goal = GOALS[goal_key]
    result = {"goal": goal_key, "goal_label": goal.label, "bmi": body["bmi"], "bmi_category": body["category"] if adult else None,
              "healthy_weight_kg": [low, high] if adult else None, "notes": notes}
    if not adult:
        return result
    base = 10 * weight + 6.25 * height - 5 * age + (5 if a["sex"] == "male" else -161)  # Mifflin-St Jeor
    training = len(a["days"]) * a["minutes"] / 60 * 3.5 * weight / 7  # extra energy of the sessions, per day
    uses = base * ACTIVITY[a["activity"]][1] + (0 if stop else training)
    change = 0 if stop else goal.kcal
    if goal_key in ("fit", "health") and body["bmi"] >= 27 and not stop:
        change = -300
    if pregnant:
        change = max(change, 0)
    floor = max(1500 if a["sex"] == "male" else 1200, base * 1.05)
    target = int(round(max(uses + change, floor) / 10) * 10)
    protein_weight = min(weight, 27.5 * (height / 100) ** 2)  # extra fat needs no extra protein
    protein = int(round(protein_weight * goal.protein))
    fat = int(round(target * 0.28 / 9))
    weeks, wanted = None, None if pregnant else a.get("target_kg")
    pace = (target - uses) * 7 / 7700  # kg per week
    if wanted:
        lowest, highest = min(low, weight), max(high, weight)
        if not lowest <= wanted <= highest:
            wanted = min(max(wanted, lowest), highest)
            notes.append(f"Your target was moved to {wanted:g} kg, because the healthy range for your height is {low:g} to {high:g} kg.")
        if abs(pace) > 0.05 and (wanted - weight) * pace > 0:
            weeks = max(1, round((wanted - weight) / pace))
    water = None if {"heart", "kidney"} & set(a["conditions"]) else round(min(max(weight * 0.033, 1.8), 4.0), 1)
    if "kidney" in a["conditions"]:  # a dietitian must set these
        return {**result, "target_kg": wanted}
    return {**result, "energy_used": int(round(uses, -1)), "energy_target": target, "protein_g": protein, "fat_g": fat,
            "carbs_g": int(round((target - protein * 4 - fat * 9) / 4)), "water_l": water, "target_kg": wanted, "weeks_to_target": weeks,
            "weekly_change_kg": round(pace, 2)}


def _choices(slot: str, a: dict, avoid: set, level: int) -> list[str]:
    places = PLACE_ORDER[a["place"]]
    moves = [m for m in POOL[slot] if m.place in places and m.level <= level and not avoid & set(m.avoid)]
    # At home, use the dumbbells first. Experienced people start with free weights.
    moves.sort(key=lambda m: (places.index(m.place) if a["place"] != "gym" else 0, -m.level if level == 3 and slot in HEAVY else 0))
    return list(dict.fromkeys(m.id for m in moves))


def _exercise(chosen: str, slot: str, ids: list[str], goal_key: str, level: int, easy: bool, a: dict) -> dict:
    goal, age = GOALS[goal_key], a["age"]
    fewer = easy or (level == 1 and (a["minutes"] < 60 or goal.sets > 3))
    sets, reps, rest = max(2, goal.sets - fewer), goal.reps, goal.rest
    if goal_key == "strength" and (slot not in HEAVY or level == 1 or easy):
        sets, reps, rest = 3 if level > 1 else 2, (8, 12), 90
    if easy or age < 18:
        reps, rest = (12, 15), max(rest, 90)
    timed = chosen in TIMED
    return {"id": chosen, "slot": slot, "sets": sets, "reps": None if timed else list(reps), "seconds": [20, 40] if timed else None,
            "rest": rest, "per_side": chosen in PER_SIDE, "swaps": [i for i in ids if i != chosen][:4]}


def _session(groups: tuple, a: dict, goal_key: str, avoid: set, level: int, easy: bool) -> dict:
    count = COUNT[a["minutes"]]
    if len(groups) == 1:
        wanted = GROUPS[groups[0]][:count]
    else:
        first = (count * 3 + 4) // 5
        wanted = GROUPS[groups[0]][:first] + GROUPS[groups[1]][:count - first]
    leg_day = "Legs" in groups
    used, exercises = set(), []

    def add(slot):
        ids = _choices(slot, a, avoid, level)
        chosen = next((i for i in ids if i not in used), None)
        if chosen:
            used.add(chosen)
            exercises.append(_exercise(chosen, slot, ids, goal_key, level, easy, a))

    for slot in wanted:
        add(slot)
    for slot in FILL[leg_day]:
        if len(exercises) < min(count, 4):
            add(slot)
    cardio_ids = _choices("cardio", a, avoid, 1 if easy else level)
    cardio = {"id": cardio_ids[0], "minutes": GOALS[goal_key].cardio, "swaps": cardio_ids[1:5]}

    def length():
        work = sum(e["sets"] * ((sum(e["reps"]) * 2 if e["reps"] else 30) * (2 if e["per_side"] else 1) + e["rest"]) for e in exercises)
        return round(work / 60 + cardio["minutes"] + 10)  # 10: warm-up and stretching

    while length() > a["minutes"] + 5 and cardio["minutes"] > 5:
        cardio["minutes"] -= 1
    while length() > a["minutes"] + 5 and len(exercises) > 3:
        exercises.pop()
    while length() > a["minutes"] + 5 and max(e["sets"] for e in exercises) > 2:
        for e in exercises:
            e["sets"] = min(e["sets"], max(x["sets"] for x in exercises) - 1) if e["sets"] > 2 else e["sets"]
    lower = sum(e["slot"] in LOWER for e in exercises) * 2 >= len(exercises)
    for e in exercises:  # swaps must not repeat what is already in this session
        e["swaps"] = [s for s in e["swaps"] if s not in {x["id"] for x in exercises}]
    return {"groups": list(groups), "title": " + ".join(groups), "minutes": length(), "warmup": WARMUPS["lower" if lower else "upper"],
            "exercises": exercises, "cardio": cardio, "stretch": STRETCHES["full" if len(groups) == 1 else FOCUS[groups[0]]]}


def _gentle_day() -> dict:
    moves = [{"id": i, "slot": "mobility", "sets": 1, "reps": None, "seconds": [30, 45], "rest": 30, "per_side": False, "swaps": []}
             for i in ("Arm_Circles", "Shoulder_Circles", "Standing_Hip_Circles")]
    return {"groups": ["Gentle movement"], "title": "Gentle movement", "minutes": 15, "warmup": [], "exercises": moves,
            "cardio": {"id": "Walking_Treadmill", "minutes": 10, "swaps": []}, "stretch": "Shoulder_Stretch"}


def _left_out(avoid: set, a: dict, level: int) -> list[dict]:
    places, out = PLACE_ORDER[a["place"]], {}
    for moves in POOL.values():
        for m in moves:
            reason = next((s for s in m.avoid if s in avoid), None)
            if reason and m.place in places and m.level <= level:
                out[m.id] = {"name": library()[m.id]["name"], "reason": STRAIN[reason]}
    return list(out.values())[:12]


def make_plan(a: dict) -> dict:
    """`a` holds the checked interview answers."""
    stop = needs_doctor(a)
    conditions = [CONDITIONS[c] for c in a["conditions"]]
    analysis = analyse(a, stop)
    avoid = {s for c in conditions for s in c.avoid}
    if analysis["bmi"] >= 35:
        avoid |= {"impact", "balance", "wrist"}
    if a["age"] >= 65:
        avoid |= {"impact", "brace", "balance"}
    if a["age"] < 18:
        avoid |= {"brace"}
    easy = any(c.gentle for c in conditions) or a["age"] >= 65 or a["age"] < 18 or analysis["goal"] == "health"
    level = min(LEVELS[a["level"]][1], 1 if easy else 3)
    days = sorted(a["days"])
    split = FULL_BODY if len(days) <= 3 and (a["age"] >= 65 or analysis["goal"] == "health") else SPLITS[len(days)]
    week = []
    for d, name in enumerate(DAYS):
        if d in days:
            session = _gentle_day() if stop else _session(split[days.index(d)], a, analysis["goal"], avoid, level, easy)
            week.append({"day": d, "name": name, "rest": False, **session})
        else:
            week.append({"day": d, "name": name, "rest": True, "title": "Rest day", "groups": [], "exercises": [],
                         "tip": "Walk 20 to 30 minutes if you feel well, drink water, and sleep 7 to 9 hours. Muscles grow on rest days."})
    plan = {"status": "doctor_first" if stop else "ready", "doctor_reasons": stop, "analysis": analysis, "week": week,
            "advice": [{"title": c.label, "training": c.training, "food": c.food} for c in conditions],
            "left_out": [] if stop else _left_out(avoid, a, level),
            "effort": "Stop each set when you could still do 3 or 4 more." if easy or level == 1 else "Stop each set when you could still do 1 or 2 more.",
            "month": [{"week": 1, "text": "Learn the movements with a light weight."}, {"week": 2, "text": "Same weight, one more repetition in each set."},
                      {"week": 3, "text": "When every set reaches the top number, add the smallest weight step."},
                      {"week": 4, "text": "Easier week: one set less for each exercise. Then start again a little heavier."}],
            "stop_signs": "Stop and get help for chest pain, fainting, strong breathlessness, or sudden sharp pain."}
    if a["ramadan"]:
        plan["training_time"] = "While fasting, train 1 to 2 hours after iftar, or lightly just before iftar. Drink water between iftar and suhoor."
    if "protein_g" in analysis:
        plan["food"] = food_plan(analysis["energy_target"], analysis["protein_g"], a["diet"], a["allergies"], a["conditions"], a["ramadan"])
    return plan
