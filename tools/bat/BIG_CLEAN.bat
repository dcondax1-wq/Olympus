@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Liquidity Engine: BIG CLEAN (double-click; owner 2026-12-25 "clean my pc ... anything other than money related ... can go").
rem Opens ONE window: what goes, your call, what stays. Nothing is removed before the button. Then programs, junk, memory.
rem NinjaTrader, TradingView, Claude, Roblox, the bot, browsers, drivers and Windows are never offered. scripts\big_clean.ps1
setlocal EnableExtensions
title Liquidity Engine - BIG CLEAN
cd /d "%LE_HOME%"
where powershell >nul 2>&1
if errorlevel 1 goto :nops
if not exist "%LE_HOME%scripts\big_clean.ps1" goto :old
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\big_clean.ps1" %*
if errorlevel 1 pause
exit /b

:old
echo  [FIX] This bot folder is older than the cleaner: double-click UPDATE.bat first, then this again.
echo.
pause
exit /b

:nops
echo  [FIX] Windows PowerShell not found. Send a photo of this window to Claude.
echo.
pause
endlocal
