@echo off
setlocal
cd /d "%~dp0"

echo Menjalankan FastAPI ^(backend\.venv^) dan Vite untuk jaringan LAN...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0lan_tools.ps1" -Mode StartLan
if errorlevel 1 (
    echo.
    echo Server LAN gagal dijalankan. Periksa pesan error di atas.
    pause
    exit /b 1
)
exit /b 0
