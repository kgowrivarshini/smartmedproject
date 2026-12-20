"""Sample data.   Run:  python seed.py   (creates tables, demo doctors and a demo patient)"""
from database import Base, SessionLocal, engine
import auth
import models

DOCTORS = [
    ("Dr. Suresh Kumar", "General Physician", 4.8), ("Dr. Lakshmi Devi", "Cardiologist", 4.7),
    ("Dr. Ramesh Babu", "Diabetologist", 4.6), ("Dr. Anitha Reddy", "Pediatrician", 4.9),
    ("Dr. Venkat Rao", "Orthopedic", 4.5), ("Dr. Padma Priya", "Dermatologist", 4.4),
]
SLOTS = "09:00,09:30,10:00,10:30,11:00,11:30,14:00,14:30,15:00,16:00"


def seed_doctors(db):
    if db.query(models.Doctor).count():
        return
    for name, spec, rating in DOCTORS:  # DEMO data - not real doctors
        db.add(models.Doctor(name=name, specialization=spec, rating=rating, available_days="0,1,2,3,4,5", slots=SLOTS))
    db.commit()


def seed_demo_user(db):
    if db.query(models.User).filter_by(mobile="9876543210").first():
        return
    u = models.User(mobile="9876543210", email="ravi@example.com", password_hash=auth.hash_password("Demo@1234"))
    u.patient = models.PatientDetail(full_name="Ravi Kumar", age=62, gender="male", blood_group="B+",
                                     mobile="9876543210", language="te")
    u.guardian = models.GuardianDetail(name="Suresh Kumar", relationship_type="Son", mobile="9123456780",
                                       email="suresh@example.com")
    u.contacts.append(models.EmergencyContact(name="Dr. Suresh Kumar (family doctor)", mobile="9000000001",
                                              relationship_type="Doctor"))
    for name, dose, t, food in [("Paracetamol", "1 Tablet", "09:00", "after"), ("Vitamin D", "1 Tablet", "13:00", "after"),
                                ("Calcium", "1 Tablet", "20:00", "after")]:
        m = models.Medicine(name=name, dosage=dose, food_timing=food)
        m.schedules.append(models.MedicineSchedule(time_of_day=t))
        u.medicines.append(m)
    db.add(u)
    db.commit()


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        seed_doctors(session)
        seed_demo_user(session)
    print("Done. Demo login -> mobile: 9876543210   password: Demo@1234")
