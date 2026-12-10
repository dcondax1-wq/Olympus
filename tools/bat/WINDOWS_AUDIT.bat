@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem WINDOWS AUDIT (double-click): a READ-ONLY look at the Windows settings that silently stop the bots (sleep, update
rem restart hours, network adapter power saving, disk space, time sync, OneDrive). It prints what needs a look and how to
rem fix it, and saves one short line for the phone status. It changes NOTHING. Guide: docs\ARGUS.md
setlocal EnableExtensions
title Olympus - Windows audit (read only)
cd /d "%LE_HOME%"
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" -X utf8 tools\win_audit.py
echo.
pause
endlocal
