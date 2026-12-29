<#
PC MAKEOVER (double-click tools\bat\PC_MAKEOVER.bat; undo: tools\bat\UNDO_PC_MAKEOVER.bat). Owner 2026-12-20: "my computer is just
very laggy. I don't like the background. I think the font's not the best ... Files, settings, display, all of that I want fixed."

One run, in this order, each step printed in plain words:
  1. BEFORE: memory, CPU, disk, days since the last restart, the 8 programs using the most memory, screen mode, text size.
  2. SPEED: scripts\pc_care.ps1 -Yes (power plan, startup apps, background apps, animations off; its own undo:
     tools\bat\UNDO_PC_TUNE.bat). Skipped with -NoSpeed.
  3. SHARP TEXT: ClearType font smoothing ON right now (an older "best performance" setting switches it off and makes every
     letter jagged), visual effects "custom" (animations stay off), thumbnails and icon-label shadows back.
  4. LOOK: dark mode for Windows and apps, the accent colour taken from the wallpaper (not painted on title bars), the Olympus
     wallpaper (black + neon purple, 3840x2160, all three copied to %LOCALAPPDATA%\Olympus\wallpaper so a right-click
     > "Set as desktop background" switches), JPEG kept at full quality, a tidy taskbar (search as an icon, no Task View,
     Widgets, Chat or Copilot buttons).
  5. SCREEN: the fastest refresh rate the screen offers at its resolution (a 144 Hz screen left at 60 Hz feels laggy), and the
     screen's own native resolution when Windows reports it (one screen only). After a change the screen blinks once and you
     have 15 seconds to press Y; no Y = it goes back by itself. The right text size is worked out from the screen's real size;
     if Windows' Scale is off, Display settings opens at the end with the number to pick.
  6. FILES: loose files on the Desktop go into Desktop\Files\<Pictures|Videos|Music|Documents|Archives>; Downloads files older
     than 14 days go into Downloads\Sorted\<type>. NEVER moved: shortcuts, .bat/.cmd/.ps1/.exe on the Desktop, folders, .csv,
     .zip, .json, .txt (TradingView exports and the code zip live there), anything changed in the last day. Nothing is
     deleted, ever. Skipped with -NoFiles.
  7. Windows' taskbar restarts once (Explorer) so the changes show; open File Explorer windows close.
  8. AFTER + one line, and tips (restart if it has run for a week, the biggest memory user, an old graphics driver).

Every change is written to %LOCALAPPDATA%\Olympus\pc_makeover_state.json BEFORE it is made, with the old value; -Undo puts
back every registry value, the old wallpaper, the old screen mode and every moved file. Running it twice is safe.
NinjaTrader, python and the bot are never closed or changed; nothing is downloaded or installed; no Administrator needed
(pc_care asks Windows once for its own part).

  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\pc_makeover.ps1            (tools\bat\PC_MAKEOVER.bat)
  ... -DryRun        shows what it would do, changes nothing
  ... -Undo          puts everything back (tools\bat\UNDO_PC_MAKEOVER.bat)
  ... -Look aurora   another wallpaper (orbit = default, aurora, graphite)
  ... -NoSpeed -NoFiles -NoDisplay   skip that part
Tests: tests/test_pc_makeover.py. Wallpapers: tools/pc_look/make_wallpapers.py.
#>
param(
    [switch]$DryRun,
    [switch]$Undo,
    [string]$Look = 'orbit',
    [switch]$NoSpeed,
    [switch]$NoFiles,
    [switch]$NoDisplay
)

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $Root 'scripts'))) { $Root = (Get-Location).Path }
$StateDir = Join-Path $env:LOCALAPPDATA 'Olympus'
$StateFile = Join-Path $StateDir 'pc_makeover_state.json'
$WallDir = Join-Path $StateDir 'wallpaper'
$LogDir = Join-Path $Root 'logs'
if (-not (Test-Path -LiteralPath $LogDir)) { $LogDir = $StateDir }
New-Item -ItemType Directory -Path $StateDir -Force -ErrorAction SilentlyContinue | Out-Null
New-Item -ItemType Directory -Path $LogDir -Force -ErrorAction SilentlyContinue | Out-Null
$Log = Join-Path $LogDir ('pc_makeover-' + (Get-Date -Format 'yyyyMMdd-HHmm') + '.txt')
$Done = New-Object System.Collections.Generic.List[string]
$Tips = New-Object System.Collections.Generic.List[string]

function Say([string]$Tag, [string]$Text) {
    $c = 'Gray'
    if ($Tag -eq 'OK') { $c = 'Green' } elseif ($Tag -eq 'FIX') { $c = 'Yellow' } elseif ($Tag -eq 'TIP') { $c = 'Cyan' }
    Write-Host ('  [' + $Tag + '] ' + $Text) -ForegroundColor $c
    try { Add-Content -LiteralPath $Log -Value ('  [' + $Tag + '] ' + $Text) -Encoding UTF8 } catch { }
}
function Head([string]$Text) {
    Write-Host ''
    Write-Host ('  ==== ' + $Text + ' ====') -ForegroundColor Cyan
    try { Add-Content -LiteralPath $Log -Value ('==== ' + $Text) -Encoding UTF8 } catch { }
}

# ------------------------------------------------------------------ Windows calls (no Administrator)
$Sig = @'
using System;
using System.Runtime.InteropServices;
public static class OlyWin {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct DEVMODE {
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmDeviceName;
        public short dmSpecVersion; public short dmDriverVersion; public short dmSize; public short dmDriverExtra; public int dmFields;
        public int dmPositionX; public int dmPositionY; public int dmDisplayOrientation; public int dmDisplayFixedOutput;
        public short dmColor; public short dmDuplex; public short dmYResolution; public short dmTTOption; public short dmCollate;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string dmFormName;
        public short dmLogPixels; public int dmBitsPerPel; public int dmPelsWidth; public int dmPelsHeight;
        public int dmDisplayFlags; public int dmDisplayFrequency;
        public int dmICMMethod; public int dmICMIntent; public int dmMediaType; public int dmDitherType;
        public int dmReserved1; public int dmReserved2; public int dmPanningWidth; public int dmPanningHeight;
    }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct DISPLAY_DEVICE {
        public int cb;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string DeviceName;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceString;
        public int StateFlags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceID;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)] public string DeviceKey;
    }
    [DllImport("user32.dll", CharSet = CharSet.Unicode, EntryPoint = "SystemParametersInfoW")]
    public static extern bool SpiStr(uint action, uint uParam, string vParam, uint winIni);
    [DllImport("user32.dll", EntryPoint = "SystemParametersInfoW")]
    public static extern bool SpiPtr(uint action, uint uParam, IntPtr vParam, uint winIni);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern bool EnumDisplayDevices(string dev, uint i, ref DISPLAY_DEVICE dd, uint flags);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern bool EnumDisplaySettings(string dev, int mode, ref DEVMODE dm);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int ChangeDisplaySettingsEx(string dev, ref DEVMODE dm, IntPtr hwnd, uint flags, IntPtr lParam);
    [DllImport("user32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr SendMessageTimeout(IntPtr h, uint msg, UIntPtr w, string l, uint flags, uint timeout, out UIntPtr result);
}
'@
$HaveWin = $true
try { Add-Type -TypeDefinition $Sig -ErrorAction Stop } catch { if (-not ('OlyWin' -as [type])) { $HaveWin = $false } }

function Broadcast-Change([string]$What) {
    if (-not $HaveWin) { return }
    try { $r = [UIntPtr]::Zero; [void][OlyWin]::SendMessageTimeout([IntPtr]0xffff, 0x001A, [UIntPtr]::Zero, $What, 2, 3000, [ref]$r) } catch { }
}

# ------------------------------------------------------------------ the undo file
function New-State { [pscustomobject]@{ v = 1; t = (Get-Date).ToString('s'); reg = @(); wallpaper = $null; display = @(); moves = @() } }
$StateBad = $false
function Load-State {
    $script:StateBad = $false
    if (-not (Test-Path -LiteralPath $StateFile)) { return (New-State) }
    try {
        $s = Get-Content -LiteralPath $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json
        return [pscustomobject]@{ v = 1; t = $s.t; reg = @($s.reg | Where-Object { $_ }); wallpaper = $s.wallpaper;
                                  display = @($s.display | Where-Object { $_ }); moves = @($s.moves | Where-Object { $_ }) }
    } catch {   # keep the unreadable file: the next save would write over the only record of the old settings
        $keep = $StateFile + '.unreadable-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
        try { Copy-Item -LiteralPath $StateFile -Destination $keep -Force -ErrorAction Stop } catch { $keep = $StateFile }
        $script:StateBad = $true
        Say 'FIX' ('The undo file could not be read. Kept as ' + $keep + '; send it to Claude.')
        return (New-State)
    }
}
function Save-State {
    if ($DryRun) { return }
    try { $script:State | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $StateFile -Encoding UTF8 -ErrorAction Stop } catch { Say '..' ('Could not write the undo file: ' + $_.Exception.Message) }
}
$State = Load-State

function Reg-Get([string]$Path, [string]$Name) {
    try { $p = Get-ItemProperty -LiteralPath $Path -Name $Name -ErrorAction Stop; return @{ ok = $true; v = $p.$Name } } catch { return @{ ok = $false; v = $null } }
}
function Set-Look([string]$Path, [string]$Name, $Value, [string]$Kind, [string]$Why) {
    $cur = Reg-Get $Path $Name
    if ($cur.ok -and ([string]$cur.v -eq [string]$Value)) { Say 'OK' ($Why + ' (already)'); return $true }
    if ($DryRun) { Say '..' ('Would: ' + $Why); return $true }
    $key = $Path + '|' + $Name
    if (-not ($script:State.reg | Where-Object { $_.k -eq $key })) {
        $script:State.reg = @($script:State.reg) + @([pscustomobject]@{ k = $key; path = $Path; name = $Name; existed = $cur.ok; v = $cur.v; kind = $Kind })
        Save-State
    }
    try {
        if (-not (Test-Path -LiteralPath $Path)) { New-Item -Path $Path -Force -ErrorAction Stop | Out-Null }
        New-ItemProperty -LiteralPath $Path -Name $Name -Value $Value -PropertyType $Kind -Force -ErrorAction Stop | Out-Null
        Say 'OK' $Why
        return $true
    } catch { Say '..' ($Why + ': Windows did not allow it (' + $_.Exception.Message + ')'); return $false }
}

# ------------------------------------------------------------------ health snapshot (read only)
function Snap {
    $o = [ordered]@{}
    try {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop
        $o.ramGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
        $o.ramUsed = [int][math]::Round(100 * (1 - $os.FreePhysicalMemory / $os.TotalVisibleMemorySize))
        $o.upDays = [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalDays, 1)
        $o.win = ([string]$os.Caption).Trim() + ' build ' + $os.BuildNumber
    } catch { }
    try { $o.cpu = [int]((Get-CimInstance Win32_Processor -ErrorAction Stop | Measure-Object -Property LoadPercentage -Average).Average) } catch { }
    try { $d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'" -ErrorAction Stop; $o.freeGB = [math]::Round($d.FreeSpace / 1GB, 1) } catch { }
    try {
        $o.top = @(Get-Process -ErrorAction Stop | Group-Object ProcessName | ForEach-Object {
                [pscustomobject]@{ n = $_.Name; gb = [math]::Round((($_.Group | Measure-Object WorkingSet64 -Sum).Sum) / 1GB, 2) } } |
            Sort-Object gb -Descending | Select-Object -First 8)
    } catch { $o.top = @() }
    try {
        $g = Get-CimInstance Win32_VideoController -ErrorAction Stop | Where-Object { $_.CurrentHorizontalResolution } | Select-Object -First 1
        if (-not $g) { $g = Get-CimInstance Win32_VideoController | Select-Object -First 1 }
        $o.gpu = [string]$g.Name
        if ($g.DriverDate) { $o.gpuDriverDays = [int]((Get-Date) - [datetime]$g.DriverDate).TotalDays }
    } catch { }
    return $o
}
function Show-Snap($S, [string]$When) {
    $line = $When + ': memory ' + $S.ramUsed + '% used of ' + $S.ramGB + ' GB, CPU ' + $S.cpu + '%, C: ' + $S.freeGB + ' GB free, running ' + $S.upDays + ' days since the last restart'
    Say '..' $line
    if ($S.top -and $S.top.Count) { Say '..' ('Biggest memory users: ' + (($S.top | Select-Object -First 6 | ForEach-Object { $_.n + ' ' + $_.gb + ' GB' }) -join ', ')) }
}

# ------------------------------------------------------------------ 3 + 4: sharp text and the look
function Invoke-Text {
    Head 'Sharp text'
    $D = 'HKCU:\Control Panel\Desktop'
    [void](Set-Look 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects' 'VisualFXSetting' 3 'DWord' 'Visual effects: custom (animations stay off, text and thumbnails look right)')
    [void](Set-Look $D 'FontSmoothing' '2' 'String' 'Font smoothing on (no more jagged letters)')
    [void](Set-Look $D 'FontSmoothingType' 2 'DWord' 'ClearType text on')
    [void](Set-Look 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' 'ListviewShadow' 1 'DWord' 'Shadows under desktop icon names (readable on a dark wallpaper)')
    [void](Set-Look 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' 'IconsOnly' 0 'DWord' 'Picture thumbnails in folders back on')
    if (-not $DryRun -and $HaveWin) {
        try { [void][OlyWin]::SpiPtr(0x004B, 1, [IntPtr]::Zero, 3); [void][OlyWin]::SpiPtr(0x200B, 0, [IntPtr]2, 3); Say 'OK' 'ClearType switched on right now' } catch { }
    }
    $script:Done.Add('sharp text')
}
function Invoke-Look {
    Head 'The look: dark mode, wallpaper, taskbar'
    $P = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
    [void](Set-Look $P 'AppsUseLightTheme' 0 'DWord' 'Dark mode for apps')
    [void](Set-Look $P 'SystemUsesLightTheme' 0 'DWord' 'Dark mode for the taskbar and Start')
    [void](Set-Look $P 'ColorPrevalence' 0 'DWord' 'Accent colour kept off title bars (clean black windows)')
    [void](Set-Look 'HKCU:\Control Panel\Desktop' 'AutoColorization' '1' 'String' 'Accent colour taken from the wallpaper (purple)')
    [void](Set-Look 'HKCU:\Control Panel\Desktop' 'JPEGImportQuality' 100 'DWord' 'Wallpaper kept at full quality (Windows squeezes it otherwise)')
    # wallpaper
    $src = Join-Path $Root 'tools\pc_look\wallpapers'
    $names = @('orbit', 'aurora', 'graphite')
    if ($names -notcontains $Look) { Say '..' ('Unknown look "' + $Look + '": using orbit'); $script:Look = 'orbit' }
    $pick = Join-Path $WallDir ('olympus-' + $Look + '.jpg')
    if (-not (Test-Path -LiteralPath (Join-Path $src ('olympus-' + $Look + '.jpg')))) {
        Say 'FIX' ('The wallpaper files are not in this bot folder yet (' + $src + '): double-click UPDATE.bat first, then run this again.')
    } elseif ($DryRun) {
        Say '..' ('Would set the wallpaper: olympus-' + $Look + '.jpg (copies of all three in ' + $WallDir + ')')
    } else {
        New-Item -ItemType Directory -Path $WallDir -Force -ErrorAction SilentlyContinue | Out-Null
        foreach ($n in $names) { $f = Join-Path $src ('olympus-' + $n + '.jpg'); if (Test-Path -LiteralPath $f) { Copy-Item -LiteralPath $f -Destination $WallDir -Force -ErrorAction SilentlyContinue } }
        if (-not $script:State.wallpaper) {
            $old = Reg-Get 'HKCU:\Control Panel\Desktop' 'Wallpaper'; $st = Reg-Get 'HKCU:\Control Panel\Desktop' 'WallpaperStyle'; $tl = Reg-Get 'HKCU:\Control Panel\Desktop' 'TileWallpaper'
            $script:State.wallpaper = [pscustomobject]@{ path = [string]$old.v; style = [string]$st.v; tile = [string]$tl.v }
            Save-State
        }
        try {
            Set-ItemProperty -LiteralPath 'HKCU:\Control Panel\Desktop' -Name 'WallpaperStyle' -Value '10' -ErrorAction Stop   # Fill
            Set-ItemProperty -LiteralPath 'HKCU:\Control Panel\Desktop' -Name 'TileWallpaper' -Value '0' -ErrorAction Stop
            $ok = $false
            if ($HaveWin) { $ok = [OlyWin]::SpiStr(0x0014, 0, $pick, 3) }
            if ($ok) { Say 'OK' ('New wallpaper: ' + $Look + ' (to switch: open ' + $WallDir + ', right-click a picture > Set as desktop background)') }
            else { Say 'FIX' ('Windows refused the wallpaper. Right-click ' + $pick + ' > Set as desktop background.') }
        } catch { Say 'FIX' ('Wallpaper not set: ' + $_.Exception.Message) }
    }
    # taskbar
    $A = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced'
    [void](Set-Look 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Search' 'SearchboxTaskbarMode' 1 'DWord' 'Taskbar search: a small icon instead of the wide box')
    [void](Set-Look $A 'ShowTaskViewButton' 0 'DWord' 'Task View button off')
    [void](Set-Look $A 'TaskbarMn' 0 'DWord' 'Chat button off')
    [void](Set-Look $A 'ShowCopilotButton' 0 'DWord' 'Copilot button off')
    [void](Set-Look $A 'TaskbarDa' 0 'DWord' 'Widgets button off')
    Broadcast-Change 'ImmersiveColorSet'
    $script:Done.Add('dark look + wallpaper + tidy taskbar')
}

# ------------------------------------------------------------------ 5: the screen
function Get-Modes([string]$Dev) {
    $list = @(); $i = 0
    while ($i -lt 2000) {
        $m = New-Object OlyWin+DEVMODE; $m.dmSize = [int16][Runtime.InteropServices.Marshal]::SizeOf([type][OlyWin+DEVMODE])
        if (-not [OlyWin]::EnumDisplaySettings($Dev, $i, [ref]$m)) { break }
        if ($m.dmBitsPerPel -ge 32 -and $m.dmDisplayFixedOutput -eq 0) { $list += [pscustomobject]@{ w = $m.dmPelsWidth; h = $m.dmPelsHeight; hz = $m.dmDisplayFrequency } }
        $i++
    }
    return $list
}
function Set-Mode([string]$Dev, [int]$W, [int]$H, [int]$Hz, [switch]$Test) {
    $m = New-Object OlyWin+DEVMODE; $m.dmSize = [int16][Runtime.InteropServices.Marshal]::SizeOf([type][OlyWin+DEVMODE])
    [void][OlyWin]::EnumDisplaySettings($Dev, -1, [ref]$m)
    $m.dmPelsWidth = $W; $m.dmPelsHeight = $H; $m.dmDisplayFrequency = $Hz
    $m.dmFields = 0x80000 -bor 0x100000 -bor 0x400000
    $flags = 1; if ($Test) { $flags = 2 }
    return [OlyWin]::ChangeDisplaySettingsEx($Dev, [ref]$m, [IntPtr]::Zero, $flags, [IntPtr]::Zero)
}
function Confirm-Seen {
    try { while ([Console]::KeyAvailable) { [void][Console]::ReadKey($true) } } catch { }
    Write-Host ''
    Write-Host '  >>> Can you see this clearly? Press Y within 15 seconds. (No key = it goes back by itself.)' -ForegroundColor Yellow
    $end = (Get-Date).AddSeconds(15)
    while ((Get-Date) -lt $end) {
        try { if ([Console]::KeyAvailable) { $k = [Console]::ReadKey($true); return ($k.KeyChar -eq 'y' -or $k.KeyChar -eq 'Y') } } catch { return $false }
        Start-Sleep -Milliseconds 150
    }
    return $false
}
function Invoke-Display {
    Head 'Screen: resolution, refresh rate, text size'
    if (-not $HaveWin) { Say '..' 'Windows display calls not available here: screen left as it is'; return }
    $devs = @(); $i = 0
    while ($i -lt 16) {
        $dd = New-Object OlyWin+DISPLAY_DEVICE; $dd.cb = [Runtime.InteropServices.Marshal]::SizeOf([type][OlyWin+DISPLAY_DEVICE])
        if (-not [OlyWin]::EnumDisplayDevices($null, $i, [ref]$dd, 0)) { break }
        if (($dd.StateFlags -band 1) -eq 1) { $devs += $dd.DeviceName }
        $i++
    }
    if (-not $devs.Count) { Say '..' 'No screen found: left as it is'; return }
    # the screen's own best resolution (EDID preferred mode), trusted only with ONE screen
    $native = $null; $cm = $null
    try {
        $sm = @(Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorListedSupportedSourceModes -ErrorAction Stop)
        if ($sm.Count -eq 1 -and $devs.Count -eq 1) {
            $pm = $sm[0].MonitorSourceModes[$sm[0].PreferredMonitorSourceModeIndex]
            if ($pm.HorizontalActivePixels -gt 0) { $native = @{ w = [int]$pm.HorizontalActivePixels; h = [int]$pm.VerticalActivePixels } }
        }
        $bp = @(Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorBasicDisplayParams -ErrorAction Stop)
        if ($bp.Count -ge 1 -and $bp[0].MaxHorizontalImageSize -gt 0) { $cm = [int]$bp[0].MaxHorizontalImageSize }
    } catch { }
    foreach ($dev in $devs) {
        $cur = New-Object OlyWin+DEVMODE; $cur.dmSize = [int16][Runtime.InteropServices.Marshal]::SizeOf([type][OlyWin+DEVMODE])
        [void][OlyWin]::EnumDisplaySettings($dev, -1, [ref]$cur)
        $cw = $cur.dmPelsWidth; $ch = $cur.dmPelsHeight; $chz = $cur.dmDisplayFrequency
        $modes = Get-Modes $dev
        $tw = $cw; $th = $ch
        if ($native -and ($native.w -ne $cw -or $native.h -ne $ch) -and ($modes | Where-Object { $_.w -eq $native.w -and $_.h -eq $native.h })) { $tw = $native.w; $th = $native.h }
        $best = ($modes | Where-Object { $_.w -eq $tw -and $_.h -eq $th } | Measure-Object -Property hz -Maximum).Maximum
        if (-not $best) { $best = $chz }
        Say '..' ($dev.TrimStart('\', '.') + ': now ' + $cw + 'x' + $ch + ' at ' + $chz + ' Hz; best ' + $tw + 'x' + $th + ' at ' + $best + ' Hz')
        if ($tw -eq $cw -and $th -eq $ch -and $best -le $chz) { Say 'OK' 'Screen already at its best mode'; continue }
        if ($DryRun) { Say '..' ('Would switch to ' + $tw + 'x' + $th + ' at ' + $best + ' Hz (15-second check, goes back by itself)'); continue }
        if ((Set-Mode $dev $tw $th $best -Test) -ne 0) { Say '..' 'Windows says that mode will not work on this screen: left as it is'; continue }
        if (-not ($script:State.display | Where-Object { $_.dev -eq $dev })) {
            $script:State.display = @($script:State.display) + @([pscustomobject]@{ dev = $dev; w = $cw; h = $ch; hz = $chz }); Save-State
        }
        $r = Set-Mode $dev $tw $th $best
        if ($r -ne 0 -and $r -ne 1) { Say '..' ('Windows did not switch the screen (code ' + $r + '): left as it is'); continue }
        if (Confirm-Seen) { Say 'OK' ('Screen now ' + $tw + 'x' + $th + ' at ' + $best + ' Hz (was ' + $cw + 'x' + $ch + ' at ' + $chz + ' Hz)'); $script:Done.Add('screen ' + $best + ' Hz') }
        else { [void](Set-Mode $dev $cw $ch $chz); Say 'OK' 'Put back the old screen mode (no Y pressed)' }
    }
    # text size: the screen's pixels per inch -> the Windows scale that reads best
    $applied = (Reg-Get 'HKCU:\Control Panel\Desktop\WindowMetrics' 'AppliedDPI').v
    if ($cm -and $applied) {
        $m2 = New-Object OlyWin+DEVMODE; $m2.dmSize = [int16][Runtime.InteropServices.Marshal]::SizeOf([type][OlyWin+DEVMODE])
        [void][OlyWin]::EnumDisplaySettings($devs[0], -1, [ref]$m2)
        $ppi = [math]::Round($m2.dmPelsWidth / ($cm / 2.54))
        $want = 100; if ($ppi -ge 115) { $want = 125 }; if ($ppi -ge 145) { $want = 150 }; if ($ppi -ge 175) { $want = 175 }; if ($ppi -ge 210) { $want = 200 }
        $now = [int][math]::Round(100 * [int]$applied / 96)
        if ($now -eq $want) { Say 'OK' ('Text size ' + $now + '% fits this screen (' + $ppi + ' pixels per inch)') }
        else {
            Say 'FIX' ('Text size is ' + $now + '%; this screen (' + $ppi + ' pixels per inch) reads best at ' + $want + '%. Display settings opens at the end: Scale -> ' + $want + '%.')
            $script:OpenDisplay = $true
        }
    }
}

# ------------------------------------------------------------------ 6: files
$NeverMove = @('.lnk', '.url', '.website', '.bat', '.cmd', '.ps1', '.vbs', '.exe', '.appref-ms', '.ini', '.csv', '.zip', '.json', '.txt',
               '.log', '.xml', '.cfg', '.py', '.tmp', '.crdownload', '.part', '.partial')
$Types = [ordered]@{
    Pictures  = @('.jpg', '.jpeg', '.png', '.gif', '.webp', '.heic', '.bmp', '.tif', '.tiff', '.svg')
    Videos    = @('.mp4', '.mov', '.avi', '.mkv', '.wmv', '.m4v', '.webm')
    Music     = @('.mp3', '.wav', '.m4a', '.flac', '.aac')
    Documents = @('.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.rtf', '.odt', '.pages', '.numbers')
    Archives  = @('.rar', '.7z', '.gz', '.tar')
    Installers = @('.msi', '.msix')
}
function Type-Of([string]$Ext) { foreach ($k in $Types.Keys) { if ($Types[$k] -contains $Ext) { return $k } }; return $null }
function Tidy-Folder([string]$Folder, [string]$Into, [int]$MinAgeDays, [string]$Label) {
    if (-not $Folder -or -not (Test-Path -LiteralPath $Folder)) { Say '..' ($Label + ': folder not found'); return 0 }
    $cut = (Get-Date).AddDays(-$MinAgeDays); $n = 0
    $files = @(Get-ChildItem -LiteralPath $Folder -File -Force -ErrorAction SilentlyContinue)
    foreach ($f in $files) {
        if ($n -ge 500) { Say '..' ($Label + ': 500 files moved, the rest next run'); break }
        $ext = $f.Extension.ToLower()
        if ($NeverMove -contains $ext) { continue }
        if ($f.Attributes -band [IO.FileAttributes]::Hidden) { continue }
        if ($f.Name -like 'OLYMPUS*' -or $f.Name -like 'LE_*') { continue }
        if ($f.LastWriteTime -gt $cut) { continue }
        $t = Type-Of $ext
        if (-not $t) { continue }
        $dir = Join-Path (Join-Path $Folder $Into) $t
        $to = Join-Path $dir $f.Name
        $k = 2
        while (Test-Path -LiteralPath $to) { $to = Join-Path $dir ($f.BaseName + ' (' + $k + ')' + $f.Extension); $k++ }
        if ($DryRun) { $n++; continue }
        try {
            New-Item -ItemType Directory -Path $dir -Force -ErrorAction Stop | Out-Null
            Move-Item -LiteralPath $f.FullName -Destination $to -ErrorAction Stop
            $script:State.moves = @($script:State.moves) + @([pscustomobject]@{ from = $f.FullName; to = $to })
            $n++
            if ($n % 10 -eq 0) { Save-State }     # a power cut must not lose the record of what moved
        } catch { }   # in use or not allowed: left where it is
    }
    Save-State
    if ($DryRun) { Say '..' ($Label + ': would sort ' + $n + ' files into ' + (Join-Path $Folder $Into)) }
    elseif ($n) { Say 'OK' ($Label + ': ' + $n + ' files sorted into ' + (Join-Path $Folder $Into) + ' (nothing deleted)') }
    else { Say 'OK' ($Label + ': already tidy') }
    return $n
}
function Invoke-Files {
    Head 'Files: Desktop and Downloads'
    $desk = [Environment]::GetFolderPath('Desktop')
    $dl = $null
    try { $dl = (New-Object -ComObject Shell.Application).Namespace('shell:Downloads').Self.Path } catch { }
    if (-not $dl) { $dl = Join-Path $env:USERPROFILE 'Downloads' }
    $a = Tidy-Folder $desk 'Files' 1 'Desktop'
    $b = Tidy-Folder $dl 'Sorted' 14 'Downloads (older than 14 days)'
    Say '..' 'Never moved: shortcuts, programs and .bat files on the Desktop, folders, .csv / .zip / .json / .txt (TradingView exports, the code zip), anything from the last day.'
    if (($a + $b) -gt 0) { $script:Done.Add([string]($a + $b) + ' files sorted') }
}

# ------------------------------------------------------------------ explorer (taskbar) restart
function Restart-Explorer {
    if ($DryRun) { return }
    try {
        Get-Process explorer -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 3
        if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe }
        Say 'OK' 'Taskbar restarted so the changes show'
    } catch { Say '..' 'Sign out and in once to see every change' }
}

# ------------------------------------------------------------------ undo
function Invoke-Undo {
    Head 'Undo PC makeover'
    if (-not (Test-Path -LiteralPath $StateFile)) { Say 'OK' 'Nothing to undo (no makeover on this account)'; return }
    $s = Load-State
    if ($StateBad) { $script:UndoLeft = 1; return }
    $bad = 0
    $mv = @($s.moves); [array]::Reverse($mv); $back = 0
    foreach ($m in $mv) {
        if ((Test-Path -LiteralPath $m.to) -and -not (Test-Path -LiteralPath $m.from)) {
            try { Move-Item -LiteralPath $m.to -Destination $m.from -ErrorAction Stop; $back++ } catch { }
        }
    }
    foreach ($m in $mv) {   # remove the sort folders when empty
        foreach ($d in @((Split-Path -Parent $m.to), (Split-Path -Parent (Split-Path -Parent $m.to)))) {
            try { if ((Test-Path -LiteralPath $d) -and -not (Get-ChildItem -LiteralPath $d -Force -ErrorAction Stop)) { Remove-Item -LiteralPath $d -ErrorAction Stop } } catch { }
        }
    }
    if ($mv.Count) { Say 'OK' ([string]$back + ' of ' + $mv.Count + ' files moved back') }
    foreach ($r in @($s.reg)) {
        try {
            if ($r.existed) { New-ItemProperty -LiteralPath $r.path -Name $r.name -Value $r.v -PropertyType $r.kind -Force -ErrorAction Stop | Out-Null }
            else { Remove-ItemProperty -LiteralPath $r.path -Name $r.name -ErrorAction SilentlyContinue }
        } catch { $bad++; Say 'FIX' ('Could not put back ' + $r.name + ': ' + $_.Exception.Message) }
    }
    if (@($s.reg).Count) { Say 'OK' ([string](@($s.reg).Count - $bad) + ' of ' + @($s.reg).Count + ' settings put back') }
    if ($s.wallpaper) {
        try {
            if ($s.wallpaper.style) { Set-ItemProperty -LiteralPath 'HKCU:\Control Panel\Desktop' -Name 'WallpaperStyle' -Value $s.wallpaper.style -ErrorAction Stop }
            if ($s.wallpaper.tile) { Set-ItemProperty -LiteralPath 'HKCU:\Control Panel\Desktop' -Name 'TileWallpaper' -Value $s.wallpaper.tile -ErrorAction Stop }
            if ($HaveWin) { [void][OlyWin]::SpiStr(0x0014, 0, [string]$s.wallpaper.path, 3) }
            Say 'OK' 'Old wallpaper back'
        } catch { $bad++; Say 'FIX' ('Old wallpaper not put back: ' + $_.Exception.Message) }
    }
    if ($HaveWin) {
        $fs = (Reg-Get 'HKCU:\Control Panel\Desktop' 'FontSmoothing').v
        try { if ([string]$fs -eq '0') { [void][OlyWin]::SpiPtr(0x004B, 0, [IntPtr]::Zero, 3) } } catch { }
        foreach ($d in @($s.display)) {
            try { $r = Set-Mode $d.dev ([int]$d.w) ([int]$d.h) ([int]$d.hz); Say 'OK' ('Screen back to ' + $d.w + 'x' + $d.h + ' at ' + $d.hz + ' Hz') } catch { }
        }
    }
    Broadcast-Change 'ImmersiveColorSet'
    $script:UndoLeft = $bad
    if (-not $bad) { try { Move-Item -LiteralPath $StateFile -Destination ($StateFile + '.undone-' + (Get-Date -Format 'yyyyMMdd-HHmm')) -Force -ErrorAction Stop } catch { } }
    Restart-Explorer
    if ($bad) { Say 'FIX' ([string]$bad + ' setting(s) could not be put back (above). The undo file is kept: run tools\bat\UNDO_PC_MAKEOVER.bat again.'); return }
    Say 'OK' 'PC makeover undone. Speed settings from PC care: tools\bat\UNDO_PC_TUNE.bat.'
}

# ------------------------------------------------------------------ main
Write-Host ''
Write-Host '  ==== PC MAKEOVER: faster, sharper, darker, tidier ====' -ForegroundColor Cyan
Write-Host '  NinjaTrader and the bot keep running; nothing is deleted; tools\bat\UNDO_PC_MAKEOVER.bat puts it all back.' -ForegroundColor Gray
if ($DryRun) { Write-Host '  DRY RUN: nothing will change.' -ForegroundColor Yellow }
$UndoLeft = 0
if ($Undo) { Invoke-Undo; if ($UndoLeft) { exit 1 }; exit 0 }

$OpenDisplay = $false
Head 'Before'
$before = Snap
Show-Snap $before 'Before'

if (-not $NoSpeed) {
    Head 'Speed (PC care, no questions)'
    $care = Join-Path $Root 'scripts\pc_care.ps1'
    if (-not (Test-Path -LiteralPath $care)) { Say '..' 'PC care is not in this folder: speed part skipped' }
    elseif ($DryRun) { Say '..' 'Would run PC care with -Yes (power plan, startup apps, background apps, animations off)' }
    else {
        Say '..' 'PC care runs now (Windows may ask Yes once for the power plan).'
        try { & powershell -NoProfile -ExecutionPolicy Bypass -File $care -Yes; if ($LASTEXITCODE -eq 0) { $Done.Add('speed (PC care)') } else { Say 'FIX' 'PC care did not finish: double-click tools\bat\PC_CARE.bat on its own.' } } catch { Say '..' ('PC care stopped: ' + $_.Exception.Message) }
    }
}
Invoke-Text
Invoke-Look
if (-not $NoDisplay) { Invoke-Display }
if (-not $NoFiles) { Invoke-Files }
Restart-Explorer

Head 'After'
Start-Sleep -Seconds 2
$after = Snap
Show-Snap $after 'After'
if ($after.upDays -ge 7) { $Tips.Add('This PC has run ' + $after.upDays + ' days without a restart: restart it Saturday (tools\bat\BOTS_BACK.bat brings NinjaTrader and the bots back).') }
if ($after.ramUsed -ge 85) {
    $hog = $after.top | Where-Object { $_.n -notmatch '^(NinjaTrader|python|pythonw|System|Memory Compression|explorer|dwm)$' } | Select-Object -First 1
    if ($hog) { $Tips.Add('Memory is ' + $after.ramUsed + '% full; the biggest extra program is ' + $hog.n + ' (' + $hog.gb + ' GB): close it while trading.') }
}
$nt = $after.top | Where-Object { $_.n -eq 'NinjaTrader' } | Select-Object -First 1
if ($nt -and $nt.gb -ge 3) { $Tips.Add('NinjaTrader uses ' + $nt.gb + ' GB: close chart tabs you do not watch, or fewer days to load (tools\bat\NO_CHART_MODE.bat keeps the bot fed with no chart).') }
if ($after.gpuDriverDays -ge 730) { $Tips.Add('The graphics driver is ' + [int]($after.gpuDriverDays / 365) + ' years old: Windows Update > Advanced options > Optional updates.') }
foreach ($t in $Tips) { Say 'TIP' $t }

$line = 'PC MAKEOVER DONE: ' + ($Done -join ', ')
if ($DryRun) { $line = 'DRY RUN: nothing changed' }
Write-Host ''
Write-Host ('  ' + $line) -ForegroundColor Green
try {
    [ordered]@{ t = (Get-Date).ToString('s'); dry = [bool]$DryRun; look = $Look; done = @($Done); tips = @($Tips); before = $before; after = $after } |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $LogDir 'pc_makeover.json') -Encoding UTF8
} catch { }
Say '..' ('Log: ' + $Log + '   Undo: tools\bat\UNDO_PC_MAKEOVER.bat')
if ($OpenDisplay -and -not $DryRun) { try { Start-Process 'ms-settings:display' } catch { } }
exit 0
