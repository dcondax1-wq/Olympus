@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem LIT PAUSE (double-click; owner 2026-12-21): no NEW LIT entry on any account (the 50K, 25K #2, Rapids). No phrase needed.
rem LIT still runs in shadow (logged 'would have traded'); an open LIT trade is managed to its exit; ATLAS + keep-alive unchanged. Resume: LIT_RESUME.bat
setlocal EnableExtensions
title Olympus - LIT PAUSE
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.lit_pause --pause
"%PY%" -X utf8 -m engine.lit_pause --status
echo.
pause
endlocal
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click LIT_PAUSE.bat again.
echo.
pause
exit /b 1
