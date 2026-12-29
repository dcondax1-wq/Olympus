@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem KALSHI LIVE (double-click). Real money, small: it shows the plan, its limits (checked before every order) and what it
rem would place right now, then YOU type the phrase I ACCEPT KALSHI LIVE RISK. Only then it starts, in the background.
rem It switches itself OFF after any stop (daily loss stop, kill switch, phone FLATTEN / KILL, a plan change): then you type
rem the phrase again. Claude never types it and this file never arms anything by itself.
rem Stop: KALSHI_STOP.bat or the phone's ZEUS Safety page. Key first: KALSHI_KEY_SETUP.bat. Code: engine\kalshi_live.py
setlocal EnableExtensions
title Kalshi - GO LIVE
cd /d "%LE_HOME%"
if not exist "%LE_HOME%engine\kalshi_live.py" goto :old
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.kalshi_live --go
echo.
pause
endlocal
exit /b

:old
echo  [FIX] This bot folder has old code. Double-click UPDATE.bat first, then KALSHI_LIVE.bat again. Nothing was changed.
echo.
pause
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click KALSHI_LIVE.bat again.
echo.
pause
exit /b 1
