@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating project virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 (
    echo Could not create the virtual environment. Install Python 3.10 or newer and try again.
    exit /b 1
  )
)

call ".venv\Scripts\activate.bat"
echo Installing or checking Python dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check your network connection and retry.
  exit /b 1
)

echo.
echo Campus Pulse is starting at http://127.0.0.1:5000
echo Press Ctrl+C to stop the server.
python app.py
