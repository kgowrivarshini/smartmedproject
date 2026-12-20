@echo off
REM Double-click to start the SmartMed website (http://localhost:5500)
cd /d "%~dp0"
python serve.py
pause
