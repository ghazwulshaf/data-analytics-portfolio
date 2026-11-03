@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0lan_tools.ps1" -Mode StartLocalhost
if errorlevel 1 (
    echo.
    echo Server localhost tidak berhasil dijalankan. Baca pesan error di atas.
    pause
    exit /b 1
)
