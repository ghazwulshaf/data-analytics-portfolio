@echo off
setlocal
cd /d "%~dp0"

echo ==============================================
echo  DATA ANALYST PORTFOLIO - WINDOWS SETUP
echo ==============================================

where node.exe >nul 2>&1
if errorlevel 1 (
    echo Node.js tidak ditemukan. Instal Node.js LTS, lalu buka terminal baru.
    goto :failed
)
node.exe -e "process.exit(Number(process.versions.node.split('.')[0]) >= 26 ? 0 : 1)"
if errorlevel 1 (
    echo Versi Node.js harus 26 atau lebih baru sesuai package.json.
    goto :failed
)

where npm.cmd >nul 2>&1
if errorlevel 1 (
    echo npm tidak ditemukan. Periksa instalasi Node.js.
    goto :failed
)

if not exist .env copy .env.example .env >nul
if errorlevel 1 goto :failed
if not exist backend\.env copy backend\.env.example backend\.env >nul
if errorlevel 1 goto :failed

if not exist backend\.venv\Scripts\python.exe (
    echo Membuat virtual environment backend...
    where py.exe >nul 2>&1
    if not errorlevel 1 (
        py -3 -m venv backend\.venv
    ) else (
        where python.exe >nul 2>&1
        if errorlevel 1 (
            echo Python 3.11+ tidak ditemukan. Instal Python, lalu jalankan setup kembali.
            goto :failed
        )
        python.exe -m venv backend\.venv
    )
    if errorlevel 1 goto :failed
)

backend\.venv\Scripts\python.exe -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
    echo Virtual environment harus menggunakan Python 3.11 atau lebih baru.
    goto :failed
)

echo Memasang dependency backend ke backend\.venv...
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto :failed

echo Memasang dependency frontend dari package-lock.json...
call npm.cmd ci
if errorlevel 1 goto :failed

if not exist backend\.venv\Scripts\python.exe goto :failed
if not exist node_modules\vite\bin\vite.js goto :failed

echo.
echo Setup selesai.
echo Backend akan dijalankan dengan backend\.venv\Scripts\python.exe.
echo Frontend akan dijalankan dengan Vite melalui node_modules.
echo Periksa root .env dan backend\.env sebelum menjalankan server.
echo Jalankan start_windows.bat untuk localhost atau start_lan.bat untuk LAN.
pause
exit /b 0

:failed
echo.
echo Setup gagal. Perbaiki pesan di atas, lalu jalankan setup_windows.bat kembali.
pause
exit /b 1
