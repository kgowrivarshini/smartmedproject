@echo off
REM Double-click to set up and start the SmartMed backend (http://localhost:8000)
cd /d "%~dp0"
if not exist venv\Scripts\python.exe python -m venv venv
call venv\Scripts\activate
python -m pip install -r requirements.txt
python seed.py
python -m uvicorn main:app --reload --port 8000
pause
