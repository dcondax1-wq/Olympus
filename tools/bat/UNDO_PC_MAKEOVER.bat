@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Liquidity Engine: UNDO PC MAKEOVER (double-click). Puts back everything PC_MAKEOVER.bat changed on this account: every
rem setting it wrote (with its old value), the old wallpaper, the old screen mode, and every file it sorted goes back to the
rem Desktop / Downloads. Reads %LOCALAPPDATA%\Olympus\pc_makeover_state.json. The speed part (PC care) has its own undo:
rem tools\bat\UNDO_PC_TUNE.bat. NinjaTrader and the bot are never touched. scripts\pc_makeover.ps1
setlocal EnableExtensions
title Liquidity Engine - UNDO PC MAKEOVER
cd /d "%LE_HOME%"
where powershell >nul 2>&1
if errorlevel 1 goto :nops
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\pc_makeover.ps1" -Undo
echo.
pause
exit /b

:nops
echo  [FIX] Windows PowerShell not found. Send a photo of this window to Claude.
echo.
pause
endlocal
