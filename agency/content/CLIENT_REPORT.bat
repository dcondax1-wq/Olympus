@echo off
rem Monthly client report (docs\AGENCY_CONTENT.md): last month's one-page report + the email, for one client. Double-click.
rem It asks four things: the client id, the Google review count now and a month ago, and the form export (drag the CSV in).
rem Reads the client list the CRM saved (data\agency\clients.json, crm.json or leads.json).
rem Out: data\agency\reports\<client>\<month>\report.pdf (attach it), email.txt (paste it), report.html.
setlocal EnableExtensions
cd /d "%~dp0..\.."
set "PY=python"
if defined LE_PYTHON set "PY=%LE_PYTHON%"
"%PY%" --version >nul 2>&1
if errorlevel 1 goto :nopy
set "CID="
set "REV="
set "REVB="
set "LEADS="
set /p CID=  Client id (as in the client list):
if defined CID set "CID=%CID:"=%"
if "%CID%"=="" goto :nocid
set /p REV=  Google reviews now (Enter to skip):
set /p REVB=  Google reviews a month ago (Enter to skip):
set /p LEADS=  Form export CSV - drag the file here (Enter to skip):
rem a dragged file with a space in its path arrives inside quotes: take them off here, one pair goes back on below
if defined LEADS set "LEADS=%LEADS:"=%"
set "ARGS=--id "%CID%" --month last"
if not "%REV%"=="" set "ARGS=%ARGS% --reviews %REV%"
if not "%REVB%"=="" set "ARGS=%ARGS% --reviews-before %REVB%"
if not "%LEADS%"=="" set "ARGS=%ARGS% --leads "%LEADS%""
"%PY%" -X utf8 agency\content\client_report.py %ARGS%
if errorlevel 1 goto :failed
echo.
echo  [OK] Done. Attach report.pdf and paste email.txt into your email to the client.
start "" explorer "data\agency\reports"
pause
exit /b 0

:failed
echo.
echo  [FIX] Something went wrong above. Send a photo of this window to Claude.
pause
exit /b 1

:nocid
echo  [FIX] No client id typed. Run it again.
pause
exit /b 1

:nopy
echo  [FIX] Python was not found. Send a photo of this window to Claude.
pause
exit /b 1
