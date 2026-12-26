<#
NO FLASH (night-noflash 2026-12-05, owner: "a CMD is like flashing constantly coming up on my computer").
Run by tools\bat\NO_FLASH.bat (double-click; right-click > Run as administrator only when it asks).

1. Lists every Scheduled Task that is OURS (an exact name the repo's scripts register, or a task whose program / arguments /
   folder is inside this bot folder) with its program and how often it runs. Every other task is never changed.
2. Each of ours that would flash a console in your session (powershell / pwsh / cmd / .bat / .cmd / python.exe / py.exe /
   w32tm / conhost, run "only when you are logged on") gets a hidden launch: python.exe -> pythonw.exe next to it, anything
   else -> wscript.exe //B //Nologo scripts\hidden_run.vbs <program> <args>. Only the action changes (Set-ScheduledTask
   -Action): the schedule, the user and the settings stay as they are. SYSTEM / S4U / "whether logged on or not" tasks never
   show a window and are left alone.
3. Names what it could not change (needs Administrator).
4. Lists the console programs from this bot folder running right now (python / cmd / powershell), and whether each has a window.
5. Writes all of it to logs\no_flash.txt.
Never stops the bot or NinjaTrader, never arms, starts or trades anything.   -DryRun: only looks.
#>
param([switch]$DryRun)

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
# tools\bat\hidden.vbs waits for the program, so the task's time limit, "one at a time" and restart-on-failure keep working;
# hidden_run.vbs (does not wait) only when the first one is missing
$Vbs = Join-Path (Split-Path -Parent $PSScriptRoot) 'tools\bat\hidden.vbs'
if (-not (Test-Path -LiteralPath $Vbs)) { $Vbs = Join-Path $PSScriptRoot 'hidden_run.vbs' }
$Wscript = Join-Path $env:SystemRoot 'System32\wscript.exe'
$LogDir = Join-Path $Root 'logs'
if (-not (Test-Path -LiteralPath $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }
$Log = Join-Path $LogDir 'no_flash.txt'
$Lines = New-Object System.Collections.Generic.List[string]
function Say([string]$T) { Write-Host $T; $Lines.Add($T) }

# every task name the repo's own scripts / .bat files register (tools/task_audit.py OUR_TASKS)
$Ours = @('OlympusPCReport', 'OlympusLiveSite', 'OlympusPublishNQ', 'LiquidityEngineOps', 'LiquidityEngine',
          'LiquidityEngine-Keeper', 'LiquidityEngine-WeeklyCare', 'LiquidityEngine-IndexPause', 'LiquidityEngine-IndexResume',
          'LiquidityEngineWake', 'LiquidityEngineSleep', 'OlympusWakeDaily', 'OlympusWakeSunday', 'OlympusClock',
          'OlympusWeeklyBackup', 'OlympusAgencyMail', 'OlympusMoneyInbox', 'LE Money Engine', 'Kalshi to Jarvis', 'OlympusArgus', 'OlympusReportGuard')
$ConsoleExe = @('powershell.exe', 'pwsh.exe', 'cmd.exe', 'python.exe', 'py.exe', 'python3.exe', 'w32tm.exe', 'conhost.exe')

$isAdmin = $false
try { $isAdmin = [bool]([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) } catch { }

function Exe-Name($E) { ([string]$E).Trim().Trim('"').Replace('/', '\').Split('\')[-1].ToLower() }
function Is-Console($E) { $n = Exe-Name $E; ($ConsoleExe -contains $n) -or $n.EndsWith('.bat') -or $n.EndsWith('.cmd') }
function Every($T) {
    $out = @()
    foreach ($g in @($T.Triggers)) {
        if (-not $g) { continue }
        $kind = ([string]$g.CimClass.CimClassName) -replace '^MSFT_Task', '' -replace 'Trigger$', ''
        $iv = ''
        try { $iv = [string]$g.Repetition.Interval } catch { }
        if ($iv) { $out += "$kind every $iv" } else { $out += $kind }
    }
    if ($out.Count) { $out -join ' + ' } else { 'no trigger' }
}
function New-Hidden($A) {
    $exe = ([string]$A.Execute).Trim().Trim('"')
    $n = Exe-Name $exe
    $p = @{}
    if ($A.WorkingDirectory) { $p['WorkingDirectory'] = [string]$A.WorkingDirectory }
    if ($n -eq 'python.exe' -or $n -eq 'py.exe' -or $n -eq 'python3.exe') {
        $dir = Split-Path -Parent $exe
        $pyw = if ($dir) { Join-Path $dir $(if ($n -eq 'py.exe') { 'pyw.exe' } else { 'pythonw.exe' }) } else { 'pythonw.exe' }
        if ((-not $dir) -or (Test-Path -LiteralPath $pyw)) {
            if ($A.Arguments) { $p['Argument'] = [string]$A.Arguments }
            return New-ScheduledTaskAction -Execute $pyw @p
        }
    }
    $p['Argument'] = ("//B //Nologo `"$Vbs`" `"$exe`" " + [string]$A.Arguments).Trim()
    return New-ScheduledTaskAction -Execute $Wscript @p
}

Say ("NO FLASH  {0}  bot folder {1}  admin: {2}{3}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Root, $isAdmin, $(if ($DryRun) { '  (dry run: only looks)' } else { '' }))
if (-not (Test-Path -LiteralPath $Vbs) -or -not (Test-Path -LiteralPath $Wscript)) { Say "[!!] scripts\hidden_run.vbs or wscript.exe missing: only python tasks can be fixed" }
Say ""
Say "1. Scheduled tasks that are ours"
$rootL = $Root.ToLower()
$fixed = 0; $flash = 0; $needAdmin = @(); $all = @()
try { $all = @(Get-ScheduledTask -ErrorAction Stop) } catch { Say "[!!] could not list the scheduled tasks: $($_.Exception.Message)" }
foreach ($t in $all) {
    $mine = $Ours -contains $t.TaskName
    if (-not $mine) {
        foreach ($a in @($t.Actions)) { if (("{0} {1} {2}" -f $a.Execute, $a.Arguments, $a.WorkingDirectory).ToLower().Contains($rootL)) { $mine = $true } }
    }
    if (-not $mine) { continue }
    $logon = [string]$t.Principal.LogonType; $user = [string]$t.Principal.UserId
    $quiet = (@('S4U', 'ServiceAccount', 'Password') -contains $logon) -or ($user -match '^(NT AUTHORITY\\)?(SYSTEM|LOCAL ?SERVICE|NETWORK ?SERVICE)$')
    $acts = @($t.Actions | Where-Object { $_.Execute })
    $exes = ($acts | ForEach-Object { Exe-Name $_.Execute }) -join ', '
    $vis = @($acts | Where-Object { Is-Console $_.Execute })
    $line = "{0}{1}  [{2}]  {3}  ({4} as {5})" -f $t.TaskPath, $t.TaskName, $exes, (Every $t), $logon, $user
    if ($quiet -or $vis.Count -eq 0) { Say "  OK     $line"; continue }
    $flash++
    Say "  FLASH  $line"
    if ($DryRun) { continue }
    try {
        $new = @(foreach ($a in $acts) { if (Is-Console $a.Execute) { New-Hidden $a } else { $a } })
        Set-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -Action $new -ErrorAction Stop | Out-Null
        $fixed++
        Say ("         -> fixed: now runs {0} (hidden)" -f (Exe-Name $new[0].Execute))
    } catch {
        $needAdmin += $t.TaskName
        Say "         -> NOT changed: $($_.Exception.Message.Trim())"
    }
}
Say ("  {0} would flash, {1} fixed now, {2} not changed" -f $flash, $fixed, $needAdmin.Count)

Say ""
Say "2. Console programs from the bot folder running right now"
try {
    $procs = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object {
        (@('python.exe', 'cmd.exe', 'powershell.exe', 'pwsh.exe', 'conhost.exe', 'py.exe') -contains ([string]$_.Name).ToLower()) -and
        ([string]$_.CommandLine).ToLower().Contains($rootL) })
    foreach ($p in $procs) {
        $win = $false
        try { $win = ((Get-Process -Id $p.ProcessId -ErrorAction Stop).MainWindowHandle -ne [IntPtr]::Zero) } catch { }
        $cl = ([string]$p.CommandLine).Replace($Root, '<bot>')
        if ($cl.Length -gt 160) { $cl = $cl.Substring(0, 160) + '...' }
        Say ("  pid {0,-6} parent {1,-6} {2,-15} window: {3}  {4}" -f $p.ProcessId, $p.ParentProcessId, $p.Name, $(if ($win) { 'YES' } else { 'no' }), $cl)
    }
    if (-not $procs.Count) { Say "  none" }
} catch { Say "  could not list processes: $($_.Exception.Message)" }

Say ""
if ($needAdmin.Count -and -not $isAdmin) {
    Say "[ADMIN] Not changed without Administrator: $($needAdmin -join ', ')."
    Say "        Right-click tools\bat\NO_FLASH.bat > Run as administrator once (it changes only these tasks of ours)."
} elseif ($needAdmin.Count) {
    Say "[!!] Not changed even as Administrator: $($needAdmin -join ', '). Send a photo of this window to Claude."
} else {
    Say "Done. The black windows from our tasks should be gone. The list is in logs\no_flash.txt."
}
try { [System.IO.File]::WriteAllLines($Log, $Lines, (New-Object System.Text.UTF8Encoding($false))) } catch { }
exit 0
