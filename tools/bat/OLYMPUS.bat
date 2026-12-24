@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem OLYMPUS (double-click, or the OLYMPUS PC icon on the Desktop; owner 2026-12-23 "everything needs to be more simple").
rem ONE window with 5 big buttons + More instead of ~70 files: 1 TRADING ON (BOTS BACK: never arms a real account, the live
rem phrase stays yours), 2 PAUSE (shows the running pause; how to pause from the phone; LIT-only pause or full stop here),
rem 3 CHECK and FIX PC (STATUS, then CLEAN STORAGE and PC CARE, each asks Y itself), 4 SEND DATA (EXPORT ALL), 5 HELP
rem (PC DOCTOR, then the PC report to the phone so Claude can read it), M More (12 rare files), Q Quit.
rem Every button only runs a file that already exists here. No order, nothing armed, nothing deleted.
rem The work is done by scripts\olympus_menu.ps1 (docs\SIMPLE_PLAN.md part 2, docs\PC_PERFORMANCE.md).
rem Desktop icon again: add -MakeIcon. List the buttons only, run nothing: add -DryRun.
setlocal EnableExtensions
title OLYMPUS
cd /d "%LE_HOME%"
where powershell >nul 2>&1
if errorlevel 1 goto :nops
if not exist "%LE_HOME%scripts\olympus_menu.ps1" goto :old
powershell -NoProfile -ExecutionPolicy Bypass -File "%LE_HOME%scripts\olympus_menu.ps1" %*
if errorlevel 1 pause
exit /b

:old
echo  [FIX] This bot folder has old code: double-click UPDATE.bat first, then this again. Nothing was changed.
echo.
pause
exit /b

:nops
echo  [FIX] Windows PowerShell not found. Send a photo of this window to Claude.
echo.
pause
endlocal
