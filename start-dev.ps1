# ARTHIQON AI — Local Development Launcher (Windows PowerShell)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting ARTHIQON AI Backend on http://127.0.0.1:8008 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; .\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8008"
Write-Host "Starting ARTHIQON AI Frontend on http://localhost:5174 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev"
