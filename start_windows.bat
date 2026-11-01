@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\activate.bat (echo Jalankan setup_windows.bat terlebih dahulu.& pause & exit /b 1)
if not exist node_modules (echo Jalankan setup_windows.bat terlebih dahulu.& pause & exit /b 1)
start "Portfolio API - FastAPI" /D "%~dp0backend" cmd /k "call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "Portfolio Frontend - React" /D "%~dp0" cmd /k "npm run dev"
echo FastAPI : http://127.0.0.1:8000/docs
echo Website : http://127.0.0.1:5173
echo Admin   : http://127.0.0.1:5173/admin
