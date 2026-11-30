@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Nejprve spust install.bat
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m laser_on_off
pause
