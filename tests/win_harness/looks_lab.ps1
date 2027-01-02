# The five looks on a real Windows (scripts/looks/win). Parts: first (film + widgets), later more. Pictures and result.txt go to lab_out.
param([string]$Part = 'first')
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
$env:LE_LOOKS_SRC = Join-Path $repo 'scripts\looks\win'; $env:LE_LOOKS_FILES = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/night-0102-looks-win-files/'

if ($Part -eq 'first') {
    $fd = Join-Path $D 'files'; New-Item -ItemType Directory $fd -Force | Out-Null
    foreach ($f in @('horizon.mp4', 'horizon.jpg', 'summit.jpg', 'peak.png', 'blackout.jpg', 'reactor.jpg', 'neon.jpg', 'fonts.zip')) { Invoke-WebRequest -UseBasicParsing -Uri ($env:LE_LOOKS_FILES + $f) -OutFile (Join-Path $fd $f) }; Expand-Archive (Join-Path $fd 'fonts.zip') (Join-Path $fd 'fonts') -Force
    '{"accounts": [{"key": "atlas", "stage": "funded", "balance": 429}]}' | Set-Content (Join-Path $D 'board.json')
    $fw = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'; $exe = Join-Path $D 'OlympusLooks.exe'
    & "$fw\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /unsafe /warn:0 ("/win32manifest:" + (Join-Path $env:LE_LOOKS_SRC 'looks.manifest')) "/out:$exe" "/r:$fw\WPF\PresentationCore.dll" "/r:$fw\WPF\PresentationFramework.dll" "/r:$fw\WPF\WindowsBase.dll" /r:System.Xaml.dll /r:System.Drawing.dll (Join-Path $env:LE_LOOKS_SRC 'src\*.cs') 2>&1 | ForEach-Object { Note "$_" }
    Snap 'before.png'; [LW]::Tree([LW]::FindWindow('Progman', $null)) | ForEach-Object { Note $_ }
    (New-Object -ComObject Shell.Application).MinimizeAll()
    foreach ($way in @('', 'warp', 'memory')) {
        $env:LOOKS_FILM = $way; $p = Start-Process $exe -ArgumentList '--look', 'horizon' -PassThru; Start-Sleep 12; Snap ("film_$way.png"); Start-Sleep 1; Snap ("film_${way}_2.png")
        if ($way -eq '') { [LW]::Tree([LW]::FindWindow('Progman', $null)) | ForEach-Object { Note $_ } }
        $p.Refresh(); $c = $p.TotalProcessorTime.TotalMilliseconds; Start-Sleep 30; $p.Refresh(); Note ("way '$way': " + (($p.TotalProcessorTime.TotalMilliseconds - $c) / 300 / [int]$env:NUMBER_OF_PROCESSORS).ToString('0.0') + ' % of the processor, private ' + [int]($p.PrivateMemorySize64 / 1MB) + ' MB, in memory ' + [int]($p.WorkingSet64 / 1MB) + ' MB, alive ' + (-not $p.HasExited)); if (-not $p.HasExited) { $p.Kill() }; Start-Sleep 2
    }
    $env:LOOKS_FILM = ''; foreach ($l in @('blackout', 'reactor', 'summit', 'neon')) { $p = Start-Process $exe -ArgumentList '--look', $l -PassThru; Start-Sleep 7; Snap "$l.png"; if (-not $p.HasExited) { $p.Kill() }; Start-Sleep 1 }
    Copy-Item (Join-Path $D 'log.txt') $out -ErrorAction SilentlyContinue
}
Note "$script:bad failed"; if ($script:bad) { exit 1 }; exit 0
