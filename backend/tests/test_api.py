"""Automated tests.  Run from the backend folder:  pytest -v
They use a temporary in-memory SQLite database, so your MySQL data is never touched."""
import os
from datetime import date, datetime, timedelta

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["BACKGROUND_JOB"] = "0"
os.environ["NOTIFY_MODE"] = "demo"

import pytest
from fastapi.testclient import TestClient

from database import SessionLocal
import models
from main import app
from services.reminders import mark_missed

REG = {"full_name": "Test Patient", "age": 60, "gender": "male", "mobile": "9000011111", "password": "secret1",
       "language": "en", "guardian_name": "Guardian One", "relationship": "Son", "guardian_mobile": "9000022222"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # "with" runs start-up (creates tables + demo doctors)
        yield c


@pytest.fixture(scope="module")
def headers(client):
    token = client.post("/api/auth/register", json=REG).json()["access_token"]
    return {"Authorization": "Bearer " + token}


def test_register_login_and_duplicate(client, headers):
    assert client.post("/api/auth/register", json=REG).status_code == 409
    ok = client.post("/api/auth/login", json={"identifier": "9000011111", "password": "secret1"})
    assert ok.status_code == 200 and "access_token" in ok.json()
    assert client.post("/api/auth/login", json={"identifier": "9000011111", "password": "wrong"}).status_code == 401
    assert client.get("/api/profile").status_code == 401  # no token


def test_password_is_hashed(client, headers):
    with SessionLocal() as db:
        u = db.query(models.User).filter_by(mobile="9000011111").one()
        assert u.password_hash.startswith("pbkdf2$") and "secret1" not in u.password_hash


def test_medicine_crud(client, headers):
    r = client.post("/api/medicines", headers=headers, json={"name": "Paracetamol", "dosage": "1 Tablet", "time": "09:00"})
    assert r.status_code == 201
    mid = r.json()["id"]
    assert client.put(f"/api/medicines/{mid}", headers=headers,
                      json={"name": "Paracetamol", "dosage": "2 Tablets", "time": "10:30"}).json()["dosage"] == "2 Tablets"
    assert client.post("/api/medicines", headers=headers, json={"name": "X", "dosage": "1", "time": "25:99"}).status_code == 422
    assert len(client.get("/api/medicines", headers=headers).json()) >= 1
    assert client.delete(f"/api/medicines/{mid}", headers=headers).status_code == 204


def test_confirm_flow(client, headers):
    client.post("/api/medicines", headers=headers, json={"name": "Calcium", "dosage": "1 Tablet", "time": "20:00"})
    cid = client.post("/api/reminders/demo-trigger", headers=headers, json={}).json()["id"]
    assert any(c["id"] == cid for c in client.get("/api/reminders/due", headers=headers).json())
    assert client.post(f"/api/reminders/{cid}/confirm", headers=headers).json()["status"] == "confirmed"


def test_missed_confirmation_notifies_guardian(client, headers):
    cid = client.post("/api/reminders/demo-trigger", headers=headers, json={}).json()["id"]
    with SessionLocal() as db:  # pretend the deadline has passed
        c = db.get(models.MedicineConfirmation, cid)
        c.deadline_at = datetime.now() - timedelta(minutes=1)
        db.commit()
        mark_missed(db)
    r = client.get(f"/api/reminders/{cid}", headers=headers).json()
    assert r["status"] == "not_confirmed" and r["guardian_notified"] is True
    notes = client.get("/api/notifications", params={"confirmation_id": cid}, headers=headers).json()
    assert notes and notes[0]["status"] == "demo_logged"


def test_appointments(client, headers):
    doctors = client.get("/api/doctors", headers=headers).json()
    assert len(doctors) >= 6
    day = date.today() + timedelta(days=1)
    while day.weekday() == 6:  # demo doctors do not work on Sunday
        day += timedelta(days=1)
    body = {"doctor_id": doctors[0]["id"], "date": day.isoformat(), "slot": "10:00"}
    assert client.post("/api/appointments", headers=headers, json=body).status_code == 201
    assert client.post("/api/appointments", headers=headers, json=body).status_code == 409  # double booking
    assert len(client.get("/api/appointments", headers=headers).json()) == 1


def test_sos_requires_confirmation(client, headers):
    assert client.post("/api/sos/trigger", headers=headers, json={"confirm": False}).status_code == 400
    r = client.post("/api/sos/trigger", headers=headers, json={"confirm": True}).json()
    assert r["alerted"] >= 1
