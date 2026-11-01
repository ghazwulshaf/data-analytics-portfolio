@echo off
setlocal
cd /d "%~dp0"
echo ==============================================
echo  DATA ANALYST PORTFOLIO - DEVELOPMENT SETUP
echo ==============================================
node -v
if errorlevel 1 (echo Node.js belum terpasang.& pause & exit /b 1)
py --version
if errorlevel 1 (echo Python belum terpasang.& pause & exit /b 1)
if not exist .env copy .env.example .env
if not exist backend\.env copy backend\.env.example backend\.env
if not exist backend\.venv py -3 -m venv backend\.venv
call backend\.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
call deactivate
npm install
echo.
echo Setup selesai. Periksa root .env dan backend\.env, lalu jalankan start_windows.bat.
echo Ganti SECRET_KEY dan ADMIN_PASSWORD di backend\.env sebelum pertama kali start.
pause
