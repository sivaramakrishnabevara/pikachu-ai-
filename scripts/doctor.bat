@echo off
cd /d "%~dp0\.."
echo ====================================================
echo   PIKACHU AI - Diagnostic Doctor (Redacted Report)
echo ====================================================
set PYTHONPATH=backend
backend\.venv\Scripts\python.exe -c "import json; from app.utils.hardware import detect_hardware_and_environment; print(json.dumps(detect_hardware_and_environment(), indent=2))"
pause
