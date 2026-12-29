@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem LATE ENTRY ON (double-click; owner yes 2026-12-15): ATLAS E4 late entry on its own account. Asks for the live phrase.
rem A 5m open seen 45-120 s late still enters with a LIMIT at most 2 pts worse than the open; past it = no trade. OFF: LATE_ENTRY_OFF.bat
setlocal EnableExtensions
title Olympus - ATLAS LATE ENTRY ON
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.account_b --late-entry on
"%PY%" -X utf8 -m engine.account_b --late-entry status
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click LATE_ENTRY_ON.bat again.
echo.
pause
exit /b 1
