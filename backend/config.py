"""Reads settings from environment variables / the .env file."""
import os
from dotenv import load_dotenv

load_dotenv()  # loads .env if it exists (real environment variables win)

# If DATABASE_URL is missing we fall back to a local SQLite file so the app still starts.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smartmed_dev.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-secret-change-me")
TOKEN_EXPIRE_HOURS = int(os.getenv("TOKEN_EXPIRE_HOURS", "12"))
CONFIRM_WINDOW_MINUTES = float(os.getenv("CONFIRM_WINDOW_MINUTES", "10"))
SNOOZE_MINUTES = float(os.getenv("SNOOZE_MINUTES", "2"))
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
NOTIFY_MODE = os.getenv("NOTIFY_MODE", "demo").lower()
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
BACKGROUND_JOB = os.getenv("BACKGROUND_JOB", "1") == "1"  # checks missed medicines every 30 s
