@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0lan_tools.ps1" -Mode Stop
if errorlevel 1 (
    echo.
    echo Sebagian server mungkin belum berhenti. Baca pesan error di atas.
    pause
    exit /b 1
)
