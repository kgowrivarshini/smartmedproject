from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import auth
import config
import models
import schemas
from database import get_db
from services import reminders
from services.notifications import notify_guardian

router = APIRouter(prefix="/api", tags=["reminders & notifications"])
C = models.MedicineConfirmation


def _own(db, user, cid):
    c = db.get(C, cid)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Reminder not found")
    return c


@router.get("/reminders/dashboard")
def dashboard(user=Depends(auth.current_user), db: Session = Depends(get_db)):
    return reminders.build_dashboard(db, user)


@router.get("/reminders/due")
def due(user=Depends(auth.current_user), db: Session = Depends(get_db)):
    """The app calls this every ~15 s. Returns reminders that should ring now."""
    reminders.generate_due(db, user.id)
    reminders.mark_missed(db, user.id)
    return [schemas.confirmation_out(c) for c in reminders.due_list(db, user.id)]


@router.get("/reminders/history")
def history(user=Depends(auth.current_user), db: Session = Depends(get_db)):
    rows = db.query(C).filter_by(user_id=user.id).order_by(C.due_at.desc()).limit(50).all()
    return [schemas.confirmation_out(c) for c in rows]


@router.post("/reminders/demo-trigger", status_code=201)
def demo_trigger(data: schemas.DemoTriggerIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    """Testing helper: rings a medicine reminder immediately (instead of waiting for its time)."""
    q = db.query(models.MedicineSchedule).join(models.Medicine).filter(models.Medicine.user_id == user.id)
    if data.medicine_id:
        q = q.filter(models.Medicine.id == data.medicine_id)
    s = q.first()
    if not s:
        raise HTTPException(400, "Add a medicine first")
    now = datetime.now()
    c = C(schedule_id=s.id, user_id=user.id, due_at=now, status="pending",
          deadline_at=now + timedelta(minutes=config.CONFIRM_WINDOW_MINUTES))
    db.add(c)
    db.commit()
    return schemas.confirmation_out(c)


@router.get("/reminders/{cid}")
def get_reminder(cid: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    reminders.mark_missed(db, user.id)
    return schemas.confirmation_out(_own(db, user, cid))


@router.post("/reminders/{cid}/confirm")
def confirm(cid: int, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    """The explicit 'I Took Medicine' button. Only this marks a medicine as taken."""
    c = _own(db, user, cid)
    if c.status == "confirmed":
        return schemas.confirmation_out(c)
    c.status = "confirmed"
    c.confirmed_at = datetime.now()
    c.snoozed_until = None
    db.commit()
    return schemas.confirmation_out(c)


@router.post("/reminders/{cid}/snooze")
def snooze(cid: int, data: schemas.SnoozeIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    c = _own(db, user, cid)
    if c.status not in ("pending", "snoozed"):
        raise HTTPException(409, "This reminder is already closed")
    until = datetime.now() + timedelta(minutes=data.minutes or config.SNOOZE_MINUTES)
    c.status, c.snoozed_until = "snoozed", min(until, c.deadline_at)  # snooze never extends the deadline
    db.commit()
    return schemas.confirmation_out(c)


@router.get("/notifications")
def list_notifications(confirmation_id: int | None = None, user=Depends(auth.current_user),
                       db: Session = Depends(get_db)):
    q = db.query(models.Notification).filter_by(user_id=user.id)
    if confirmation_id:
        q = q.filter_by(confirmation_id=confirmation_id)
    return [schemas.notification_out(n) for n in q.order_by(models.Notification.id.desc()).limit(50)]


@router.post("/notifications/guardian", status_code=201)
def notify_now(data: schemas.NotifyIn, user=Depends(auth.current_user), db: Session = Depends(get_db)):
    """'Notify Guardian' / 'Send SMS' buttons on the Family Alert screen."""
    c = _own(db, user, data.confirmation_id)
    note = notify_guardian(db, c, data.channel, respect_prefs=False)
    if note is None:
        raise HTTPException(400, "Guardian has no saved " + ("email address" if data.channel == "email" else "mobile number"))
    return schemas.notification_out(note)
