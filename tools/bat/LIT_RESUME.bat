@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem LIT RESUME (double-click): LIT routes live entries again. Asks for the live phrase; refused while a LIT position is open (flat only).
rem A missing / broken data\lit_pause.json keeps LIT PAUSED (owner 2026-12-21). Pause again: LIT_PAUSE.bat
setlocal EnableExtensions
title Olympus - LIT RESUME
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.lit_pause --resume
"%PY%" -X utf8 -m engine.lit_pause --status
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click LIT_RESUME.bat again.
echo.
pause
exit /b 1
