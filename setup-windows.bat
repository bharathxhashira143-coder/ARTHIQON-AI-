@echo off
setlocal
cd /d "%~dp0"
echo [1/4] Checking Python and Node.js...
python --version || exit /b 1
node --version || exit /b 1
npm --version || exit /b 1

echo [2/4] Creating backend virtual environment...
if not exist backend\.venv python -m venv backend\.venv
call backend\.venv\Scripts\activate.bat

echo [3/4] Installing backend packages...
python -m pip install --upgrade pip
pip install -r backend\requirements.txt

echo [4/4] Installing frontend packages...
cd frontend
call npm ci
cd ..
if not exist .env copy .env.example .env

echo.
echo Setup complete. Run start-windows.bat to launch the app.
endlocal
