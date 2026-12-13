@echo off
setlocal
cd /d "%~dp0\.."

echo Starting PIKACHU AI FastAPI Backend on 127.0.0.1:8765...
start "PIKACHU-AI-Backend" /min cmd /c "cd backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765"

echo Waiting for backend health check...
timeout /t 3 /nobreak >nul
powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://127.0.0.1:8765/api/health' -TimeoutSec 5; Write-Host 'Backend OK:' $r.status } catch { Write-Host 'Backend starting...' }"

echo Starting PIKACHU AI Electron Desktop App...
pushd desktop
call npm start
popd
