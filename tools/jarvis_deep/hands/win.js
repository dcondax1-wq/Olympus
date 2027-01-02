/* His Windows PC (APPHANDS): fixed PowerShell 5.1 texts and the jobs made of them. No double quote in any script, no value in any script: what changes
 * arrives as one base64 word ($b, run.js). Before EVERY key the script looks who is in front: the wrong window in front = nothing is pressed.
 * tests/test_p0101_apphands_win.mjs gives every text to PowerShell's own parser. Nothing here needs admin. */
import { Say, one } from './guard.js';
import { winStats } from './stats.js';
const HEAD = `$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
try{[Console]::OutputEncoding=New-Object Text.UTF8Encoding $false}catch{}
$d=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b))|ConvertFrom-Json
function Out-J($o){[Console]::Out.Write((ConvertTo-Json -InputObject $o -Compress -Depth 4))}
`;
const USER32 = `$src='using System;using System.Text;using System.Runtime.InteropServices;public static class JW{[DllImport(~user32.dll~)]public static extern IntPtr GetForegroundWindow();[DllImport(~user32.dll~)]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);[DllImport(~user32.dll~)]public static extern bool SetForegroundWindow(IntPtr h);[DllImport(~user32.dll~)]public static extern bool ShowWindow(IntPtr h,int n);[DllImport(~user32.dll~)]public static extern bool SetProcessDPIAware();[DllImport(~user32.dll~)]public static extern void keybd_event(byte k,byte s,uint f,UIntPtr x);[DllImport(~user32.dll~,CharSet=CharSet.Unicode)]public static extern int GetWindowText(IntPtr h,StringBuilder s,int n);[StructLayout(LayoutKind.Sequential)]public struct R{public int l,t,r,b;}[DllImport(~user32.dll~)]public static extern bool GetWindowRect(IntPtr h,out R r);[DllImport(~user32.dll~)]public static extern bool MoveWindow(IntPtr h,int x,int y,int w,int t,bool p);}'
Add-Type -TypeDefinition $src.Replace('~',[string][char]34)
function Front{$p=[uint32]0;[void][JW]::GetWindowThreadProcessId([JW]::GetForegroundWindow(),[ref]$p);try{(Get-Process -Id $p).ProcessName}catch{''}}
function Title{$s=New-Object Text.StringBuilder 400;[void][JW]::GetWindowText([JW]::GetForegroundWindow(),$s,400);$s.ToString()}
function Tap([byte]$k){[JW]::keybd_event($k,0,0,[UIntPtr]::Zero);[JW]::keybd_event($k,0,2,[UIntPtr]::Zero)}
`;
export const PS = {
  apps: HEAD + `Out-J @(Get-StartApps|ForEach-Object{@{name=$_.Name;id=$_.AppID}})`,
  openApp: HEAD + `if($d.id -match '[\\r\\n\`]'){throw 'bad id'}
Start-Process -FilePath 'explorer.exe' -ArgumentList ('shell:AppsFolder\\'+$d.id)
Out-J @{ok=$true}`,
  link: HEAD + `if($d.url -notmatch '^(https|discord|spotify|msteams|zoommtg|whatsapp|tel|mailto|ms-settings):'){throw 'bad link'}
Start-Process -FilePath $d.url
Out-J @{ok=$true}`,
  folder: HEAD + `if(-not (Test-Path -LiteralPath $d.path -PathType Container)){throw 'no folder'}
Invoke-Item -LiteralPath $d.path
Out-J @{ok=$true}`,
  place: HEAD + USER32 + `[void][JW]::SetProcessDPIAware()
Add-Type -AssemblyName System.Windows.Forms
$A=[System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$was=New-Object Collections.ArrayList
$names=New-Object Collections.ArrayList
$no='^(NinjaTrader.*|claude|python.*|powershell|pwsh|cmd|conhost|WindowsTerminal)$'
function Say($ok,$at,$app){Out-J @{ok=$ok;at=$at;app=[string]$app;was=@($was);names=@($names)}}
function Find($n){$W=@(Get-Process|Where-Object{$_.MainWindowHandle -ne 0 -and $_.ProcessName -notmatch $no});$t=$n -replace '[^A-Za-z0-9]','';
foreach($p in $W){if(($p.ProcessName -replace '[^A-Za-z0-9]','') -eq $t){return $p}}
foreach($p in $W){$x='';try{$x=[string]$p.Description}catch{};if($x -eq $n){return $p}}
foreach($p in $W){if($p.MainWindowTitle -eq $n -or $p.MainWindowTitle.EndsWith(' - '+$n)){return $p}}
return $null}
foreach($g in $d.list){$h=[IntPtr]::Zero;$n=[string]$g.name
if($g.hwnd){$h=[IntPtr][int64]$g.hwnd}
elseif($g.front){if((Front) -match $no){Say $false 'front' '';exit};$h=[JW]::GetForegroundWindow();$n=(Front)}
else{$e=(Get-Date).AddSeconds(9);while($true){$p=Find $n;if($p){$h=$p.MainWindowHandle;break};if((Get-Date) -gt $e){break};Start-Sleep -Milliseconds 250}}
if($h -eq [IntPtr]::Zero){Say $false 'window' $n;exit}
$r=New-Object JW+R;[void][JW]::GetWindowRect($h,[ref]$r)
[void]$names.Add($n);[void]$was.Add(@{hwnd=[string][int64]$h;name=$n;x=$r.l;y=$r.t;w=$r.r-$r.l;h=$r.b-$r.t})
if($g.min){[void][JW]::ShowWindow($h,6);continue}
[void][JW]::ShowWindow($h,9)
if($g.abs){[void][JW]::MoveWindow($h,$g.x,$g.y,$g.w,$g.h,$true)}
else{[void][JW]::MoveWindow($h,[int]($A.X+$A.Width*$g.at[0]),[int]($A.Y+$A.Height*$g.at[1]),[int]($A.Width*$g.at[2]),[int]($A.Height*$g.at[3]),$true)}
[void][JW]::SetForegroundWindow($h)}
Say $true '' ''`,
  close: HEAD + `$f={@(Get-Process|Where-Object{$n=$_.ProcessName;try{if($_.Description){$n=$_.Description}}catch{};$_.MainWindowHandle -ne 0 -and $n -eq $d.name -and $_.ProcessName -notmatch '^(NinjaTrader.*|claude|python.*|powershell|pwsh|cmd|conhost|WindowsTerminal|explorer)$'})}
foreach($p in (& $f)){[void]$p.CloseMainWindow()}
$e=(Get-Date).AddSeconds(3)
while(@(& $f).Count -and (Get-Date) -lt $e){Start-Sleep -Milliseconds 150}
Out-J @{gone=(-not @(& $f).Count)}`,
  hideAll: HEAD + USER32 + `foreach($p in @(Get-Process|Where-Object{$_.MainWindowHandle -ne 0 -and $_.ProcessName -notmatch '^(NinjaTrader.*|claude|python.*|powershell|pwsh|cmd|conhost|WindowsTerminal)$'})){[void][JW]::ShowWindow($p.MainWindowHandle,6)}
Out-J @{ok=$true}`,
  dark: HEAD + `$k='HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize'
Set-ItemProperty -Path $k -Name AppsUseLightTheme -Value ([int](-not $d.on))
Set-ItemProperty -Path $k -Name SystemUsesLightTheme -Value ([int](-not $d.on))
Out-J @{ok=$true}`,
  running: HEAD + USER32 + `$L=@(Get-Process|Where-Object{$_.MainWindowTitle}|ForEach-Object{$n=$_.ProcessName;try{if($_.Description){$n=$_.Description}}catch{};$n}|Select-Object -Unique)
Out-J @{apps=$L;front=(Front)}`,
  keys: HEAD + USER32 + `foreach($k in $d.keys){Tap ([byte]$k)}
Out-J @{ok=$true}`,
  volume: HEAD + USER32 + `if($d.to -ge 0){1..50|ForEach-Object{Tap 0xAE};$n=[int][Math]::Round($d.to/2);if($n -gt 0){1..$n|ForEach-Object{Tap 0xAF}}}
Out-J @{ok=$true}`,
  stats: HEAD + `$o=Get-CimInstance Win32_OperatingSystem
$c=(Get-CimInstance Win32_Processor|Measure-Object -Property LoadPercentage -Average).Average
$k=Get-CimInstance Win32_LogicalDisk|Where-Object{$_.DeviceID -eq $env:SystemDrive}|Select-Object -First 1
$w=Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue|Select-Object -First 1
$r=@{cpu=$c;ram=100*($o.TotalVisibleMemorySize-$o.FreePhysicalMemory)/$o.TotalVisibleMemorySize;disk=$null;battery=$null}
if($k -and $k.Size){$r.disk=100*($k.Size-$k.FreeSpace)/$k.Size}
if($w){$r.battery=[int]$w.EstimatedChargeRemaining}
Out-J $r`,
  player: HEAD + `$p=@(Get-Process -Name Spotify -ErrorAction SilentlyContinue|Where-Object{$_.MainWindowTitle})
if($p.Count){Out-J @{on=$true;title=[string]$p[0].MainWindowTitle}}else{Out-J @{on=$false;title=''}}`,
  shot: HEAD + USER32 + `[void][JW]::SetProcessDPIAware()
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$r=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$m=New-Object System.Drawing.Bitmap $r.Width,$r.Height
$g=[System.Drawing.Graphics]::FromImage($m)
$g.CopyFromScreen($r.Location,[System.Drawing.Point]::Empty,$r.Size)
$g.Dispose()
$m.Save($d.file,[System.Drawing.Imaging.ImageFormat]::Jpeg)
$m.Dispose()
Out-J @{ok=$true}`,
  about: HEAD + `$q=[string][char]34
$s=[string][char]39
$W=@(([string]$d.q) -split '[^\\p{L}\\p{N}]+'|Where-Object{$_.Length -gt 1}|Select-Object -First 6)
$L=New-Object Collections.ArrayList
if($W.Count){try{
$w=(@($W|ForEach-Object{$q+$_+$q}) -join ' AND ')
$h=([Environment]::GetFolderPath('UserProfile')).Replace($s,$s+$s)
$c=New-Object -ComObject ADODB.Connection
$c.Open('Provider=Search.CollatorDSO;Extended Properties='+$q+'Application=Windows'+$q+';')
$r=$c.Execute('SELECT TOP 80 System.ItemPathDisplay FROM SystemIndex WHERE SCOPE='+$s+'file:'+$h+$s+' AND CONTAINS(*,'+$s+$w+$s+')')
while(-not $r.EOF){[void]$L.Add([string]$r.Fields.Item(0).Value);$r.MoveNext()}
$c.Close()}catch{}}
Out-J @($L)`,
  find: HEAD + `$h=[Environment]::GetFolderPath('UserProfile')
$R=@('Desktop','Downloads','Documents','Pictures','Videos','Music','OneDrive')|ForEach-Object{Join-Path $h $_}|Where-Object{Test-Path -LiteralPath $_}
$w=[Diagnostics.Stopwatch]::StartNew()
$L=New-Object Collections.ArrayList
foreach($x in $R){if($w.Elapsed.TotalSeconds -gt 9){break};Get-ChildItem -LiteralPath $x -Recurse -Depth 5 -Filter ('*'+$d.q+'*') -ErrorAction SilentlyContinue|Select-Object -First 80|ForEach-Object{[void]$L.Add($_.FullName)}}
Out-J @($L)`,
  copy: HEAD + `Set-Clipboard -Value ([string]$d.text)
Out-J @{ok=$true}`,
  steps: HEAD + USER32 + `Add-Type -AssemblyName System.Windows.Forms
$script:app=''
function Say($ok,$at){Out-J @{ok=$ok;at=$at;app=$script:app}}
function Till($ms,$f){$e=(Get-Date).AddMilliseconds($ms);while($true){if(& $f){return $true};if((Get-Date) -gt $e){return $false};Start-Sleep -Milliseconds 120}}
$M=@{control='^';shift='+';option='%'}
foreach($s in $d.steps){
if($s.do -eq 'wait'){Start-Sleep -Milliseconds $s.ms}
elseif($s.do -eq 'here'){$script:app=$s.app}
elseif($s.do -eq 'front'){$script:app=$s.app
if(-not (Get-Process -Name $script:app -ErrorAction SilentlyContinue)){try{Start-Process -FilePath 'spotify:'}catch{Say $false 'app';exit}}
$ok=Till $s.ms {if((Front) -eq $script:app){return $true};$w=@(Get-Process -Name $script:app -ErrorAction SilentlyContinue|Where-Object{$_.MainWindowHandle -ne 0});if($w.Count){[void][JW]::ShowWindow($w[0].MainWindowHandle,9);try{[void](New-Object -ComObject WScript.Shell).AppActivate($w[0].Id)}catch{};[void][JW]::SetForegroundWindow($w[0].MainWindowHandle)};return ((Front) -eq $script:app)}
if(-not $ok){Say $false 'front';exit}}
else{if((Front) -ne $script:app){Say $false 'front';exit}
if($s.do -eq 'type'){[System.Windows.Forms.SendKeys]::SendWait(($s.text -replace '([+^%~(){}\\[\\]])','{$1}'))}
elseif($s.do -eq 'key'){$m='';foreach($x in $s.mods){$m+=$M[$x]};[System.Windows.Forms.SendKeys]::SendWait($m+$s.send)}}}
Say $true ''`,
};
/** the pages of Windows Settings: learn.microsoft.com/windows/apps/develop/launch/launch-settings */
const PAGE = { wifi: 'network-wifi', network: 'network-status', bluetooth: 'bluetooth', sound: 'sound', display: 'display', battery: 'powersleep', notifications: 'notifications', focus: 'notifications', wallpaper: 'personalization-background', appearance: 'colors', keyboard: 'typing', mouse: 'mousetouchpad', trackpad: 'devices-touchpad', printers: 'printers', storage: 'storagesense', update: 'windowsupdate' };
export function createWin(R, desktop, home) {
  const run = (k, d, opt) => R.ps(PS[k], d, opt), sep = '\\';
  let list = null;
  const link = (u) => run('link', { url: u });
  return {
    kind: 'win', word: 'PC', link,
    async apps() { if (list) return list; const L = await run('apps', {}); list = (Array.isArray(L) ? L : [L]).filter((a) => a && a.name && a.id && !/^https?:/i.test(a.id)).map((a) => ({ name: one(a.name, 80), id: String(a.id) })); setTimeout(() => { list = null; }, 600000).unref?.(); return list; },
    openApp: (a) => run('openApp', { id: a.id }, { app: a.name }),
    openFolder: (p) => run('folder', { path: p }),
    linkIn: null,                                                                    // Windows opens a page in the browser he made his own
    place: (L) => run('place', { list: L.map(({ hwnd, name, at, x, y, w, h, abs, min, front }) => ({ hwnd, name, at, x, y, w, h, abs: !!abs, min: !!min, front: !!front })) }, { wait: 45000 }),
    close: (name) => run('close', { name }),
    hideAll: () => run('hideAll', {}),
    dark: (on) => run('dark', { on: !!on }),
    settings: (k) => link('ms-settings:' + PAGE[k]),
    running: () => run('running', {}),
    async volume(w) { if (w === 'mute' || w === 'unmute') await run('keys', { keys: [0xAD] }); else if (w === 'up' || w === 'down') await run('keys', { keys: Array(5).fill(w === 'up' ? 0xAF : 0xAE) }); else if (w !== 'now') { await run('volume', { to: Number(w) }); return Number(w); } return NaN; },
    async player(app, what) {
      const K = { toggle: 0xB3, play: 0xB3, pause: 0xB3, next: 0xB0, previous: 0xB1 }, song = (t) => { const m = /^(.+?) - (.+)$/.exec(t || ''); return m ? { on: true, state: 'playing', artist: m[1], track: m[2] } : null; };
      const was = await run('player', {}); if (what === 'now') return song(was.title) || { on: was.on, state: was.on ? 'paused' : '', track: '', artist: '' };
      if (!((what === 'play' && song(was.title)) || (what === 'pause' && was.on && !song(was.title)))) await run('keys', { keys: [K[what]] });
      await new Promise((ok) => setTimeout(ok, 500)); const r = await run('player', {}); return song(r.title) || { on: true, state: what === 'pause' ? 'paused' : '', track: '', artist: '' };
    },
    library: async () => ({ found: 0 }),
    shot: (file) => run('shot', { file }),
    about: async (q) => { const L = await run('about', { q }, { wait: 30000 }); return (Array.isArray(L) ? L : [L]).filter((x) => typeof x === 'string'); },
    find: async (q) => { const L = await run('find', { q }, { wait: 30000 }); return (Array.isArray(L) ? L : [L]).filter((x) => typeof x === 'string'); },
    async note(t) { const f = home + sep + 'Documents' + sep + 'JARVIS notes.txt', stamp = new Date().toLocaleString('en-US', { dateStyle: 'medium', timeStyle: 'short' }); await desktop.fs.mkdir(home + sep + 'Documents', { recursive: true }).catch(() => {}); await desktop.fs.appendFile(f, `${stamp}\r\n${t.replace(/\n/g, '\r\n')}\r\n\r\n`, 'utf8'); return 'Documents, JARVIS notes'; },
    remind: null, event: null,                                                      // no door without an account: jobs.js keeps reminders itself and opens a calendar file
    async lock() { await R.program('lock', ['user32.dll,LockWorkStation']); return true; },
    copy: (t) => run('copy', { text: t }),
    contacts: async () => [],
    steps: (L, wait) => run('steps', { steps: L }, { wait: wait || 45000, app: 'that app' }),
    /** CALLS' own script, its own words; the question arrives in OLY_G, which the one line before it fills from the base64 word */
    discord: (S, ask) => R.ps("$env:OLY_G=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b))\n" + S.win.script, { keys: S.win.keys, buttons: S.win.buttons, wait: S.win.wait, ...ask }, { wait: S.win.limit_ms, app: 'Discord' }),
    trusted: async () => ({ keys: true, screen: true }),
    stats: () => run('stats', {}).then(winStats),
    pane: () => link('ms-settings:privacy-microphone'),
    facetime: () => Promise.reject(new Say('FaceTime lives on your Mac and your iPhone, not on this PC.')),
    message: () => Promise.reject(new Say('Messages lives on your Mac and your iPhone, not on this PC.')),
    tel: (to) => link('tel:' + to),
  };
}
