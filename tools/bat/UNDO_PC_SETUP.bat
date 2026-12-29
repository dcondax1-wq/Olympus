@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem UNDO PC SETUP (double-click, night-pcsetup 2026-12-15): puts back every setting PC_SETUP.bat changed. Windows asks once for
rem Administrator: click Yes. The old values come from logs\pc_setup\state.json (power plan values, Windows Update
rem settings, network adapter power saving, the Defender exclusions it added, NinjaTrader's config.xml from its backup:
rem only with NinjaTrader closed). Never arms, never trades. tools\pc_setup.py --undo
setlocal EnableExtensions
title Olympus - UNDO PC SETUP
fltmc >nul 2>&1
if errorlevel 1 goto :elevate
cd /d "%LE_HOME%"
set "PY=python"
if exist "%LE_HOME%.venv\Scripts\python.exe" set "PY=%LE_HOME%.venv\Scripts\python.exe"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopython
"%PY%" -X utf8 tools\pc_setup.py --undo
goto :end

:elevate
echo  Asking Windows for Administrator (click Yes)...
rem the path and the arguments go over in variables: an apostrophe in a folder name cannot break them, and --undo is kept
set "LE_SELF=%~f0"
set "LE_ARGS=%*"
powershell -NoProfile -Command "$a = @{ FilePath = $env:LE_SELF; ErrorAction = 'Stop' }; if ($env:LE_ARGS) { $a.ArgumentList = $env:LE_ARGS }; try { Start-Process @a -Verb RunAs } catch { exit 1 }"
if errorlevel 1 goto :noadmin
endlocal
exit /b 0

:noadmin
echo  [FIX] Windows said no. Right-click UNDO_PC_SETUP.bat ^> Run as administrator.
goto :end

:nopython
echo  [FIX] Python not found. Install Python 3.12 from python.org and tick "Add python.exe to PATH".

:end
echo.
pause
endlocal
