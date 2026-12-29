<#
REPORT GUARD task (owner 2026-12-15: the phone report must keep itself running; engine/report_guard.py).

  default   installs (or replaces) the Windows task "OlympusReportGuard": every 5 minutes, and at sign-in, it runs
            python -m engine.report_guard with pythonw (no window), only while you are signed in, at most one at a time, limited
            rights, 10 minutes at most. When the phone report has not posted for 20 minutes it stops a stuck report run (that
            process only), clears a stale report lock, lets the network watch try its fix and runs the report again.
            It never starts, stops, arms or routes the bot and never touches NinjaTrader or an order.
  -Remove   deletes the task. Nothing else.
  -DryRun   says what it would do, changes nothing.
The bot server's report keeper installs it by itself at every start (LE_REPORT_GUARD=0 = off).
Tests: tests\test_report_guard.py (LE_BB_T_LOG=<file>: the task is written to that file instead of Task Scheduler).
#>
param(
    [switch]$Remove,
    [switch]$DryRun,
    [string]$Python = ""
)

$ErrorActionPreference = 'Continue'
trap {
    Write-Host '  [FIX] The report guard task could not be set up: take a photo of this window and send it to Claude.' -ForegroundColor Red
    exit 1
}
$TaskName = 'OlympusReportGuard'
$Root = Split-Path -Parent $PSScriptRoot

if ($Remove) {
    if ($DryRun) { Write-Host "  DRY RUN - would delete the task $TaskName"; exit 0 }
    if ($env:LE_BB_T_LOG) { Add-Content -LiteralPath $env:LE_BB_T_LOG -Value "TASK REMOVE $TaskName" }
    else {
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue } catch { }
        if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) { Write-Host "  [FIX] Windows did not remove the task ${TaskName}: right-click the file you opened > Run as administrator, then run it once more." -ForegroundColor Red; exit 1 }
    }
    Write-Host "  [OK] report guard task $TaskName removed"
    exit 0
}

if (-not $Python) {
    if ($env:LE_PYTHON) { $Python = $env:LE_PYTHON }
    else {
        $cmd = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($cmd) { try { $Python = "$(& $cmd.Source -c 'import sys; print(sys.executable)' 2>$null | Select-Object -Last 1)".Trim() } catch { $Python = '' } }   # the empty Microsoft Store alias does not run: not found
    }
}
if (-not $Python -or -not (Test-Path -LiteralPath $Python)) { Write-Host '  [FIX] python not found: the report guard task was not set up.'; exit 1 }
$Pyw = [System.IO.Path]::Combine((Split-Path -Parent $Python), 'pythonw.exe')
if (-not (Test-Path -LiteralPath $Pyw)) { $Pyw = $Python }
$argLine = "-X utf8 -m engine.report_guard"

if ($DryRun) {
    Write-Host "  DRY RUN - would install the task $TaskName every 5 minutes while you are signed in: $Pyw $argLine (start in $Root)"
    exit 0
}
if ($env:LE_BB_T_LOG) {
    Add-Content -LiteralPath $env:LE_BB_T_LOG -Value "TASK REGISTER $TaskName every 5 min: $Pyw $argLine"
    Write-Host "  [OK] report guard task ${TaskName}: every 5 minutes"
    exit 0
}
try {
    $user = "$env:USERDOMAIN\$env:USERNAME"
    $action = New-ScheduledTaskAction -Execute $Pyw -Argument $argLine -WorkingDirectory $Root
    $every = New-ScheduledTaskTrigger -Once -At '00:00' -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Days 1)
    $daily = New-ScheduledTaskTrigger -Daily -At '00:00'
    $daily.Repetition = $every.Repetition
    $logon = New-ScheduledTaskTrigger -AtLogOn -User $user
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew -Priority 7
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
    $task = New-ScheduledTask -Action $action -Trigger @($daily, $logon) -Settings $settings -Principal $principal `
        -Description "OLYMPUS: keeps the phone report running (engine\report_guard.py). Installed from $Root"
    Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force -ErrorAction Stop | Out-Null
    Write-Host "  [OK] report guard task ${TaskName}: every 5 minutes"
} catch {
    Write-Host "  [FIX] could not create the report guard task: $($_.Exception.Message)"
    exit 1
}
exit 0
