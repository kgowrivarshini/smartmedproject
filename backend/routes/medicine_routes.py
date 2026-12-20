from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth
import models
import schemas
from database import get_db

router = APIRouter(prefix="/api/medicines", tags=["medicines"])


def _own(db, user, medicine_id):
    m = db.get(models.Medicine, medicine_id)
    if not m or m.user_id != user.id:  # users can only touch their own medicines
        raise HTTPException(404, "Medicine not found")
    return m


def _apply(m, data):
    m.name, m.dosage, m.food_timing, m.notes = data.name, data.dosage, data.food_timing, data.notes
    weekdays = ",".join(str(d) for d in sorted(set(data.weekdays))) if data.repeat == "weekly" else ""
    if m.schedules:
        s = m.schedules[0]
        if s.time_of_day != data.time:
            s.created_at = datetime.now()  # a new time must not fire for the past
        s.time_of_day, s.repeat_type, s.weekdays = data.time, data.repeat, weekdays
    else:
        m.schedules.append(models.MedicineSchedule(time_of_day=data.time, repeat_type=data.repeat, weekdays=weekdays))


@router.get("")
def list_medicines(user=Depends(auth.current_user), db: Session = Depends(get_db)):
    rows = db.query(models.Medicine).filter_by(user_id=user.id, active=True).all()
    return sorted((schemas.medicine_out(m) for m in rows), key=lambda m: m["time"] or "")


@router.post("", status_code=201)
def add_medicine(data: schemas.MedicineIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    m = models.Medicine(user_id=user.id)
    _apply(m, data)
    db.add(m)
    db.commit()
    return schemas.medicine_out(m)


@router.get("/{medicine_id}")
def get_medicine(medicine_id: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    return schemas.medicine_out(_own(db, user, medicine_id))


@router.put("/{medicine_id}")
def update_medicine(medicine_id: int, data: schemas.MedicineIn, user=Depends(auth.current_user),
                    db: Session = Depends(get_db)):
    m = _own(db, user, medicine_id)
    _apply(m, data)
    db.commit()
    return schemas.medicine_out(m)


@router.delete("/{medicine_id}", status_code=204)
def delete_medicine(medicine_id: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, medicine_id))
    db.commit()
