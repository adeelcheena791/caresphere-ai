"""Gym coach: the interview, the weekly plan, the workout diary and the guides."""
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import current_user
from ..fitness.exercises import MACHINES, SOURCE, describe, describe_machine, library
from ..fitness.planner import make_plan
from ..fitness.progress import next_steps, streak, weight_review
from ..fitness.rules import ACTIVITY, ALLERGIES, CONDITIONS, DIETS, GOALS, LEVELS, MINUTES, PLACES, SCREENING, interview
from ..models import FitnessPlan, HealthReading, User, WorkoutLog

router = APIRouter(prefix="/fitness", tags=["fitness"])
NOTE = "General fitness guidance, not medical advice. If you have a health condition, show this plan to your doctor first."


def _one_of(value, allowed, what: str):
    if value not in allowed:
        raise ValueError(f"Please choose one of the offered answers for: {what}")
    return value


class Answers(ApiModel):
    goal: str
    sex: Literal["male", "female"]
    age: int = Field(ge=14, le=90)
    height_cm: float = Field(ge=120, le=230)
    weight_kg: float = Field(ge=30, le=250)
    target_kg: float | None = Field(default=None, ge=30, le=250)
    conditions: list[str] = Field(default_factory=list, max_length=20)
    screening: list[str] = Field(default_factory=list, max_length=10)
    doctor_agreed: bool = False
    level: str = "beginner"
    place: str = "gym"
    days: list[int] = Field(min_length=2, max_length=6)
    minutes: int = 45
    activity: str = "light"
    diet: str = "everything"
    allergies: list[str] = Field(default_factory=list, max_length=10)
    ramadan: bool = False

    @model_validator(mode="after")
    def _known(self):
        for field, allowed in (("goal", GOALS), ("level", LEVELS), ("place", PLACES), ("activity", ACTIVITY), ("diet", DIETS), ("minutes", MINUTES)):
            _one_of(getattr(self, field), allowed, field)
        for field, allowed in (("conditions", CONDITIONS), ("screening", SCREENING), ("allergies", ALLERGIES), ("days", range(7))):
            values = list(dict.fromkeys(getattr(self, field)))
            for v in values:
                _one_of(v, allowed, field)
            setattr(self, field, values)
        if len(self.days) < 2:
            raise ValueError("Please choose at least 2 days")
        if not 12 <= self.weight_kg / (self.height_cm / 100) ** 2 <= 80:
            raise ValueError("Please check your height and weight, they do not fit together")
        if self.sex == "male" and "pregnancy" in self.conditions:
            raise ValueError("Please check the answers about sex and pregnancy")
        return self


class Swap(ApiModel):
    day: int = Field(ge=0, le=6)
    old: str = Field(max_length=120)
    new: str = Field(max_length=120)


class SetDone(ApiModel):
    reps: int = Field(ge=0, le=600)  # seconds for timed exercises
    weight: float = Field(default=0, ge=0, le=600)


class ExerciseDone(ApiModel):
    id: str = Field(max_length=120)
    sets: list[SetDone] = Field(max_length=12)


class WorkoutIn(ApiModel):
    day: date
    title: str = Field(default="", max_length=80)
    minutes: int = Field(default=0, ge=0, le=300)
    feeling: Literal["easy", "good", "hard", "pain"] = "good"
    exercises: list[ExerciseDone] = Field(max_length=20)
    note: str = Field(default="", max_length=300)

    @field_validator("exercises")
    @classmethod
    def _real(cls, value):
        if any(e.id not in library() for e in value):
            raise ValueError("Unknown exercise")
        return value


def _plan(db: Session, user_id: str) -> FitnessPlan | None:
    return db.scalar(select(FitnessPlan).where(FitnessPlan.user_id == user_id))


def _logs(db: Session, user_id: str, limit: int = 60) -> list[WorkoutLog]:
    """Newest first."""
    return list(db.scalars(select(WorkoutLog).where(WorkoutLog.user_id == user_id).order_by(WorkoutLog.day.desc()).limit(limit)))


def _weights(db: Session, user_id: str) -> list[tuple[datetime, float]]:
    rows = db.execute(select(HealthReading.measured_at, HealthReading.value)
                      .where(HealthReading.user_id == user_id, HealthReading.kind == "weight")
                      .order_by(HealthReading.measured_at.desc()).limit(60)).all()
    return [(when if when.tzinfo else when.replace(tzinfo=timezone.utc), value) for when, value in reversed(rows)]


def _pressure_is_high(db: Session, user_id: str) -> bool:
    last = db.scalar(select(HealthReading).where(
        HealthReading.user_id == user_id, HealthReading.kind == "blood_pressure",
        HealthReading.measured_at >= datetime.now(timezone.utc) - timedelta(days=30))
        .order_by(HealthReading.measured_at.desc()).limit(1))
    return bool(last and (last.value >= 180 or (last.value2 or 0) >= 110))


def _log(row: WorkoutLog) -> dict:
    return {"id": row.id, "day": row.day, "title": row.title, "minutes": row.minutes, "feeling": row.feeling, "exercises": row.exercises, "note": row.note}


def _ids(plan: dict) -> set[str]:
    found = set()
    for d in plan["week"]:
        if not d["rest"]:
            found |= {d["stretch"], *d["warmup"], d["cardio"]["id"], *d["cardio"]["swaps"]}
            for e in d["exercises"]:
                found |= {e["id"], *e["swaps"]}
    return found


def _show(db: Session, row: FitnessPlan | None, user_id: str) -> dict:
    if not row:
        return {"plan": None}
    logs = [_log(x) for x in _logs(db, user_id)]
    return {"plan": row.plan, "answers": row.answers, "created_at": row.updated_at, "exercises": {i: describe(i) for i in sorted(_ids(row.plan))},
            "workouts": logs, "next": next_steps(row.plan, logs), "streak": streak(row.plan, logs, date.today()),
            "weight": weight_review(row.plan, _weights(db, user_id)), "source": SOURCE, "info": NOTE}


@router.get("/interview")
def get_interview(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """The questions, with the last answers filled in."""
    row, weights = _plan(db, user.id), _weights(db, user.id)
    known = dict(row.answers) if row else {}
    if weights:
        known["weight_kg"] = weights[-1][1]
    return {"questions": interview(), "answers": known, "info": NOTE}


@router.post("/plan", status_code=201)
def create_plan(data: Answers, user: User = Depends(current_user), db: Session = Depends(get_db)):
    answers = data.model_dump()
    plan = make_plan({**answers, "blood_pressure_high": _pressure_is_high(db, user.id)})
    weights = _weights(db, user.id)
    if not weights or weights[-1][1] != data.weight_kg:
        db.add(HealthReading(user_id=user.id, kind="weight", value=data.weight_kg, unit="kg", note=""))
    row = _plan(db, user.id)
    if row:
        row.answers, row.plan = answers, plan
    else:
        db.add(FitnessPlan(user_id=user.id, answers=answers, plan=plan))
    try:
        db.commit()
    except IntegrityError:  # the button was pressed twice at the same moment
        db.rollback()
    return _show(db, _plan(db, user.id), user.id)


@router.get("/plan")
def get_plan(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _show(db, _plan(db, user.id), user.id)


@router.put("/plan/swap")
def swap_exercise(data: Swap, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Replace one exercise by one of its safe alternatives."""
    row = _plan(db, user.id)
    if not row:
        raise HTTPException(404, "Please make a plan first")
    plan = {**row.plan, "week": [dict(d) for d in row.plan["week"]]}
    session = plan["week"][data.day]
    if not session["rest"]:
        for items in (session["exercises"], [session["cardio"]]):
            for i, e in enumerate(items):
                if e["id"] == data.old and data.new in e["swaps"]:
                    changed = {**e, "id": data.new, "swaps": [s for s in [data.old, *e["swaps"]] if s != data.new]}
                    if "slot" in e:
                        session["exercises"] = [*items[:i], changed, *items[i + 1:]]
                    else:
                        session["cardio"] = changed
                    row.plan = plan
                    db.commit()
                    return _show(db, row, user.id)
    raise HTTPException(422, "This exercise cannot be changed to that one")


@router.delete("/plan")
def delete_plan(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = _plan(db, user.id)
    if row:
        db.delete(row)
        db.commit()
    return {"status": "deleted"}


@router.post("/workouts", status_code=201)
def save_workout(data: WorkoutIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """One workout per day; saving again replaces it."""
    if not date.today() - timedelta(days=60) <= data.day <= date.today() + timedelta(days=1):
        raise HTTPException(422, "Please choose a day in the last 60 days")
    values = {"title": data.title, "minutes": data.minutes, "feeling": data.feeling, "note": data.note,
              "exercises": [e.model_dump() for e in data.exercises if e.sets]}
    for attempt in range(2):
        row = db.scalar(select(WorkoutLog).where(WorkoutLog.user_id == user.id, WorkoutLog.day == data.day.isoformat()))
        if row:
            for k, v in values.items():
                setattr(row, k, v)
        else:
            row = WorkoutLog(user_id=user.id, day=data.day.isoformat(), **values)
            db.add(row)
        try:
            db.commit()
            break
        except IntegrityError:
            db.rollback()
            if attempt:
                raise
    warning = "You felt pain. Rest this area, use a lighter weight or another exercise next time, and see a doctor if it stays more than a few days." \
        if data.feeling == "pain" else ""
    return {**_log(row), "warning": warning}


@router.delete("/workouts/{workout_id}")
def delete_workout(workout_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(WorkoutLog).where(WorkoutLog.id == workout_id, WorkoutLog.user_id == user.id))
    if not row:
        raise HTTPException(404, "Workout not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


@router.get("/machines")
def machines(_: User = Depends(current_user)):
    return {"machines": [describe_machine(m) for m in MACHINES], "source": SOURCE}


@router.get("/exercises")
def exercises(q: str = Query(default="", max_length=80), muscle: str = Query(default="", max_length=30), equipment: str = Query(default="", max_length=30),
              offset: int = Query(default=0, ge=0), limit: int = Query(default=24, ge=1, le=60), _: User = Depends(current_user)):
    words = q.lower().split()
    found = [e for e in library().values()
             if (not muscle or muscle in e["primaryMuscles"]) and (not equipment or e["equipment"] == equipment) and all(w in e["name"].lower() for w in words)]
    return {"total": len(found), "exercises": [describe(e["id"]) for e in found[offset:offset + limit]], "source": SOURCE,
            "muscles": sorted({m for e in library().values() for m in e["primaryMuscles"]}),
            "equipment": sorted({e["equipment"] for e in library().values() if e["equipment"]})}
