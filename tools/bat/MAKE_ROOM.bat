@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Liquidity Engine: MAKE ROOM (double-click, or TRADE HOME 15). Frees a LOT of disk on the bot's drive using your other disk:
rem NO QUESTIONS (Windows asks Yes once): shows drives + 15 biggest folders, picks the other disk, then runs: the normal cleaner,
rem MOVE big folders (ticks, depth, order flow, research runs, logs, backups, NinjaTrader's old tick / minute data) there with a
rem junction left behind so everything keeps working, hibernation off, Windows component cleanup, git gc.
rem Moves only after 16:05 ET or at the weekend, with the bot stopped and NinjaTrader closed. Your own files are never touched.
rem Plan only: MAKE_ROOM.bat -DryRun   One Y/N per step: -Ask      Log: logs\make_room-YYYYMMDD-HHMM.txt      docs\PC_PERFORMANCE.md
setlocal EnableExtensions
title Liquidity Engine - MAKE ROOM
cd /d "%LE_HOME%"
where powershell >nul 2>&1
if errorlevel 1 goto :nops
if not exist "%LE_HOME%scripts\make_room.ps1" goto :noscript
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\make_room.ps1" %* & echo. & pause & exit /b

:noscript
echo  [FIX] scripts\make_room.ps1 is missing: run UPDATE first, then MAKE ROOM again.
echo.
pause
exit /b 1

:nops
echo  [FIX] Windows PowerShell not found. Send a photo of this window to Claude.
echo.
pause
endlocal
