@echo off
set "LE_HOME=%~dp0"
if not exist "%~dp0engine\" if exist "%~dp0..\..\engine\" for %%I in ("%~dp0..\..") do set "LE_HOME=%%~fI\"
rem Hyperprop personal API key (day-hyperprop 2026-12-03, docs/HYPERPROP_SETUP.md). One double-click, once: paste the key you
rem made in Hyperprop (Settings - API keys - Personal Keys, Read and write). It stays hidden, is saved in %LOCALAPPDATA%\Olympus
rem (never in this folder) and the account ids it reaches are listed. It never places an order and never arms anything.
cd /d "%LE_HOME%"
title Liquidity Engine - Hyperprop key
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
set "PYTHONIOENCODING=utf-8"
"%PY%" -X utf8 -m engine.hyperprop --key-setup
echo.
pause
