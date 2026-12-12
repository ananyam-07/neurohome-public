@echo off
cd /d "%~dp0"
echo Starting NEUROHOME (Backend + Production Web UI) on http://localhost:8000 ...
python -c "import serial" >nul 2>&1
if errorlevel 1 (
  echo WARNING: pyserial is not installed, so COM ports cannot be detected.
  echo Run: pip install -r requirements.txt
)
start "" http://localhost:8000
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
