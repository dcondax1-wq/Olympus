<#
OLYMPUS ON THIS PC (docs/os/MAC.md). One pasted line in PowerShell starts it (no admin):
    irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1 | iex
Everything goes to %USERPROFILE%\.olympus: Python (its own copy) and the Olympus core. It starts at sign-in without a window. It never touches the bot,
NinjaTrader or their files, sends nothing and buys nothing. Safe to run again: that is also how it is updated. Take it away, records stay:
    & ([scriptblock]::Create((irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1))) -Remove
#>
param([switch]$Remove, [switch]$NoBrowser)
$Ref = $env:OLY_REF; if (-not $Ref) { $Ref = 'pc' }
$Raw = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/' + $Ref; $Url = 'http://127.0.0.1:4870'; $UvV = '0.11.32'
$Base = Join-Path $env:USERPROFILE '.olympus'; $Bin = Join-Path $Base 'bin'; $Py = Join-Path $Base 'py\Scripts\python.exe'; $Keep = Join-Path $Base 'app\core\mac\keep.py'
$Lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus core.lnk'; $Now = @{ stopped = $false }
function Say([string]$T, [string]$C = 'Gray') { Write-Host ('  ' + $T) -ForegroundColor $C }
function Stop-Core {        # only our own Python, known by its folder; first the keeper, so that it starts nothing again
    foreach ($part in @('keep\.py', '-m core')) { Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Base) -and $_.CommandLine -match $part } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }
    Start-Sleep -Seconds 1
}
function Test-Core { try { $r = [Net.HttpWebRequest]::Create($Url + '/api/status'); $r.Proxy = $null; $r.Timeout = 3000; $r.GetResponse().Close(); return $true } catch { return $false } }

function Start-Core([int]$Seconds = 40) {       # the keeper, without a window; true when Olympus answers
    $w = Join-Path $Base 'py\Scripts\pythonw.exe'; if (-not (Test-Path -LiteralPath $w) -or -not (Test-Path -LiteralPath $Keep)) { return $false }
    Start-Process -FilePath $w -ArgumentList ('"' + $Keep + '"') -WorkingDirectory $Base
    for ($n = 0; $n -lt $Seconds; $n++) { if (Test-Core) { return $true }; Start-Sleep -Seconds 1 }; return (Test-Core)
}
function Restore-Core {     # an update that failed after Olympus was stopped never leaves him without it: the copy he has starts again, and if that one does not answer, the one before it
    if (-not $Now.stopped -or (Test-Core)) { return }
    Stop-Core; if (Start-Core) { Say 'The Olympus you had is on again.'; return }
    if (-not (Test-Path -LiteralPath (Join-Path $Base 'app.old'))) { return }; $b = @('app', 'app.old') | ForEach-Object { Join-Path $Base ($_ + '\core\mac\fetch.py') } | Where-Object { (Test-Path -LiteralPath $_) -and (Select-String -LiteralPath $_ -Pattern '--back' -SimpleMatch -Quiet) } | Select-Object -First 1; if (-not $b) { return }
    Stop-Core; $t = Join-Path $env:TEMP 'olympus-back.py'; Copy-Item -LiteralPath $b -Destination $t -Force; $got = (& $Py $t --back $Base 2>&1 | Out-String).Trim(); $bad = $LASTEXITCODE; Remove-Item -LiteralPath $t -Force
    if (-not $bad -and (Start-Core)) { Say ('The Olympus from before is on again. ' + $got) }
}
function Find-Bot {         # the same places as scripts/big_clean.ps1; the folder is only read
    $c = @(); $desks = @((Join-Path $env:USERPROFILE 'Desktop'), (Join-Path $env:USERPROFILE 'OneDrive\Desktop')); $sh = New-Object -ComObject WScript.Shell
    foreach ($l in @(Get-ChildItem -LiteralPath $desks -Filter '*.lnk' -ErrorAction SilentlyContinue)) { try { $s = $sh.CreateShortcut($l.FullName); foreach ($p in @($s.WorkingDirectory, (Split-Path -Parent $s.TargetPath))) { for ($i = 0; $p -and $i -lt 3; $i++) { $c += $p; $p = Split-Path -Parent $p } } } catch { } }
    foreach ($d in $desks + @($env:USERPROFILE, (Join-Path $env:USERPROFILE 'Documents'), (Join-Path $env:USERPROFILE 'Downloads'), 'C:\')) { $c += (Join-Path $d 'nq-liquidity-engine'); $c += (Join-Path $d 'Olympus') }
    foreach ($p in $c) { try { if ((Test-Path -LiteralPath (Join-Path $p 'server.py')) -and (Test-Path -LiteralPath (Join-Path $p 'engine\ninjatrader.py'))) { return $p } } catch { } }
}
function Copy-StopLists {   # who must never be written to or called: from the bot folder into Olympus, on this PC only. The names stay unseen; a list never gets shorter (the third list, agency_never.json, already lives in .olympus)
    $to = Join-Path $Base 'stop-lists'; New-Item -ItemType Directory -Path $to -Force | Out-Null; $bot = Find-Bot; if (-not $bot) { return }
    foreach ($f in @('agency\suppress.txt', 'agency\calls\out\optouts.json', 'agency_never.json')) {
        $a = Get-Item -LiteralPath (Join-Path $bot $f) -ErrorAction SilentlyContinue; if (-not $a) { continue }; $b = Join-Path $to $a.Name
        if (-not (Test-Path -LiteralPath $b) -or $a.Length -ge (Get-Item -LiteralPath $b).Length) { Copy-Item -LiteralPath $a.FullName -Destination $b -Force; Say ('EDITH has the do-not-contact list ' + $a.Name) }
    }
}

function Install-Olympus {
    Set-Location -LiteralPath $env:USERPROFILE      # never stand in the folder that is replaced
    $ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    if ($Remove) {
        Stop-Core; Remove-Item -LiteralPath $Lnk -Force -ErrorAction SilentlyContinue
        foreach ($d in @('app', 'app.old', 'app.new', 'py', 'python', 'uv-cache', 'site', 'screen')) { $p = Join-Path $Base $d; if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Recurse -Force } }
        Say ('Olympus is gone from this PC. Your records stay in ' + (Join-Path $Base 'core.db') + '.') 'Green'; return
    }
    Say 'Olympus on this PC. About 2 minutes.' 'Cyan'; New-Item -ItemType Directory -Path $Bin -Force | Out-Null
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $Base 'python'; $env:UV_CACHE_DIR = Join-Path $Base 'uv-cache'

    Say '1 of 3  Python'
    $uv = Join-Path $Bin 'uv.exe'; $c = Get-Command uv.exe -ErrorAction SilentlyContinue; if ($c) { $uv = $c.Source }
    if (-not (Test-Path -LiteralPath $uv)) {
        $f = Join-Path $env:TEMP 'olympus-uv.ps1'; Invoke-WebRequest -UseBasicParsing -Uri ('https://astral.sh/uv/' + $UvV + '/install.ps1') -OutFile $f; $env:UV_INSTALL_DIR = $Bin; $env:UV_NO_MODIFY_PATH = '1'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $f *> $null; Remove-Item -LiteralPath $f -Force; if (-not (Test-Path -LiteralPath $uv)) { throw 'The Python helper (uv) did not install. Is the PC online?' }
    }
    $ErrorActionPreference = 'Continue'     # a program that writes a remark is not a fault: from here the exit codes count
    if (-not (Test-Path -LiteralPath $Py)) {
        & $uv python install -q --no-bin 3.13; if ($LASTEXITCODE) { throw 'Python did not install.' }
        & $uv venv -q --clear --managed-python --python 3.13 (Join-Path $Base 'py'); if ($LASTEXITCODE) { throw 'Python did not install.' }
    }
    & $uv pip install -q --python $Py tzdata; if ($LASTEXITCODE) { throw 'The list of time zones did not install.' }      # Windows has none of its own that Python can read

    Say '2 of 3  Olympus'
    $f = Join-Path $env:TEMP 'olympus-fetch.py'; try { Invoke-WebRequest -UseBasicParsing -Uri ($Raw + '/core/mac/fetch.py') -OutFile $f -ErrorAction Stop } catch { throw 'Olympus did not download. Is the PC online?' }
    Stop-Core; $Now.stopped = $true
    $got = (& $Py $f $Base $Ref 2>&1 | Out-String).Trim(); if ($LASTEXITCODE) { throw $got }; Say ('done: ' + $got); Remove-Item -LiteralPath $f -Force

    Say '3 of 3  Starts by itself'
    if (Test-Core) { throw ('Something else already answers at ' + $Url + '. Close the window where Olympus runs, then run the same line again.') }
    $w = Join-Path $Base 'py\Scripts\pythonw.exe'; $s = (New-Object -ComObject WScript.Shell).CreateShortcut($Lnk); $s.TargetPath = $w; $s.Arguments = '"' + $Keep + '"'; $s.WorkingDirectory = $Base; $s.Description = 'Olympus core'; $s.Save()
    if (-not (Start-Core)) { throw ('Olympus did not start. Its last words: ' + ((Get-Content -LiteralPath (Join-Path $Base 'core.log') -Tail 3 -ErrorAction SilentlyContinue) -join ' ')) }

    Copy-StopLists
    Push-Location (Join-Path $Base 'app'); & $Py -m core.mac.check; $fine = -not $LASTEXITCODE; Pop-Location
    if (-not $NoBrowser) { Start-Process $Url }
    Say ('OLYMPUS IS ON: ' + $Url) 'Green'
    $a = @(Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | Sort-Object { $_.MediaType -ne '802.3' })
    if ($a.Count) { Say ('To let the MacBook wake this PC, tell JARVIS on the Mac:   my PC address is ' + $a[0].MacAddress); if ($a[0].MediaType -ne '802.3') { Say 'This PC is on Wi-Fi. Waking works reliably only with a network cable.' 'Yellow' } }
    if (-not $fine) { throw 'Olympus is on, but not all of it works: see DOES NOT WORK above.' }
}
$Was = Get-Location
try { Install-Olympus } catch { Write-Host ''; Say ('STOPPED: ' + $_.Exception.Message) 'Yellow'; Restore-Core; Say 'Your records are untouched. Send Claude a photo of this window.' }
Set-Location -LiteralPath $Was.Path
