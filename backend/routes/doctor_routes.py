from datetime import date as Date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth
import models
import schemas
from database import get_db

router = APIRouter(prefix="/api", tags=["doctors & appointments"])


def doctor_out(d):
    return {"id": d.id, "name": d.name, "specialization": d.specialization, "rating": d.rating,
            "available_days": [int(x) for x in d.available_days.split(",") if x],
            "is_demo": d.is_demo}  # is_demo=True means sample data, not a real doctor


def appointment_out(a):
    return {"id": a.id, "doctor": a.doctor.name, "specialization": a.doctor.specialization,
            "date": a.appt_date.isoformat(), "slot": a.slot, "status": a.status, "is_demo": a.doctor.is_demo}


def _free_slots(db, doctor, day):
    if str(day.weekday()) not in doctor.available_days.split(","):
        return []
    booked = {a.slot for a in db.query(models.Appointment).filter_by(doctor_id=doctor.id, appt_date=day, status="booked")}
    return [{"slot": s, "available": s not in booked} for s in doctor.slots.split(",")]


@router.get("/doctors")
def list_doctors(search: str = "", user=Depends(auth.current_user), db: Session = Depends(get_db)):
    q = db.query(models.Doctor)
    if search:
        like = f"%{search}%"
        q = q.filter(models.Doctor.name.ilike(like) | models.Doctor.specialization.ilike(like))
    return [doctor_out(d) for d in q.order_by(models.Doctor.id)]


@router.get("/doctors/{doctor_id}/availability")
def availability(doctor_id: int, date: Date, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    d = db.get(models.Doctor, doctor_id)
    if not d:
        raise HTTPException(404, "Doctor not found")
    return {"date": date.isoformat(), "slots": _free_slots(db, d, date)}


@router.get("/appointments")
def my_appointments(user=Depends(auth.current_user), db: Session = Depends(get_db)):
    rows = (db.query(models.Appointment).filter_by(user_id=user.id, status="booked")
            .order_by(models.Appointment.appt_date, models.Appointment.slot).all())
    return [appointment_out(a) for a in rows]


@router.post("/appointments", status_code=201)
def book(data: schemas.AppointmentIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    d = db.get(models.Doctor, data.doctor_id)
    if not d:
        raise HTTPException(404, "Doctor not found")
    if data.date < Date.today():
        raise HTTPException(400, "Choose today or a future date")
    free = {s["slot"] for s in _free_slots(db, d, data.date) if s["available"]}
    if data.slot not in free:
        raise HTTPException(409, "That slot is not available. Please pick another one.")
    a = models.Appointment(user_id=user.id, doctor_id=d.id, appt_date=data.date, slot=data.slot)
    db.add(a)
    db.commit()
    return appointment_out(a)


@router.delete("/appointments/{appointment_id}", status_code=204)
def cancel(appointment_id: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    a = db.get(models.Appointment, appointment_id)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Appointment not found")
    a.status = "cancelled"
    db.commit()
