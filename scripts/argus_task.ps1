<#
ARGUS v2 WATCHDOG task (night-1215; engine/argus/watchdog.py, docs/ARGUS.md).

  default   installs (or replaces) the Windows task "OlympusArgus": every 5 minutes, and at sign-in, it runs
            python -m engine.argus.watchdog --loop 285 with pythonw (no window), only while you are signed in, at most one at a
            time, limited rights. One look every 60 s at below-normal priority, a fresh process each 5 minutes: a hung look dies with its process.
            It only READS the PC (files, the process list, the bot's /api/health/alive) and writes logs\argus\. It never starts,
            stops, arms or routes the bot and never touches NinjaTrader or an order.
  -Remove   deletes the task. Nothing else.
  -DryRun   says what it would do, changes nothing.
The bot server's report keeper installs it by itself only with LE_ARGUS_TASK=1 (off by default).
#>
param(
    [switch]$Remove,
    [switch]$DryRun,
    [string]$Python = ""
)

$ErrorActionPreference = 'Continue'
trap {
    Write-Host '  [FIX] The ARGUS task could not be set up: take a photo of this window and send it to Claude.' -ForegroundColor Red
    exit 1
}
$TaskName = 'OlympusArgus'
$Root = Split-Path -Parent $PSScriptRoot

if ($Remove) {
    if ($DryRun) { Write-Host "  DRY RUN - would delete the task $TaskName"; exit 0 }
    if ($env:LE_BB_T_LOG) { Add-Content -LiteralPath $env:LE_BB_T_LOG -Value "TASK REMOVE $TaskName" }
    else {
        try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue } catch { }
        if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) { Write-Host "  [FIX] Windows did not remove the task ${TaskName}: right-click the file you opened > Run as administrator, then run it once more." -ForegroundColor Red; exit 1 }
    }
    Write-Host "  [OK] ARGUS task $TaskName removed"
    exit 0
}

if (-not $Python) {
    if ($env:LE_PYTHON) { $Python = $env:LE_PYTHON }
    else {
        $cmd = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($cmd) { try { $Python = "$(& $cmd.Source -c 'import sys; print(sys.executable)' 2>$null | Select-Object -Last 1)".Trim() } catch { $Python = '' } }   # the empty Microsoft Store alias does not run: not found
    }
}
if (-not $Python -or -not (Test-Path -LiteralPath $Python)) { Write-Host '  [FIX] python not found: the ARGUS task was not set up.'; exit 1 }
$Pyw = [System.IO.Path]::Combine((Split-Path -Parent $Python), 'pythonw.exe')
if (-not (Test-Path -LiteralPath $Pyw)) { $Pyw = $Python }
$argLine = "-X utf8 -m engine.argus.watchdog --loop 285"

if ($DryRun) {
    Write-Host "  DRY RUN - would install the task $TaskName every 5 minutes while you are signed in: $Pyw $argLine (start in $Root)"
    exit 0
}
if ($env:LE_BB_T_LOG) {
    Add-Content -LiteralPath $env:LE_BB_T_LOG -Value "TASK REGISTER $TaskName every 5 min: $Pyw $argLine"
    Write-Host "  [OK] ARGUS task ${TaskName}: every 5 minutes"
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
        -ExecutionTimeLimit (New-TimeSpan -Minutes 6) -MultipleInstances IgnoreNew -Priority 7
    $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
    $task = New-ScheduledTask -Action $action -Trigger @($daily, $logon) -Settings $settings -Principal $principal `
        -Description "OLYMPUS ARGUS: the independent health watchdog (read only). Installed from $Root"
    Register-ScheduledTask -TaskName $TaskName -InputObject $task -Force -ErrorAction Stop | Out-Null
    Write-Host "  [OK] ARGUS task ${TaskName}: every 5 minutes (read only)"
} catch {
    Write-Host "  [FIX] could not create the ARGUS task: $($_.Exception.Message)"
    exit 1
}
exit 0
