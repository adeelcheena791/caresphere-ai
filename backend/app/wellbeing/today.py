"""Everything for the "Today" view of My Health, read from the user's own data.
It never diagnoses: it repeats the user's numbers and points to a doctor."""
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..assistant.handlers.wellbeing import recent_readings
from ..models import DailyCheckin, Medication, MedicationLog
from . import readings
from .medicines import local_ingredients, shared_ingredients

WATCH = {"raised", "high", "low"}


def active_on(m: Medication, day: str) -> bool:
    return (not m.start_date or m.start_date <= day) and (not m.end_date or day <= m.end_date)


def tiles(db: Session, user_id: str) -> list[dict]:
    """The latest reading of each kind, with the change since the one before."""
    out = []
    for kind, spec in readings.KINDS.items():
        rows = recent_readings(db, user_id, kind, 2)
        if not rows:
            continue
        last = rows[-1]
        data = {"kind": kind, "value": last.value, "value2": last.value2, "unit": last.unit}
        change = round(last.value - rows[0].value, 1) if len(rows) == 2 else None
        out.append({**data, "name": spec.names["en"].capitalize(), "show": readings.show(data),
                    "level": readings.level(data), "measured_at": last.measured_at, "change": change})
    return out


def adherence(db: Session, meds: list[Medication], today: date, clock: str, days: int = 7) -> dict:
    """Doses taken out of doses planned, per day, for the last `days` days."""
    first = (today - timedelta(days=days - 1)).isoformat()
    logs = {(x.medication_id, x.day, x.time): x.status for x in db.scalars(select(MedicationLog).where(
        MedicationLog.medication_id.in_([m.id for m in meds]), MedicationLog.day >= first))} if meds else {}
    per_day = []
    for n in range(days - 1, -1, -1):
        day = (today - timedelta(days=n)).isoformat()
        planned = [(m.id, t) for m in meds if active_on(m, day) and m.created_at.date().isoformat() <= day
                   for t in m.times if n or t <= clock]
        taken = sum(logs.get((mid, day, t)) == "taken" for mid, t in planned)
        per_day.append({"day": day, "planned": len(planned), "taken": taken})
    planned = sum(d["planned"] for d in per_day)
    return {"days": per_day, "percent": round(100 * sum(d["taken"] for d in per_day) / planned) if planned else None}


def streak(days_with_checkin: set[str], today: date) -> int:
    """Days in a row with a check-in, ending today (or yesterday, if today is not done yet)."""
    day = today if today.isoformat() in days_with_checkin else today - timedelta(days=1)
    count = 0
    while day.isoformat() in days_with_checkin:
        count, day = count + 1, day - timedelta(days=1)
    return count


def checkin_dict(row: DailyCheckin | None) -> dict | None:
    if not row:
        return None
    return {k: getattr(row, k) for k in ("day", "mood", "sleep_hours", "water_glasses", "steps", "pain", "symptoms", "note")}


def alerts(cards: list[dict], doses: list[dict], meds: list[Medication], days: list[dict]) -> list[dict]:
    """Short notes, most important first. Words are plain; no diagnosis."""
    out = []
    for t in cards:
        recent = (datetime.now(t["measured_at"].tzinfo) - t["measured_at"]).days <= 7 if t["measured_at"].tzinfo else True
        if t["level"].startswith("urgent") and recent:
            out.append({"level": "bad", "text": f"Your last {t['name'].lower()} was {t['show']}. If you feel unwell, "
                                                "get medical help now. Otherwise measure again and call your doctor today."})
        elif t["level"] in WATCH and recent:
            out.append({"level": "warn", "text": f"Your last {t['name'].lower()} ({t['show']}) was outside the usual range. "
                                                 "Measure again after resting, and tell your doctor if it stays this way."})
    for same in shared_ingredients([(m.name, m.ingredients or local_ingredients(m.name)) for m in meds]):
        out.append({"level": "bad", "text": f"{' and '.join(same['medicines'])} both contain {same['ingredient']}. "
                                            "Taking both can mean too much of it. Ask your doctor or pharmacist before taking them together."})
    late = [d for d in doses if d["status"] == "missed_or_due"]
    if late:
        out.append({"level": "warn", "text": f"{len(late)} dose{'s' if len(late) > 1 else ''} from earlier today "
                                             f"{'are' if len(late) > 1 else 'is'} not marked yet ({', '.join(sorted({d['name'] for d in late}))}). "
                                             "If you missed one, do not take two together: check the leaflet or ask your pharmacist."})
    sleep = [d["sleep_hours"] for d in days[-5:] if d.get("sleep_hours") is not None]
    if len(sleep) >= 3 and sum(sleep) / len(sleep) < 6:
        out.append({"level": "info", "text": f"You slept about {sum(sleep) / len(sleep):.1f} hours a night lately. "
                                             "Most adults need 7 to 9. A fixed bedtime and no screens in bed help."})
    water = [d["water_glasses"] for d in days[-3:] if d.get("water_glasses") is not None]
    if len(water) >= 2 and max(water) < 5:
        out.append({"level": "info", "text": "You drank fewer than 5 glasses of water a day lately. "
                                             "Unless your doctor limits water, aim for about 8."})
    order = {"bad": 0, "warn": 1, "info": 2}
    return sorted(out, key=lambda a: order[a["level"]])
