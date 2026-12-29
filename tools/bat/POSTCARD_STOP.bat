@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem POSTCARD STOP (double-click). Switches the postcards OFF: no card is sent until POSTCARD_SETUP.bat again. The email autopilot is separate
rem (EMAIL_STOP.bat). Your settings and the never-again list stay.
setlocal EnableExtensions
title Agency - POSTCARD STOP
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 tools\postcards.py stop
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click POSTCARD_STOP.bat again.
echo.
pause
exit /b 1
