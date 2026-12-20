"""Database tables (one class = one table)."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[Optional[str]] = mapped_column(String(120), unique=True)
    mobile: Mapped[str] = mapped_column(String(20), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))  # never the plain password
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    patient: Mapped["PatientDetail"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    guardian: Mapped["GuardianDetail"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    medicines: Mapped[list["Medicine"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    contacts: Mapped[list["EmergencyContact"]] = relationship(cascade="all, delete-orphan")
    appointments: Mapped[list["Appointment"]] = relationship(cascade="all, delete-orphan")


class PatientDetail(Base):
    __tablename__ = "patient_details"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    full_name: Mapped[str] = mapped_column(String(100))
    age: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(10))
    blood_group: Mapped[Optional[str]] = mapped_column(String(5))
    mobile: Mapped[str] = mapped_column(String(20))
    language: Mapped[str] = mapped_column(String(2), default="en")  # te / en / hi
    voice_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    alarm_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    family_alerts: Mapped[bool] = mapped_column(Boolean, default=True)
    user: Mapped[User] = relationship(back_populates="patient")


class GuardianDetail(Base):
    __tablename__ = "guardian_details"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    relationship_type: Mapped[str] = mapped_column("relationship", String(50))
    mobile: Mapped[str] = mapped_column(String(20))
    email: Mapped[Optional[str]] = mapped_column(String(120))
    notify_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    user: Mapped[User] = relationship(back_populates="guardian")


class Medicine(Base):
    __tablename__ = "medicines"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    dosage: Mapped[str] = mapped_column(String(50))
    food_timing: Mapped[str] = mapped_column(String(10), default="none")  # before / after / none
    notes: Mapped[Optional[str]] = mapped_column(String(300))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    user: Mapped[User] = relationship(back_populates="medicines")
    schedules: Mapped[list["MedicineSchedule"]] = relationship(back_populates="medicine", cascade="all, delete-orphan")


class MedicineSchedule(Base):
    __tablename__ = "medicine_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    medicine_id: Mapped[int] = mapped_column(ForeignKey("medicines.id", ondelete="CASCADE"))
    time_of_day: Mapped[str] = mapped_column(String(5))      # "HH:MM" (24 hour)
    repeat_type: Mapped[str] = mapped_column(String(10), default="daily")  # daily / weekly
    weekdays: Mapped[str] = mapped_column(String(20), default="")  # "0,2,4" Monday=0 (weekly only)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    medicine: Mapped[Medicine] = relationship(back_populates="schedules")
    confirmations: Mapped[list["MedicineConfirmation"]] = relationship(back_populates="schedule", cascade="all, delete-orphan")


class MedicineConfirmation(Base):
    """One row per reminder. status: pending | snoozed | confirmed | not_confirmed."""
    __tablename__ = "medicine_confirmations"
    id: Mapped[int] = mapped_column(primary_key=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("medicine_schedules.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    due_at: Mapped[datetime] = mapped_column(DateTime)
    deadline_at: Mapped[datetime] = mapped_column(DateTime)   # after this the guardian is alerted
    status: Mapped[str] = mapped_column(String(20), default="pending")
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime)
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    guardian_notified: Mapped[bool] = mapped_column(Boolean, default=False)
    schedule: Mapped[MedicineSchedule] = relationship(back_populates="confirmations")
    user: Mapped[User] = relationship()


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    confirmation_id: Mapped[Optional[int]] = mapped_column(ForeignKey("medicine_confirmations.id", ondelete="SET NULL"))
    channel: Mapped[str] = mapped_column(String(10))       # sms / email
    recipient: Mapped[str] = mapped_column(String(120))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20))        # sent / demo_logged / failed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    specialization: Mapped[str] = mapped_column(String(100))
    rating: Mapped[float] = mapped_column(Float, default=4.5)
    available_days: Mapped[str] = mapped_column(String(20))   # "0,1,2,3,4" Monday=0
    slots: Mapped[str] = mapped_column(String(200))           # "09:00,09:30,..."
    is_demo: Mapped[bool] = mapped_column(Boolean, default=True)  # sample data, not real doctors


class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    appt_date: Mapped[date] = mapped_column(Date)
    slot: Mapped[str] = mapped_column(String(5))
    status: Mapped[str] = mapped_column(String(10), default="booked")  # booked / cancelled
    doctor: Mapped[Doctor] = relationship()


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    mobile: Mapped[str] = mapped_column(String(20))
    relationship_type: Mapped[Optional[str]] = mapped_column("relationship", String(50))
