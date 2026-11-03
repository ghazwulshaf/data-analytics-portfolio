@echo off
setlocal
cd /d "%~dp0"

echo Menghentikan server backend dan frontend yang dijalankan oleh project...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0lan_tools.ps1" -Mode Stop
if errorlevel 1 (
    echo.
    echo Server belum seluruhnya berhenti. Periksa pesan error di atas.
    pause
    exit /b 1
)
exit /b 0
