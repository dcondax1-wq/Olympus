<#
Helper run by the tasks that scripts\schedule_pc.ps1 creates. Not meant to be run by hand.
  -Mode wake   start the LiquidityEngine supervisor task (if it is not running) and NinjaTrader (if a path is given)
  -Mode sleep  hibernate, unless the bot reports an open position: then retry every 10 min until 18:00 ET
Lines go to logs\schedule-YYYYMMDD.log.
#>
param(
    [ValidateSet('wake', 'sleep')][string]$Mode,
    [int]$Port = 8766,
    [string]$NinjaTrader = ""
)
$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root 'logs'
if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }
function Log([string]$t) {
    $line = "[schedule] {0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $t
    try { Add-Content -LiteralPath (Join-Path $LogDir ("schedule-{0}.log" -f (Get-Date -Format 'yyyyMMdd'))) -Value $line } catch { }
    Write-Host $line
}
function Get-BotState {
    try { return Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/live/state" -TimeoutSec 5 } catch { return $null }
}

if ($Mode -eq 'wake') {
    Log "wake: starting"
    $bot = Get-ScheduledTask -TaskName 'LiquidityEngine' -ErrorAction SilentlyContinue
    if ($bot) {
        if ($bot.State -ne 'Running') { Start-ScheduledTask -TaskName 'LiquidityEngine'; Log "started task LiquidityEngine" }
        else { Log "task LiquidityEngine already running" }
    } else { Log "task LiquidityEngine is missing: run scripts\install_autostart.ps1" }
    if ($NinjaTrader) {
        if (Get-Process -Name 'NinjaTrader' -ErrorAction SilentlyContinue) { Log "NinjaTrader already running" }
        else { Start-Process -FilePath $NinjaTrader; Log "started NinjaTrader ($NinjaTrader)" }
    }
    # keep the screen from sleeping for a minute so the session is fully back, then let the bot's keep-awake take over
    Start-Sleep -Seconds 60
    $s = Get-BotState
    if ($s) { Log ("bot state: running={0} model={1}" -f $s.running, $s.state.model_state) } else { Log "bot not answering yet on port $Port (the supervisor may still be starting)" }
    exit 0
}

# a missed evening is not made up: Windows starts a missed task when the PC comes on again, maybe the next morning
try {
    $sb = "$(@((Get-ScheduledTask -TaskName 'LiquidityEngineSleep' -ErrorAction Stop).Triggers)[0].StartBoundary)"
    if ($sb -match 'T(\d\d):(\d\d)' -and $sb -notmatch 'Z$') {
        $now = Get-Date
        $late = ($now.Hour * 60 + $now.Minute) - ([int]$Matches[1] * 60 + [int]$Matches[2])
        if ($late -lt -75) { $late += 1440 }
        if ($late -gt 75) { Log "sleep: $late min after the planned time, the PC was off then: staying awake"; exit 0 }
    }
} catch { }
# sleep: never hibernate on top of an open position
$et = [TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')
$deadline = [TimeZoneInfo]::ConvertTimeToUtc([DateTime]::SpecifyKind((Get-Date).Date.AddHours(18), 'Unspecified'), $et)
# every account counts, not only the first one, and also when the server does not answer: engine.ops_checks --update-guard reads
# the state files of all of them (exit 1 = a trade or a setup is open, 0 / 2 = flat). No answer at all = treat it as open.
function Test-AnyTradeOpen {
    $s = Get-BotState
    if ($s -and $s.state -and $s.state.position) { return $true }
    $py = $env:LE_PYTHON
    if (-not $py) { $py = Join-Path $Root '.venv\Scripts\python.exe'; if (-not (Test-Path -LiteralPath $py)) { $py = 'python' } }
    Push-Location $Root
    $code = 99
    try { $global:LASTEXITCODE = 99; & $py -X utf8 -m engine.ops_checks --update-guard 2>$null | Out-Null; $code = $global:LASTEXITCODE } catch { $code = 99 }
    Pop-Location
    if ($code -eq 0 -or $code -eq 2) { return $false }
    if ($code -ne 1) { Log "sleep: could not check the accounts (code $code): staying awake" }
    return $true
}
while ($true) {
    $open = Test-AnyTradeOpen
    if (-not $open) { break }
    if ((Get-Date).ToUniversalTime() -ge $deadline) { Log "sleep: position still open at 18:00 ET, giving up (PC stays on)"; exit 0 }
    Log "sleep: position open, retrying in 10 min"
    Start-Sleep -Seconds 600
}
if ($NinjaTrader -and (Get-Process -Name 'NinjaTrader' -ErrorAction SilentlyContinue)) { Log "NinjaTrader left running (hibernation keeps it)" }
Log "sleep: hibernating"
Start-Sleep -Seconds 5
& shutdown.exe /h
if ($LASTEXITCODE -ne 0) { Log "sleep: Windows did not hibernate (code $LASTEXITCODE; hibernation may be off: run scripts\schedule_pc.ps1 once as Administrator): the PC stays on"; exit 1 }
