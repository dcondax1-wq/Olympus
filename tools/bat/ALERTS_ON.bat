@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem ALERTS ON (double-click): the alert bus back on (Telegram / Discord first, ntfy + the Olympus app as backups).
setlocal EnableExtensions
title Olympus - ALERTS ON
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 tools\alerts_setup.py on
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click ALERTS_ON.bat again.
echo.
pause
exit /b 1
