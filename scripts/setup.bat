@echo off
setlocal enabledelayedexpansion
echo ====================================================
echo   PIKACHU AI - Windows Setup & Environment Check
echo ====================================================

cd /d "%~dp0\.."

echo [1/6] Checking Python 3.11+...
python --version || (echo ERROR: Python not found in PATH & exit /b 1)

echo [2/6] Checking Node.js & npm...
node --version || (echo ERROR: Node.js not found in PATH & exit /b 1)
call npm --version || (echo ERROR: npm not found & exit /b 1)

echo [3/6] Checking FFmpeg & FFprobe...
ffmpeg -version >nul 2>&1 || echo WARNING: FFmpeg not found in PATH!
ffprobe -version >nul 2>&1 || echo WARNING: FFprobe not found in PATH!

echo [4/6] Setting up Python Virtual Environment...
if not exist "backend\.venv\Scripts\python.exe" (
    python -m venv backend\.venv
)
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

if not exist "backend\.env" (
    copy backend\.env.example backend\.env >nul
    echo Created backend\.env from template. Please set MYSQL_PASSWORD if required.
)

echo [5/6] Installing Frontend & Desktop Node Dependencies...
pushd frontend
call npm install
call npm run build
popd

pushd desktop
call npm install
call npm run build
popd

echo [6/6] Checking MySQL & Storage Folders...
for %%d in (scripts storyboards characters backgrounds scenes animations voices music subtitles thumbnails generated_videos approved_videos published_videos temporary logs reports) do (
    if not exist "storage\%%d" mkdir "storage\%%d"
)

echo.
echo Setup complete!
echo Next: Initialize MySQL schema using database\schema.sql and database\seed.sql in DBeaver or mysql CLI.
echo Then run scripts\start.bat
pause
