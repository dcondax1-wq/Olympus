@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Liquidity Engine: NO FLASH (double-click once). Stops the black windows that flash up: every Scheduled Task of OURS that
rem would open a console (powershell, cmd, a .bat, python.exe, w32tm) is switched to a hidden launch (pythonw.exe, or
rem scripts\hidden_run.vbs through wscript). Only tasks the bot made; the schedule and user stay the same. It also lists the
rem bot programs running right now. Never stops the bot or NinjaTrader. Log: logs\no_flash.txt. scripts\no_flash.ps1
rem If it says [ADMIN]: right-click NO_FLASH.bat > Run as administrator once.
setlocal EnableExtensions
title Liquidity Engine - NO FLASH
cd /d "%LE_HOME%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\no_flash.ps1" %*
echo.
pause
endlocal
