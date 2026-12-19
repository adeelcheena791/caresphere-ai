import re
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import geo
from ..config import BACKEND_DIR
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, current_user, require_role, user_roles
from ..directory import doctor_dict, verified_doctors
from ..models import DoctorPhoto, DoctorProfile, User

router = APIRouter(tags=["doctors"])
UPLOAD_DIR = BACKEND_DIR / "uploads" / "doctors"  # photos from before they were kept in the database
PHOTO_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
_PHOTO_NAME = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")
MAX_PHOTO = 3 * 1024 * 1024

class DoctorIn(ApiModel):
    full_name: str = Field(min_length=2, max_length=160)
    specialty: str = Field(default="", max_length=160)
    qualifications: str = Field(default="", max_length=300)
    university: str = Field(default="", max_length=300)
    experience_years: int = Field(default=0, ge=0, le=70)
    languages: str = Field(default="", max_length=300)
    city: str = Field(default="", max_length=120)
    country: str = Field(default="Pakistan", max_length=120)
    clinic: str = Field(default="", max_length=300)
    mobile: str = Field(default="", max_length=40)
    whatsapp: str = Field(default="", max_length=40)
    registration: str = Field(default="", max_length=120)
    bio: str = Field(default="", max_length=1000)
    photo_url: str = Field(default="", max_length=500)

    @field_validator("photo_url")
    @classmethod
    def safe_photo(cls, value: str) -> str:
        if value and not re.match(r"^(https://|/(?!/))", value):
            raise ValueError("The photo address must start with https://")
        return value

def _profile(db: Session, doctor_id: str) -> DoctorProfile:
    row = db.get(DoctorProfile, doctor_id)
    if not row:
        raise HTTPException(404, "Doctor profile not found")
    return row

def _editable(db: Session, doctor_id: str, user: User) -> DoctorProfile:
    row = _profile(db, doctor_id)
    if row.submitted_by != user.id and "admin" not in user_roles(user):
        raise HTTPException(403, "You can only edit your own profile")
    return row

def _needs_review(row: DoctorProfile, user: User) -> None:
    """Any change by the owner is checked again before patients see it."""
    if "admin" not in user_roles(user):
        row.status = "pending"

@router.get("/doctors")
def list_doctors(specialty: str = Query(default="", max_length=160), city: str = Query(default="", max_length=120),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"doctors": verified_doctors(db, specialty, city)}

@router.get("/doctors/mine")
def my_profiles(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Profiles this user submitted, with their review status."""
    rows = db.scalars(select(DoctorProfile).where(DoctorProfile.submitted_by == user.id).order_by(DoctorProfile.created_at))
    return {"doctors": [doctor_dict(r) for r in rows]}

@router.post("/doctors/submit", status_code=201)
def submit_doctor(data: DoctorIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = DoctorProfile(**data.model_dump(), status="pending", submitted_by=user.id)
    db.add(row); db.flush()
    audit(db, user.id, "doctor.submitted_pending", "doctor_profile", row.id)
    db.commit()
    return {"id": row.id, "status": "pending",
            "note": "Profile submitted. It will appear after admin verification."}

@router.get("/admin/doctors/pending")
def pending_doctors(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    rows = db.scalars(select(DoctorProfile).where(DoctorProfile.status == "pending")
                      .order_by(DoctorProfile.created_at)).all()
    return {"doctors": [doctor_dict(r) for r in rows]}

def _decide(db: Session, doctor_id: str, user: User, status: str, action: str) -> dict:
    row = _profile(db, doctor_id)
    row.status = status
    audit(db, user.id, action, "doctor_profile", row.id)
    db.commit()
    return {"id": row.id, "status": status}

@router.post("/admin/doctors/{doctor_id}/approve")
def approve_doctor(doctor_id: str, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return _decide(db, doctor_id, user, "verified", "doctor.approved")

@router.post("/admin/doctors/{doctor_id}/reject")
def reject_doctor(doctor_id: str, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return _decide(db, doctor_id, user, "rejected", "doctor.rejected")

@router.get("/nearby")
async def nearby(kind: str = "pharmacy", lat: float | None = Query(default=None, ge=-90, le=90),
                 lon: float | None = Query(default=None, ge=-180, le=180),
                 city: str = Query(default="", max_length=120), user: User = Depends(current_user)):
    if kind not in geo.KINDS:
        raise HTTPException(422, "kind must be pharmacy, hospital or clinic")
    try:
        return await geo.nearby_places(kind, lat, lon, city)
    except Exception:
        return {"places": [], "center": None,
                "note": "Location search is unavailable right now. Please try again, "
                        "or search in Google Maps: https://www.google.com/maps/search/" + kind}

@router.patch("/doctors/{doctor_id}")
def edit_doctor(doctor_id: str, data: DoctorIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = _editable(db, doctor_id, user)
    for key, value in data.model_dump(exclude_unset=True).items():  # fields not sent stay as they are
        setattr(row, key, value)
    _needs_review(row, user)
    audit(db, user.id, "doctor.edited", "doctor_profile", row.id)
    db.commit()
    return {"id": row.id, "status": row.status}

def _photo_type(data: bytes) -> str:
    """The real type, from the file's first bytes."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return ""

@router.post("/doctors/{doctor_id}/photo")
def upload_photo(doctor_id: str, file: UploadFile = File(...), user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    row = _editable(db, doctor_id, user)
    if file.content_type not in PHOTO_TYPES:
        raise HTTPException(422, "Photo must be JPG, PNG or WebP")
    data = file.file.read(MAX_PHOTO + 1)
    if len(data) > MAX_PHOTO:
        raise HTTPException(422, "Photo must be under 3 MB")
    if _photo_type(data) != file.content_type:
        raise HTTPException(422, "File is not a real image")
    name, previous = f"{uuid.uuid4().hex}{PHOTO_TYPES[file.content_type]}", row.photo_url.rsplit("/", 1)[-1]
    was_ours = row.photo_url.startswith("/doctor-photos/") and _PHOTO_NAME.match(previous)
    db.add(DoctorPhoto(name=name, content_type=file.content_type, data=data))
    row.photo_url = f"/doctor-photos/{name}"
    _needs_review(row, user)
    audit(db, user.id, "doctor.photo_changed", "doctor_profile", row.id)
    db.commit()
    # Remove the replaced photo, unless another profile points to it.
    if was_ours and not db.scalar(select(DoctorProfile.id).where(
            DoctorProfile.photo_url == f"/doctor-photos/{previous}").limit(1)):
        db.execute(delete(DoctorPhoto).where(DoctorPhoto.name == previous))
        db.commit()
        (UPLOAD_DIR / previous).unlink(missing_ok=True)
    return {"id": row.id, "photo_url": row.photo_url, "status": row.status}

@router.get("/doctor-photos/{name}")
def doctor_photo(name: str, db: Session = Depends(get_db)):
    if not _PHOTO_NAME.match(name):
        raise HTTPException(404, "Photo not found")
    keep = {"Cache-Control": "public, max-age=86400"}  # the name changes with every upload
    photo = db.get(DoctorPhoto, name)
    if photo:
        return Response(photo.data, media_type=photo.content_type, headers=keep)
    if (UPLOAD_DIR / name).is_file():
        return FileResponse(UPLOAD_DIR / name, headers=keep)
    raise HTTPException(404, "Photo not found")
