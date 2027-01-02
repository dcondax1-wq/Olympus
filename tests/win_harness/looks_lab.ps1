# The five looks on a real Windows (scripts/looks/win). Parts: main (looks, dock, windows, switcher, Explorer), undo (over December, twice, back), ways (drawing ways, 48 px logos, switches). Pictures and result.txt go to lab_out.
param([string]$Part = 'main')
$ErrorActionPreference = 'Continue'; if (-not $env:GITHUB_ACTIONS) { Write-Host 'Only on the GitHub test machine.'; exit 1 }
$out = Join-Path (Get-Location) 'lab_out'; New-Item -ItemType Directory -Path $out -Force | Out-Null; $script:bad = 0
function Note([string]$l) { Write-Host $l; Add-Content -LiteralPath (Join-Path $out 'result.txt') -Value $l }
function Check([string]$N, [bool]$Ok, [string]$D = '') { if (-not $Ok) { $script:bad++ }; Note ($(if ($Ok) { 'PASS ' } else { 'FAIL ' }) + $N + $(if ($D) { '   ' + $D })) }
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -TypeDefinition @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class LW {
  public struct R { public int L, T, Rr, B; }
  public delegate bool EP(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr p, EP e, IntPtr l);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW")] static extern IntPtr GetLong(IntPtr h, int i);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte s, uint f, IntPtr e);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool r);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetLayeredWindowAttributes(IntPtr h, out uint key, out byte alpha, out uint flags);
  [DllImport("user32.dll")] public static extern uint GetSysColor(int i);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr FindWindowEx(IntPtr p, IntPtr a, string c, string t);
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)] public static extern void SHChangeNotify(int e, uint f, string a, string b);
  public static string Key(IntPtr h) { uint k, f; byte a; bool ok = GetLayeredWindowAttributes(h, out k, out a, out f); return ok + " key " + k.ToString("x6") + " alpha " + a + " flags " + f; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern bool SystemParametersInfo(int a, int b, string c, int d);
  public static string Cls(IntPtr h) { var s = new StringBuilder(99); GetClassName(h, s, 99); return s.ToString(); }
  public static string Txt(IntPtr h) { var s = new StringBuilder(99); GetWindowText(h, s, 99); return s.ToString(); }
  public static string[] Tree(IntPtr p) { var l = new List<string>(); l.Add(Cls(p) + " ex " + GetLong(p, -20).ToString("x")); EnumChildWindows(p, delegate(IntPtr h, IntPtr x) { R r; GetWindowRect(h, out r); l.Add("  " + Cls(h) + " '" + Txt(h) + "' vis " + IsWindowVisible(h) + " ex " + GetLong(h, -20).ToString("x") + " " + r.L + "," + r.T + " " + (r.Rr - r.L) + "x" + (r.B - r.T)); return true; }, IntPtr.Zero); return l.ToArray(); }
}
'@
[void][LW]::SetProcessDPIAware(); try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch { Note ('resolution: ' + $_) }
function Snap([string]$F) { $i = New-Object System.Drawing.Bitmap 1920, 1080; $g = [System.Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(0, 0, 0, 0, $i.Size); $g.Dispose(); $i.Save((Join-Path $out $F), [System.Drawing.Imaging.ImageFormat]::Png); $i.Dispose() }
$D = Join-Path $env:LOCALAPPDATA 'Olympus\looks'; $repo = (Get-Location).Path
Note ((Get-CimInstance Win32_OperatingSystem).Caption + ' ' + [Environment]::OSVersion.Version + ', ' + (Get-CimInstance Win32_VideoController | ForEach-Object Name) + ', ' + $env:NUMBER_OF_PROCESSORS + ' processors, screen ' + [System.Windows.Forms.Screen]::PrimaryScreen.Bounds)
Note ('media: ' + ((Get-WindowsFeature Server-Media-Foundation -ErrorAction SilentlyContinue).InstallState) + ', mfplat ' + (Test-Path "$env:WINDIR\System32\mfplat.dll") + ', h264 ' + (Test-Path "$env:WINDIR\System32\msmpeg2vdec.dll"))
if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe; Start-Sleep 8 }
$ref = $env:GITHUB_SHA; $raw = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/'; $env:LE_LOOKS_SRC = $raw + $ref + '/scripts/looks/win/'; $env:LE_LOOKS_FILES = $raw + '2e9f6937e39ce60a0818b80d908dbbf8dcc04d37/'; $env:LOOKS_LOG = '1'; $env:LE_LOOKS_ET = '2027-01-02 12:00'
$desk = [Environment]::GetFolderPath('Desktop'); $pub = [Environment]::GetFolderPath('CommonDesktopDirectory'); $pins = Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'; $sh = New-Object -ComObject WScript.Shell; $sa = New-Object -ComObject Shell.Application; $log = Join-Path $D 'log.txt'; $exe = Join-Path $D 'OlympusLooks.exe'
function Win([string]$T, [string]$C) { $a = [NullString]::Value; $b = [NullString]::Value; if ($C) { $a = $C }; if ($T) { $b = $T }; return [LW]::FindWindow($a, $b) }
function Clear-Lab { foreach ($t in @('System Properties', 'Performance Options')) { for ($i = 0; $i -lt 4; $i++) { $h = Win $t; if ($h -ne [IntPtr]::Zero) { [void][LW]::PostMessage($h, 0x10, [IntPtr]::Zero, [IntPtr]::Zero); Start-Sleep -Milliseconds 400 } } }; $sa.MinimizeAll(); Start-Sleep 2 }
function Lnk([string]$Dir, [string]$Name, [string]$To = "$env:SystemRoot\System32\notepad.exe", [string]$Arg = '') { $l = $sh.CreateShortcut((Join-Path $Dir ($Name + '.lnk'))); $l.TargetPath = $To; $l.Arguments = $Arg; $l.WorkingDirectory = 'C:\Windows'; $l.Save() }
function Icon([string]$F) { return [string]$sh.CreateShortcut($F).IconLocation }
function Plant {
    New-Item -ItemType Directory $pins -Force | Out-Null; foreach ($n in @('NinjaTrader 8', 'TradingView', 'Olympus', 'Jarvis', 'LE START', 'LE STOP BOT', 'Claude', 'ChatGPT', 'Obsidian', 'Discord', 'Spotify', 'OBS Studio')) { Lnk $desk $n -Arg ('"C:\a b\' + $n + '" --x=1') }
    Lnk $desk 'Settings' 'shell:AppsFolder\windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel'; Lnk $desk 'Paint thing' "$env:SystemRoot\System32\charmap.exe"; Lnk $pub 'Microsoft Edge' "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"; Lnk $pins 'Google Chrome' "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"; Lnk $pins 'File Explorer' "$env:SystemRoot\explorer.exe"; Lnk $pins 'Firefox' "$env:ProgramFiles\Mozilla Firefox\firefox.exe"
    Set-Content (Join-Path $desk 'Epic Games Launcher.url') @('[InternetShortcut]', 'URL=com.epicgames.launcher://x', 'IconFile=C:\old.ico', 'IconIndex=0'); New-Item -ItemType Directory (Join-Path $desk 'School') -Force | Out-Null; New-Item -ItemType Directory (Join-Path $desk 'bot\.git') -Force | Out-Null; 'x' | Set-Content (Join-Path $desk 'report.pdf'); (Get-Item (Join-Path $desk 'report.pdf')).LastWriteTime = (Get-Date).AddDays(-9)
    $b = New-Object System.Drawing.Bitmap 1920, 1080; $g = [System.Drawing.Graphics]::FromImage($b); $g.Clear([System.Drawing.Color]::FromArgb(70, 90, 110)); $g.Dispose(); $script:wp = Join-Path ([Environment]::GetFolderPath('MyPictures')) 'my wallpaper.png'; $b.Save($wp); $b.Dispose(); [void][LW]::SystemParametersInfo(20, 0, $wp, 3)
}
function All-Links { return @(Get-ChildItem $desk, $pub, $pins -Include *.lnk, *.url -Recurse -File | ForEach-Object FullName) }
function Regs { $o = @(); foreach ($p in @('HKCU:\Control Panel\Desktop|WallPaper', 'HKCU:\Control Panel\Desktop|WallpaperStyle', 'HKCU:\Control Panel\Desktop|TileWallpaper', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize|AppsUseLightTheme', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize|SystemUsesLightTheme', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Wallpapers|BackgroundType', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon|(default)', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon|empty', 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon|full', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons|29')) { $k, $v = $p.Split('|'); $o += ($v + '=' + [string](Get-ItemProperty -LiteralPath $k -ErrorAction SilentlyContinue).$v) }; return $o }
function Go([string]$File) { $t = Get-Date; $f = Join-Path $out $File; $q = Start-Process powershell.exe -WindowStyle Minimized -PassThru -RedirectStandardOutput $f -RedirectStandardError ($f + '.err') -ArgumentList ('-NoProfile -ExecutionPolicy Bypass -Command "irm ' + $env:LE_LOOKS_SRC + 'go.ps1 | iex"'); if (-not $q.WaitForExit(300000)) { Note 'the line did not end in 5 minutes'; Snap ($File + '.png'); Stop-Process $q -Force }; $s = [string](Get-Content $f -Raw) + [string](Get-Content ($f + '.err') -Raw); Note ('the line took ' + [int]((Get-Date) - $t).TotalSeconds + ' s: ' + (($s -replace '\s+', ' ').Trim())); return $s }
function Proc { return (Get-Process OlympusLooks -ErrorAction SilentlyContinue | Select-Object -First 1) }
function Cost([string]$What, [int]$Sec = 30) { $p = Proc; if (-not $p) { Note ($What + ': not running'); return 99 }; $c = $p.TotalProcessorTime.TotalMilliseconds; Start-Sleep $Sec; $p.Refresh(); $v = ($p.TotalProcessorTime.TotalMilliseconds - $c) / $Sec / 10 / [int]$env:NUMBER_OF_PROCESSORS; Note ($What + ': ' + $v.ToString('0.0') + ' % of the processor, private ' + [int]($p.PrivateMemorySize64 / 1MB) + ' MB, in memory ' + [int]($p.WorkingSet64 / 1MB) + ' MB'); return $v }
function Mouse([int]$X, [int]$Y) { $p = [System.Windows.Forms.Cursor]::Position; for ($i = 1; $i -le 12; $i++) { [void][LW]::SetCursorPos($p.X + ($X - $p.X) * $i / 12, $p.Y + ($Y - $p.Y) * $i / 12); Start-Sleep -Milliseconds 15 } }
function Click([switch]$Right) { $d = 2; $u = 4; if ($Right) { $d = 8; $u = 16 }; [LW]::mouse_event($d, 0, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 60; [LW]::mouse_event($u, 0, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 400 }
function At([string]$Name) { $l = @(Select-String -LiteralPath $log -Pattern 'dock: ' | Select-Object -Last 1); if ($l.Count -and $l[0].Line -match ([regex]::Escape($Name) + '@(\d+)')) { return [int]$Matches[1] }; return -1 }
function Ask { $q = Start-Process $exe -ArgumentList $args -PassThru; if (-not $q.WaitForExit(20000)) { Note ('no answer: ' + ($args -join ' ')) } }
function DockUp { $h = Win 'Olympus Looks dock'; return ($h -ne [IntPtr]::Zero -and [LW]::IsWindowVisible($h)) }
function Settle-Explorer { for ($i = 0; $i -lt 20 -and -not (Get-Process explorer -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }; if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe; Start-Sleep 8 } }

if ($Part -eq 'main') {
    Clear-Lab; Plant; Start-Sleep 2; Snap 'before.png'; '{"accounts": [{"key": "atlas", "stage": "funded", "balance": 429}]}' | ForEach-Object { New-Item -ItemType Directory $D -Force | Out-Null; $_ | Set-Content (Join-Path $D 'board.json') }
    $s = Go 'go.txt'; Check 'the line says it is on' ($s -match 'Your new desktop is on'); Check 'no error text' ($s -notmatch 'Exception|CategoryInfo|At line|did not work|went wrong'); Clear-Lab; Mouse 1000 400; Start-Sleep 10
    Check 'the program runs' ($null -ne (Proc)); Check 'dock is there' (DockUp); Snap 'first.png'; [LW]::Tree((Win '' 'Progman')) | Select-Object -First 14 | ForEach-Object { Note $_ }
    foreach ($l in @('horizon', 'reactor', 'summit', 'neon', 'blackout')) { Ask '--look' $l; Start-Sleep 9; Snap "$l.png"; if ($l -eq 'blackout') { $pm = Win '' 'Progman'; $dv = [LW]::FindWindowEx($pm, [IntPtr]::Zero, 'SHELLDLL_DefView', [NullString]::Value); Note ('colors: icons ' + [LW]::Key($dv) + ', desktop ' + [LW]::Key($pm) + ', system ' + [LW]::GetSysColor(1).ToString('x6') + ', saved ' + (Get-ItemProperty 'HKCU:\Control Panel\Colors').Background) } }; Ask '--look' 'blackout'; Start-Sleep 8
    foreach ($l in (Select-String -LiteralPath $log -Pattern 'look .* after (\d+) ms')) { Note $l.Line; Check 'under 3 seconds' ([int]$l.Matches[0].Groups[1].Value -lt 3000) }
    $v = Cost 'film playing'; $x = At 'Chrome'; Mouse $x 1015; Start-Sleep 2; Snap 'dock_hover.png'; Click -Right; Start-Sleep 1; Snap 'dock_menu.png'; Mouse 700 300; Click; Start-Sleep 1
    [LW]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); [LW]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [LW]::keybd_event(0x4C, 0, 0, [IntPtr]::Zero); [LW]::keybd_event(0x4C, 0, 2, [IntPtr]::Zero); [LW]::keybd_event(0x12, 0, 2, [IntPtr]::Zero); [LW]::keybd_event(0x11, 0, 2, [IntPtr]::Zero); Start-Sleep 4; Snap 'switcher.png'; $h = Win 'Olympus Looks'; Check 'Ctrl Alt L opens the switcher' ($h -ne [IntPtr]::Zero); [void][LW]::PostMessage($h, 0x10, [IntPtr]::Zero, [IntPtr]::Zero); Start-Sleep 1
    # windows and the dock
    $np = Start-Process notepad.exe -PassThru; Start-Sleep 4; $nh = [LW]::GetForegroundWindow(); [void][LW]::MoveWindow($nh, 500, 150, 800, 500, $true); Start-Sleep 2; Mouse 1000 800; Snap 'window.png'; $x = At 'Notepad'; Check 'a running app joins the dock' ($x -gt 0) "at $x"; Check 'a small window leaves the dock alone' (DockUp)
    Mouse $x 1015; Start-Sleep 1; Click; Start-Sleep 1; Check 'click = the front window goes down' ([LW]::IsIconic($nh)); Click; Start-Sleep 1; Check 'click again = it comes back in front' (-not [LW]::IsIconic($nh) -and [LW]::GetForegroundWindow() -eq $nh); Mouse 1000 400
    [void][LW]::ShowWindow($nh, 3); Start-Sleep 3; Check 'maximized: the dock is gone' (-not (DockUp)); Snap 'maximized.png'; $v = Cost 'maximized window, film stopped' 15; Check 'the film stops under it' ($v -lt 1.5) "$v"; Mouse 1000 1079; Start-Sleep -Milliseconds 900; Snap 'maximized_edge.png'; Check 'mouse at the bottom edge: the dock is back' (DockUp); Mouse 1000 400; Start-Sleep 3; [LW]::ShowWindow($nh, 6) | Out-Null; Start-Sleep 2; Check 'window down: the dock is back' (DockUp); $np | Stop-Process -Force -ErrorAction SilentlyContinue; Get-Process notepad -ErrorAction SilentlyContinue | Stop-Process -Force
    Clear-Lab; Mouse 960 1079; for ($i = 0; $i -lt 12; $i++) { [LW]::mouse_event(1, ($i % 2) * 6 - 3, 3, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 120 }; Start-Sleep 1; Snap 'bar_and_dock.png'; $b = New-Object LW+R; [void][LW]::GetWindowRect((Win '' 'Shell_TrayWnd'), [ref]$b); Check 'the Windows bar slides up under the dock' ($b.T -lt 1060 -and (DockUp)) ('bar top ' + $b.T); Mouse 1000 400; for ($i = 0; $i -lt 8; $i++) { [LW]::mouse_event(1, ($i % 2) * 6 - 3, -3, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 120 }; Click; Start-Sleep 3; Snap 'bar_gone.png'; [void][LW]::GetWindowRect((Win '' 'Shell_TrayWnd'), [ref]$b); Check 'and goes away again' ($b.T -gt 1070) ('bar top ' + $b.T)
    Get-Process explorer | Stop-Process -Force; Start-Sleep 4; Settle-Explorer; Start-Sleep 10; Snap 'explorer_restarted.png'; Check 'the film window is back after Explorer restarted' (@([LW]::Tree((Win '' 'Progman')) | Where-Object { $_ -match 'Olympus Looks' -and $_ -match 'vis True' }).Count -ge 2); Check 'the dock too' (DockUp)
    Clear-Lab; try { Set-DisplayResolution -Width 1280 -Height 720 -Force } catch { }; Start-Sleep 12; Snap 'small_screen.png'; try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch { }; Start-Sleep 12; Snap 'screen_back.png'
    Check 'still the same program' (@(Get-Process OlympusLooks -ErrorAction SilentlyContinue).Count -eq 1); $v = Cost 'at the end' 30
}
if ($Part -eq 'undo') {
    Clear-Lab; Plant; Start-Sleep 2; $H0 = @{}; foreach ($f in (All-Links)) { $H0[$f] = (Get-FileHash $f).Hash }; $R0 = Regs; $N0 = @(Get-ChildItem $desk | ForEach-Object Name | Sort-Object) -join ';'; $A0 = [int](Get-Item (Join-Path $desk 'School')).Attributes; $u0 = @(Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID' -ErrorAction SilentlyContinue).Count
    # the December set first, then the looks over it
    $env:LE_REF = 'pc'; $env:LE_T_ET = '2026-12-26 10:00'; & cmd.exe /c 'powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/go.ps1 | iex" 2>&1' | Out-File (Join-Path $out 'december.txt') -Encoding utf8; Start-Sleep 5; Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match 'go\.ps1' -and $_.CommandLine -match '-After' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Settle-Explorer; Check 'December set is on' (Test-Path (Join-Path $env:LOCALAPPDATA 'Olympus\desk\state.json')); Clear-Lab; Snap 'december.png'
    # NinjaTrader open in market hours: a harmless copy of ping with that name stands in for it
    $fake = Join-Path $env:TEMP 'NinjaTrader.exe'; Copy-Item "$env:SystemRoot\System32\PING.EXE" $fake; $fp = Start-Process $fake -ArgumentList '-n', '600', '127.0.0.1' -PassThru -WindowStyle Hidden; $env:LE_LOOKS_ET = '2027-01-04 10:00'; $s = Go 'market.txt'; Check 'market hours: nothing changed, says when' ($s -match 'after 4:05 PM' -and -not (Test-Path $exe)); $fp | Stop-Process -Force; $env:LE_LOOKS_ET = '2027-01-02 12:00'
    $s = Go 'go.txt'; Check 'on over the December set' ($s -match 'Your new desktop is on'); Start-Sleep 6; Clear-Lab; Snap 'over_december.png'
    Check 'the December widgets are off' (@(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match 'desk\\widgets\.ps1' -and $_.CommandLine -match '-File' }).Count -eq 0 -and -not (Test-Path (Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus widgets.lnk')))
    foreach ($f in (All-Links)) { $i = ''; if ($f -match '\.url$') { $i = (Get-Content $f | Where-Object { $_ -match '^IconFile' }) -join '' } else { $i = Icon $f }; Check ('logo: ' + (Split-Path -Leaf $f)) ($i -match '\\Olympus\\looks\\') ($i -replace '^.*\\looks\\', '') }
    $l = $sh.CreateShortcut((Join-Path $desk 'Claude.lnk')); Check 'it still opens the same thing' ($l.TargetPath -match 'notepad\.exe$' -and $l.Arguments -eq '"C:\a b\Claude" --x=1' -and $l.WorkingDirectory -eq 'C:\Windows'); Check 'the folder with code was left alone' (-not (Test-Path (Join-Path $desk 'bot\desktop.ini'))); Check 'starts at sign-in' (Test-Path (Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus Looks.lnk')); Check 'in the Start menu' (Test-Path (Join-Path ([Environment]::GetFolderPath('Programs')) 'Olympus Looks.lnk'))
    $st1 = Get-Content (Join-Path $D 'state.json') -Raw; $s = Go 'twice.txt'; Check 'twice: fine' ($s -match 'Your new desktop is on'); $j1 = $st1 | ConvertFrom-Json; $j2 = Get-Content (Join-Path $D 'state.json') -Raw | ConvertFrom-Json; Check 'twice: the saved state is the same' ($j1.links.Count -eq $j2.links.Count -and $j1.regs.Count -eq $j2.regs.Count -and $j1.folders.Count -eq $j2.folders.Count) ("$($j1.links.Count)/$($j2.links.Count) $($j1.regs.Count)/$($j2.regs.Count) $($j1.folders.Count)/$($j2.folders.Count)"); Check 'one copy runs' (@(Get-Process OlympusLooks -ErrorAction SilentlyContinue).Count -eq 1)
    Ask '--look' 'neon'; Start-Sleep 6; Ask '--undo'; for ($i = 0; $i -lt 90 -and (Proc); $i++) { Start-Sleep 1 }; Settle-Explorer; Start-Sleep 5; Clear-Lab; Snap 'undone.png'
    Check 'undo: the program ended' ($null -eq (Proc)); $df = @($H0.Keys | Where-Object { (Get-FileHash $_ -ErrorAction SilentlyContinue).Hash -ne $H0[$_] }); Check 'undo: every shortcut is byte for byte the old one' ($df.Count -eq 0) ($df -join ', '); $N1 = @(Get-ChildItem $desk | ForEach-Object Name | Sort-Object) -join ';'; Check 'undo: the desktop holds the same files' ($N0 -eq $N1) $N1
    $R1 = Regs; for ($i = 0; $i -lt $R0.Count; $i++) { Check ('undo: ' + $R0[$i].Split('=')[0]) ($R0[$i] -eq $R1[$i]) ($(if ($R0[$i] -ne $R1[$i]) { $R0[$i] + ' -> ' + $R1[$i] })) }; Check 'undo: the folder is as before' ($A0 -eq [int](Get-Item (Join-Path $desk 'School')).Attributes -and -not (Test-Path (Join-Path $desk 'School\desktop.ini')))
    Check 'undo: no sign-in start, no Start menu entry' (-not (Test-Path (Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus Looks.lnk')) -and -not (Test-Path (Join-Path ([Environment]::GetFolderPath('Programs')) 'Olympus Looks.lnk')) -and -not (Test-Path (Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus widgets.lnk')))
    $s = Go 'again.txt'; Check 'on again after going back' ($s -match 'Your new desktop is on'); Start-Sleep 8; Clear-Lab; Snap 'on_again.png'
}
if ($Part -eq 'try') {          # questions about Windows itself
    Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices; using System.Runtime.InteropServices.ComTypes; using System.Text;
public static class TR {
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct FI { public IntPtr icon; public int index; public uint attr; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string name; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 80)] public string type; }
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SHGetFileInfo(string p, uint a, ref FI i, int n, uint f);
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern void SHUpdateImage(string item, int index, uint flags, int image);
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int Shell_GetCachedImageIndexW(string p, int i, uint f);
  public static string Where(string f) { FI a = new FI(), b = new FI(); int n = Marshal.SizeOf(typeof(FI)); IntPtr r = SHGetFileInfo(f, 0, ref a, n, 0x1000); SHGetFileInfo(f, 0, ref b, n, 0x4000); return r + " '" + a.name + "' " + a.index + " image " + b.index; }
  public static string Drop(string ico) { string o = ""; foreach (uint fl in new uint[] { 0, 2, 8, 16 }) { int i = Shell_GetCachedImageIndexW(ico, 0, fl); o += " " + i; SHUpdateImage(ico, 0, fl, i); } return o; }
  [ComImport, Guid("FBF23B40-E3F0-101B-8488-00AA003E56F8")] class CUrl { }
  [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ILink { void a1(IntPtr a, int b, IntPtr c, uint d); void a2(out IntPtr p); void a3(IntPtr p); void a4(IntPtr a, int b); void a5(IntPtr a); void a6(IntPtr a, int b); void a7(IntPtr a); void a8(IntPtr a, int b); void a9(IntPtr a); void b1(out short k); void b2(short k); void b3(out int c); void b4(int c); void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i); }
  public static string Put(string f, string ico) { object o = new CUrl(); IPersistFile p = (IPersistFile)o; p.Load(f, 2); ILink l = (ILink)o; l.SetIconLocation(ico, 0); p.Save(f, true); p.SaveCompleted(f); Marshal.ReleaseComObject(o); return "ok"; }
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct LF { public int h, w, e, o, wt; public byte it, ul, st, cs, op, cp, q, pf; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string face; }
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern bool SystemParametersInfo(uint a, uint n, ref LF l, uint f);
  [DllImport("gdi32.dll", CharSet = CharSet.Unicode)] static extern int AddFontResource(string f);
  public static string Font(string file, string face, int h) { int n = file == "" ? 0 : AddFontResource(file); LF l = new LF(); SystemParametersInfo(0x1F, (uint)Marshal.SizeOf(typeof(LF)), ref l, 0); string was = l.face + " " + l.h + " " + l.wt; l.face = face; l.h = h; bool ok = SystemParametersInfo(0x22, (uint)Marshal.SizeOf(typeof(LF)), ref l, 3); return n + " was " + was + " -> " + ok; }
}
'@
    Clear-Lab; Plant; $s = Go 'go.txt'; Clear-Lab; Mouse 1000 400; Start-Sleep 4; Snap 'try_0.png'
    # one dark color in an ordinary window: does this machine show it?
    $f = New-Object System.Windows.Forms.Form; $f.FormBorderStyle = 'None'; $f.StartPosition = 'Manual'; $f.Location = '900,300'; $f.Size = '200,200'; $f.TopMost = $true; $f.BackColor = [System.Drawing.Color]::FromArgb(13, 11, 12); $f.Show(); [System.Windows.Forms.Application]::DoEvents(); Start-Sleep 1; [System.Windows.Forms.Application]::DoEvents(); $i = New-Object System.Drawing.Bitmap 20, 20; $g = [System.Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(950, 350, 0, 0, $i.Size); Note ('a plain window of 13,11,12 is seen as ' + $i.GetPixel(5, 5)); $f.Close()
    $u = Join-Path $desk 'Epic Games Launcher.url'; foreach ($l in @('neon', 'summit', 'horizon', 'reactor')) { Ask '--look' $l; Start-Sleep 4 }; Ask '--look' 'blackout'; Start-Sleep 4; Note ('url now: ' + [TR]::Where($u))
    $ico = { param($l) Join-Path $D "ico\$l\epic_78.ico" }; function Say-Url([string]$N) { Start-Sleep 3; Snap "try_url_$N.png"; Note ("url ${N}: " + [TR]::Where($u)) }
    try { Note ([TR]::Put($u, (& $ico 'neon'))) } catch { Note "$_" }; Say-Url 'com'; Note (Get-Content $u -Raw)
    (Get-Content $u) -replace '^IconFile=.*', ('IconFile=' + (& $ico 'summit')) | Set-Content $u; Note ([TR]::Drop((& $ico 'neon')) + ' |' + [TR]::Drop((& $ico 'blackout')) + ' |' + [TR]::Drop($u)); Say-Url 'drop'
    (Get-Content $u) -replace '^IconFile=.*', ('IconFile=' + (& $ico 'horizon')) | Set-Content $u; Start-Process ie4uinit.exe -ArgumentList '-show' -Wait; Say-Url 'ie4'
    (Get-Content $u) -replace '^IconFile=.*', ('IconFile=' + (& $ico 'reactor')) | Set-Content $u; $t = Join-Path $env:TEMP 'e.url'; Copy-Item $u $t; Remove-Item $u; Start-Sleep 2; Copy-Item $t $u; Say-Url 'new'
    # the letters under the icons
    Expand-Archive (Join-Path $D 'files\fonts.zip') (Join-Path $env:TEMP 'f') -Force; $in = @(Get-ChildItem (Join-Path $env:TEMP 'f') | ForEach-Object Name) -join ' '; Note $in; $ttf = @(Get-ChildItem (Join-Path $env:TEMP 'f') | Where-Object { $_.Name -match 'Inter.*400' })[0].FullName; Note ([TR]::Font($ttf, 'Inter', -15)); Start-Sleep 4; Snap 'try_font.png'; Start-Process explorer.exe 'C:\Windows'; Start-Sleep 5; Snap 'try_font_window.png'; Clear-Lab
    # memory of the film: as it is, with a smaller level written in the file, and with the decoder's short way
    $v = Cost 'film as it is' 15; $fm = Join-Path $D 'files\blackout-1920.mp4'; Ask '--quit'; Copy-Item $fm "$fm.keep"; Invoke-WebRequest -UseBasicParsing -Uri ($env:LE_LOOKS_FILES + 'level42.mp4') -OutFile $fm; Start-Process $exe; Start-Sleep 14; $v = Cost 'level 4.2' 15; $env:LOOKS_LOW = '1'; Ask '--quit'; Start-Process $exe; Start-Sleep 26; $v = Cost 'level 4.2 and short way' 15; Ask '--quit'; Copy-Item "$fm.keep" $fm -Force; Start-Process $exe; Start-Sleep 26; $v = Cost 'short way' 15; $env:LOOKS_LOW = ''
}
if ($Part -eq 'ways') {
    Clear-Lab; Plant; $s = Go 'go.txt'; Clear-Lab; Mouse 1000 400
    foreach ($w in @('comp', 'old')) { Ask '--quit'; $env:LOOKS_LAYER = $w; Start-Process $exe; Start-Sleep 9; Snap "layer_$w.png"; [LW]::Tree((Win '' 'Progman')) | Select-Object -First 9 | ForEach-Object { Note $_ } }; $env:LOOKS_LAYER = 'comp'
    foreach ($w in @('warp', 'memory')) { Ask '--quit'; $env:LOOKS_FILM = $w; Start-Process $exe; Start-Sleep 12; $v = Cost "film $w" 30 }; $env:LOOKS_FILM = ''
    Ask '--quit'; $env:LOOKS_PX = '48'; $s = Go 'px.txt'; Clear-Lab; Mouse 1000 400; Start-Sleep 5; Snap 'icons48.png'
    Ask '--set' 'widgets' 'off'; Start-Sleep 3; Snap 'no_widgets.png'; Ask '--set' 'moving' 'off'; Start-Sleep 3; $v = Cost 'moving off' 20; Ask '--set' 'dock' 'off'; Start-Sleep 4; Snap 'no_dock.png'; Check 'dock off: gone' (-not (DockUp)); foreach ($k in @('widgets', 'moving', 'dock')) { Ask '--set' $k 'on' }; [void][LW]::SystemParametersInfo(0x9F, 1, [NullString]::Value, 1); Start-Sleep 12; Snap 'bigger_text.png'; [void][LW]::SystemParametersInfo(0x9F, 0, [NullString]::Value, 1); Start-Sleep 5
}
Copy-Item $log, (Join-Path $D 'state.json'), (Join-Path $D 'settings.json') $out -ErrorAction SilentlyContinue
Note "$script:bad failed"; if ($script:bad) { exit 1 }; exit 0
