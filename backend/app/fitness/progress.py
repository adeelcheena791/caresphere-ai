"""What the workout diary and the weight readings say about the next step."""
from datetime import date, datetime, timedelta


def next_steps(plan: dict, logs: list[dict]) -> dict[str, dict]:
    """For every exercise done before: the last result and what to do next.
    `logs` is newest first."""
    targets = {e["id"]: e for d in plan["week"] for e in d["exercises"]}
    result = {}
    for log in logs:
        for done in log["exercises"]:
            target = targets.get(done["id"])
            if not target or done["id"] in result or not done["sets"]:
                continue
            low, high = target["reps"] or target["seconds"]
            reps, weight = [s["reps"] for s in done["sets"]], max(s["weight"] for s in done["sets"])
            full = len(reps) >= target["sets"]
            if log["feeling"] == "pain":
                tip, suggested = "You felt pain last time. Go lighter or swap this exercise.", round(weight * 0.8 * 2) / 2
            elif full and min(reps) >= high and log["feeling"] != "hard":
                step = 2.5 if weight < 60 else 5
                tip, suggested = "Great, you reached the top number in every set. Add a little weight." if weight else "Great. Choose a harder version or slow down the movement.", weight + step if weight else 0
            elif min(reps) < low and weight:
                tip, suggested = "Use a little less weight, so every set reaches the lower number.", max(0, round(weight * 0.9 * 2) / 2)
            else:
                tip, suggested = "Keep this weight and try one more repetition." if weight else "Try one more repetition in every set.", weight
            result[done["id"]] = {"last_day": log["day"], "last": done["sets"], "tip": tip, "weight": suggested}
    return result


def streak(plan: dict, logs: list[dict], today: date) -> dict:
    """Workouts this week, and how many weeks in a row were finished."""
    planned = sum(not d["rest"] for d in plan["week"])
    days = {date.fromisoformat(x["day"]) for x in logs}
    monday = today - timedelta(days=today.weekday())

    def done(start):
        return sum(start <= d < start + timedelta(days=7) for d in days)

    weeks = 1 if done(monday) >= planned else 0
    start = monday - timedelta(days=7)
    while done(start) >= planned:
        weeks, start = weeks + 1, start - timedelta(days=7)
    return {"this_week": done(monday), "planned": planned, "weeks": weeks, "total": len(days)}


def weight_review(plan: dict, weights: list[tuple[datetime, float]]) -> dict | None:
    """Compare the weight change with the plan after at least two weeks."""
    points = [{"day": when.date().isoformat(), "kg": value} for when, value in weights]
    wanted = plan["analysis"].get("weekly_change_kg")
    recent = [w for w in weights if weights and w[0] >= weights[-1][0] - timedelta(days=35)]
    if wanted is None or len(recent) < 2 or (recent[-1][0] - recent[0][0]).days < 14:
        return {"points": points, "text": ""} if points else None
    pace = (recent[-1][1] - recent[0][1]) / ((recent[-1][0] - recent[0][0]).days / 7)
    if wanted > 0.05 and pace < wanted * 0.4:
        text = "Your weight is rising slower than planned. Add one snack a day, for example milk with dates or a handful of nuts."
    elif wanted > 0.05 and pace > wanted * 2 + 0.2:
        text = "Your weight is rising faster than planned. Leave out one roti or one snack a day."
    elif wanted < -0.05 and pace > wanted * 0.4:
        text = "Your weight is falling slower than planned. Check oil, sweet drinks and snacks, and add a 20-minute walk."
    elif wanted < -0.05 and pace < wanted * 2 - 0.2:
        text = "Your weight is falling too fast. Eat a little more, and see a doctor if you are not trying to lose this much."
    else:
        text = "Your weight is moving as planned. Keep going."
    return {"points": points, "pace": round(pace, 2), "text": text}
