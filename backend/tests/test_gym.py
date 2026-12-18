"""Gym coach: safe plans for very different people, diary, guides and chat."""
import itertools
from datetime import date, datetime, timedelta, timezone

import pytest

from app.fitness.exercises import MACHINES, POOL, describe, library
from app.fitness.food import FOODS, MEALS, SWAP
from app.fitness.planner import make_plan
from app.fitness.progress import next_steps, streak, weight_review
from app.fitness.rules import CONDITIONS, DIETS, GOALS, PLACES
from tests.helpers import ask, new_user

PERSON = dict(goal="muscle", sex="male", age=22, height_cm=175, weight_kg=68, target_kg=75, conditions=[], screening=[], doctor_agreed=False,
              level="beginner", place="gym", days=[0, 1, 3, 4], minutes=60, activity="light", diet="everything", allergies=[], ramadan=False)
STRAINS: dict[str, set] = {}
for _moves in POOL.values():
    for _m in _moves:
        STRAINS.setdefault(_m.id, set()).update(_m.avoid)


def plan(**changes):
    return make_plan({**PERSON, **changes})


def training(p):
    return [d for d in p["week"] if not d["rest"]]


def foods(p):
    return {i["food"] for d in p["food"]["week"] for m in d["meals"] for i in m["items"]}


def test_every_entry_points_to_real_data():
    assert all(m.id in library() for moves in POOL.values() for m in moves)
    assert all(e in library() for m in MACHINES for e in m.exercises)
    used = {f for meals in MEALS.values() for _, items in meals for i in items.split() for f in i.split("|")} | {f for s in SWAP.values() for f in s.split("|")}
    assert used <= set(FOODS)


def test_two_muscle_groups_each_day():
    p = plan()
    assert [d["title"] for d in training(p)] == ["Chest + Triceps", "Back + Biceps", "Legs + Calves", "Shoulders + Abs"]
    assert [d["day"] for d in training(p)] == [0, 1, 3, 4]
    assert all(5 <= len(d["exercises"]) <= 7 and d["minutes"] <= 65 and d["cardio"] and d["stretch"] for d in training(p))


@pytest.mark.parametrize("condition", list(CONDITIONS))
def test_no_plan_contains_an_exercise_that_hurts(condition):
    banned = set(CONDITIONS[condition].avoid)
    for place, days, level in itertools.product(PLACES, ([0, 3], [0, 2, 4], [0, 1, 2, 3, 4, 5]), ("beginner", "experienced")):
        p = plan(conditions=[condition], doctor_agreed=True, place=place, days=days, level=level, sex="female", goal="fit")
        for d in training(p):
            assert len(d["exercises"]) >= 3
            for e in [*d["exercises"], d["cardio"]]:
                for i in (e["id"], *e["swaps"]):
                    assert not banned & STRAINS[i], (condition, i)


def test_doctor_comes_first():
    for changes in ({"screening": ["chest_pain"]}, {"conditions": ["heart"]}, {"screening": ["told_no"], "doctor_agreed": True}, {"blood_pressure_high": True, "doctor_agreed": True}):
        p = plan(**changes)
        assert p["status"] == "doctor_first" and p["doctor_reasons"]
        assert all(d["title"] == "Gentle movement" for d in training(p))
    assert plan(conditions=["heart"], doctor_agreed=True)["status"] == "ready"


def test_goals_that_would_harm_are_changed():
    assert plan(goal="lose", weight_kg=55)["analysis"]["goal"] == "fit"
    assert plan(goal="lose", sex="female", weight_kg=80, conditions=["pregnancy"], doctor_agreed=True)["analysis"]["goal"] == "fit"
    assert plan(goal="gain", weight_kg=100)["analysis"]["goal"] == "fit"
    young = plan(goal="lose", age=15)
    assert "food" not in young and "energy_target" not in young["analysis"] and young["analysis"]["goal"] == "fit"
    moved = plan(goal="lose", weight_kg=90, target_kg=40)["analysis"]
    assert moved["target_kg"] == moved["healthy_weight_kg"][0] and moved["notes"]


def test_energy_is_never_too_low():
    for sex, age, weight in itertools.product(("male", "female"), (20, 45, 80), (50, 70, 120)):
        a = plan(goal="lose", sex=sex, age=age, weight_kg=weight)["analysis"]
        assert a["energy_target"] >= (1500 if sex == "male" else 1200)
        assert a["weekly_change_kg"] >= -0.8


def test_food_follows_the_target():
    for goal, diet in itertools.product(GOALS, DIETS):
        p = plan(goal=goal, diet=diet, weight_kg=75)
        target, days = p["analysis"]["energy_target"], p["food"]["week"]
        assert abs(sum(d["kcal"] for d in days) / 7 - target) < target * 0.06, (goal, diet)


def test_food_respects_diet_allergy_and_illness():
    def contains(p, word):
        return [f.name for f in FOODS.values() if f.name in foods(p) and word in f.contains.split()]
    vegan = plan(diet="vegan", allergies=["soy", "nuts", "wheat"])
    assert not any(contains(vegan, w) for w in ("meat", "fish", "egg", "milk", "soy", "nuts", "wheat"))
    assert not contains(plan(conditions=["diabetes"]), "sweet") and not contains(plan(conditions=["diabetes"]), "white")
    kidney = plan(conditions=["kidney"], doctor_agreed=True)
    assert "food" not in kidney and "protein_g" not in kidney["analysis"]
    heart = plan(conditions=["heart"], doctor_agreed=True)
    assert heart["analysis"]["water_l"] is None


def test_ramadan_meals():
    p = plan(ramadan=True)
    assert [m["meal"] for m in p["food"]["week"][0]["meals"]] == ["Opening the fast", "Iftar meal", "Late meal", "Suhoor"] and "iftar" in p["training_time"]


# ---------- progress ----------
def test_next_weight():
    p = plan()
    e = p["week"][0]["exercises"][0]["id"]

    def step(sets, feeling="good"):
        return next_steps(p, [{"day": "2026-01-05", "feeling": feeling, "exercises": [{"id": e, "sets": [{"reps": r, "weight": w} for r, w in sets]}]}])[e]["weight"]
    assert step([(12, 40)] * 3) == 42.5 and step([(10, 40)] * 3) == 40
    assert step([(5, 40)] * 3) == 36 and step([(12, 40)] * 3, "pain") == 32


def test_streak_counts_full_weeks():
    p, monday = plan(), date(2026, 3, 2)
    logs = [{"day": (monday + timedelta(days=d)).isoformat()} for d in (0, 1, 3, 4, 7, 8, 10, 11, 14)]
    assert streak(p, logs, date(2026, 3, 17)) == {"this_week": 1, "planned": 4, "weeks": 2, "total": 9}


def test_weight_review_needs_two_weeks():
    p, now = plan(goal="gain"), datetime(2026, 3, 1, tzinfo=timezone.utc)
    assert weight_review(p, [(now, 68), (now + timedelta(days=5), 70)])["text"] == ""
    assert "slower" in weight_review(p, [(now, 68), (now + timedelta(days=21), 68)])["text"]


# ---------- API ----------
def test_full_journey(client):
    headers, *_ = new_user(client)
    first = client.get("/fitness/interview", headers=headers).json()
    assert len(first["questions"]) == 17 and first["answers"] == {}
    assert client.get("/fitness/plan", headers=headers).json() == {"plan": None}
    made = client.post("/fitness/plan", json=PERSON, headers=headers)
    assert made.status_code == 201, made.text
    made = made.json()
    e = made["plan"]["week"][0]["exercises"][0]
    assert len(made["exercises"][e["id"]]["images"]) == 2 and made["exercises"][e["id"]]["steps"]
    assert client.get("/fitness/interview", headers=headers).json()["answers"]["weight_kg"] == 68

    swapped = client.put("/fitness/plan/swap", json={"day": 0, "old": e["id"], "new": e["swaps"][0]}, headers=headers).json()
    assert swapped["plan"]["week"][0]["exercises"][0]["id"] == e["swaps"][0]
    assert client.put("/fitness/plan/swap", json={"day": 0, "old": e["swaps"][0], "new": "Barbell_Squat"}, headers=headers).status_code == 422

    done = {"day": date.today().isoformat(), "title": "Chest", "minutes": 50, "exercises": [{"id": e["swaps"][0], "sets": [{"reps": 12, "weight": 20}] * 3}]}
    assert client.post("/fitness/workouts", json=done, headers=headers).status_code == 201
    again = client.post("/fitness/workouts", json={**done, "feeling": "pain"}, headers=headers).json()
    assert "pain" in again["warning"]
    now = client.get("/fitness/plan", headers=headers).json()
    assert len(now["workouts"]) == 1 and now["next"][e["swaps"][0]]["weight"] == 16
    exported = client.get("/account/export", headers=headers).json()
    assert len(exported["gym_plan"]) == 1 and len(exported["workouts"]) == 1

    other, *_ = new_user(client)
    assert client.get("/fitness/plan", headers=other).json() == {"plan": None}
    assert client.delete(f"/fitness/workouts/{again['id']}", headers=other).status_code == 404
    assert client.delete("/fitness/plan", headers=headers).status_code == 200


@pytest.mark.parametrize("bad", [{"goal": "x"}, {"days": [1]}, {"days": [1, 1]}, {"age": 8}, {"weight_kg": 30, "height_cm": 220}, {"conditions": ["none"]}, {"days": [0, 9]}])
def test_wrong_answers_are_refused(client, bad):
    headers, *_ = new_user(client)
    assert client.post("/fitness/plan", json={**PERSON, **bad}, headers=headers).status_code == 422


def test_guides_need_sign_in_and_can_be_searched(client):
    assert client.get("/fitness/machines").status_code == 401
    headers, *_ = new_user(client)
    assert len(client.get("/fitness/machines", headers=headers).json()["machines"]) == len(MACHINES)
    found = client.get("/fitness/exercises?q=press&muscle=chest&equipment=machine", headers=headers).json()
    assert found["total"] > 3 and all("chest" in x["muscles"] for x in found["exercises"])
    assert describe("Leg_Press")["machine"] == "leg_press"


def test_chat_coach(client):
    headers, *_ = new_user(client)
    assert ask(client, headers, "make me a gym plan")["link"] == "/gym"
    assert "Gym Coach" in ask(client, headers, "mujhe gym ka plan bana do")["answer"]
    guide = ask(client, headers, "how to use the lat pulldown machine")
    assert "Set up" in guide["answer"] and len(guide["images"]) == 2
    assert "Chest press" in ask(client, headers, "which machine is for chest?")["answer"]
    client.post("/fitness/plan", json={**PERSON, "days": [0, 1, 2, 3, 4, 5]}, headers=headers)
    today = ask(client, headers, "what is my workout today?")["answer"]
    assert "rest day" in today or "Warm up" in today


def test_chat_coach_leaves_health_questions_alone(client):
    headers, *_ = new_user(client)
    for q in ("I have back pain", "how to use an inhaler", "I have muscle weakness in my legs"):
        assert ask(client, headers, q)["mode"] != "gym", q
