<#
DESKTOP WIDGETS (2026-12-25; owner picked: his own wallpaper, still, chrome logos, widgets on, then "Install it").
A see-through layer on the right side of the desktop, behind every window; clicks go through it to the desktop. It shows the clock, when NQ opens
or closes, ATLAS to its first payout, what is next, the song that is playing, processor and memory. Drawn by Windows itself (WPF): no
extra app, no moving picture, so it costs almost nothing on the 8 GB PC. It never reads or touches the bot, NinjaTrader or an order.
Numbers from outside (every 15 minutes, read only, the owner's own public repository): board.json (the PC's last real report) and next.json.
Installed, started at sign-in and taken away again by scripts/desk/desk.ps1.   -Once 20 = close after 20 s (tests)
#>
param([int]$Once = 0)
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot; $Raw = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/'
$Mx = New-Object System.Threading.Mutex($false, 'Local\OlympusDeskWidgets'); try { if (-not $Mx.WaitOne(0)) { exit 0 } } catch { }
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Runtime.WindowsRuntime
Add-Type -TypeDefinition @'
using System; using System.Runtime.InteropServices;
public static class DeskWin {
  [StructLayout(LayoutKind.Sequential)] public struct POS { public IntPtr h, after; public int x, y, cx, cy, flags; }
  [StructLayout(LayoutKind.Sequential)] public class MEM { public uint len = 64, load; public ulong total, avail, a, b, c, d, e; }
  [DllImport("user32.dll")] static extern IntPtr FindWindow(string c, string t);
  [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW")] static extern IntPtr SetLong(IntPtr h, int i, IntPtr v);
  [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW")] static extern IntPtr GetLong(IntPtr h, int i);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint f);
  [DllImport("kernel32.dll")] static extern bool GetSystemTimes(out long idle, out long kernel, out long user);
  [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx([In, Out] MEM m);
  [DllImport("psapi.dll")] static extern bool EmptyWorkingSet(IntPtr p);
  // behind every window, not in Alt+Tab, never takes the keyboard, clicks pass through; owned by the desktop so "Show desktop" keeps it
  public static void Pin(IntPtr h) { SetLong(h, -20, new IntPtr(GetLong(h, -20).ToInt64() | 0x08000000 | 0x80 | 0x20)); SetLong(h, -8, FindWindow("Progman", null)); SetWindowPos(h, new IntPtr(1), 0, 0, 0, 0, 0x13); }
  public static IntPtr Hook(IntPtr h, int m, IntPtr w, IntPtr l, ref bool done) { if (m == 0x46) { POS p = (POS)Marshal.PtrToStructure(l, typeof(POS)); p.after = new IntPtr(1); Marshal.StructureToPtr(p, l, false); } return IntPtr.Zero; }
  static long i0, t0; public static double Cpu() { long i, k, u; GetSystemTimes(out i, out k, out u); double t = (k + u) - t0, r = t > 0 && t0 > 0 ? 1 - (i - i0) / t : 0; i0 = i; t0 = k + u; return Math.Max(0, Math.Min(1, r)); }
  public static MEM Memory() { MEM m = new MEM(); GlobalMemoryStatusEx(m); return m; }
  public static void Trim() { EmptyWorkingSet(System.Diagnostics.Process.GetCurrentProcess().Handle); }
}
'@
$ET = [TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')
$script:Data = @{ next = @(); closed = @('2026-12-25', '2027-01-01', '2027-03-26', '2027-12-24'); profit = $null; goal = 1350; pays = 250 }

# ---------------------------------------------------------------- NQ hours: Sunday 6 PM to Friday 5 PM ET, an hour off each day at 5 PM
function Test-Open([DateTime]$U) {
    $e = [TimeZoneInfo]::ConvertTimeFromUtc($U, $ET); $m = $e.Hour * 60 + $e.Minute; $d = [string]$e.DayOfWeek
    if ($m -ge 1080) { $s = $e.Date.AddDays(1) } else { $s = $e.Date }                                     # after 6 PM it is the next day's session
    if ($script:Data.closed -contains $s.ToString('yyyy-MM-dd')) { return $false }
    if ($d -eq 'Saturday') { return $false }; if ($d -eq 'Sunday') { return ($m -ge 1080) }; if ($d -eq 'Friday') { return ($m -lt 1020) }
    return ($m -lt 1020 -or $m -ge 1080)
}
function Get-NQ([DateTime]$U) {
    $is = Test-Open $U; $q = [TimeSpan]::FromMinutes(15).Ticks; $t = New-Object DateTime ((([Math]::Floor($U.Ticks / $q)) + 1) * $q), 'Utc'
    for ($i = 0; $i -lt 700 -and (Test-Open $t) -eq $is; $i++) { $t = $t.AddMinutes(15) }
    $m = [Math]::Max([double]0, [Math]::Ceiling([double]($t - $U).TotalMinutes)); $a = [Math]::Floor($m / 1440); $b = [Math]::Floor($m / 60) % 24; $c = $m % 60
    $left = "${c}m"; if ($b) { $left = "${b}h ${c}m" }; if ($a) { $left = "${a}d ${b}h ${c}m" }
    $e = [TimeZoneInfo]::ConvertTimeFromUtc($t, $ET); $span = 2 * 1440 + 300; if ($is) { $span = 1380 }
    return @{ is = $is; left = $left; at = ($e.ToString('dddd h:mm tt', [Globalization.CultureInfo]::InvariantCulture) + ' ET'); f = [Math]::Max([double]0.02, [Math]::Min([double]1, [double](1 - $m / $span))) }
}

# ---------------------------------------------------------------- the picture (drawn for a 1080-high screen, scaled to his)
$Font = 'Segoe UI Variable Text, Segoe UI'; $F3 = $Font; $F5 = $Font; $F6 = $Font
if (Test-Path -LiteralPath (Join-Path $Here 'font\Desk-Light.ttf')) { $u = (New-Object Uri ((Join-Path $Here 'font') + '\')).AbsoluteUri; $F3 = "$u#Desk Light"; $F5 = "$u#Desk Medium"; $F6 = "$u#Desk SemiBold" }
$Card = '<Border.Background><LinearGradientBrush StartPoint="0,0" EndPoint=".3,1"><GradientStop Color="#A8221C24" Offset="0"/><GradientStop Color="#B408060A" Offset="1"/></LinearGradientBrush></Border.Background><Border.BorderBrush><LinearGradientBrush StartPoint="0,0" EndPoint="0,1"><GradientStop Color="#30FFFFFF" Offset="0"/><GradientStop Color="#08FFFFFF" Offset=".2"/></LinearGradientBrush></Border.BorderBrush>'
function Ring([string]$N) { return "<Grid Width='84' Height='84' Margin='0,0,20,0'><Ellipse Stroke='#26FFFFFF' StrokeThickness='7.6' Margin='1.2'/><Ellipse x:Name='$N' Stroke='#FFFF4A4F' StrokeThickness='7.6' Margin='1.2' StrokeDashCap='Round' StrokeDashArray='0 1000' RenderTransformOrigin='.5,.5'><Ellipse.RenderTransform><RotateTransform Angle='-90'/></Ellipse.RenderTransform></Ellipse></Grid>" }
function Row([string]$N) { return "<DockPanel x:Name='${N}Row' Margin='0,0,0,26'>" + (Ring "${N}Ring") + "<StackPanel VerticalAlignment='Center'><TextBlock x:Name='${N}A' FontSize='18'/><TextBlock x:Name='${N}B' FontFamily='$F6' FontSize='30' Margin='0,1,0,1'/><TextBlock x:Name='${N}C' FontSize='16.5' Foreground='#B8FFFFFF'/></StackPanel></DockPanel>" }
function Bar([string]$N, [string]$T, [int]$C) { return "<StackPanel Grid.Column='$C'><DockPanel><TextBlock x:Name='${N}T' DockPanel.Dock='Right' FontSize='15.5' Foreground='#B8FFFFFF'/><TextBlock Text='$T' FontSize='15.5'/></DockPanel><Border Height='6' CornerRadius='3' Background='#26FFFFFF' Margin='0,9,0,0'><Border x:Name='${N}F' CornerRadius='3' Background='#FFFF4A4F' HorizontalAlignment='Left' Width='0'/></Border></StackPanel>" }
$Eq = ''; foreach ($h in @(12, 28, 40, 24, 46, 30, 18, 38, 26, 14)) { $Eq += "<Border Width='3.5' Height='$h' CornerRadius='1.7' Background='#FFFF4A4F' Margin='0,0,3.4,0' VerticalAlignment='Center'/>" }
$Xaml = @"
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" Title="Olympus widgets" WindowStyle="None" AllowsTransparency="True" Background="Transparent" ShowInTaskbar="False" ShowActivated="False" ResizeMode="NoResize" Foreground="White" FontFamily="$F5" UseLayoutRounding="True" IsHitTestVisible="False" TextOptions.TextRenderingMode="Grayscale">
 <Grid x:Name="Root" Width="396" HorizontalAlignment="Left" VerticalAlignment="Top"><Grid.LayoutTransform><ScaleTransform x:Name="Sc"/></Grid.LayoutTransform>
  <StackPanel VerticalAlignment="Top">
   <TextBlock x:Name="H" FontFamily="$F3" FontSize="138" Margin="19,-22,0,-14"/>
   <TextBlock x:Name="D" FontSize="25" Margin="28,0,0,28"/>
   <Border CornerRadius="30" BorderThickness="1.2" Padding="28,28,20,26">$Card<StackPanel>$(Row 'Nq')$(Row 'Pay')<StackPanel x:Name="Next"><TextBlock Text="Next up" FontSize="18" Margin="0,0,0,2"/></StackPanel></StackPanel></Border>
  </StackPanel>
  <Border VerticalAlignment="Bottom" CornerRadius="30" BorderThickness="1.2" Padding="28,26">$Card<StackPanel>
   <DockPanel x:Name="Song" Margin="0,0,0,24" Visibility="Collapsed"><Border x:Name="Art" Width="66" Height="66" CornerRadius="16" Background="#FFFF4A4F" Margin="0,0,18,0"/><StackPanel DockPanel.Dock="Right" Orientation="Horizontal" Margin="14,0,0,0">$Eq</StackPanel><StackPanel VerticalAlignment="Center"><TextBlock x:Name="SongA" FontFamily="$F6" FontSize="21" TextTrimming="CharacterEllipsis"/><TextBlock x:Name="SongB" FontSize="16.5" Foreground="#B8FFFFFF" TextTrimming="CharacterEllipsis"/></StackPanel></DockPanel>
   <Grid><Grid.ColumnDefinitions><ColumnDefinition/><ColumnDefinition Width="22"/><ColumnDefinition/></Grid.ColumnDefinitions>$(Bar 'Cpu' 'Processor' 0)$(Bar 'Mem' 'Memory' 2)</Grid></StackPanel></Border>
 </Grid></Window>
"@
function G([string]$N) { return $script:W.FindName($N) }
function Put([string]$N, [string]$T) { $x = G $N; if ($x.Text -cne $T) { $x.Text = $T } }
function Set-Ring([string]$N, [double]$F) { $c = [Math]::PI * (81.6 - 7.6) / 7.6; (G $N).StrokeDashArray = New-Object System.Windows.Media.DoubleCollection (, [double[]]@([Math]::Max([double]0.01, [double]($c * [Math]::Min([double]1, [double]$F))), 1000)) }
function Place { $sw = [System.Windows.SystemParameters]::PrimaryScreenWidth; $sh = [System.Windows.SystemParameters]::PrimaryScreenHeight; $wa = [System.Windows.SystemParameters]::WorkArea; $k = "$sw $sh $wa"; if ($k -eq $script:Pl) { return }; $script:Pl = $k
    $s = [Math]::Min($sw / 1920, $sh / 1080); $s = [Math]::Max($s, 0.62); (G 'Sc').ScaleX = $s; (G 'Sc').ScaleY = $s; $script:W.Width = 396 * $s + 2; $script:W.Left = $wa.Right - (396 + 48) * $s; $script:W.Top = $wa.Top + 40 * $s; $hh = $wa.Height - 72 * $s; $script:W.Height = $hh; (G 'Root').Height = $hh / $s }
function Show-Data {
    $p = $script:Data.profit; $r = G 'PayRow'; if ($null -eq $p) { $r.Visibility = 'Collapsed' } else { $r.Visibility = 'Visible'; $go = [Math]::Max([double]0, [double]($script:Data.goal - $p)); Put 'PayA' 'ATLAS first payout'; $in = [Globalization.CultureInfo]::InvariantCulture
        if ($go -gt 0) { Put 'PayB' ('$' + $go.ToString('N0', $in) + ' to go'); Put 'PayC' ('It pays $' + $script:Data.pays + ' at $' + ([double]$script:Data.goal).ToString('N0', $in)) } else { Put 'PayB' 'Ready'; Put 'PayC' 'Ask Claude for the next click' }; Set-Ring 'PayRing' ([Math]::Max([double]0, [double]$p) / $script:Data.goal) }
    $n = G 'Next'; while ($n.Children.Count -gt 1) { $n.Children.RemoveAt(1) }
    $up = @($script:Data.next | Where-Object { [DateTime]::Parse($_.t, [Globalization.CultureInfo]::InvariantCulture, 'AdjustToUniversal') -gt [DateTime]::UtcNow } | Select-Object -First 2)
    foreach ($e in $up) { $g = New-Object System.Windows.Controls.DockPanel; $g.Margin = '0,10,0,0'; $a = New-Object System.Windows.Controls.TextBlock; $a.Text = $e.d; $a.Width = 112; $a.FontSize = 16.5; $a.Foreground = (New-Object System.Windows.Media.SolidColorBrush ([System.Windows.Media.Color]::FromArgb(184, 255, 255, 255))); $b = New-Object System.Windows.Controls.TextBlock; $b.Text = $e.x; $b.FontSize = 18.5; $b.FontFamily = New-Object System.Windows.Media.FontFamily $F6; $b.TextWrapping = 'Wrap'; [void]$g.Children.Add($a); [void]$g.Children.Add($b); [void]$n.Children.Add($g) }
    if ($up.Count) { $n.Visibility = 'Visible' } else { $n.Visibility = 'Collapsed' }
}
function Read-Data([string]$T, [string]$K) { try { $j = $T | ConvertFrom-Json; if ($K -eq 'next') { if ($j.next) { $script:Data.next = @($j.next) }; if ($j.closed) { $script:Data.closed = @($j.closed) } } else { foreach ($a in @($j.accounts)) { if ($a.key -eq 'atlas' -and $a.stage -eq 'funded' -and $null -ne $a.balance) { $b = [double]$a.balance; if ($b -gt 10000) { $b -= 25000 }; $script:Data.profit = $b } } } } catch { } }
function Get-Online {                                       # never waits: the answer comes back to this same thread; the last good answer is kept on disk
    foreach ($f in @(@('next', 'scripts/desk/next.json'), @('board', 'tools/web_public/board/board.json'))) {
        try { $c = New-Object System.Net.WebClient; $c.Encoding = [Text.Encoding]::UTF8; $c.Add_DownloadStringCompleted({ param($s, $e) try { if (-not $e.Error -and -not $e.Cancelled) { Set-Content -LiteralPath (Join-Path $Here ($e.UserState + '.json')) -Value $e.Result -Encoding UTF8; Read-Data $e.Result $e.UserState; Show-Data } } catch { }; $s.Dispose() }); $c.DownloadStringAsync((New-Object Uri ($Raw + $f[1])), $f[0]) } catch { }
    }
}
# ---------------------------------------------------------------- the song (Windows' own "now playing": Spotify, Chrome, Edge ...)
$script:Mgr = $null; $script:SongKey = ''; $AsTask = $null
try { $AsTask = @([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0] } catch { }
function Await($Op, $Type) { $k = $AsTask.MakeGenericMethod($Type).Invoke($null, @($Op)); if ($k.Wait(900)) { return $k.Result }; return $null }
function Show-Song {
    $row = G 'Song'
    try {
        if ($null -eq $script:Mgr) { [void][Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType = WindowsRuntime]; [void][Windows.Storage.Streams.IRandomAccessStreamWithContentType, Windows.Storage.Streams, ContentType = WindowsRuntime]; $script:Mgr = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]) }
        $s = $null; if ($script:Mgr) { $s = $script:Mgr.GetCurrentSession() }
        if ($null -eq $s -or [string]$s.GetPlaybackInfo().PlaybackStatus -ne 'Playing') { if ($row.Visibility -ne 'Collapsed') { $row.Visibility = 'Collapsed' }; return }
        $i = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties]); if ($null -eq $i -or -not $i.Title) { $row.Visibility = 'Collapsed'; return }
        $k = $i.Title + '|' + $i.Artist + '|' + ($null -ne $i.Thumbnail); $row.Visibility = 'Visible'; if ($k -eq $script:SongKey) { return }; $script:SongKey = $k
        Put 'SongA' $i.Title; Put 'SongB' $i.Artist; $art = G 'Art'; $art.Background = New-Object System.Windows.Media.SolidColorBrush ([System.Windows.Media.Color]::FromRgb(255, 74, 79))
        if ($i.Thumbnail) { $st = Await ($i.Thumbnail.OpenReadAsync()) ([Windows.Storage.Streams.IRandomAccessStreamWithContentType]); $net = [System.IO.WindowsRuntimeStreamExtensions].GetMethod('AsStreamForRead', [type[]]@([Windows.Storage.Streams.IInputStream, Windows.Storage.Streams, ContentType = WindowsRuntime])).Invoke($null, @($st)); $ms = New-Object IO.MemoryStream; $net.CopyTo($ms); $ms.Position = 0; $im = New-Object System.Windows.Media.Imaging.BitmapImage; $im.BeginInit(); $im.CacheOption = 'OnLoad'; $im.DecodePixelHeight = 132; $im.StreamSource = $ms; $im.EndInit(); $im.Freeze(); $br = New-Object System.Windows.Media.ImageBrush $im; $br.Stretch = 'UniformToFill'; $art.Background = $br; $net.Dispose() }
    } catch { $row.Visibility = 'Collapsed' }
}
$script:N = 0
function Tick {
    $now = Get-Date; Put 'H' ($now.ToString('h:mm')); Put 'D' ($now.ToString('dddd, MMMM d', [Globalization.CultureInfo]::InvariantCulture)); $n = $script:N; $script:N++
    if ($n % 10 -eq 0) { Place; $q = Get-NQ ([DateTime]::UtcNow); $w = 'NQ opens in'; if ($q.is) { $w = 'NQ closes in' }; Put 'NqA' $w; Put 'NqB' $q.left; Put 'NqC' $q.at; Set-Ring 'NqRing' $q.f }
    if ($n % 3 -eq 0) { $c = [DeskWin]::Cpu(); $m = [DeskWin]::Memory(); $f = 1 - $m.avail / $m.total; $full = (G 'CpuF').Parent.ActualWidth; Put 'CpuT' ('{0:N0}%' -f ($c * 100)); (G 'CpuF').Width = $full * $c; Put 'MemT' ('{0:N1} of {1:N0} GB' -f (($m.total - $m.avail) / 1GB), ($m.total / 1GB)); (G 'MemF').Width = $full * $f }
    if ($n % 4 -eq 1) { Show-Song }
    if ($n % 900 -eq 2) { Show-Data; Get-Online }
    if ($n -eq 20 -or $n % 1800 -eq 1799) { [GC]::Collect(); [DeskWin]::Trim() }
}
foreach ($k in @('next', 'board')) { $f = Join-Path $Here ($k + '.json'); if (Test-Path -LiteralPath $f) { Read-Data (Get-Content -LiteralPath $f -Raw -Encoding UTF8) $k } }
$t0 = Get-Date
while ($true) {                                             # when Windows restarts its desktop the layer goes with it: draw it again
    $script:W = [Windows.Markup.XamlReader]::Load((New-Object System.Xml.XmlNodeReader ([xml]$Xaml))); $script:Pl = ''; $script:N = 0; $script:SongKey = ''
    $frame = New-Object System.Windows.Threading.DispatcherFrame; $script:W.Add_Closed({ $frame.Continue = $false }); try { Show-Data } catch { }; Place; $script:W.Show()
    $h = (New-Object System.Windows.Interop.WindowInteropHelper $script:W).Handle; [DeskWin]::Pin($h)
    $hook = [Delegate]::CreateDelegate([System.Windows.Interop.HwndSourceHook], [DeskWin].GetMethod('Hook')); [System.Windows.Interop.HwndSource]::FromHwnd($h).AddHook($hook)
    $tm = New-Object System.Windows.Threading.DispatcherTimer; $tm.Interval = [TimeSpan]::FromSeconds(1); $tm.Add_Tick({ try { Tick } catch { }; if ($Once -and ((Get-Date) - $t0).TotalSeconds -gt $Once) { $script:W.Close() } }); Tick; $tm.Start()
    [System.Windows.Threading.Dispatcher]::PushFrame($frame); $tm.Stop(); if ($Once -and ((Get-Date) - $t0).TotalSeconds -gt $Once) { break }; Start-Sleep -Seconds 4
}
