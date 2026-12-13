@echo off
setlocal
cd /d "%~dp0\.."
echo [1/3] Building React Frontend (Electron relative paths)...
pushd frontend
set ELECTRON_BUILD=true
call npm run build || exit /b 1
set ELECTRON_BUILD=
popd

echo [2/3] Building Electron Main/Preload...
pushd desktop
call npm install || exit /b 1
call npm run build || exit /b 1
echo [3/3] Packaging Windows NSIS Installer...
call npm run pack || exit /b 1
popd

echo Installer build complete! Check desktop\release\
pause
