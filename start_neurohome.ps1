Set-Location $PSScriptRoot
Write-Host "Starting NEUROHOME (Backend + Production Web UI) on http://localhost:8000 ..." -ForegroundColor Cyan
python -c "import serial" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Warning "pyserial is not installed, so COM ports cannot be detected. Run: pip install -r requirements.txt"
}
Start-Process "http://localhost:8000"
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
