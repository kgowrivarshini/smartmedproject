from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

import auth
import models
import schemas
from database import get_db

router = APIRouter(prefix="/api", tags=["auth & profile"])


def _token_reply(user):
    return {"access_token": auth.create_token(user.id), "token_type": "bearer", "language": user.patient.language}


@router.post("/auth/register", status_code=201)
def register(data: schemas.RegisterIn, db: Session = Depends(get_db)):
    """Creates the account + patient + guardian + preferences in one request (Screen 2)."""
    if db.query(models.User).filter(models.User.mobile == data.mobile).first():
        raise HTTPException(409, "This mobile number is already registered")
    if data.email and db.query(models.User).filter(models.User.email == data.email).first():
        raise HTTPException(409, "This email is already registered")
    user = models.User(mobile=data.mobile, email=data.email, password_hash=auth.hash_password(data.password))
    user.patient = models.PatientDetail(
        full_name=data.full_name, age=data.age, gender=data.gender, blood_group=data.blood_group or None,
        mobile=data.mobile, language=data.language, voice_enabled=data.voice_enabled,
        alarm_enabled=data.alarm_enabled, family_alerts=data.family_alerts)
    user.guardian = models.GuardianDetail(
        name=data.guardian_name, relationship_type=data.relationship, mobile=data.guardian_mobile,
        email=data.guardian_email, notify_enabled=data.notify_guardian)
    db.add(user)
    db.commit()
    return _token_reply(user)


@router.post("/auth/login")
def login(data: schemas.LoginIn, db: Session = Depends(get_db)):
    ident = data.identifier.strip().replace(" ", "")
    user = db.query(models.User).filter(or_(models.User.mobile == ident, models.User.email == ident.lower())).first()
    if not user or not auth.verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Wrong email/mobile or password")
    return _token_reply(user)


@router.get("/profile")
def get_profile(user: models.User = Depends(auth.current_user)):
    return schemas.profile_out(user)


@router.put("/profile")
def update_profile(data: schemas.ProfileUpdate, user: models.User = Depends(auth.current_user),
                   db: Session = Depends(get_db)):
    """Patient + guardian information management (partial update)."""
    changes = data.model_dump(exclude_unset=True)
    guardian_map = {"guardian_name": "name", "relationship": "relationship_type", "guardian_mobile": "mobile",
                    "guardian_email": "email", "notify_guardian": "notify_enabled"}
    for key, value in changes.items():
        if key in guardian_map:
            if user.guardian is None:
                raise HTTPException(400, "No guardian saved yet")
            setattr(user.guardian, guardian_map[key], value)
        else:
            setattr(user.patient, key, value)
    db.commit()
    return schemas.profile_out(user)
