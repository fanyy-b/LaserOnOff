@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher 'py' nebyl nalezen. Nainstaluj Python 3.10+.
  pause
  exit /b 1
)
py -3 -m venv .venv
if errorlevel 1 goto error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto error
pip install -r requirements.txt
if errorlevel 1 goto error
if not exist config.json copy config.example.json config.json >nul
echo.
echo Instalace dokoncena. Uprav config.json a spust pair-lightburn.bat.
pause
exit /b 0
:error
echo Instalace selhala.
pause
exit /b 1
