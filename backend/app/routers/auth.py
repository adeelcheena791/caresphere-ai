import hmac
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Header, HTTPException, Request, Response
from pydantic import EmailStr, Field
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import mailer
from ..config import settings
from ..core.cache import TTLCache
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import audit, current_user, token_payload, user_roles
from ..models import (AuditLog, ConsentRecord, PasswordResetToken, PatientProfile, RefreshToken, Role, User, UserRole)
from ..security import (DUMMY_HASH, create_access_token, hash_password, hash_token, new_opaque_token,
                        verify_password)

router = APIRouter(prefix="/auth", tags=["auth"])
_failures = TTLCache(maxsize=10000)
_reset_mails = TTLCache(maxsize=10000)  # per address: so nobody can flood an inbox
COMMON_PASSWORDS = {"password", "password1", "password123", "12345678", "123456789", "1234567890",
                    "qwerty123", "qwertyuiop", "11111111", "iloveyou", "pakistan", "pakistan123",
                    "india123", "abcd1234", "abc12345", "admin123", "welcome1", "caresphere"}

class RegisterIn(ApiModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)
    preferred_language: str = Field(default="en", pattern="^(en|ur|roman_ur|hi)$")
    consent_prototype: bool = False

class LoginIn(ApiModel):
    email: EmailStr
    password: str = Field(max_length=128)

class ResetRequestIn(ApiModel):
    email: EmailStr

class ResetConfirmIn(ApiModel):
    token: str = Field(max_length=200)
    new_password: str = Field(min_length=8, max_length=128)

class PasswordChangeIn(ApiModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

class ProfileIn(ApiModel):
    display_name: str | None = Field(default=None, max_length=120)
    preferred_language: str | None = Field(default=None, pattern="^(en|ur|roman_ur|hi)$")

def _now():
    return datetime.now(timezone.utc)

def _expired(moment: datetime) -> bool:
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)) < _now()

def _recent(db, user_id: str, action: str, minutes: int) -> int:
    """How often this happened lately, from the security log. Unlike the fast
    counters in memory it also counts what other copies of the app saw."""
    return db.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.actor_user_id == user_id, AuditLog.action == action,
        AuditLog.created_at > _now() - timedelta(minutes=minutes)))

def check_password_strength(password: str, email: str = "") -> None:
    if password.lower() in COMMON_PASSWORDS or password.lower() == email.lower():
        raise HTTPException(422, "This password is too easy to guess. Please choose another one.")

def ensure_role(db, name):
    role = db.scalar(select(Role).where(Role.name == name))
    if not role:
        role = Role(name=name); db.add(role); db.flush()
    return role

def public_user(user):
    return {"id": user.id, "email": user.email, "display_name": user.display_name,
            "preferred_language": user.preferred_language, "roles": user_roles(user),
            "email_verified": user.email_verified, "synthetic_data_only": True}

def set_auth_cookies(response, refresh, csrf):
    secure, age = not settings.is_development, settings.refresh_token_days * 86400
    response.set_cookie("refresh_token", refresh, httponly=True, secure=secure, samesite="lax", max_age=age, path="/")
    response.set_cookie("csrf_token", csrf, httponly=False, secure=secure, samesite="lax", max_age=age, path="/")

def issue_tokens(db, response, user, family_id=None):
    refresh, csrf, family_id = new_opaque_token(), new_opaque_token(), family_id or str(uuid.uuid4())
    db.add(RefreshToken(user_id=user.id, token_hash=hash_token(refresh), family_id=family_id,
                        expires_at=_now() + timedelta(days=settings.refresh_token_days)))
    set_auth_cookies(response, refresh, csrf)
    return {"access_token": create_access_token(user.id, user_roles(user), family_id), "token_type": "bearer",
            "csrf_token": csrf, "user": public_user(user)}

def revoke_sessions(db, user_id, family_id=None, keep=None):
    """End one session, or all of them except `keep`."""
    q = update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
    if family_id:
        q = q.where(RefreshToken.family_id == family_id)
    if keep:
        q = q.where(RefreshToken.family_id != keep)
    return db.execute(q.values(revoked_at=_now())).rowcount

def check_csrf(cookie_csrf, header_csrf):
    if not cookie_csrf or not header_csrf or not hmac.compare_digest(cookie_csrf.encode(), header_csrf.encode()):
        raise HTTPException(403, "CSRF check failed")

@router.post("/register", status_code=201)
def register(data: RegisterIn, response: Response, db: Session = Depends(get_db)):
    email = data.email.lower()
    check_password_strength(data.password, email)
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, password_hash=hash_password(data.password), display_name=data.display_name,
                preferred_language=data.preferred_language)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:  # the same email registered twice at the same moment
        db.rollback()
        raise HTTPException(409, "Email already registered")
    db.add(UserRole(user_id=user.id, role_id=ensure_role(db, "patient").id))
    db.add(PatientProfile(user_id=user.id, preferred_language=data.preferred_language, synthetic=True))
    if data.consent_prototype:
        db.add(ConsentRecord(user_id=user.id, consent_type="prototype_synthetic_data", scope="R1 prototype", granted=True))
    audit(db, user.id, "user.registered", "user", user.id)
    db.flush()
    result = issue_tokens(db, response, user)
    db.commit()
    return result

@router.post("/login")
def login(data: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    email = data.email.lower()
    key, lockout = f"{email}|{request.client.host if request.client else ''}", settings.login_lockout_minutes * 60
    failures, everywhere = _failures.get(key, 0), _failures.get(email, 0)
    # The second limit stops guessing one account's password from many addresses.
    if failures >= settings.login_max_failures or everywhere >= settings.login_max_failures * 10:
        raise HTTPException(429, "Too many failed logins. Try again later.")
    user = db.scalar(select(User).where(User.email == email))
    if user and _recent(db, user.id, "user.login_failed", settings.login_lockout_minutes) >= settings.login_max_failures * 10:
        raise HTTPException(429, "Too many failed logins. Try again later.")
    correct = verify_password(data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not correct or user.status != "active":
        _failures.set(key, failures + 1, lockout)
        _failures.set(email, everywhere + 1, lockout)
        if user:
            audit(db, user.id, "user.login_failed", "user", user.id); db.commit()
        raise HTTPException(401, "Wrong email or password")
    _failures.set(key, 0, lockout)
    _failures.set(email, 0, lockout)
    result = issue_tokens(db, response, user)
    audit(db, user.id, "user.login", "user", user.id)
    db.commit()
    return result

@router.post("/refresh")
def refresh(response: Response, refresh_token: str | None = Cookie(default=None),
            csrf_token: str | None = Cookie(default=None), x_csrf_token: str | None = Header(default=None),
            db: Session = Depends(get_db)):
    check_csrf(csrf_token, x_csrf_token)
    if not refresh_token:
        raise HTTPException(401, "Login required")
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token)).with_for_update())
    if not record:
        raise HTTPException(401, "Invalid session")
    if record.revoked_at is not None:
        # Reuse of a rotated token: someone may have copied it, so end the session.
        revoke_sessions(db, record.user_id, record.family_id)
        db.commit()
        raise HTTPException(401, "Session revoked. Login again.")
    if _expired(record.expires_at):
        raise HTTPException(401, "Session expired. Login again.")
    user = db.get(User, record.user_id)
    if not user or user.status != "active":
        raise HTTPException(401, "User not active")
    record.revoked_at = _now()
    result = issue_tokens(db, response, user, family_id=record.family_id)
    db.commit()
    return result

@router.post("/logout")
def logout(response: Response, refresh_token: str | None = Cookie(default=None),
           csrf_token: str | None = Cookie(default=None), x_csrf_token: str | None = Header(default=None),
           db: Session = Depends(get_db)):
    check_csrf(csrf_token, x_csrf_token)
    if refresh_token:
        record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token)))
        if record:
            revoke_sessions(db, record.user_id, record.family_id)
            audit(db, record.user_id, "user.logout", "user", record.user_id)
            db.commit()
    response.delete_cookie("refresh_token", path="/")
    response.delete_cookie("csrf_token", path="/")
    return {"status": "logged_out"}

@router.get("/me")
def me(user: User = Depends(current_user)):
    return public_user(user)

@router.patch("/me")
def update_me(data: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.commit()
    return public_user(user)

@router.get("/sessions")
def list_sessions(user: User = Depends(current_user), payload: dict = Depends(token_payload), db: Session = Depends(get_db)):
    rows = db.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None),
                      RefreshToken.expires_at > _now()).order_by(RefreshToken.created_at.desc())).all()
    return [{"id": r.family_id, "last_active": r.created_at, "expires_at": r.expires_at,
             "current": r.family_id == payload["sid"]} for r in rows]

@router.delete("/sessions/{session_id}")
def end_session(session_id: str, user: User = Depends(current_user), payload: dict = Depends(token_payload),
                db: Session = Depends(get_db)):
    """Use "others" to sign out everywhere except here."""
    count = revoke_sessions(db, user.id, keep=payload["sid"]) if session_id == "others" \
        else revoke_sessions(db, user.id, session_id)
    if not count and session_id != "others":
        raise HTTPException(404, "Session not found")
    audit(db, user.id, "user.sessions_ended", "user", user.id, {"count": count})
    db.commit()
    return {"ended": count}

@router.post("/password/change")
def change_password(data: PasswordChangeIn, tasks: BackgroundTasks, user: User = Depends(current_user),
                    payload: dict = Depends(token_payload), db: Session = Depends(get_db)):
    if not verify_password(data.current_password, user.password_hash):
        raise HTTPException(403, "Current password is wrong")
    check_password_strength(data.new_password, user.email)
    user.password_hash = hash_password(data.new_password)
    revoke_sessions(db, user.id, keep=payload["sid"])
    audit(db, user.id, "user.password_changed", "user", user.id)
    db.commit()
    tasks.add_task(mailer.send_password_changed, user.email)
    return {"status": "password_changed", "note": "Other devices were signed out."}

@router.post("/password-reset/request")
def reset_request(data: ResetRequestIn, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    email = data.email.lower()
    # The same answer whether or not the address is registered, and the email is
    # sent after the answer, so the waiting time does not tell either.
    result = {"status": "If this email is registered, a reset link has been sent. Check your inbox and spam folder."}
    recent = _reset_mails.get(email) or []
    if len(recent) >= 5 or (recent and recent[-1] > _now() - timedelta(minutes=2)):
        return result  # at most one email every 2 minutes and 5 an hour for each address
    user = db.scalar(select(User).where(User.email == email))
    if user and _recent(db, user.id, "user.password_reset_requested", 60) < 5:
        _reset_mails.set(email, [*recent, _now()], 3600)
        token = new_opaque_token()
        db.execute(update(PasswordResetToken).where(PasswordResetToken.user_id == user.id,  # only the newest works
                   PasswordResetToken.used_at.is_(None)).values(used_at=_now()))
        db.add(PasswordResetToken(user_id=user.id, token_hash=hash_token(token),
                                  expires_at=_now() + timedelta(minutes=settings.reset_link_minutes)))
        audit(db, user.id, "user.password_reset_requested", "user", user.id)
        db.commit()
        tasks.add_task(mailer.send_reset_link, user.email, token, settings.reset_link_minutes)
        if settings.is_development and not mailer.is_configured():
            result["dev_only_reset_token"] = token
            result["dev_note"] = "Development only: email is not set up, so the link is shown here."
    return result

@router.post("/password-reset/confirm")
def reset_confirm(data: ResetConfirmIn, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(data.token)).with_for_update())
    if not record or record.used_at is not None:
        raise HTTPException(400, "This reset link was already used or is not valid. Please ask for a new one.")
    if _expired(record.expires_at):
        raise HTTPException(400, "This reset link has expired. Please ask for a new one.")
    user = db.get(User, record.user_id)
    check_password_strength(data.new_password, user.email)
    user.password_hash = hash_password(data.new_password)
    record.used_at = _now()
    revoke_sessions(db, user.id)
    audit(db, user.id, "user.password_reset_completed", "user", user.id)
    db.commit()
    tasks.add_task(mailer.send_password_changed, user.email)
    return {"status": "password_updated_login_again"}
