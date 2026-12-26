<#
MAKE ROOM (tools\bat\MAKE_ROOM.bat, TRADE HOME 15): free a LOT of disk on the bot's drive by using the owner's other disk.
day-makeroom 2026-12-02. The owner's PC ran down to 1.5 GB free; he has another disk and wants "a ton of room".

  1. Shows every fixed drive (letter, name, size, free) and the 15 biggest folders on the bot's drive. Your own folders
     (Users\<you>\Downloads, Videos, OneDrive ...) are LISTED so you can decide; MAKE ROOM never touches them.
  2. Picks the other disk itself (fixed, NTFS, not USB, not network, the most free space).
  3. Owner 2026-12-02 "ONE thing that solves everything": EVERY safe step runs, no questions (Windows asks Yes ONCE at the
     start; -Ask brings back one Y/N per step). A step that may not run now is skipped with its plain reason, the rest go on:
     a. the normal cleaner (scripts\clean_storage.ps1 -Yes -Extras: temp, caches, Windows Update cache, old logs / zips,
        Recycle Bin, Windows.old)
     b. MOVE big folders to <other disk>\LE_STORAGE and leave a junction at the old place, so every program keeps working:
        the bot's data\ticks, data\depth, data\of*, research\runs\_cache (never research\runs: git tracks it), logs, backups; NinjaTrader's db\tick, db\minute, backup.
        Never NinjaTrader.sqlite, workspaces, templates, bin, the bot's state files or live_model*.json.
        Only after 16:05 ET or at the weekend, bot folders only with the bot stopped, NinjaTrader folders only with it closed
        (tools\make_room.py decides and moves: copy -> check -> rename -> junction -> check -> delete old; any error = put back).
     c. hibernation off (frees the hiberfil.sys size; Windows asks Yes once) - skipped on a laptop running on battery
     d. Windows component cleanup (DISM, Windows asks Yes once, 10+ minutes)
     e. git gc on the bot folder (only when no git is running)
  4. "Freed X GB on C:, moved Y GB to D:" + logs\make_room-YYYYMMDD-HHMM.txt. The next status post's "sh" line
     (engine/self_heal) shows the new free GB.
  -DryRun: changes nothing, prints the plan.
docs\PC_PERFORMANCE.md "Make LOTS of room"; tests: tests/test_make_room.py.
#>
param(
    [switch]$DryRun,
    [switch]$Ask,           # the old way: one Y/N question per step (default: every safe step runs, no questions)
    [switch]$Elevated       # internal: this copy was started with the one Windows Yes at the start
)

$ErrorActionPreference = 'Continue'
trap {
    Write-Host ''
    Write-Host '  [FIX] Something unexpected stopped MAKE ROOM: take a photo of this window and send it to Claude. Nothing is half moved: every move puts things back on an error.' -ForegroundColor Red
    try { if ($script:Log) { Add-Content -LiteralPath $script:Log -Value ('  UNEXPECTED: ' + $_.Exception.Message) -Encoding UTF8 } } catch { }
    exit 1
}

$BotRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $BotRoot 'engine'))) { $BotRoot = (Get-Location).Path }
$MR = Join-Path $BotRoot 'tools\make_room.py'
$Stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$LogDir = Join-Path $BotRoot 'logs'
try { if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir -ErrorAction Stop | Out-Null } } catch { $LogDir = $env:TEMP }
$script:Log = Join-Path $LogDir ("make_room-" + $Stamp + ".txt")
$script:Moved = [int64]0
$script:Later = [int64]0     # skipped only because NinjaTrader / the bot was running: the closing hint line

function Say([string]$Kind, [string]$Text) {
    $c = 'Gray'
    if ($Kind -eq 'OK') { $c = 'Green' } elseif ($Kind -eq 'FIX') { $c = 'Yellow' } elseif ($Kind -eq '!!') { $c = 'Red' }
    Write-Host ("  [" + $Kind + "] " + $Text) -ForegroundColor $c
    try { Add-Content -LiteralPath $script:Log -Value ("[" + $Kind + "] " + $Text) -Encoding UTF8 } catch { }
}
function Head([string]$Text) {
    Write-Host ''; Write-Host $Text -ForegroundColor Cyan
    try { Add-Content -LiteralPath $script:Log -Value ("`r`n" + $Text) -Encoding UTF8 } catch { }
}
function Ask-YN([string]$Question) {
    if ($env:LE_T_ANSWER) { return ($env:LE_T_ANSWER -match '^(y|yes)$') }
    if (-not $Ask) { return $true }                                       # the default: every safe step, no questions
    try { $a = Read-Host ("  " + $Question + " Type Y or N, then Enter"); return ($a -match '^\s*(y|yes)\s*$') } catch { return $false }
}
function Test-Admin {
    try { return [bool]([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) } catch { return $false }
}
function Step([string]$N, [string]$Text) {
    Head ("[step " + $N + " of 7] " + $Text + "   (" + (Get-Date -Format 'HH:mm') + ")")
}
function GB([double]$B) { return ("{0:N1} GB" -f ($B / 1GB)) }
function Get-Free([string]$Drive) {
    try { return [int64]([System.IO.DriveInfo]::new($Drive.Substring(0, 2) + '\')).AvailableFreeSpace } catch { return [int64]0 }
}
function Test-Port([int]$Port) {
    $c = $null
    try {
        $c = New-Object System.Net.Sockets.TcpClient
        $iar = $c.BeginConnect('127.0.0.1', $Port, $null, $null)
        if ($iar.AsyncWaitHandle.WaitOne(400) -and $c.Connected) { return $true }
        return $false
    } catch { return $false } finally { if ($null -ne $c) { try { $c.Close() } catch { } } }
}
function Test-BotRunning {
    $port = 8766; if ($env:PORT) { try { $port = [int]$env:PORT } catch { } }
    if (Test-Port $port) { return $true }
    try {
        $ps = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { $_.Name -match '^(python|pythonw|powershell|pwsh)(\.exe)?$' -and $_.CommandLine -match 'server\.py|run_bot\.ps1|engine[\\/.]live|lit_live' })
        if ($ps.Count -gt 0) { return $true }
    } catch { }
    return $false
}
function Find-Python {
    if ($env:LE_PYTHON -and (Test-Path -LiteralPath $env:LE_PYTHON)) { return $env:LE_PYTHON }
    foreach ($v in @('.venv\Scripts\python.exe', 'venv\Scripts\python.exe')) { $p = Join-Path $BotRoot $v; if (Test-Path -LiteralPath $p) { return $p } }
    foreach ($cand in @(@('python'), @('py', '-3'))) {
        $cmd = Get-Command $cand[0] -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $cmd) { continue }
        $pre = @($cand | Select-Object -Skip 1)
        try { $exe = & $cmd.Source @pre -c "import sys; print(sys.executable)" 2>$null | Select-Object -Last 1 } catch { $exe = $null }
        if ($LASTEXITCODE -eq 0 -and $exe -and (Test-Path -LiteralPath "$exe".Trim())) { return "$exe".Trim() }
    }
    return $null
}
function Run-Py([string[]]$PyArgs) {
    $env:PYTHONIOENCODING = 'utf-8'
    $out = & $Py -X utf8 $MR @PyArgs 2>$null
    return (@($out) -join "`n")
}

Head ("MAKE ROOM" + $(if ($DryRun) { ' - DRY RUN: nothing is changed, this is the plan' } else { ' - does everything safe, no questions' }))
# ONE Windows Yes at the start (hibernation and the Windows cleanup need it); No = the rest still runs
$IsAdmin = Test-Admin
if (-not $DryRun -and -not $Elevated -and -not $IsAdmin -and $env:OS -eq 'Windows_NT') {
    Say '..' 'Windows asks ONCE now: click Yes. MAKE ROOM then continues in a new window.'
    # -NoExit (owner 12-02: 'I hit yes ... it didn't do anything'): the admin window stays open whatever happens (an early stop, an error), so he can read it
    $al = @('-NoExit', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $PSCommandPath + '"'), '-Elevated')
    if ($Ask) { $al += '-Ask' }
    try {
        $p = Start-Process -FilePath 'powershell.exe' -ArgumentList $al -Verb RunAs -Wait -PassThru -ErrorAction Stop
        Say '..' ('MAKE ROOM finished in the other window. Its full report: ' + $script:Log)
        exit $p.ExitCode
    } catch { Say 'FIX' 'You clicked No: MAKE ROOM runs anyway, without the two Windows parts (hibernation, Windows cleanup).' }
}
$Py = Find-Python
if (-not $Py -or -not (Test-Path -LiteralPath $MR)) { Say 'FIX' 'Python or tools\make_room.py not found in the bot folder. Run UPDATE, then MAKE ROOM again.'; exit 1 }
$BotDrive = $BotRoot.Substring(0, 2).ToUpperInvariant()
$FreeBefore = Get-Free $BotDrive

# ---------------------------------------------------------------------------------------------- 1. drives + biggest folders
Step "1" "Your drives and the biggest folders"
$drives = @()
try {
    foreach ($d in @(Get-CimInstance Win32_LogicalDisk -ErrorAction Stop)) {
        $bus = ''
        try { $bus = [string]((Get-Partition -DriveLetter $d.DeviceID.Substring(0, 1) -ErrorAction Stop | Get-Disk -ErrorAction Stop).BusType) } catch { }
        $drives += [pscustomobject]@{ letter = $d.DeviceID; label = [string]$d.VolumeName; fs = [string]$d.FileSystem; type = [int]$d.DriveType; bus = $bus; size = [int64]$d.Size; free = [int64]$d.FreeSpace }
    }
} catch { Say '!!' 'Windows did not list the drives.' }
foreach ($d in $drives) {
    if ($d.type -ne 3) { continue }
    $mark = ''; if ($d.letter -ieq $BotDrive) { $mark = '  <- the bot is here' }
    Write-Host ("    {0}  {1,-14} {2,8} total {3,8} free  {4} {5}{6}" -f $d.letter, $d.label, (GB $d.size), (GB $d.free), $d.fs, $d.bus, $mark)
}
$DrivesJson = Join-Path $env:TEMP ("le_make_room_drives_" + $Stamp + ".json")
ConvertTo-Json -InputObject @($drives) -Depth 3 | Set-Content -LiteralPath $DrivesJson -Encoding UTF8

Head ("   The 15 biggest folders on " + $BotDrive + " (about a minute; nothing is changed)")
$big = Run-Py @('biggest', '--drive', ($BotDrive + '\'), '--top', '15', '--budget', '60')
foreach ($ln in ($big -split "`n")) { if ($ln.Trim()) { Write-Host ("    " + $ln) } }
Say '..' '"yours" = your own files (Downloads, Videos, OneDrive ...): MAKE ROOM never touches them, you decide. "bot" = MAKE ROOM can move parts of it.'

# ---------------------------------------------------------------------------------------------- 2. the other disk
Step "2" "The other disk"
$pick = $null
try { $pick = (Run-Py @('pick', '--drives', $DrivesJson, '--bot', $BotRoot)) | ConvertFrom-Json } catch { $pick = $null }
$Dest = ''
if ($null -eq $pick) {
    Say 'FIX' 'No other disk with room found (fixed, NTFS, not USB, 20 GB+ free). The moves are skipped; the cleans below still help.'
} else {
    Say '..' ("Other disk: " + $pick.letter + " " + $pick.label + " with " + (GB $pick.free) + " free.")
    if ($DryRun -or (Ask-YN ("Use " + $pick.letter + " (" + (GB $pick.free) + " free) for the moved folders?"))) { $Dest = $pick.letter + '\LE_STORAGE' }
}

# ---------------------------------------------------------------------------------------------- 3a. the normal cleaner
Step "3" "The normal cleaner (temp files, caches, Windows Update cache, old logs and zips, Recycle Bin, Windows.old)"
$Clean = Join-Path $BotRoot 'scripts\clean_storage.ps1'
if (Test-Path -LiteralPath $Clean) {
    if ($DryRun) {
        & powershell -NoProfile -ExecutionPolicy Bypass -File $Clean -DryRun
    } elseif (Ask-YN "Run the normal cleaner now? (it shows its table and asks its own small questions)") {
        if ($Ask) { & powershell -NoProfile -ExecutionPolicy Bypass -File $Clean -Yes }
        else {
            # no questions: -Yes -Extras answer its main / Recycle Bin / Windows.old questions; its one archive-move question is
            # answered Y through its answer hook, for that child process only (it moves only its listed old archives)
            $env:LE_T_ANSWER = 'y'
            try { & powershell -NoProfile -ExecutionPolicy Bypass -File $Clean -Yes -Extras } finally { Remove-Item -Path Env:\LE_T_ANSWER -ErrorAction SilentlyContinue }
        }
    }
}

# ---------------------------------------------------------------------------------------------- 3b. move big folders + junction
Step "4" "Move big folders to the other disk (a link stays at the old place: every program keeps working)"
if ($Dest) {
    $br = '0'; if (Test-BotRunning) { $br = '1' }
    $items = $null
    try { $items = (Run-Py @('candidates', '--bot', $BotRoot, '--bot-running', $br)) | ConvertFrom-Json } catch { $items = $null }
    if ($null -eq $items) { Say 'FIX' 'Could not list the folders (send Claude a photo).' }
    foreach ($it in $items) {
        $rel = [string]$it.dest_rel
        $size = GB ([double]$it.bytes)
        if ($it.skip) { Say '..' ($rel + " (" + $size + "): skipped, " + $it.skip); continue }
        if ($it.wait) {
            Say 'FIX' ($rel + " (" + $size + "): not now, " + $it.wait)
            if ([string]$it.wait -match 'NinjaTrader is open|bot is running|not flat') { $script:Later += [int64]$it.bytes }
            continue
        }
        if ($DryRun) {
            $r = (Run-Py @('move', '--src', [string]$it.src, '--dest-root', $Dest, '--bot', $BotRoot, '--bot-running', $br, '--dry-run')) | ConvertFrom-Json
            Say '..' ([string]$r.say)
            continue
        }
        if (Ask-YN ("Move " + $rel + " (" + $size + ") to " + $Dest + "? It keeps working from the old place.")) {
            Say '..' ("Moving " + $rel + " (" + $size + "): copy, check, junction. Big folders take a few minutes...")
            $r = (Run-Py @('move', '--src', [string]$it.src, '--dest-root', $Dest, '--bot', $BotRoot, '--bot-running', $br)) | ConvertFrom-Json
            if ($null -eq $r) { Say '!!' ($rel + ": no answer from the mover (send Claude a photo)"); continue }
            if ($r.ok) { $script:Moved += [int64]$r.moved; Say 'OK' ([string]$r.say) } else { Say 'FIX' ([string]$r.say) }
        }
    }
} else { Say '..' 'No other disk chosen: nothing moves.' }

# ---------------------------------------------------------------------------------------------- 3c. hibernation off
Step "5" "Hibernation off (frees the hiberfil.sys file)"
$hib = Join-Path ($env:SystemDrive + '\') 'hiberfil.sys'
$hibBytes = [int64]0
try { $hibBytes = [int64](Get-Item -LiteralPath $hib -Force -ErrorAction Stop).Length } catch { }
$onBattery = $false; $nightly = $false
try { $nightly = [bool](Get-ScheduledTask -TaskName 'LiquidityEngineSleep' -ErrorAction SilentlyContinue) } catch { }      # scripts\schedule_pc.ps1
try { $bat = @(Get-CimInstance Win32_Battery -ErrorAction Stop); if ($bat.Count -gt 0 -and @($bat | Where-Object { $_.BatteryStatus -eq 1 }).Count -gt 0) { $onBattery = $true } } catch { }
if ($hibBytes -le 0) { Say '..' 'Hibernation is already off.' }
elseif ($nightly) { Say '..' 'Hibernation stays on: this PC sleeps in the evening and wakes itself with it (task LiquidityEngineSleep).' }
elseif ($onBattery) { Say '..' 'This is a laptop running on battery: hibernation stays on (it protects your work when the battery runs out).' }
elseif ($DryRun) { Say '..' ("Would turn hibernation off: frees " + (GB $hibBytes) + ".") }
elseif (-not (Test-Admin)) { Say 'FIX' 'Skipped: needs the Windows Yes at the start (run MAKE ROOM again and click Yes).' }
elseif (Ask-YN ("Turn hibernation off? Frees " + (GB $hibBytes) + ".")) {
    & powercfg.exe /h off 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { Say 'OK' ("Hibernation off: " + (GB $hibBytes) + " freed.") } else { Say 'FIX' 'Windows did not turn hibernation off (nothing lost).' }
}

# ---------------------------------------------------------------------------------------------- 3d. Windows component cleanup
Step "6" "Windows component cleanup (old Windows update parts; usually 1-5 GB; takes 10+ minutes, leave the window open)"
if ($DryRun) { Say '..' 'Would run: DISM /Online /Cleanup-Image /StartComponentCleanup (Windows asks Yes once).' }
elseif (-not (Test-Admin)) { Say 'FIX' 'Skipped: needs the Windows Yes at the start (run MAKE ROOM again and click Yes).' }
elseif (Ask-YN "Run the Windows component cleanup now? It can take 10 minutes or more; leave this window open.") {
    Say '..' 'Working... (10+ minutes is normal)'
    & dism.exe /Online /Cleanup-Image /StartComponentCleanup /Quiet 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { Say 'OK' 'Windows component cleanup finished.' } else { Say 'FIX' ("Windows cleanup ended with code " + $LASTEXITCODE + " (nothing lost).") }
}

# ---------------------------------------------------------------------------------------------- 3e. git gc
Step "7" "Pack the bot's code history (git gc)"
$gitDir = Join-Path $BotRoot '.git'
$git = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $git -or -not (Test-Path -LiteralPath $gitDir)) { Say '..' 'No git here: skipped.' }
elseif (@(Get-Process -Name 'git' -ErrorAction SilentlyContinue).Count -gt 0) { Say 'FIX' 'Git is busy (an update is running): skipped, run MAKE ROOM again later.' }
elseif ($DryRun) { Say '..' 'Would run: git gc --prune=now (history is never rewritten).' }
elseif (Ask-YN "Pack the code history (git gc, a minute or two)?") {
    & $git.Source -C $BotRoot gc --prune=now --quiet 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { Say 'OK' 'Code history packed.' } else { Say 'FIX' 'git gc did not finish (nothing lost).' }
}

# ---------------------------------------------------------------------------------------------- 4. the result
try { Remove-Item -LiteralPath $DrivesJson -Force -ErrorAction SilentlyContinue } catch { }
$FreeAfter = Get-Free $BotDrive
$freed = [math]::Max(0, $FreeAfter - $FreeBefore)
$to = 'the other disk'; if ($Dest) { $to = $Dest.Substring(0, 2) }
Head ("Freed " + (GB $freed) + " on " + $BotDrive + ", moved " + (GB $script:Moved) + " to " + $to + ". " + $BotDrive + " now has " + (GB $FreeAfter) + " free.")
if ($script:Later -ge 1GB) { Say 'FIX' ("For about " + [math]::Round($script:Later / 1GB) + " GB more: after 5 PM, close NinjaTrader and stop the bot, run Make room (TRADE HOME d) again, then ask Claude to bring the bot back (trading stays as it is).") }
Say '..' ("Log: " + $script:Log + ". The next PC status shows the new free space.")
# -NoExit keeps this window open after a plain exit, and the first window waits for it: end the program itself
if ($Elevated) { try { [void](Read-Host '  Press Enter to close this window') } catch { }; [Environment]::Exit(0) }
exit 0
