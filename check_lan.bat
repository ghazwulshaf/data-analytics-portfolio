@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0lan_tools.ps1" -Mode Check
if errorlevel 1 pause
