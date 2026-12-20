SMARTMED - COMPLETE PROJECT  (frontend + backend)
=================================================
Extract this ZIP into a NEW empty folder (do not mix it with older copies).
You get two folders:  backend\  and  frontend\

You need: Python 3.10+  (check with: python --version)

A) START THE BACKEND  (keep this window open)
   Easy way : double-click backend\start_backend.bat
   Manual   : open a Command Prompt in the backend folder (the one with main.py) and run
                 python -m venv venv
                 venv\Scripts\activate
                 python -m pip install -r requirements.txt
                 python seed.py
                 python -m uvicorn main:app --reload --port 8000
   Check    : open http://localhost:8000/api/health  ->  {"status":"ok",...}

B) START THE WEBSITE  (second window, keep it open)
   Easy way : double-click frontend\start_frontend.bat
   Manual   : Command Prompt in the frontend folder (the one with login.html) and run
                 python serve.py

C) OPEN IN CHROME/EDGE
   http://localhost:5500/check.html   <- self-check, every line should say OK
   http://localhost:5500/login.html   <- the app
   Login: mobile 9876543210   password Demo@1234

Notes
 - Data is saved in a local SQLite file (backend\smartmed_dev.db). To use MySQL see backend\README.md.
 - Guardian SMS/e-mail run in DEMO mode (saved + printed in the backend window, nothing is really sent).
 - Doctors and appointments are demo data.
 - To test the missed-medicine alert fast, set CONFIRM_WINDOW_MINUTES=1 in backend\.env and restart the backend.
 - Later conversion to an Android/iOS app: see frontend\README.md.
