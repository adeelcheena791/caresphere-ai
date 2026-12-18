"""Personal health tools: readings, medicine schedule, calculators, report
explainer, interaction check and a summary to take to the doctor."""
import asyncio
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, field_validator, model_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import integrations
from ..assistant.handlers.wellbeing import recent_readings
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import current_user
from ..models import DailyCheckin, FitnessPlan, HealthReading, Medication, MedicationLog, User
from ..wellbeing import environment, labs, readings, today as today_view, weather as weather_view
from ..wellbeing.medicines import canonical, local_ingredients, local_suggestions

router = APIRouter(prefix="/wellbeing", tags=["wellbeing"])
NOTE = "General information only. Not a diagnosis. Please review it with a doctor."
MAX_MEDICINES = 100


# ---------- readings ----------
class ReadingIn(ApiModel):
    kind: Literal["blood_pressure", "blood_sugar", "weight", "heart_rate", "temperature", "oxygen"]
    value: float
    value2: float | None = None
    unit: Literal["", "mg/dL", "mmol/L", "kg", "lb", "C", "F"] = ""
    note: str = Field(default="", max_length=300)
    measured_at: datetime | None = None

    def standard(self) -> dict:
        value = self.value
        if self.unit == "mmol/L" and self.kind == "blood_sugar":
            value = round(value * 18.016)
        elif self.unit == "lb" and self.kind == "weight":
            value = round(value * 0.4536, 1)
        elif self.unit == "F" and self.kind == "temperature":
            value = round((value - 32) * 5 / 9, 1)
        return readings.make_reading(self.kind, value, self.value2)


def _reading(row: HealthReading) -> dict:
    data = {"kind": row.kind, "value": row.value, "value2": row.value2, "unit": row.unit}
    return {"id": row.id, **data, "level": readings.level(data), "note": row.note, "measured_at": row.measured_at}


@router.post("/readings", status_code=201)
def add_reading(data: ReadingIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    when = data.measured_at or now
    when = when if when.tzinfo else when.replace(tzinfo=timezone.utc)
    if when > now + timedelta(minutes=5):
        raise HTTPException(422, "The reading time cannot be in the future")
    try:
        values = data.standard()
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    row = HealthReading(user_id=user.id, note=data.note, measured_at=when, **values)
    db.add(row)
    db.commit()
    return {**_reading(row), "info": NOTE}


@router.get("/readings")
def list_readings(kind: str = "", limit: int = Query(default=100, ge=1, le=500),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(HealthReading).where(HealthReading.user_id == user.id)
    if kind:
        q = q.where(HealthReading.kind == kind)
    return {"readings": [_reading(r) for r in db.scalars(q.order_by(HealthReading.measured_at.desc()).limit(limit))]}


@router.get("/readings/{kind}/trend")
def reading_trend(kind: str, limit: int = Query(default=30, ge=2, le=365),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    if kind not in readings.KINDS:
        raise HTTPException(404, "Unknown reading type")
    rows = recent_readings(db, user.id, kind, limit)
    second = [r.value2 for r in rows if r.value2 is not None]
    return {"kind": kind, "unit": readings.KINDS[kind].unit, "summary": readings.trend([r.value for r in rows]),
            "summary_lower_number": readings.trend(second), "points": [_reading(r) for r in rows], "info": NOTE}


@router.delete("/readings/{reading_id}")
def delete_reading(reading_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(HealthReading, reading_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Reading not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


# ---------- medicine schedule ----------
class MedicationIn(ApiModel):
    """The user's own prescription, in their own words. Nothing is suggested."""
    name: str = Field(min_length=1, max_length=160)
    instructions: str = Field(default="", max_length=300)
    times: list[str] = Field(default=[], max_length=12)
    start_date: date | None = None
    end_date: date | None = None

    @field_validator("times")
    @classmethod
    def clock_times(cls, values: list[str]) -> list[str]:
        try:
            return sorted({datetime.strptime(v, "%H:%M").strftime("%H:%M") for v in values})
        except ValueError:
            raise ValueError("Use 24-hour times such as 08:00")

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("The end date is before the start date")
        return self

    def columns(self) -> dict:
        return {"name": self.name.strip(), "instructions": self.instructions, "times": self.times,
                "start_date": str(self.start_date or ""), "end_date": str(self.end_date or "")}


class DoseIn(ApiModel):
    day: date
    time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    status: Literal["taken", "skipped"] = "taken"


def _medication(row: Medication) -> dict:
    return {"id": row.id, "name": row.name, "instructions": row.instructions, "times": row.times,
            "start_date": row.start_date, "end_date": row.end_date,
            "ingredients": row.ingredients or local_ingredients(row.name)}


def _own_medication(db: Session, user: User, medication_id: str) -> Medication:
    row = db.get(Medication, medication_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Medicine not found")
    return row


def _medications(db: Session, user_id: str) -> list[Medication]:
    return list(db.scalars(select(Medication).where(Medication.user_id == user_id).order_by(Medication.name)))


async def find_ingredients(name: str) -> list[str]:
    """What a medicine contains: our own list first, then RxNorm. Empty when unknown or offline."""
    known = local_ingredients(name)
    if known:
        return known
    try:
        async with asyncio.timeout(8):
            matches = await integrations.rxnav_match(name)
            parts = await integrations.rxnav_ingredients(matches[0]["rxcui"]) if matches else []
    except Exception:  # unknown or offline: the user can still save it
        return []
    return sorted({part for p in parts for part in canonical(p).split(" and ")})


def _ingredients(name: str) -> list[str]:
    return anyio.from_thread.run(find_ingredients, name)


@router.get("/medicines/lookup")
async def medicine_lookup(q: str = Query(min_length=2, max_length=60), user: User = Depends(current_user)):
    """Names to choose from while typing, and what the best match contains."""
    names = local_suggestions(q)
    try:
        async with asyncio.timeout(6):
            names += [m["name"] for m in await integrations.rxnav_match(q)]
    except Exception:
        pass
    names = list(dict.fromkeys(n.strip() for n in names if n.strip()))[:8]
    contains = await find_ingredients(names[0] if names else q) if names or len(q) >= 3 else []
    return {"names": names, "contains": contains, "for": names[0] if names else q,
            "source": integrations.RXNAV_SOURCE}


@router.get("/medications")
def list_medications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"medications": [_medication(m) for m in _medications(db, user.id)]}


@router.post("/medications", status_code=201)
def add_medication(data: MedicationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    count = db.scalar(select(func.count(Medication.id)).where(Medication.user_id == user.id)) or 0
    if count >= MAX_MEDICINES:
        raise HTTPException(409, "The medicine list is full. Remove one first.")
    row = Medication(user_id=user.id, ingredients=_ingredients(data.name), **data.columns())
    db.add(row)
    db.commit()
    return _medication(row)


@router.put("/medications/{medication_id}")
def replace_medication(medication_id: str, data: MedicationIn, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    row = _own_medication(db, user, medication_id)
    if data.name.strip() != row.name:
        row.ingredients = _ingredients(data.name)
    for key, value in data.columns().items():
        setattr(row, key, value)
    db.commit()
    return _medication(row)


@router.delete("/medications/{medication_id}")
def delete_medication(medication_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_own_medication(db, user, medication_id))
    db.commit()
    return {"status": "deleted"}


def _now_in(tz: str) -> datetime:
    try:
        return datetime.now(ZoneInfo(tz))
    except Exception:
        raise HTTPException(422, "Unknown time zone")


def doses_today(db: Session, user: User, now: datetime, meds: list[Medication] | None = None) -> dict:
    day, clock = now.date().isoformat(), now.strftime("%H:%M")
    due = [m for m in (meds if meds is not None else _medications(db, user.id)) if today_view.active_on(m, day)]
    logged = {(x.medication_id, x.time): x.status for x in db.scalars(
        select(MedicationLog).where(MedicationLog.day == day, MedicationLog.medication_id.in_([m.id for m in due])))}
    doses = sorted(({"medication_id": m.id, "name": m.name, "instructions": m.instructions, "time": t,
                     "status": logged.get((m.id, t)) or ("missed_or_due" if t <= clock else "upcoming")}
                    for m in due for t in m.times), key=lambda d: (d["time"], d["name"]))
    return {"day": day, "now": clock, "doses": doses, "taken": sum(d["status"] == "taken" for d in doses),
            "total": len(doses)}


@router.get("/medications/today")
def todays_medicines(tz: str = Query(default="Asia/Karachi", max_length=60), user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    """Today's doses in the user's own time zone, with what was already taken."""
    return doses_today(db, user, _now_in(tz))


@router.post("/medications/{medication_id}/log")
def log_dose(medication_id: str, data: DoseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    medicine = _own_medication(db, user, medication_id)
    if data.time not in medicine.times:
        raise HTTPException(422, "This medicine has no dose at that time")
    slot = select(MedicationLog).where(MedicationLog.medication_id == medicine.id,
                                       MedicationLog.day == str(data.day), MedicationLog.time == data.time)
    row = db.scalar(slot)
    try:
        if not row:
            db.add(MedicationLog(medication_id=medicine.id, day=str(data.day), time=data.time, status=data.status))
        else:
            row.status = data.status
        db.commit()
    except IntegrityError:  # tapped twice at the same moment
        db.rollback()
        db.scalar(slot).status = data.status
        db.commit()
    return {"status": data.status, "day": data.day, "time": data.time}


# ---------- daily check-in ----------
SYMPTOMS = ["headache", "fever", "cough", "tiredness", "stomach upset", "dizziness", "body pain", "shortness of breath",
            "sore throat", "low mood", "anxiety", "poor appetite"]


class CheckinIn(ApiModel):
    mood: int | None = Field(default=None, ge=1, le=5)
    sleep_hours: float | None = Field(default=None, ge=0, le=16)
    water_glasses: int | None = Field(default=None, ge=0, le=30)
    steps: int | None = Field(default=None, ge=0, le=100_000)
    pain: int | None = Field(default=None, ge=0, le=10)
    symptoms: list[str] = Field(default=[], max_length=12)
    note: str = Field(default="", max_length=300)

    @field_validator("symptoms")
    @classmethod
    def short_words(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(v.strip().lower()[:40] for v in values if v.strip()))


def _checkins(db: Session, user_id: str, since: str) -> list[DailyCheckin]:
    return list(db.scalars(select(DailyCheckin).where(DailyCheckin.user_id == user_id, DailyCheckin.day >= since)
                           .order_by(DailyCheckin.day)))


@router.put("/checkins/{day}")
def save_checkin(day: date, data: CheckinIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Saves how the day went. Fields left out stay empty; saving again replaces the day."""
    if not date.today() - timedelta(days=60) <= day <= date.today() + timedelta(days=1):
        raise HTTPException(422, "Choose a day in the last two months")
    where = (DailyCheckin.user_id == user.id, DailyCheckin.day == day.isoformat())
    row = db.scalar(select(DailyCheckin).where(*where))
    try:
        if not row:
            row = DailyCheckin(user_id=user.id, day=day.isoformat())
            db.add(row)
        for key, value in data.model_dump().items():
            setattr(row, key, value)
        db.commit()
    except IntegrityError:  # saved twice at the same moment
        db.rollback()
        row = db.scalar(select(DailyCheckin).where(*where))
        for key, value in data.model_dump().items():
            setattr(row, key, value)
        db.commit()
    return today_view.checkin_dict(row)


@router.get("/checkins")
def list_checkins(days: int = Query(default=30, ge=1, le=366), user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    since = (date.today() - timedelta(days=days)).isoformat()
    return {"checkins": [today_view.checkin_dict(r) for r in _checkins(db, user.id, since)], "symptoms": SYMPTOMS}


# ---------- today ----------
@router.get("/overview")
def overview(tz: str = Query(default="Asia/Karachi", max_length=60), user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """The "Today" view: latest readings, medicines, the day's check-in and short notes."""
    now = _now_in(tz)
    meds = _medications(db, user.id)
    doses = doses_today(db, user, now, meds)
    recent = [today_view.checkin_dict(r) for r in _checkins(db, user.id, (now.date() - timedelta(days=60)).isoformat())]
    cards = today_view.tiles(db, user.id)
    return {"day": doses["day"], "readings": cards, "medicines": doses,
            "adherence": today_view.adherence(db, meds, now.date(), doses["now"]),
            "checkin": next((c for c in recent if c["day"] == doses["day"]), None),
            "streak": today_view.streak({c["day"] for c in recent}, now.date()),
            "week": recent[-7:], "alerts": today_view.alerts(cards, doses["doses"], meds, recent),
            "symptoms": SYMPTOMS, "info": NOTE}


@router.get("/environment")
async def todays_environment(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180),
                             user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Air, heat and sun today near the user, with advice. The place is rounded and not saved."""
    try:
        env = await integrations.environment_today(lat, lon)
    except Exception:
        raise HTTPException(503, "Air and weather information is not available right now. Please try later.")
    answers = (await anyio.to_thread.run_sync(lambda: db.scalar(
        select(FitnessPlan.answers).where(FitnessPlan.user_id == user.id)))) or {}
    age = answers.get("age") if isinstance(answers.get("age"), int) else None
    return {**env, "cards": environment.advice(env, answers.get("conditions") or [], age), "info": NOTE}


@router.get("/weather")
async def weather_week(lat: float = Query(ge=-90, le=90), lon: float = Query(ge=-180, le=180),
                       user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Now, 24 hours and 7 days of weather and air near the user, with what it
    means for their health. The place is rounded to about 1 km and not saved."""
    try:
        raw = await integrations.weather_week(lat, lon)
    except Exception:
        raise HTTPException(503, "Weather information is not available right now. Please try later.")

    def mine():
        answers = db.scalar(select(FitnessPlan.answers).where(FitnessPlan.user_id == user.id)) or {}
        meds = db.scalar(select(func.count()).select_from(Medication).where(Medication.user_id == user.id)) or 0
        return answers, meds
    answers, meds = await anyio.to_thread.run_sync(mine)
    age = answers.get("age") if isinstance(answers.get("age"), int) else None
    view = weather_view.build(raw, answers.get("conditions") or [], age, meds > 0)
    day = view["days"][0]["day"] if view["days"] else None
    if day:  # how much water was already noted in today's check-in
        row = await anyio.to_thread.run_sync(lambda: db.scalar(
            select(DailyCheckin.water_glasses).where(DailyCheckin.user_id == user.id, DailyCheckin.day == day)))
        view["water"]["logged"] = row
    return {**view, "stale": bool(raw.get("stale")), "info": NOTE}


@router.get("/places")
async def find_places(q: str = Query(min_length=2, max_length=60), user: User = Depends(current_user)):
    """Find a town or city, for people who prefer not to share their location."""
    try:
        return {"places": await integrations.find_places(q.strip())}
    except Exception:
        raise HTTPException(503, "Place search is not available right now. Please try later.")


# ---------- checks and calculators ----------
class InteractionIn(ApiModel):
    medicines: list[str] = Field(min_length=2, max_length=5)

    @field_validator("medicines")
    @classmethod
    def clean(cls, values: list[str]) -> list[str]:
        names = list(dict.fromkeys(canonical(v[:80]) for v in values if v.strip()))
        if len(names) < 2 or not all(names):
            raise ValueError("Send at least two different medicines")
        return names


@router.post("/interactions")
async def check_interactions(data: InteractionIn, user: User = Depends(current_user)):
    """What official labels say about taking these medicines together."""
    names, pairs, failed = data.medicines, [], False
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            try:
                pairs.append(await integrations.label_interaction(first, second))
            except Exception:
                failed = True
    if failed and not pairs:
        raise HTTPException(503, "The medicine label service is not available now. Please ask a pharmacist.")
    return {"pairs": pairs, "complete": not failed and all(all(p["labels_found"]) for p in pairs),
            "info": "No result does not mean the combination is safe. Ask a doctor or pharmacist."}


class ReportIn(ApiModel):
    text: str = Field(min_length=3, max_length=10000)


@router.post("/labs/explain")
def explain_labs(data: ReportIn, user: User = Depends(current_user)):
    """Each value with its range. The text is not stored."""
    items = labs.read_report(data.text)
    return {"values": items, "urgent": [i["test"] for i in items if i["status"].startswith("urgent")],
            "outside_range": [i["test"] for i in items if i["status"] != "typical"], "info": NOTE}


class BodyIn(ApiModel):
    weight_kg: float = Field(ge=20, le=400)
    height_cm: float = Field(ge=100, le=250)
    age: int = Field(ge=18, le=110)  # the formulas and ranges are for adults
    sex: Literal["male", "female"]
    activity: Literal["low", "light", "moderate", "high"] = "light"


@router.post("/calculators/body")
def body_calculator(data: BodyIn, user: User = Depends(current_user)):
    return {"bmi": readings.bmi(data.weight_kg, data.height_cm),
            "energy": readings.daily_energy(data.weight_kg, data.height_cm, data.age, data.sex, data.activity),
            "info": "For adults who are not pregnant. " + NOTE}


# ---------- doctor visit summary ----------
def build_summary(db: Session, user: User) -> dict:
    trends = []
    for kind, spec in readings.KINDS.items():
        rows = recent_readings(db, user.id, kind)
        if rows:
            last = _reading(rows[-1])
            trends.append({"kind": kind, "name": spec.names["en"], "latest": readings.show(last),
                           "level": last["level"], "measured_at": last["measured_at"],
                           **{k: v for k, v in readings.trend([r.value for r in rows]).items() if k != "latest"}})
    return {"readings": trends, "medications": [_medication(m) for m in _medications(db, user.id)]}


@router.get("/summary")
def visit_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """One page to show a doctor: saved readings and current medicines."""
    data = build_summary(db, user)
    lines = [f"Health summary for {user.display_name or 'me'}, {date.today().isoformat()}", "", "Readings:"]
    lines += [f"- {r['name'].capitalize()}: latest {r['latest']}, average {r['average']:g}, "
              f"range {r['lowest']:g} to {r['highest']:g} ({r['count']} readings)" for r in data["readings"]] or ["- None saved"]
    lines += ["", "Medicines I take:"]
    lines += ["- " + ", ".join(x for x in (m["name"], m["instructions"], " ".join(m["times"]),
                                           f"contains {' and '.join(m['ingredients'])}" if m["ingredients"] else "") if x)
              for m in data["medications"]] or ["- None saved"]
    days = _checkins(db, user.id, (date.today() - timedelta(days=30)).isoformat())
    if days:
        def average(key):
            xs = [getattr(d, key) for d in days if getattr(d, key) is not None]
            return f"{sum(xs) / len(xs):.1f}" if xs else "not recorded"
        counts: dict[str, int] = {}
        for d in days:
            for s in d.symptoms or []:
                counts[s] = counts.get(s, 0) + 1
        lines += ["", f"Daily check-ins, last 30 days ({len(days)} days):",
                  f"- Mood {average('mood')} of 5, sleep {average('sleep_hours')} hours, pain {average('pain')} of 10"]
        if counts:
            lines.append("- Symptoms: " + ", ".join(f"{s} ({n} days)" for s, n in sorted(counts.items(), key=lambda x: -x[1])))
    return {**data, "text": "\n".join([*lines, "", "Entered by the patient. Not checked by a clinician."]), "info": NOTE}
