"""SmartMed API entry point.  Run:  uvicorn main:app --reload --port 8000
Interactive API docs: http://localhost:8000/docs"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import config
import models  # noqa: F401  (makes sure all tables are registered)
from database import Base, SessionLocal, engine
from routes import auth_routes, doctor_routes, emergency_routes, medicine_routes, reminder_routes
from seed import seed_doctors
from services.reminders import mark_missed


def _missed_job():
    db = SessionLocal()
    try:
        mark_missed(db)
    finally:
        db.close()


async def _loop():
    while True:
        await asyncio.sleep(30)
        try:
            await asyncio.to_thread(_missed_job)
        except Exception as exc:
            print("background job error:", exc)


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)  # creates tables if they do not exist yet
    db = SessionLocal()
    try:
        seed_doctors(db)  # demo doctors (only when the table is empty)
    finally:
        db.close()
    task = asyncio.create_task(_loop()) if config.BACKGROUND_JOB else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="SmartMed API", version="1.0.0", lifespan=lifespan)
# Bearer-token auth (no cookies), so allowing any origin is safe for development.
# In production set CORS_ORIGINS to your real frontend address.
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

for r in (auth_routes, medicine_routes, reminder_routes, doctor_routes, emergency_routes):
    app.include_router(r.router)


@app.get("/api/health", tags=["system"])
def health():
    return {"status": "ok", "notify_mode": config.NOTIFY_MODE}
