<#
Graceful stop of the Liquidity Engine.

  .\scripts\stop_bot.ps1                   # POST /api/live/stop (clears auto-resume), stop server + supervisor
  .\scripts\stop_bot.ps1 -KeepAutostart    # stop server + supervisor but leave the bot set to auto-resume next start
  .\scripts\stop_bot.ps1 -RestartServer    # only restart server.py (supervisor brings it back, bot auto-resumes)
  .\scripts\stop_bot.ps1 -DryRun           # print what would happen
#>
param(
    [int]$Port = 0,
    [switch]$KeepAutostart,
    [switch]$RestartServer,
    [switch]$DryRun
)

$ErrorActionPreference = 'Continue'
$script:Bad = $false
$Root = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $Root 'logs'
$PidFile = Join-Path $LogDir 'supervisor.pid'
$StopFile = Join-Path $LogDir 'supervisor.stop'
if ($Port -le 0) { if ($env:PORT) { $Port = [int]$env:PORT } else { $Port = 8766 } }
$Base = "http://127.0.0.1:$Port"

$serverPids = @()
try { $serverPids = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction Stop | Select-Object -ExpandProperty OwningProcess -Unique) } catch { }
$supPid = $null
if (Test-Path -LiteralPath $PidFile) { try { $supPid = [int](Get-Content -LiteralPath $PidFile -TotalCount 1) } catch { } }
# after a power cut the pid file stays, and Windows may have given that number to another program (NinjaTrader, a browser):
# only a PowerShell that runs run_bot.ps1 is the supervisor, anything else is left alone. One typed in an open window
# (.\scripts\run_bot.ps1) has no script name in its command line: it is the supervisor when it was already running as the pid
# file was written (only it can have written that number); a program that got the number later started later
$typed = $false
if ($supPid) {
    $w = $null
    try { $w = Get-CimInstance Win32_Process -Filter "ProcessId=$supPid" -ErrorAction Stop } catch { }
    $isSup = $false
    if ($w -and $w.Name -match '^(powershell|pwsh)(\.exe)?$') {
        if ($w.CommandLine -match 'run_bot\.ps1') { $isSup = $true }
        elseif ($w.CreationDate) {
            try { $isSup = $w.CreationDate.ToUniversalTime() -le (Get-Item -LiteralPath $PidFile -ErrorAction Stop).LastWriteTimeUtc.AddSeconds(2) } catch { }
            $typed = $isSup
        }
        elseif (-not $w.CommandLine) { $isSup = $true }
    }
    if ($w -and -not $isSup) {
        Write-Host "old pid file: $supPid is now $($w.Name), not the bot's supervisor: left alone"
        $supPid = $null
        if (-not $DryRun) { Remove-Item -LiteralPath $PidFile -ErrorAction SilentlyContinue }
    }
}

if ($DryRun) {
    Write-Host "DRY RUN - nothing stopped"
    Write-Host "  server pids on port $Port : $($serverPids -join ', ')"
    Write-Host "  supervisor pid          : $supPid"
    if (-not $KeepAutostart -and -not $RestartServer) { Write-Host "  would POST $Base/api/live/stop (clears data\autostart.json)" }
    if (-not $RestartServer) { Write-Host "  would create $StopFile and stop the supervisor" }
    Write-Host "  would stop the server process(es)"
    exit 0
}

# -RestartServer only ends the server: the supervisor (run_bot.ps1) brings it back. Without one the bot would stay down
if ($RestartServer -and -not ($supPid -and (Get-Process -Id $supPid -ErrorAction SilentlyContinue))) {
    Write-Host "[FIX] no supervisor is running, so nothing would start the server again: nothing was stopped (start it with scripts\run_bot.ps1)"
    exit 1
}

if (-not $KeepAutostart -and -not $RestartServer) {
    try {
        $r = Invoke-RestMethod -Method Post -Uri "$Base/api/live/stop" -TimeoutSec 10 -ContentType 'application/json' -Body '{}'
        Write-Host "bot stopped via API (ok=$($r.ok)); auto-resume cleared"
    } catch {
        Write-Host "API stop failed ($($_.Exception.Message)); continuing"
        # the server was not there to forget its start record, and STOP must stay stopped at the next sign-in
        $rec = Join-Path $Root 'data\autostart.json'
        if (Test-Path -LiteralPath $rec) {
            try { Remove-Item -LiteralPath $rec -Force -ErrorAction Stop; Write-Host "auto-resume cleared (the server was not running)" }
            catch { Write-Host "[FIX] could not clear data\autostart.json: the bot may start again by itself"; $script:Bad = $true }
        }
    }
}

if (-not $RestartServer) {
    if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir | Out-Null }
    Set-Content -LiteralPath $StopFile -Value (Get-Date -Format o) -Encoding ASCII
    # day-deadman 2026-12-08: the supervisor deletes supervisor.stop when it exits, so this marker tells engine/deadman.py (the
    # 15-minute report's dead-man restart) that this stop was on purpose: STOP stays stopped; -KeepAutostart (UPDATE / START's
    # restart) holds it for 1 h
    $keepWord = 'false'; if ($KeepAutostart) { $keepWord = 'true' }
    try { Set-Content -LiteralPath (Join-Path $LogDir 'stop_bot.json') -Value ('{"t": ' + [DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + ', "keep": ' + $keepWord + '}') -Encoding ASCII } catch { }
}

foreach ($p in $serverPids) {
    if ($p -and $p -ne 0) {
        try { Stop-Process -Id $p -Force -ErrorAction Stop; Write-Host "server process $p stopped" }
        catch { Write-Host "could not stop server process ${p}: $($_.Exception.Message)" }
    }
}
if (-not $serverPids) { Write-Host "no server listening on port $Port" }

if ($RestartServer) { Write-Host "supervisor will restart server.py in ~5 s"; exit 0 }

if ($supPid) {
    $deadline = (Get-Date).AddSeconds(10)
    # a typed one ends but its window stays open: it has ended when it removed its pid file, and the window is left alone
    while ((Get-Process -Id $supPid -ErrorAction SilentlyContinue) -and (Get-Date) -lt $deadline -and
           -not ($typed -and -not (Test-Path -LiteralPath $PidFile))) { Start-Sleep -Milliseconds 500 }
    $sp = Get-Process -Id $supPid -ErrorAction SilentlyContinue
    if ($typed -and -not (Test-Path -LiteralPath $PidFile)) { Write-Host "supervisor $supPid ended; its window stays open" }
    elseif ($sp) {
        Stop-Process -Id $supPid -Force -ErrorAction SilentlyContinue
        Write-Host "supervisor $supPid did not exit in 10 s; stopped it"
        Remove-Item -LiteralPath $PidFile -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $StopFile -ErrorAction SilentlyContinue
    } else { Write-Host "supervisor $supPid exited" }
} else {
    Write-Host "no supervisor pid file (was it started by run_bot.ps1?)"
    # one whose pid file is gone still reads supervisor.stop when its server ends (and deletes it): give it that moment
    $deadline = (Get-Date).AddSeconds(8)
    while ($serverPids -and (Test-Path -LiteralPath $StopFile) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }
    Remove-Item -LiteralPath $StopFile -ErrorAction SilentlyContinue
}

# the truth for the caller (STOP_BOT, MOVE_BOT): exit 1 when the server still answers or the record could not be cleared
Start-Sleep -Milliseconds 700
$still = @()
try { $still = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction Stop) } catch { }
if ($still.Count -gt 0) { Write-Host "[FIX] something still listens on port ${Port}: the bot server did not stop"; exit 1 }
if ($script:Bad) { exit 1 }
exit 0
