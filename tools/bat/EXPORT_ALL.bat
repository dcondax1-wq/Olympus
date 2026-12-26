@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem EXPORT ALL (day-1221-exportall, docs/EXPORT_ALL.md): ONE double-click sends every piece of market data this PC has or can
rem fetch from NinjaTrader (1-minute history 2021-26, order flow per minute, bars) to your PRIVATE GitHub repo olympus-data, for the
rem cloud research. Safe to press at any time: it never places, changes or cancels an order, never arms, never restarts the bot.
rem What needs NinjaTrader or a lot of PC (the history add-on, the pulls, the upload) runs only outside 01:50-16:00 ET on weekdays
rem and only when flat; otherwise it is QUEUED and the PC finishes it by itself every hour. Your phone shows the % (status "ex").
cd /d "%LE_HOME%"
title Liquidity Engine - Export all market data
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 tools\export_all.py run --interactive
echo.
pause
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click EXPORT_ALL.bat again.
echo.
pause
exit /b 1
