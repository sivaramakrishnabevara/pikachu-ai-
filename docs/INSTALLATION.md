# PIKACHU AI — Installation Guide

## Prerequisites
- Windows 10 / 11 (64-bit)
- Python 3.11+
- Node.js 20+ & npm
- MySQL 8.0 Community Server
- FFmpeg & FFprobe in `PATH`
- Ollama (with `qwen3:4b` or `qwen3:1.7b`)
- Optional: eSpeak NG (`te` Telugu voice) for offline narration when internet is unavailable

## Setup Steps
1. Run `scripts\setup.bat` from the project root.
2. Open DBeaver (or MySQL CLI) and execute `database\schema.sql` followed by `database\seed.sql`.
3. Copy `backend\.env.example` to `backend\.env` and enter your local `MYSQL_PASSWORD`.
4. Run `scripts\doctor.bat` to verify all system dependencies.
5. Run `scripts\start.bat` to launch FastAPI + Electron Desktop App.
6. To enable automatic Windows startup at logon:
   `powershell -ExecutionPolicy Bypass -File scripts\install-startup.ps1`
