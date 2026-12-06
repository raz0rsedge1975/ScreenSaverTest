@echo off
rem Builds dist\ParticleSaver.exe (standalone, no Python needed to run it) and a copy as dist\ParticleSaver.scr.
rem Needs Python 3.10+ on Windows. The build tools go into a private .venv-build next to this file.
setlocal
cd /d "%~dp0"

if not exist ".venv-build\Scripts\python.exe" (
  python -m venv .venv-build || goto fail
)
".venv-build\Scripts\python.exe" -m pip install --upgrade pip pygame numpy pyinstaller || goto fail
".venv-build\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --name ParticleSaver particle_saver.py || goto fail

copy /y "dist\ParticleSaver.exe" "dist\ParticleSaver.scr" >nul || goto fail
echo.
echo  Done:
echo    dist\ParticleSaver.exe   run it like any program
echo    dist\ParticleSaver.scr   right click - Install, or copy to C:\Windows\System32 to pick it as screen saver
exit /b 0

:fail
echo.
echo  Build failed.
pause
exit /b 1
