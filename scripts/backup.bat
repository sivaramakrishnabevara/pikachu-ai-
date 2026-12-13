@echo off
setlocal
cd /d "%~dp0\.."
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set dt=%%I
set STAMP=%dt:~0,8%_%dt:~8,6%
set BACKUP_DIR=storage\backups\%STAMP%
mkdir "%BACKUP_DIR%"

if exist "storage\studio_state.json" copy "storage\studio_state.json" "%BACKUP_DIR%\studio_state.json" >nul
if exist "backend\.env" echo Note: .env not copied to plain backup for security.
echo Local studio state backed up to %BACKUP_DIR%
pause
