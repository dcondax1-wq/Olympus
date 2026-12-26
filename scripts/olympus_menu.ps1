<#
OLYMPUS (double-click tools\bat\OLYMPUS.bat, or the OLYMPUS PC icon on the Desktop). Owner 2026-12-23: "Everything needs to be
more simple, I feel like I'm doing too much - files". ONE window, 5 big buttons + More, instead of hunting through ~70 .bat files
(docs\SIMPLE_PLAN.md part 2 and change 5). Works with the bot off: it is a plain PowerShell window, no server needed.

  1 TRADING ON       tools\bat\BOTS_BACK.bat after a Y: NinjaTrader, the bot server, the phone report. A real account is never
                     armed here; the live phrase stays the owner's own words inside START_BOT (this file never holds it).
  2 PAUSE            shows the running pause (data\entry_pause.json, read only). Already paused = nothing to do. Not paused =
                     how to pause from the phone (tell Claude, or Telegram /pause tomorrow), plus on this PC: L = LIT only
                     (tools\bat\LIT_PAUSE.bat), S = full stop (STOP_BOT.bat, asks Y itself). There is no local all-strategy
                     pause file writer here on purpose: the phone / Claude path keeps the 7-day keep-alive right.
  3 CHECK & FIX PC   tools\bat\STATUS.bat (only looks), then a Y/N for tools\bat\CLEAN_STORAGE.bat, then a Y/N for
                     tools\bat\PC_CARE.bat (each shows its own table and asks its own Y).
  4 SEND DATA        tools\bat\EXPORT_ALL.bat (safe any time: it queues what needs NinjaTrader until after hours).
  5 HELP             tools\bat\PC_DOCTOR.bat (only looks), then a Y/N to post this PC report to the phone and the Board now
                     (tools\pc_report.py: the same one run the 15-minute task does), so Claude can read it. No photo.
  M More             12 rare existing files, one plain line each; I = the Desktop icon.
  Q Quit

Every button only runs a file that already exists in this bot folder. Nothing here places, changes or cancels an order, arms an
account, deletes or moves a file, or writes into data\ (the only file it writes: %LOCALAPPDATA%\Olympus\olympus_icon_asked.txt
after a No to the icon question, so it asks once).

  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\olympus_menu.ps1            the menu
  ... -DryRun       print every button and the files it runs (and whether each exists), run nothing
  ... -MakeIcon     put the OLYMPUS PC icon on the Desktop (scripts\olympus_shortcut.ps1) and stop
  ... -NoResize     keep the window and text size as they are
Tests: tests\test_olympus_menu.py (static: every file it calls exists, no live phrase, no delete, no theme words).
#>
param(
    [switch]$DryRun,
    [switch]$MakeIcon,
    [switch]$NoResize
)

$ErrorActionPreference = 'Continue'
trap {
    Write-Host ''
    Write-Host '  [FIX] Something unexpected stopped OLYMPUS: take a photo of this window and send it to Claude.' -ForegroundColor Red
    exit 1
}

$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$IconName = 'OLYMPUS PC'
$BotPort = 8766
if ($env:PORT -match '^\d+$') { $BotPort = [int]$env:PORT }

# the 5 buttons (what -DryRun prints; each Invoke-ButtonN below runs exactly these files)
$Buttons = @(
    @{ Key = '1'; Name = 'TRADING ON';     Says = 'Bring the bot back. Never arms a real account.';      Runs = @('tools\bat\BOTS_BACK.bat') },
    @{ Key = '2'; Name = 'PAUSE';          Says = 'No new trades. Shows what is paused now.';            Runs = @('tools\bat\LIT_PAUSE.bat', 'STOP_BOT.bat') },
    @{ Key = '3'; Name = 'CHECK & FIX PC'; Says = 'Health card, free disk, speed up (each asks Y).';     Runs = @('tools\bat\STATUS.bat', 'tools\bat\CLEAN_STORAGE.bat', 'tools\bat\PC_CARE.bat') },
    @{ Key = '4'; Name = 'SEND DATA';      Says = 'All market data to the cloud, for the research.';     Runs = @('tools\bat\EXPORT_ALL.bat') },
    @{ Key = '5'; Name = 'HELP';           Says = 'Find what is wrong; send the PC report to the phone.'; Runs = @('tools\bat\PC_DOCTOR.bat', 'tools\pc_report.py') }
)

# More: the rare ones (max 12), one plain line each. Everything else stays in the old full menu (12).
$More = @(
    @{ N = '1';  Says = 'Full stop: the bot and its server off (asks Y first)';           File = 'STOP_BOT.bat' },
    @{ N = '2';  Says = 'Add a new prop account (starts held, never armed)';               File = 'ADD_ACCOUNT.bat' },
    @{ N = '3';  Says = 'Phone alerts setup (once)';                                       File = 'ALERTS_SETUP.bat' },
    @{ N = '4';  Says = 'GitHub token for SEND DATA (once)';                               File = 'tools\bat\GITHUB_TOKEN.bat' },
    @{ N = '5';  Says = 'Keep-alive OFF (then each account needs a trade by hand in 7 days)'; File = 'tools\bat\KEEPALIVE_OFF.bat' },
    @{ N = '6';  Says = 'LIT back on (only when you decide: it asks your own phrase)';     File = 'tools\bat\LIT_RESUME.bat' },
    @{ N = '7';  Says = 'Undo the PC speed changes';                                       File = 'tools\bat\UNDO_PC_TUNE.bat' },
    @{ N = '8';  Says = 'Undo the PC look changes (wallpaper, text, sorted files)';        File = 'tools\bat\UNDO_PC_MAKEOVER.bat' },
    @{ N = '9';  Says = 'Update from a code zip (when GitHub is down)';                    File = 'UPDATE_FROM_ZIP.bat' },
    @{ N = '10'; Says = 'Undo the last zip update';                                        File = 'tools\bat\UNDO_UPDATE.bat' },
    @{ N = '11'; Says = 'Contract roll (only if the March roll did not happen by itself)';  File = 'tools\bat\ROLL.bat' },
    @{ N = '12'; Says = 'The old full menu (every tool)';                                  File = 'TRADE_HOME.bat' }
)

# ------------------------------------------------------------------------------------------------ small helpers
function W([string]$Text = '', [string]$Color = 'Gray') { Write-Host $Text -ForegroundColor $Color }

function Read-Key {
    # one key press, no Enter needed; a window without a real console (ISE) falls back to typing + Enter
    try { $Host.UI.RawUI.FlushInputBuffer() } catch { }
    try {
        while ($true) {
            $k = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')
            if ($k.VirtualKeyCode -eq 27) { return 'ESC' }
            if ($k.VirtualKeyCode -eq 13) { return 'ENTER' }
            $ch = [string]$k.Character
            if ($ch.Length -gt 0 -and $ch -ne [string][char]0) { return $ch.ToUpper() }
        }
    }
    catch {
        $t = ([string](Read-Host '   Type your choice, then Enter')).Trim()
        if ($t.Length -eq 0) { return 'ENTER' }
        return $t.Substring(0, 1).ToUpper()
    }
}

function Read-YesNo([string]$Question) {
    W ''
    W "   $Question" 'White'
    W '   Press Y for yes, N for no.' 'Cyan'
    while ($true) {
        $k = Read-Key
        if ($k -eq 'Y') { return $true }
        if ($k -eq 'N' -or $k -eq 'ESC' -or $k -eq 'ENTER') { return $false }
    }
}

function Wait-Key {
    W ''
    W '   Press any key for the menu.' 'DarkGray'
    $null = Read-Key
}

function Set-Look {
    try { $Host.UI.RawUI.BackgroundColor = 'Black'; $Host.UI.RawUI.ForegroundColor = 'Gray' } catch { }
    try { $Host.UI.RawUI.WindowTitle = 'OLYMPUS' } catch { }
}

function Set-BigWindow {
    # big readable text + a full window: best effort (the classic console only; Windows Terminal keeps its own size)
    try {
        if (-not ([System.Management.Automation.PSTypeName]'OlyConsole').Type) {
            Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class OlyConsole {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct FontInfo {
        public int cbSize;
        public int nFont;
        public short sizeX;
        public short sizeY;
        public int family;
        public int weight;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
        public string face;
    }
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr GetStdHandle(int which);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool SetCurrentConsoleFontEx(IntPtr handle, bool maxWindow, ref FontInfo info);
    [DllImport("kernel32.dll")]
    static extern IntPtr GetConsoleWindow();
    [DllImport("user32.dll")]
    static extern bool ShowWindow(IntPtr hwnd, int how);
    public static bool Font(short height) {
        FontInfo f = new FontInfo();
        f.cbSize = Marshal.SizeOf(typeof(FontInfo));
        f.sizeY = height;
        f.family = 54;
        f.weight = 400;
        f.face = "Consolas";
        return SetCurrentConsoleFontEx(GetStdHandle(-11), false, ref f);
    }
    public static bool Maximize() {
        IntPtr w = GetConsoleWindow();
        if (w == IntPtr.Zero) { return false; }
        return ShowWindow(w, 3);
    }
}
'@ -ErrorAction Stop
        }
        $null = [OlyConsole]::Font(24)
        $null = [OlyConsole]::Maximize()
        Start-Sleep -Milliseconds 200
        if ($Host.UI.RawUI.WindowSize.Width -lt 110) {      # a small screen: a bit smaller, so the tables still fit
            $null = [OlyConsole]::Font(18)
            $null = [OlyConsole]::Maximize()
        }
    }
    catch { }
}

function Get-PauseText {
    # the running entry pause, READ ONLY (data\entry_pause.json, written by the phone / Claude / the dashboard)
    $f = Join-Path $Root 'data\entry_pause.json'
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try {
        $d = Get-Content -LiteralPath $f -Raw -ErrorAction Stop | ConvertFrom-Json
        $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        if ($null -eq $d.until -or [double]$d.until -le $now) { return $null }
        $ka = 'keep-alive off'
        if ($d.keepalive -eq $true) { $ka = 'the 7-day keep-alive still runs' }
        return "paused until $($d.label) ($ka)"
    }
    catch { return $null }
}

function Test-BotUp {
    # does the bot server answer on this PC (a plain connect, nothing is sent)
    $c = $null
    try {
        $c = New-Object System.Net.Sockets.TcpClient
        $a = $c.BeginConnect('127.0.0.1', $BotPort, $null, $null)
        if (-not $a.AsyncWaitHandle.WaitOne(400)) { return $false }
        $c.EndConnect($a)
        return $true
    }
    catch { return $false }
    finally { if ($c) { $c.Close() } }
}

function Invoke-Tool([string]$Rel) {
    # run ONE existing file of this bot folder in this window; it ends with its own "Press any key"
    $p = Join-Path $Root $Rel
    if (-not (Test-Path -LiteralPath $p)) {
        W ''
        W "   [FIX] $Rel is not in this bot folder. Press 5 (HELP) or tell Claude." 'Red'
        Wait-Key
        return
    }
    W ''
    W "   Opening $Rel ..." 'DarkGray'
    W ''
    & $p
    Set-Look
}

function Invoke-Python([string]$Rel) {
    $p = Join-Path $Root $Rel
    if (-not (Test-Path -LiteralPath $p)) { W "   [FIX] $Rel is not in this bot folder. Tell Claude." 'Red'; return }
    $py = 'python'
    if ($env:LE_PYTHON) { $py = $env:LE_PYTHON }
    $env:PYTHONIOENCODING = 'utf-8'
    W ''
    try { & $py -c 'pass' 2>$null; $runs = ($LASTEXITCODE -eq 0) } catch { $runs = $false }   # the empty Microsoft Store "python" starts and does nothing
    if (-not $runs) { W '   [FIX] Python did not start. Press 3 (CHECK & FIX PC) or tell Claude.' 'Red'; return }
    try { & $py -X utf8 $p } catch { W "   [FIX] It stopped: $($_.Exception.Message)" 'Red' }
}

function Show-Head([string]$Title) {
    Set-Look
    Clear-Host
    W ''
    W "   OLYMPUS  >  $Title" 'Cyan'
    W '   ------------------------------------------------------------' 'DarkCyan'
    W ''
}

function Show-Menu {
    Set-Look
    Clear-Host
    W ''
    W '   O L Y M P U S' 'Cyan'
    W '   Your PC in one place. Press a number.' 'Gray'
    W '   ------------------------------------------------------------' 'DarkCyan'
    $bot = 'OFF (press 1 to bring it back)'
    $botColor = 'Red'
    if (Test-BotUp) { $bot = 'ON'; $botColor = 'Green' }
    Write-Host '   Bot:      ' -NoNewline -ForegroundColor 'Gray'
    W $bot $botColor
    $pz = Get-PauseText
    Write-Host '   Trading:  ' -NoNewline -ForegroundColor 'Gray'
    if ($pz) { W $pz 'White' } else { W 'no pause running' 'White' }
    W ''
    foreach ($b in $Buttons) {
        Write-Host ('   [' + $b.Key + ']  ') -NoNewline -ForegroundColor 'Cyan'
        Write-Host ($b.Name.PadRight(17)) -NoNewline -ForegroundColor 'White'
        W $b.Says 'Gray'
        W ''
    }
    Write-Host '   [M]  ' -NoNewline -ForegroundColor 'Cyan'
    Write-Host ('More'.PadRight(17)) -NoNewline -ForegroundColor 'White'
    W '12 rare tools: full stop, undo, setup ...' 'Gray'
    Write-Host '   [Q]  ' -NoNewline -ForegroundColor 'Cyan'
    W 'Quit' 'White'
    W ''
}

# ------------------------------------------------------------------------------------------------ the 5 buttons
function Invoke-Button1 {
    Show-Head 'TRADING ON'
    W '   This opens NinjaTrader, starts the bot and the phone report.' 'White'
    W '   It never arms a real account and never types your phrase.' 'Gray'
    W '   While trading is paused, only the 7-day keep-alive trades.' 'Gray'
    W '   Did you stop the bot yourself? Then use START_BOT.bat in the bot folder: this button leaves it unarmed.' 'White'
    if (-not (Read-YesNo 'Bring the bot back now?')) { return }
    Invoke-Tool 'tools\bat\BOTS_BACK.bat'
}

function Invoke-Button2 {
    Show-Head 'PAUSE (no new trades)'
    $pz = Get-PauseText
    if ($pz) {
        W "   Trading is already $pz." 'Green'
        W ''
        W '   Nothing to do. Do not send a new /pause now: it would replace this one.' 'White'
        W '   Only your own words turn trading back on (tell Claude).' 'Gray'
        Wait-Key
        return
    }
    W '   No pause is running.' 'White'
    W ''
    W '   To pause ALL new trades, from your phone:' 'White'
    W '     Fastest:   tell Claude  "pause"   (Claude keeps the 7-day keep-alive running)' 'Cyan'
    W '     Telegram:  /pause tomorrow        (the keep-alive waits too, until tomorrow)' 'Cyan'
    W '   The bot keeps running, so Claude can still check this PC. An open trade keeps its stop and target.' 'Gray'
    W ''
    W '   Or on this PC now:' 'White'
    W '     [L]  Pause LIT only (no phrase needed; ATLAS and the keep-alive keep going)' 'Gray'
    W '     [S]  Full stop: the bot and its server off (asks Y first)' 'Gray'
    W '     any other key = back to the menu' 'DarkGray'
    $k = Read-Key
    if ($k -eq 'L') { Invoke-Tool 'tools\bat\LIT_PAUSE.bat' }
    elseif ($k -eq 'S') { Invoke-Tool 'STOP_BOT.bat' }
}

function Invoke-Button3 {
    Show-Head 'CHECK & FIX PC'
    W '   Step 1 of 3: the health card (it only looks, changes nothing).' 'White'
    Invoke-Tool 'tools\bat\STATUS.bat'
    Show-Head 'CHECK & FIX PC'
    if (Read-YesNo 'Step 2 of 3: free disk space? CLEAN STORAGE shows what it would free and asks Y itself.') {
        Invoke-Tool 'tools\bat\CLEAN_STORAGE.bat'
    }
    Show-Head 'CHECK & FIX PC'
    if (Read-YesNo 'Step 3 of 3: speed up this PC? PC CARE shows a table and asks Y itself.') {
        Invoke-Tool 'tools\bat\PC_CARE.bat'
    }
}

function Invoke-Button4 {
    Show-Head 'SEND DATA'
    W '   Sends all market data this PC has to your private cloud copy, for the research.' 'White'
    W '   Safe any time: what needs NinjaTrader waits until after hours and finishes by itself.' 'Gray'
    Invoke-Tool 'tools\bat\EXPORT_ALL.bat'
}

function Invoke-Button5 {
    Show-Head 'HELP'
    W '   Step 1 of 2: PC DOCTOR finds why the phone or Claude hears nothing (it only looks).' 'White'
    Invoke-Tool 'tools\bat\PC_DOCTOR.bat'
    Show-Head 'HELP'
    if (Read-YesNo 'Step 2 of 2: send this PC report to your phone and the Board now, so Claude can read it?') {
        Invoke-Python 'tools\pc_report.py'
        Wait-Key
    }
}

function Invoke-More {
    Show-Head 'More (rare tools)'
    foreach ($m in $More) {
        Write-Host ('   [' + $m.N.PadLeft(2) + ']  ') -NoNewline -ForegroundColor 'Cyan'
        W $m.Says 'White'
    }
    W ''
    Write-Host '   [ I]  ' -NoNewline -ForegroundColor 'Cyan'
    W "Put the $IconName icon on the Desktop" 'White'
    W ''
    $t = ([string](Read-Host '   Type a number (or I), then Enter. Enter alone = back')).Trim().ToUpper()
    if ($t.Length -eq 0) { return }
    if ($t -eq 'I') { Invoke-IconOffer -Force; return }
    foreach ($m in $More) {
        if ($m.N -eq $t) { Invoke-Tool $m.File; return }
    }
    W "   [FIX] $t is not on the list." 'Red'
    Start-Sleep -Seconds 1
}

# ------------------------------------------------------------------------------------------------ the one-time Desktop icon
function Invoke-IconOffer([switch]$Force) {
    $lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) ($IconName + '.lnk')
    $asked = $null
    if ($env:LOCALAPPDATA) { $asked = Join-Path (Join-Path $env:LOCALAPPDATA 'Olympus') 'olympus_icon_asked.txt' }
    if (-not $Force) {
        if (Test-Path -LiteralPath $lnk) { return }
        if ($asked -and (Test-Path -LiteralPath $asked)) { return }
    }
    Show-Head 'One icon for everything'
    if (Read-YesNo "Put the $IconName icon on the Desktop? It opens this menu.") {
        & (Join-Path $Root 'scripts\olympus_shortcut.ps1')
        Wait-Key
        return
    }
    if ($asked) {
        try {
            $null = New-Item -ItemType Directory -Force -Path (Split-Path -Parent $asked)
            Set-Content -LiteralPath $asked -Value 'no' -Encoding ASCII
        }
        catch { }
    }
    W '   OK. Not asked again: More > I puts it there later.' 'Gray'
    Start-Sleep -Seconds 1
}

# ------------------------------------------------------------------------------------------------ run
if ($DryRun) {
    W 'OLYMPUS buttons (dry run: nothing is run)' 'Cyan'
    foreach ($b in $Buttons) {
        foreach ($r in $b.Runs) {
            $ok = 'ok'
            if (-not (Test-Path -LiteralPath (Join-Path $Root $r))) { $ok = 'MISSING' }
            W ('  ' + $b.Key + '  ' + $b.Name.PadRight(15) + ' ' + $r + '  [' + $ok + ']')
        }
    }
    foreach ($m in $More) {
        $ok = 'ok'
        if (-not (Test-Path -LiteralPath (Join-Path $Root $m.File))) { $ok = 'MISSING' }
        W ('  M' + $m.N.PadRight(3) + $m.Says + ' -> ' + $m.File + '  [' + $ok + ']')
    }
    W ('  I    the Desktop icon -> scripts\olympus_shortcut.ps1')
    exit 0
}

if ($MakeIcon) {
    & (Join-Path $Root 'scripts\olympus_shortcut.ps1')
    exit 0
}

Set-Look
if (-not $NoResize) { Set-BigWindow }
Invoke-IconOffer

while ($true) {
    Show-Menu
    $k = Read-Key
    switch ($k) {
        '1' { Invoke-Button1 }
        '2' { Invoke-Button2 }
        '3' { Invoke-Button3 }
        '4' { Invoke-Button4 }
        '5' { Invoke-Button5 }
        'M' { Invoke-More }
        'Q' { Clear-Host; exit 0 }
        'ESC' { Clear-Host; exit 0 }
        default { }
    }
}
