@echo off
echo Stopping PIKACHU AI owned processes...
taskkill /FI "WINDOWTITLE eq PIKACHU-AI-Backend*" /T /F >nul 2>&1
powershell -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*uvicorn*app.main:app*8765*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo PIKACHU AI stopped safely.
