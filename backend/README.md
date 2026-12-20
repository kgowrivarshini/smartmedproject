# SmartMed Backend (FastAPI + MySQL)

REST API for **SmartMed – Medicine Reminder with Voice Assistant**. Python 3.10+.

## 1. Setup (step by step)
```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows      |  source venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
```

## 2. MySQL database
1. Install MySQL 8 and make sure it is running.
2. Create the database, user and tables: `mysql -u root -p < sql/schema.sql`
   (creates database `smartmed`, user `smartmed_user` / password `smartmed_pass`, all 10 tables and 6 DEMO doctors).
3. `copy .env.example .env` (Mac/Linux: `cp`) and check `DATABASE_URL`. **Change `SECRET_KEY`.**
4. Create the demo patient: `python seed.py`

> If `DATABASE_URL` is missing the app falls back to a local SQLite file so you can try it without MySQL. Use MySQL for the real project.

## 3. Run
```bash
uvicorn main:app --reload --port 8000
```
Open http://localhost:8000/docs – interactive API documentation (try every endpoint there).

## 4. Test login
| Mobile | Password |
|---|---|
| `9876543210` | `Demo@1234` |

(Patient "Ravi Kumar", guardian "Suresh Kumar", 3 medicines, Telugu.) You can also register a new account.

## 5. How the reminder workflow works
1. Every medicine has a schedule (`HH:MM`, daily or weekly).
2. When the time arrives, the next `GET /api/reminders/due` call creates a **pending** confirmation. The frontend polls this every 15 s, rings the alarm and speaks the reminder (browser text-to-speech).
3. The patient must press **I Took Medicine** → `POST /api/reminders/{id}/confirm` → `confirmed`. Snooze (`/snooze`) only delays the ring; it never extends the deadline.
4. If nothing is pressed within `CONFIRM_WINDOW_MINUTES` (default 10), a background job (every 30 s) and every API call set the status to **`not_confirmed`** and notify the guardian. Switching off the alarm is *not* treated as taking the medicine.
5. Testing shortcut: `POST /api/reminders/demo-trigger` rings a reminder immediately. Set `CONFIRM_WINDOW_MINUTES=1` in `.env` to see the guardian alert quickly.

## 6. Notifications (DEMO mode vs real)
Default `NOTIFY_MODE=demo`: alerts are **saved in the `notifications` table and printed in the terminal – no real SMS is sent**. The app labels them "DEMO MODE".
* Real SMS: create a Twilio account, then in `.env` set `NOTIFY_MODE=twilio`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` (trial accounts can only text verified numbers; 10-digit numbers are sent as +91). Code: `services/notifications.py`.
* E-mail: fill `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`.

## 7. API summary (all under `/api`, JSON; protected routes need `Authorization: Bearer <token>`)
| Method & path | Purpose |
|---|---|
| POST `/auth/register` | Create account + patient + guardian + preferences (returns token) |
| POST `/auth/login` | `{identifier (email/mobile), password}` → token |
| GET / PUT `/profile` | Read / partially update patient, guardian, preferences, language |
| GET / POST `/medicines` · GET / PUT / DELETE `/medicines/{id}` | Medicine CRUD (includes schedule: `time`, `repeat`, `weekdays`) |
| GET `/reminders/dashboard` | Today's schedule, summary counts, next medicine |
| GET `/reminders/due` | Reminders that should ring now |
| GET `/reminders/history` · GET `/reminders/{id}` | Confirmation records |
| POST `/reminders/{id}/confirm` · `/snooze` | Explicit confirmation / snooze |
| POST `/reminders/demo-trigger` | Testing helper |
| GET `/notifications` · POST `/notifications/guardian` | Alert log · send guardian alert (`channel`: sms/email) |
| GET `/doctors?search=` · GET `/doctors/{id}/availability?date=YYYY-MM-DD` | Demo doctor list / free slots |
| GET / POST `/appointments` · DELETE `/appointments/{id}` | Booking (double booking → 409) |
| GET / POST `/emergency-contacts` · DELETE `/emergency-contacts/{id}` | Emergency contacts |
| POST `/sos/trigger` | `{confirm:true}` required; alerts guardian + contacts |
| GET `/health` | Server check |

## 8. Project layout
`main.py` app + background job · `config.py` settings · `database.py` · `models.py` tables · `schemas.py` validation · `auth.py` hashing + JWT · `routes/` endpoints · `services/` reminder logic + notifications · `seed.py` sample data · `sql/schema.sql` · `tests/`.
Passwords are stored only as salted PBKDF2-SHA256 hashes. (The folder is `sql/`, not `database/`, to avoid clashing with `database.py`.)

## 9. Automated tests
`pytest -v` (uses an in-memory SQLite database, never your MySQL data).

## 10. Troubleshooting
* **`Can't connect to MySQL`** – is MySQL running? Check user/password/port in `DATABASE_URL`.
* **`cryptography` / `caching_sha2_password` error** – `pip install cryptography`.
* **Frontend shows "Cannot reach the server"** – backend not running, or wrong `API_BASE` in `frontend/js/config.js`.
* **`ModuleNotFoundError`** – activate the virtual environment and run `pip install -r requirements.txt`.
* **Port 8000 busy** – use `--port 8001` and update `config.js`.
* Special characters in the MySQL password must be URL-encoded in `DATABASE_URL`.
