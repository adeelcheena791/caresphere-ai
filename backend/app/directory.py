"""Doctor directory. Real doctors only: never invented names or credentials."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import DoctorProfile

FEATURED_DOCTOR = {
    "id": "featured-shoaib-akhtar", "full_name": "Dr. SHOAIB AKHTAR",
    "specialty": "Child and Family Physician", "qualifications": "MBBS, RMP",
    "university": "", "experience_years": 3, "languages": "English, Urdu, Saraiki",
    "city": "", "country": "Pakistan", "clinic": "",
    "mobile": "+923156772735", "whatsapp": "923156772735",
    "registration": "PMDC # 947548-01-M", "bio": "Trusted care for children and families.",
    "photo_url": "/dr-shoaib.jpg", "status": "verified", "featured": True,
}
_FIELDS = ("id", "full_name", "specialty", "qualifications", "university", "experience_years",
           "languages", "city", "country", "clinic", "mobile", "registration", "bio", "photo_url", "status")


def doctor_dict(d: DoctorProfile) -> dict:
    return {**{f: getattr(d, f) for f in _FIELDS},
            "whatsapp": re.sub(r"\D", "", d.whatsapp or ""), "featured": False}


def verified_doctors(db: Session, specialty: str = "", city: str = "") -> list[dict]:
    rows = db.scalars(select(DoctorProfile).where(DoctorProfile.status == "verified")
                      .order_by(DoctorProfile.created_at)).all()
    doctors = [FEATURED_DOCTOR, *(doctor_dict(r) for r in rows)]
    return [d for d in doctors if specialty.lower() in d["specialty"].lower()
            and city.lower() in d["city"].lower()]
