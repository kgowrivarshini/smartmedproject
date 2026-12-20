"""Pydantic schemas = validation of incoming data + helper functions that build JSON replies."""
import re
from datetime import date as Date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

MOBILE_RE = re.compile(r"^\+?[0-9]{10,13}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_mobile(v: str) -> str:
    v = v.replace(" ", "").replace("-", "")
    if not MOBILE_RE.match(v):
        raise ValueError("Enter a valid mobile number (10-13 digits)")
    return v


def clean_email(v):
    if v in (None, ""):
        return None
    if not EMAIL_RE.match(v):
        raise ValueError("Enter a valid email address")
    return v.lower()


# ---------- incoming data ----------
class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    age: int = Field(ge=1, le=120)
    gender: Literal["male", "female", "other"]
    blood_group: Optional[str] = Field(default=None, max_length=5)
    mobile: str
    email: Optional[str] = None
    password: str = Field(min_length=6, max_length=100)
    language: Literal["te", "en", "hi"] = "en"
    guardian_name: str = Field(min_length=2, max_length=100)
    relationship: str = Field(min_length=2, max_length=50)
    guardian_mobile: str
    guardian_email: Optional[str] = None
    notify_guardian: bool = True
    voice_enabled: bool = True
    alarm_enabled: bool = True
    family_alerts: bool = True

    @field_validator("mobile", "guardian_mobile")
    @classmethod
    def _check_mobiles(cls, v):
        return clean_mobile(v)

    @field_validator("email", "guardian_email")
    @classmethod
    def _check_emails(cls, v):
        return clean_email(v)


class LoginIn(BaseModel):
    identifier: str  # email or mobile number
    password: str


class ProfileUpdate(BaseModel):
    """Every field is optional - send only what you want to change."""
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: Optional[Literal["male", "female", "other"]] = None
    blood_group: Optional[str] = Field(default=None, max_length=5)
    language: Optional[Literal["te", "en", "hi"]] = None
    voice_enabled: Optional[bool] = None
    alarm_enabled: Optional[bool] = None
    family_alerts: Optional[bool] = None
    guardian_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    relationship: Optional[str] = Field(default=None, max_length=50)
    guardian_mobile: Optional[str] = None
    guardian_email: Optional[str] = None
    notify_guardian: Optional[bool] = None

    @field_validator("guardian_mobile")
    @classmethod
    def _gm(cls, v):
        return clean_mobile(v) if v else v

    @field_validator("guardian_email")
    @classmethod
    def _ge(cls, v):
        return clean_email(v)


class MedicineIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    dosage: str = Field(min_length=1, max_length=50)
    time: str  # "HH:MM", 24 hour
    repeat: Literal["daily", "weekly"] = "daily"
    weekdays: list[int] = []  # 0=Monday ... 6=Sunday (weekly only)
    food_timing: Literal["before", "after", "none"] = "none"
    notes: Optional[str] = Field(default=None, max_length=300)

    @field_validator("time")
    @classmethod
    def _t(cls, v):
        if not TIME_RE.match(v):
            raise ValueError("Time must look like 09:30")
        return v

    @model_validator(mode="after")
    def _w(self):
        if any(d < 0 or d > 6 for d in self.weekdays):
            raise ValueError("weekdays must be 0-6")
        if self.repeat == "weekly" and not self.weekdays:
            raise ValueError("Choose at least one weekday for a weekly reminder")
        return self


class SnoozeIn(BaseModel):
    minutes: Optional[float] = Field(default=None, gt=0, le=30)


class DemoTriggerIn(BaseModel):
    medicine_id: Optional[int] = None


class NotifyIn(BaseModel):
    confirmation_id: int
    channel: Literal["sms", "email"] = "sms"


class AppointmentIn(BaseModel):
    doctor_id: int
    date: Date
    slot: str


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    mobile: str
    relationship: Optional[str] = Field(default=None, max_length=50)

    @field_validator("mobile")
    @classmethod
    def _check_mobile(cls, v):
        return clean_mobile(v)


class SOSIn(BaseModel):
    confirm: bool = False  # the app must send true after the user confirms


# ---------- outgoing JSON builders ----------
def profile_out(user):
    p, g = user.patient, user.guardian
    return {
        "id": user.id, "email": user.email, "mobile": user.mobile,
        "patient": {"full_name": p.full_name, "age": p.age, "gender": p.gender, "blood_group": p.blood_group,
                    "language": p.language, "voice_enabled": p.voice_enabled,
                    "alarm_enabled": p.alarm_enabled, "family_alerts": p.family_alerts},
        "guardian": g and {"name": g.name, "relationship": g.relationship_type, "mobile": g.mobile,
                           "email": g.email, "notify_enabled": g.notify_enabled},
    }


def medicine_out(m):
    s = m.schedules[0] if m.schedules else None
    return {"id": m.id, "name": m.name, "dosage": m.dosage, "food_timing": m.food_timing, "notes": m.notes,
            "time": s.time_of_day if s else None, "repeat": s.repeat_type if s else "daily",
            "weekdays": [int(x) for x in s.weekdays.split(",") if x] if s else []}


def confirmation_out(c):
    med = c.schedule.medicine
    g = c.user.guardian
    return {"id": c.id, "medicine_name": med.name, "dosage": med.dosage, "time": c.schedule.time_of_day,
            "status": c.status, "due_at": c.due_at.isoformat(), "deadline_at": c.deadline_at.isoformat(),
            "snoozed_until": c.snoozed_until.isoformat() if c.snoozed_until else None,
            "guardian_notified": c.guardian_notified,
            "patient_name": c.user.patient.full_name, "language": c.user.patient.language,
            "guardian": g and {"name": g.name, "mobile": g.mobile}}


def notification_out(n):
    return {"id": n.id, "channel": n.channel, "recipient": n.recipient, "message": n.message,
            "status": n.status, "created_at": n.created_at.isoformat()}
