@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\uvicorn.exe (
  echo Run setup-windows.bat first.
  exit /b 1
)
start "ARTHIQON Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8008"
start "ARTHIQON Frontend" cmd /k "cd /d %~dp0frontend && npm run dev -- --host 127.0.0.1 --port 5174"
echo Backend: http://127.0.0.1:8008/docs
echo Frontend: http://127.0.0.1:5174
endlocal
