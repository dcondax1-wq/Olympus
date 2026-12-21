@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Liquidity Engine: PC MAKEOVER (double-click; owner 2026-12-20 "laggy ... the background ... the font ... fix it all").
rem One run: speed (PC care, no questions), sharp ClearType text, dark mode, the Olympus wallpaper, a tidy taskbar, the
rem screen's best refresh rate (15-second Y check, goes back by itself), the right text size, and Desktop / Downloads
rem sorted into folders (nothing deleted; .csv, .zip, shortcuts and .bat files never moved). NinjaTrader and the bot keep
rem running. Undo everything: tools\bat\UNDO_PC_MAKEOVER.bat. scripts\pc_makeover.ps1, docs\PC_PERFORMANCE.md
setlocal EnableExtensions
title Liquidity Engine - PC MAKEOVER
cd /d "%LE_HOME%"
where powershell >nul 2>&1
if errorlevel 1 goto :nops
if not exist "%LE_HOME%scripts\pc_makeover.ps1" goto :old
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\pc_makeover.ps1" %*
echo.
pause
exit /b

:old
echo  [FIX] This bot folder is older than the makeover: double-click UPDATE.bat first, then this again.
echo.
pause
exit /b

:nops
echo  [FIX] Windows PowerShell not found. Send a photo of this window to Claude.
echo.
pause
endlocal
