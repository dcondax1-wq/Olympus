@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem GitHub token for the PRIVATE Olympus repo (day-privaterepo 2026-12-02, docs/GO_PRIVATE.md). One double-click, once:
rem paste the token you made on the phone (it stays hidden), it is saved in %LOCALAPPDATA%\Olympus (never in this folder),
rem then a self-test proves update + phone control + data push. It never touches the bot, its files or any order.
cd /d "%LE_HOME%"
title Liquidity Engine - GitHub token (private repo)
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
"%PY%" -X utf8 -m engine.gh_auth --setup
echo.
pause
exit /b

:nopy
echo  [FIX] Python was not found, so nothing changed. Install Python 3.12 from python.org and tick
echo        "Add python.exe to PATH", then double-click GITHUB_TOKEN.bat again.
echo.
pause
exit /b 1
