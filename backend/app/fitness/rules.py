"""The interview, and what each answer changes. All numbers live here.

Training amounts follow common guidance (WHO 2020: 150 to 300 minutes of
moderate activity and 2 strength days a week). Have a clinician or certified
trainer review every change to CONDITIONS and SCREENING."""
from typing import NamedTuple

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class Goal(NamedTuple):
    label: str
    sets: int
    reps: tuple
    rest: int            # seconds
    cardio: int          # minutes after training
    kcal: int            # added to what the body uses in a day
    protein: float       # grams per kg of body weight


GOALS = {
    "muscle": Goal("Build muscle", 3, (8, 12), 75, 8, 250, 1.7),
    "gain": Goal("Gain weight", 3, (8, 12), 90, 5, 450, 1.6),
    "lose": Goal("Lose fat", 3, (10, 15), 60, 18, -500, 1.6),
    "strength": Goal("Get stronger", 4, (4, 6), 150, 5, 150, 1.6),
    "fit": Goal("Stay fit and healthy", 3, (10, 12), 60, 15, 0, 1.2),
    "health": Goal("Exercise with a health condition", 2, (12, 15), 90, 15, 0, 1.2),
}


class Condition(NamedTuple):
    label: str
    avoid: tuple                # strains, see exercises.py
    training: str
    food: str = ""
    needs_doctor: bool = False  # gentle plan only until a doctor agrees
    gentle: bool = False        # lower effort


CONDITIONS = {
    "diabetes": Condition("Diabetes", (), "Check your sugar before training. Below 100 mg/dL, eat a small snack first; above 250 mg/dL, do not train and ask your doctor. Keep something sweet with you, and check your feet after training.",
                          "Choose whole grains, lentils and vegetables, spread carbohydrates over the day, and avoid sweet drinks. If you use insulin or tablets, ask your doctor before changing how much you eat."),
    "high_bp": Condition("High blood pressure", ("brace",), "Never hold your breath: breathe out when you push. Keep the weight moderate, and rest longer.",
                         "Keep salt under one teaspoon a day in total, and eat more vegetables, fruit, yogurt and lentils.", gentle=True),
    "heart": Condition("Heart disease", ("brace", "overhead", "impact"), "Train only at the level your heart doctor agreed. Stop at once with chest pain, breathlessness or dizziness.",
                       "Choose fish, lentils, nuts and little fried food or salt. Ask your doctor how much water you may drink.", True, True),
    "asthma": Condition("Asthma", (), "Keep your reliever inhaler next to you, warm up for at least 10 minutes, and avoid dusty or very cold air."),
    "knee": Condition("Knee pain", ("knee", "impact"), "Leg exercises that strain the knee were left out. Stop if pain goes above 3 out of 10."),
    "back": Condition("Lower back pain", ("spine", "brace"), "Exercises that load the spine were left out. Keep your back supported, and lift weights from a rack, not the floor."),
    "shoulder": Condition("Shoulder pain", ("overhead", "shoulder"), "Overhead and deep pressing movements were left out. Keep your elbows below shoulder height."),
    "arthritis": Condition("Arthritis", ("impact", "brace"), "Warm up longer, use slow movements, and train on days with less pain.", gentle=True),
    "osteoporosis": Condition("Osteoporosis (weak bones)", ("spine", "balance", "impact"), "No bending forward or twisting with weight. Hold on to something for balance.",
                              "Get enough calcium (milk, yogurt, sesame) and ask your doctor about vitamin D.", gentle=True),
    "pregnancy": Condition("Pregnancy", ("supine", "prone", "brace", "impact", "balance", "overhead", "spine"), "Train only after your doctor or midwife agrees. Stop with bleeding, pain, dizziness or fluid loss.",
                           "Do not diet to lose weight in pregnancy. Avoid raw eggs, raw fish and unpasteurised milk.", True, True),
    "kidney": Condition("Kidney disease", ("brace",), "Keep the effort light to moderate.",
                        "Weak kidneys need a personal diet: too much protein, potassium or water can harm. Please ask your doctor or a dietitian for your food plan. We did not make one, to keep you safe.", True, True),
    "hernia": Condition("Hernia", ("brace", "spine"), "Avoid straining and heavy lifting, and ask your surgeon before training.", "", True, True),
    "thyroid": Condition("Thyroid problem", (), "Increase slowly, because tiredness and a fast heartbeat can be part of the condition.", "Take your medicine the way your doctor told you."),
    "pcos": Condition("PCOS", (), "Strength training with regular walking suits this condition well.", "Choose whole grains, protein and vegetables at each meal, and less sugar."),
    "fatty_liver": Condition("Fatty liver", (), "Regular walking and strength training both help. Aim for slow, steady weight loss if you carry extra weight.", "Avoid sweet drinks, alcohol and fried food."),
    "anaemia": Condition("Anaemia (low blood)", (), "Rest longer, and stop if you are breathless or dizzy.", "Eat lentils, meat or spinach with lemon or fruit, and have tea an hour away from meals.", gentle=True),
}
SCREENING = {
    "chest_pain": "Chest pain or pressure when active",
    "faint": "Fainting or strong dizziness in the last year",
    "breathless": "Breathlessness at rest or with very light activity",
    "surgery": "Surgery or a serious injury in the last 3 months",
    "told_no": "A doctor told me not to exercise",
}
ACTIVITY = {"low": ("Mostly sitting", 1.25), "light": ("On my feet part of the day", 1.4), "active": ("Physical work most of the day", 1.6)}
LEVELS = {"beginner": ("New, or returning after a long break", 1), "intermediate": ("Training for 6 months or more", 2), "experienced": ("Training for 2 years or more", 3)}
PLACES = {"gym": "Gym with machines", "dumbbells": "At home with dumbbells", "bodyweight": "At home without equipment"}
DIETS = {"everything": "Everything (halal)", "eggs": "Vegetarian with eggs", "vegetarian": "Vegetarian with milk", "vegan": "Only plant food"}
ALLERGIES = {"milk": "Milk", "egg": "Egg", "nuts": "Nuts and peanuts", "fish": "Fish", "wheat": "Wheat or gluten", "soy": "Soy"}
MINUTES = (30, 45, 60, 75)


def _options(items: dict) -> list[dict]:
    return [{"value": k, "label": v if isinstance(v, str) else v[0]} for k, v in items.items()]


def interview() -> list[dict]:
    """The questions, in order. The app draws itself from this list."""
    return [
        {"key": "goal", "type": "one", "title": "What do you want to achieve?", "options": _options(GOALS)},
        {"key": "sex", "type": "one", "title": "Are you male or female?", "help": "Used only to work out your daily energy.",
         "options": [{"value": "male", "label": "Male"}, {"value": "female", "label": "Female"}]},
        {"key": "age", "type": "number", "title": "How old are you?", "unit": "years", "min": 14, "max": 90},
        {"key": "height_cm", "type": "number", "title": "How tall are you?", "unit": "cm", "min": 120, "max": 230},
        {"key": "weight_kg", "type": "number", "title": "What is your weight now?", "unit": "kg", "min": 30, "max": 250},
        {"key": "target_kg", "type": "number", "title": "Do you have a target weight?", "unit": "kg", "min": 30, "max": 250, "optional": True},
        {"key": "conditions", "type": "many", "title": "Do you have any of these?", "help": "Your plan will leave out exercises that could hurt you.", "options": _options(CONDITIONS)},
        {"key": "screening", "type": "many", "title": "Has any of this happened to you?", "help": "Please be honest. This keeps you safe.", "options": _options(SCREENING)},
        {"key": "doctor_agreed", "type": "yesno", "title": "Has your doctor agreed that you may exercise?", "only_if_medical": True,
         "medical": [k for k, c in CONDITIONS.items() if c.needs_doctor]},
        {"key": "level", "type": "one", "title": "How much experience do you have?", "options": _options(LEVELS)},
        {"key": "place", "type": "one", "title": "Where will you train?", "options": _options(PLACES)},
        {"key": "days", "type": "days", "title": "Which days can you train?", "help": "Choose 2 to 6 days.", "min": 2, "max": 6,
         "options": [{"value": i, "label": d[:3]} for i, d in enumerate(DAYS)]},
        {"key": "minutes", "type": "one", "title": "How long can one session be?", "options": [{"value": m, "label": f"{m} minutes"} for m in MINUTES]},
        {"key": "activity", "type": "one", "title": "How active is your day without training?", "options": _options(ACTIVITY)},
        {"key": "diet", "type": "one", "title": "What do you eat?", "options": _options(DIETS)},
        {"key": "allergies", "type": "many", "title": "Any food allergy?", "options": _options(ALLERGIES)},
        {"key": "ramadan", "type": "yesno", "title": "Are you fasting (Ramadan) now?"},
    ]
