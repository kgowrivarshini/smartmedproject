"""The reminder workflow:
 1. generate_due   -> when a scheduled time arrives, create a 'pending' confirmation row
 2. due_list       -> the app asks which reminders to ring right now
 3. confirm/snooze -> done in routes/reminder_routes.py
 4. mark_missed    -> if nobody pressed 'I Took Medicine' before the deadline,
                      status becomes 'not_confirmed' and the guardian is notified."""
from datetime import datetime, time, timedelta

import config
import models
from services.notifications import notify_guardian

C = models.MedicineConfirmation


def user_schedules(db, user_id):
    return (db.query(models.MedicineSchedule).join(models.Medicine)
            .filter(models.Medicine.user_id == user_id, models.Medicine.active.is_(True)).all())


def applies_today(s, today):
    return s.repeat_type == "daily" or str(today.weekday()) in s.weekdays.split(",")


def due_datetime(s, today):
    h, m = map(int, s.time_of_day.split(":"))
    return datetime.combine(today, time(h, m))


def generate_due(db, user_id):
    now = datetime.now()
    for s in user_schedules(db, user_id):
        if not applies_today(s, now.date()):
            continue
        due = due_datetime(s, now.date())
        # skip future times, and times that passed before this reminder was created
        if due > now or due < s.created_at.replace(second=0, microsecond=0):
            continue
        if not db.query(C).filter_by(schedule_id=s.id, due_at=due).first():
            db.add(C(schedule_id=s.id, user_id=user_id, due_at=due, status="pending",
                     deadline_at=due + timedelta(minutes=config.CONFIRM_WINDOW_MINUTES)))
    db.commit()


def mark_missed(db, user_id=None):
    """Runs on every /reminders/due call and also every 30 s in the background."""
    q = db.query(C).filter(C.status.in_(["pending", "snoozed"]), C.deadline_at <= datetime.now())
    if user_id:
        q = q.filter(C.user_id == user_id)
    for conf in q.all():
        conf.status = "not_confirmed"  # silence is NOT treated as 'taken'
        db.commit()
        notify_guardian(db, conf, "sms")


def due_list(db, user_id):
    now = datetime.now()
    rows = db.query(C).filter(C.user_id == user_id, C.status.in_(["pending", "snoozed"]),
                              C.deadline_at > now).order_by(C.due_at).all()
    return [c for c in rows if c.status == "pending" or (c.snoozed_until and c.snoozed_until <= now)]


def build_dashboard(db, user):
    generate_due(db, user.id)
    mark_missed(db, user.id)
    today = datetime.now().date()
    items = []
    for s in user_schedules(db, user.id):
        if not applies_today(s, today):
            continue
        c = db.query(C).filter_by(schedule_id=s.id, due_at=due_datetime(s, today)).first()
        items.append({"confirmation_id": c.id if c else None, "medicine_name": s.medicine.name,
                      "dosage": s.medicine.dosage, "time": s.time_of_day,
                      "status": c.status if c else "upcoming"})
    items.sort(key=lambda i: i["time"])
    summary = {"total": len(items),
               "taken": sum(i["status"].startswith("confirmed") for i in items),
               "pending": sum(i["status"] in ("pending", "snoozed") for i in items),
               "missed": sum(i["status"] == "not_confirmed" for i in items)}
    nxt = next((i for i in items if i["status"] == "upcoming"), None) or \
        next((i for i in items if i["status"] in ("pending", "snoozed")), None)
    g = user.guardian
    return {"patient": {"full_name": user.patient.full_name, "language": user.patient.language},
            "guardian": g and {"name": g.name, "relationship": g.relationship_type, "mobile": g.mobile},
            "summary": summary, "schedule": items, "next": nxt}
