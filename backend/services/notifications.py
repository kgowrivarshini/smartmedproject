"""Sending alerts to guardians. DEMO mode (default) only saves the message in the database
and prints it - nothing leaves your computer. Set NOTIFY_MODE=twilio in .env for real SMS."""
import base64
import smtplib
import urllib.parse
import urllib.request
from email.message import EmailMessage

import config
import models


def _phone(number: str) -> str:
    """Twilio needs international format. 10-digit numbers are treated as Indian (+91)."""
    n = number.replace(" ", "")
    return n if n.startswith("+") else "+91" + n[-10:] if len(n) >= 10 else n


def _send_sms(to: str, text: str) -> str:
    if config.NOTIFY_MODE != "twilio" or not config.TWILIO_ACCOUNT_SID:
        print(f"[DEMO SMS] to={to}: {text}")
        return "demo_logged"
    url = f"https://api.twilio.com/2010-04-01/Accounts/{config.TWILIO_ACCOUNT_SID}/Messages.json"
    data = urllib.parse.urlencode({"To": _phone(to), "From": config.TWILIO_FROM_NUMBER, "Body": text}).encode()
    req = urllib.request.Request(url, data=data)
    token = base64.b64encode(f"{config.TWILIO_ACCOUNT_SID}:{config.TWILIO_AUTH_TOKEN}".encode()).decode()
    req.add_header("Authorization", "Basic " + token)
    try:
        urllib.request.urlopen(req, timeout=10)
        return "sent"
    except Exception as exc:  # network error, wrong credentials, ...
        print("SMS failed:", exc)
        return "failed"


def _send_email(to: str, text: str) -> str:
    if not config.SMTP_HOST:
        print(f"[DEMO EMAIL] to={to}: {text}")
        return "demo_logged"
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = "SmartMed alert", config.SMTP_USER, to
    msg.set_content(text)
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
            smtp.starttls()
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(msg)
        return "sent"
    except Exception as exc:
        print("Email failed:", exc)
        return "failed"


def send_message(db, user_id, recipient, channel, text, confirmation_id=None):
    """Send one message and store a record of it in the notifications table."""
    status = _send_email(recipient, text) if channel == "email" else _send_sms(recipient, text)
    note = models.Notification(user_id=user_id, confirmation_id=confirmation_id, channel=channel,
                               recipient=recipient, message=text, status=status)
    db.add(note)
    db.commit()
    return note


def notify_guardian(db, conf, channel="sms", respect_prefs=True):
    """Alert the guardian that a medicine was not confirmed. Returns the Notification or None."""
    user = conf.user
    g, p = user.guardian, user.patient
    if g is None:
        return None
    if respect_prefs and not (g.notify_enabled and p.family_alerts):
        return None
    recipient = g.email if channel == "email" else g.mobile
    if not recipient:
        return None
    med = conf.schedule.medicine
    text = (f"SmartMed alert: {p.full_name} has NOT confirmed taking {med.name} ({med.dosage}) "
            f"scheduled at {conf.due_at:%I:%M %p}. Please check on them. Patient mobile: {p.mobile}")
    note = send_message(db, user.id, recipient, channel, text, conf.id)
    conf.guardian_notified = True
    db.commit()
    return note
