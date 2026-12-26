@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem LATE ENTRY OFF (double-click): ATLAS skips a 5m open seen more than 45 s late again (no phrase needed).
rem The running bot picks it up at its next poll. ON again: LATE_ENTRY_ON.bat
setlocal EnableExtensions
title Olympus - ATLAS LATE ENTRY OFF
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.account_b --late-entry off
"%PY%" -X utf8 -m engine.account_b --late-entry status
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click LATE_ENTRY_OFF.bat again.
echo.
pause
exit /b 1
