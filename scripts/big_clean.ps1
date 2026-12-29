<#
BIG CLEAN (2026-12-25). Owner: "clean my pc: anything other than money related, like claude, trading view, and roblox can go;
find a way to get a ton of memory; make my pc better."

One window: what GOES (ticked), YOUR CALL (not ticked, with the reason), what STAYS (cannot be ticked). Nothing is removed before
he presses the button. Then it
  1. asks Windows for a restore point
  2. removes the ticked programs with their own uninstallers (quiet where the uninstaller can be), Store apps, Steam and Epic games
  3. junk: scripts\clean_storage.ps1 (temp, caches, old updates, Recycle Bin, old logs), the sleep file, Windows' own update clean-up
  4. memory: scripts\pc_care.ps1 -Yes (start-up programs off, background off; its own undo is UNDO_PC_TUNE.bat)
  5. shows before / after: disk, memory, and whether the PC has a free memory slot
Never offered: NinjaTrader, TradingView, Claude, ChatGPT, Obsidian, Notion, the bot, python, git, Chrome, Edge, OneDrive (NinjaTrader's folder may
live there), Roblox, Office, money apps, drivers, security, Windows itself. His own files are never deleted; the only files he can
tick are old installers in Downloads. While NinjaTrader or the bot runs in market hours it stops at once.

  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\big_clean.ps1            (tools\bat\BIG_CLEAN.bat runs this)
  -ListOnly          prints the list as JSON, changes nothing        -Shot x.png   a picture of the window, changes nothing
  -Pick "A;B" -Auto  no window: removes exactly these names (tests)  -NoDeep       only the programs, not steps 3 and 4
Log: %LOCALAPPDATA%\Olympus\big_clean\ (also the list of what was removed). Tests: tests/test_big_clean.py and
.github/workflows/big-clean-test.yml (a real Windows).
#>
param(
    [switch]$ListOnly,
    [string]$Shot = '',
    [string]$Pick = '',
    [switch]$Auto,
    [switch]$NoDeep,
    [switch]$Elevated,      # internal: started again with the one Windows Yes
    [string]$Sid = '',      # internal: whose programs (the person who double-clicked)
    [string]$Prof = ''      # internal: that person's folder
)
$ErrorActionPreference = 'Continue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
if (-not $Sid) { try { $Sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value } catch { $Sid = '' } }
if (-not $Prof) { $Prof = $env:USERPROFILE }
$Quiet = ($ListOnly -or $Shot -or $Auto)

function Test-Admin { try { return [bool]([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) } catch { return $false } }
if (-not $Quiet -and -not $Elevated -and -not (Test-Admin)) {
    Write-Host ''
    Write-Host '  Windows asks one question now: click Yes. Then your list opens.' -ForegroundColor Cyan
    try {
        Start-Process -FilePath 'powershell.exe' -Verb RunAs -ErrorAction Stop -ArgumentList @('-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $PSCommandPath + '"'), '-Elevated', '-Sid', $Sid, '-Prof', ('"' + $Prof + '"'))
        exit 0
    } catch { Write-Host '  You clicked No, so nothing was changed. Open it again and click Yes.' -ForegroundColor Red; Start-Sleep -Seconds 6; exit 1 }
}

$OutDir = Join-Path (Join-Path (Join-Path $Prof 'AppData\Local') 'Olympus') 'big_clean'
try { New-Item -ItemType Directory -Path $OutDir -Force -ErrorAction Stop | Out-Null } catch { $OutDir = $env:TEMP }
$Log = Join-Path $OutDir ('big_clean-' + (Get-Date -Format 'yyyyMMdd-HHmm') + '.txt')
function Note([string]$T) { try { Add-Content -LiteralPath $Log -Value ((Get-Date -Format 'HH:mm:ss') + '  ' + $T) -Encoding UTF8 } catch { }; if (-not $ListOnly) { Write-Host ('  ' + $T) } }
function GB([double]$B) { if ($B -ge 1GB) { return ('{0:N1} GB' -f ($B / 1GB)) }; if ($B -ge 1MB) { return ('{0:N0} MB' -f ($B / 1MB)) }; return '' }
function V($O, [string]$N) { if ($null -eq $O) { return $null }; $p = $O.PSObject.Properties[$N]; if ($null -eq $p) { return $null }; return $p.Value }

# ------------------------------------------------------------------ the clock and the bot
function Get-ET {
    if ($env:LE_T_ET) { return [DateTime]::Parse($env:LE_T_ET, [Globalization.CultureInfo]::InvariantCulture) }
    try { return [TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, [TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')) } catch { return (Get-Date) }
}
function Test-Trading {
    $e = Get-ET; $m = $e.Hour * 60 + $e.Minute
    if ($e.DayOfWeek -eq 'Saturday' -or $e.DayOfWeek -eq 'Sunday' -or $m -lt 75 -or $m -ge 965) { return $false }
    if (@(Get-Process -Name 'NinjaTrader*' -ErrorAction SilentlyContinue).Count -gt 0) { return $true }
    try { return (@(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { $_.Name -match '^pythonw?\.exe$' -and $_.CommandLine -match 'server\.py|lit_live|engine[\\/.]live' }).Count -gt 0) } catch { return $false }
}
function Find-Bot {
    $c = @()
    if ($PSScriptRoot) { $c += (Split-Path -Parent $PSScriptRoot) }
    $desks = @((Join-Path $Prof 'Desktop'), (Join-Path $Prof 'OneDrive\Desktop'))
    try {
        $sh = New-Object -ComObject WScript.Shell
        foreach ($d in $desks) { foreach ($l in @(Get-ChildItem -LiteralPath $d -Filter '*.lnk' -ErrorAction SilentlyContinue)) { try { $w = $sh.CreateShortcut($l.FullName); foreach ($p in @($w.WorkingDirectory, (Split-Path -Parent $w.TargetPath))) { if ($p) { $c += $p; $c += (Split-Path -Parent $p); $q = Split-Path -Parent $p; if ($q) { $c += (Split-Path -Parent $q) } } } } catch { } } }
    } catch { }
    foreach ($d in $desks + @($Prof, (Join-Path $Prof 'Documents'), (Join-Path $Prof 'Downloads'), 'C:\')) { $c += (Join-Path $d 'nq-liquidity-engine'); $c += (Join-Path $d 'Olympus') }
    foreach ($p in $c) { try { if ($p -and (Test-Path -LiteralPath (Join-Path $p 'server.py')) -and (Test-Path -LiteralPath (Join-Path $p 'engine\ninjatrader.py'))) { return $p } } catch { } }
    return ''
}
$Bot = Find-Bot

# ------------------------------------------------------------------ what stays, what goes
# first match wins: STAY (his money tools, what they need, Roblox), GO, CALL (his daily apps, with the reason), then the maker
$Stay = '(?i)ninja ?trader|trading ?view|\bclaude\b|anthropic|chat ?gpt|openai|codex|obsidian|notion|olympus|jarvis|liquidity|\bpython\b|\bgit\b|github|node\.?js|roblox|lively|google chrome|^chrome|microsoft edge|webview|visual c\+\+|\.net|asp\.net|windows|onedrive|quickbooks|turbotax|stripe|paypal|\bwise\b|\bcash app\b|mt[45]\b|metatrader|thinkorswim|tradovate|rithmic|microsoft (365|office)|office 16|excel|powershell|terminal|visual studio code|docker|tailscale|ngrok|cloudflare|1password|bitwarden|authenticator|malwarebytes|defender|directx|vulkan|openal|redistributable|maintenance service|update health|driver|firmware|chipset'
$Go = '(?i)epic games|epic online|unreal engine|\bsteam\b|steam ?vr|\bea (app|desktop)\b|electronic arts|\borigin\b|ubisoft|uplay|battle\.net|blizzard|riot |valorant|league of legends|vanguard|gog galaxy|minecraft|mojang|fortnite|rockstar|xbox|solitaire|bluestacks|noxplayer|ldplayer|overwolf|curseforge|medal\b|candy ?crush|king\.com|bloons|btd6|balloons|clash |genshin|hoyoplay|itch\b|cheat engine|skype|microsoft teams|msteams|bingnews|bingweather|news and weather|feedback ?hub|gethelp|get ?started|windowsmaps|mixed ?reality|3dviewer|print3d|clipchamp|zunevideo|movies|yourphone|phone link|linkedin|tiktok|instagram|facebook|messenger|netflix|disney|prime ?video|hulu|crunchyroll|deezer|pandora|itunes|apple (music|tv|mobile|application|software)|bonjour|utorrent|bittorrent|wave browser|onelaunch|pc ?app ?store|driver ?booster|iobit|ccleaner|wps office|web ?companion|booking|amazon (games|appstore)|expressvpn trial|dropbox promotion'
$Call = @(
    @('(?i)discord', 'You use it. It takes memory while it is open.'),
    @('(?i)spotify', 'Your music. It takes memory while it is open.'),
    @('(?i)\bzoom\b', 'Keep it if you take calls with it.'),
    @('(?i)\bobs\b|obs studio', 'Keep it if you record or stream.'),
    @('(?i)firefox|opera|brave|vivaldi|arc\b', 'A second browser. Check your saved passwords in it first.'),
    @('(?i)mcafee|norton|avast|avg |avira|kaspersky|bitdefender|webroot', 'Slows a PC down. Windows has its own protection that takes over.'),
    @('(?i)whatsapp|telegram|signal|slack', 'Your chats stay on your phone.'),
    @('(?i)adobe|photoshop|premiere|canva|capcut|davinci|blender|audacity', 'Big. Keep it if you make things with it.'),
    @('(?i)vlc|7-zip|winrar|notepad\+\+', 'Small and useful.'))
$Maker = '(?i)microsoft|nvidia|advanced micro|\bamd\b|intel|realtek|\bacer\b|asus|\bmsi\b|gigabyte|asrock|\bdell\b|\bhp\b|hewlett|lenovo|logitech|corsair|razer|hyperx|kingston|steelseries|elgato|blue microphones|samsung|western digital|seagate|crucial|broadcom|qualcomm|mediatek|killer|synaptics|elan|canon|epson|brother|govee|nanoleaf|philips'
$Nice = @{ 'Microsoft.MicrosoftSolitaireCollection' = 'Solitaire'; 'Clipchamp.Clipchamp' = 'Clipchamp'; 'Microsoft.BingNews' = 'Microsoft News'; 'Microsoft.BingWeather' = 'Weather'; 'Microsoft.GetHelp' = 'Get Help'; 'Microsoft.Getstarted' = 'Tips'; 'Microsoft.WindowsFeedbackHub' = 'Feedback Hub'; 'Microsoft.WindowsMaps' = 'Maps'; 'Microsoft.ZuneVideo' = 'Movies & TV'; 'Microsoft.YourPhone' = 'Phone Link'; 'Microsoft.GamingApp' = 'Xbox'; 'Microsoft.XboxGamingOverlay' = 'Xbox Game Bar'; 'Microsoft.Xbox.TCUI' = 'Xbox pop-ups'; 'Microsoft.XboxSpeechToTextOverlay' = 'Xbox speech'; 'Microsoft.XboxIdentityProvider' = 'Xbox sign-in'; 'Microsoft.XboxGameOverlay' = 'Xbox overlay'; 'Microsoft.SkypeApp' = 'Skype'; 'MicrosoftTeams' = 'Teams (personal)'; 'MSTeams' = 'Teams'; 'SpotifyAB.SpotifyMusic' = 'Spotify'; '5319275A.WhatsAppDesktop' = 'WhatsApp' }
function Sort-One([string]$Name, [string]$Pub, [bool]$Store) {
    $t = $Name
    if ($Name -match '(?i)roblox') { return @('stay', '') }
    if ($Store -and $Nice.ContainsKey($Name) -and $Name -notmatch '(?i)spotify|whatsapp') { return @('go', 'Came with Windows') }
    if ($t -match $Go -and $t -notmatch '(?i)ninja ?trader|trading ?view|claude|chat ?gpt') { return @('go', '') }
    if ($t -match $Stay) { return @('stay', '') }
    foreach ($c in $Call) { if ($t -match $c[0]) { return @('call', $c[1]) } }
    if ($Pub -match $Maker) { return @('stay', '') }
    return @('call', 'I do not know this one. Tick it if you do not use it.')
}

# ------------------------------------------------------------------ sizes (a time limit each: a rough number is enough)
function Get-Size([string]$Dir, [int]$Ms = 2500) {
    $sum = [int64]0; if (-not $Dir -or -not (Test-Path -LiteralPath $Dir)) { return $sum }
    $w = [Diagnostics.Stopwatch]::StartNew(); $st = New-Object System.Collections.Stack; $st.Push((New-Object IO.DirectoryInfo $Dir))
    while ($st.Count -gt 0 -and $w.ElapsedMilliseconds -lt $Ms) {
        $d = $st.Pop()
        try { foreach ($f in $d.GetFiles()) { $sum += $f.Length } } catch { }
        try { foreach ($s in $d.GetDirectories()) { if (-not ($s.Attributes -band [IO.FileAttributes]::ReparsePoint)) { $st.Push($s) } } } catch { }
    }
    return $sum
}
function Test-GameDir([string]$Dir, [string]$Must) {       # a game folder we may delete whole: deep enough, not a system / personal / bot folder, and it has the launcher's own mark
    if (-not $Dir) { return $false }
    try { $f = [IO.Path]::GetFullPath($Dir).TrimEnd('\') } catch { return $false }
    if (($f -split '\\').Count -lt 3) { return $false }
    foreach ($b in @($env:SystemRoot, $Prof, (Join-Path $Prof 'Documents'), (Join-Path $Prof 'Desktop'), (Join-Path $Prof 'Downloads'), $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData, $Bot)) { if ($b -and ($f -ieq $b.TrimEnd('\') -or $b.StartsWith($f + '\', [StringComparison]::OrdinalIgnoreCase))) { return $false } }
    if ($env:SystemRoot -and $f.StartsWith($env:SystemRoot, [StringComparison]::OrdinalIgnoreCase)) { return $false }
    if ($f -match '(?i)ninjatrader|liquidity|olympus|roblox') { return $false }
    try { if ((Get-Item -LiteralPath $f -Force -ErrorAction Stop).Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false } } catch { return $false }
    if ($Must -eq 'steam') { return ($f -match '(?i)\\steamapps\\common\\[^\\]+$') }
    return (Test-Path -LiteralPath (Join-Path $f $Must))
}

# ------------------------------------------------------------------ the list
function Get-Rows {
    $rows = New-Object System.Collections.ArrayList; $seen = @{}
    function Add-Row([string]$Name, [string]$Kind, [int64]$Size, $Data, [string]$Pub, [bool]$Store) {
        $n = $Name; if ($Store -and $Nice.ContainsKey($Name)) { $n = $Nice[$Name] } elseif ($Store) { $n = ($Name -replace '^[^.]+\.', '') -creplace '([a-z])([A-Z])', '$1 $2' }
        $k = ($n -replace '\W', '').ToLower(); if ($seen.ContainsKey($k)) { if ($Size -gt $seen[$k].Size) { $seen[$k].Size = $Size }; if ($seen[$k].Kind -ne $Kind -or $Kind -eq 'app') { $seen[$k].Also += , @{ Kind = $Kind; Data = $Data } }; return }
        $s = Sort-One $Name $Pub $Store
        if ($Kind -eq 'steam' -or $Kind -eq 'epic') { $s = @('go', 'Game'); if ($Name -match '(?i)roblox') { $s = @('stay', '') } }
        $r = New-Object PSObject -Property @{ Name = $n; Kind = $Kind; Size = $Size; Data = $Data; Group = $s[0]; Why = $s[1]; Pub = $Pub; On = ($s[0] -eq 'go'); Also = @(); Box = $null }
        $seen[$k] = $r; [void]$rows.Add($r)
    }
    # programs
    foreach ($root in @('Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'Registry::HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall', ('Registry::HKEY_USERS\' + $Sid + '\Software\Microsoft\Windows\CurrentVersion\Uninstall'))) {
        foreach ($k in @(Get-ChildItem -LiteralPath $root -ErrorAction SilentlyContinue)) {
            $p = Get-ItemProperty -LiteralPath $k.PSPath -ErrorAction SilentlyContinue; $name = [string](V $p 'DisplayName')
            if (-not $name -or (V $p 'SystemComponent') -eq 1 -or (V $p 'ParentKeyName') -or ([string](V $p 'ReleaseType')) -match 'Update|Hotfix') { continue }
            if ($k.PSChildName -match '^Steam App \d+$') { continue }
            $un = [string](V $p 'UninstallString'); $qu = [string](V $p 'QuietUninstallString'); if (-not $un -and -not $qu) { continue }
            $loc = ([string](V $p 'InstallLocation')).Trim('"', ' '); $est = [int64]0; try { $est = [int64](V $p 'EstimatedSize') * 1KB } catch { }
            $s = Sort-One $name ([string](V $p 'Publisher')) $false
            if ($s[0] -ne 'stay' -and $loc -and $loc.Length -gt 6 -and $loc -notmatch '(?i)^[a-z]:\\(windows|program files( \(x86\))?|users)\\?$') { $m = Get-Size $loc 1500; if ($m -gt $est) { $est = $m } }
            Add-Row ($name.Trim()) 'program' $est @{ Key = $k.PSPath; Un = $un; Qu = $qu; Loc = $loc; Msi = ((V $p 'WindowsInstaller') -eq 1); Id = $k.PSChildName } ([string](V $p 'Publisher')) $false
        }
    }
    # Store apps
    $apps = @(); try { $apps = @(Get-AppxPackage -User $Sid -ErrorAction Stop) } catch { try { $apps = @(Get-AppxPackage -ErrorAction Stop) } catch { } }
    foreach ($a in $apps) {
        if ($a.IsFramework -or (V $a 'NonRemovable') -eq $true -or [string]$a.SignatureKind -eq 'System') { continue }
        $ms = ([string]$a.Publisher -match '(?i)microsoft'); $s = Sort-One $a.Name ([string]$a.Publisher) $true
        if ($ms -and $s[0] -ne 'go') { continue }
        Add-Row $a.Name 'app' (Get-Size $a.InstallLocation 700) @{ Full = $a.PackageFullName } ([string]$a.Publisher) $true
    }
    # Steam games
    $steam = ''; foreach ($q in @('Registry::HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam', 'Registry::HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam')) { try { $x = (Get-ItemProperty -LiteralPath $q -ErrorAction Stop).InstallPath; if ($x) { $steam = $x; break } } catch { } }
    if ($steam) {
        $libs = @($steam); $vdf = Join-Path $steam 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) { foreach ($m in [regex]::Matches((Get-Content -LiteralPath $vdf -Raw), '"path"\s+"([^"]+)"')) { $libs += ($m.Groups[1].Value -replace '\\\\', '\') } }
        foreach ($l in ($libs | Select-Object -Unique)) {
            foreach ($f in @(Get-ChildItem -LiteralPath (Join-Path $l 'steamapps') -Filter 'appmanifest_*.acf' -ErrorAction SilentlyContinue)) {
                $t = Get-Content -LiteralPath $f.FullName -Raw; $n = [regex]::Match($t, '"name"\s+"([^"]+)"').Groups[1].Value; $d = [regex]::Match($t, '"installdir"\s+"([^"]+)"').Groups[1].Value; $z = [int64]0; [void][int64]::TryParse([regex]::Match($t, '"SizeOnDisk"\s+"(\d+)"').Groups[1].Value, [ref]$z)
                if (-not $n -or -not $d -or $n -match '(?i)redistributable|proton|runtime') { continue }
                $dir = Join-Path (Join-Path $l 'steamapps\common') $d; if (Test-GameDir $dir 'steam') { Add-Row $n 'steam' $z @{ Dir = $dir; File = $f.FullName } '' $false }
            }
        }
    }
    # Epic games
    foreach ($f in @(Get-ChildItem -LiteralPath (Join-Path $env:ProgramData 'Epic\EpicGamesLauncher\Data\Manifests') -Filter '*.item' -ErrorAction SilentlyContinue)) {
        try { $j = Get-Content -LiteralPath $f.FullName -Raw | ConvertFrom-Json } catch { continue }
        $dir = [string](V $j 'InstallLocation'); if (-not (Test-GameDir $dir '.egstore')) { continue }
        $z = [int64]0; try { $z = [int64](V $j 'InstallSize') } catch { }; if ($z -le 0) { $z = Get-Size $dir 2500 }
        Add-Row ([string](V $j 'DisplayName')) 'epic' $z @{ Dir = $dir; File = $f.FullName } '' $false
    }
    # junk, and old installers
    $sys = $env:SystemDrive + '\'; $jz = [int64]0
    try { $jz += (Get-Item -LiteralPath (Join-Path $sys 'hiberfil.sys') -Force -ErrorAction Stop).Length } catch { }
    foreach ($d in @((Join-Path $Prof 'AppData\Local\Temp'), (Join-Path $env:SystemRoot 'Temp'), (Join-Path $env:SystemRoot 'SoftwareDistribution\Download'), (Join-Path $sys 'Windows.old'), (Join-Path $sys ('$Recycle.Bin\' + $Sid)))) { $jz += (Get-Size $d 1800) }
    [void]$rows.Add((New-Object PSObject -Property @{ Name = 'Junk'; Kind = 'junk'; Size = $jz; Data = $null; Group = 'go'; Why = 'Temporary files, caches, old Windows updates, the Recycle Bin and the sleep file'; Pub = ''; On = $true; Also = @(); Box = $null }))
    $old = @(Get-ChildItem -LiteralPath (Join-Path $Prof 'Downloads') -File -ErrorAction SilentlyContinue | Where-Object { $_.Extension -match '(?i)^\.(exe|msi|iso|msix|msixbundle)$' -and $_.LastWriteTime -lt (Get-Date).AddDays(-30) -and $_.Name -notmatch '(?i)ninja|trading|liquid|olympus|claude' })
    if ($old.Count -gt 0) { $z = [int64]0; $old | ForEach-Object { $z += $_.Length }; [void]$rows.Add((New-Object PSObject -Property @{ Name = ("$($old.Count) old installers in Downloads"); Kind = 'files'; Size = $z; Data = @($old | ForEach-Object { $_.FullName }); Group = 'call'; Why = 'Set-up files older than 30 days. The programs stay installed.'; Pub = ''; On = $false; Also = @(); Box = $null })) }
    return $rows
}

# ------------------------------------------------------------------ removing one thing
function Split-Cmd([string]$C) {
    $C = $C.Trim(); if ($C.StartsWith('"')) { $e = $C.IndexOf('"', 1); if ($e -gt 0) { return @($C.Substring(1, $e - 1), $C.Substring($e + 1).Trim()) } }
    foreach ($m in [regex]::Matches($C, '(?i)\.exe')) { $x = $C.Substring(0, $m.Index + 4); if (Test-Path -LiteralPath $x) { return @($x, $C.Substring($m.Index + 4).Trim()) } }
    $s = $C.IndexOf(' '); if ($s -gt 0) { return @($C.Substring(0, $s), $C.Substring($s + 1).Trim()) }
    return @($C, '')
}
function Get-Plan($D) {                                    # which command, and can it be quiet
    $g = [regex]::Match([string]$D.Un + ' ' + [string]$D.Id, '\{[0-9A-Fa-f-]{36}\}').Value
    if ($g -and ($D.Msi -or [string]$D.Un -match '(?i)msiexec')) { return @('msiexec.exe', ('/x ' + $g + ' /qn /norestart REBOOT=ReallySuppress'), $true) }
    if ($D.Qu) { $q = Split-Cmd $D.Qu; return @($q[0], $q[1], $true) }
    $u = Split-Cmd $D.Un; $exe = $u[0]; $a = $u[1]
    if ($exe -match '(?i)\\unins\d*\.exe$') { return @($exe, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', $true) }
    if ($exe -match '(?i)\\update\.exe$' -and $a -match '--uninstall') { return @($exe, ($a + ' -s'), $true) }
    try { $fs = [IO.File]::Open($exe, 'Open', 'Read', 'ReadWrite'); try { $b = New-Object byte[] ([Math]::Min(700000, $fs.Length)); [void]$fs.Read($b, 0, $b.Length) } finally { $fs.Close() }; $txt = [Text.Encoding]::ASCII.GetString($b); if ($txt -match 'NullsoftInst|Nullsoft\.NSIS|NSIS Error') { return @($exe, (($a + ' /S').Trim()), $true) } } catch { }
    return @($exe, $a, $false)
}
function Wait-For([scriptblock]$Done, [int]$Sec) { $w = [Diagnostics.Stopwatch]::StartNew(); while ($w.Elapsed.TotalSeconds -lt $Sec) { if (& $Done) { return $true }; Pump; Start-Sleep -Milliseconds 150 }; return [bool](& $Done) }
function Remove-Dir([string]$Dir) { $e = Join-Path $env:TEMP ('le_empty_' + [Guid]::NewGuid().ToString('N')); New-Item -ItemType Directory -Path $e -Force | Out-Null; $p = Start-Process -FilePath 'robocopy.exe' -ArgumentList @(('"' + $e + '"'), ('"' + $Dir + '"'), '/MIR', '/XJ', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NJS') -WindowStyle Hidden -PassThru; [void](Wait-For { $p.HasExited } 1800); try { Remove-Item -LiteralPath $Dir -Recurse -Force -ErrorAction Stop } catch { }; Remove-Item -LiteralPath $e -Force -ErrorAction SilentlyContinue; return (-not (Test-Path -LiteralPath $Dir)) }
function Remove-Part([string]$Kind, $D, [string]$Name) {
    if ($Kind -eq 'app') { try { Remove-AppxPackage -Package $D.Full -User $Sid -ErrorAction Stop } catch { try { Remove-AppxPackage -Package $D.Full -ErrorAction Stop } catch { Note ('   ' + $_.Exception.Message); return $false } }; return $true }
    if ($Kind -eq 'steam' -or $Kind -eq 'epic') {
        $must = 'steam'; if ($Kind -eq 'epic') { $must = '.egstore' }
        if (-not (Test-GameDir $D.Dir $must)) { return (-not (Test-Path -LiteralPath $D.Dir)) }
        if (-not (Remove-Dir $D.Dir)) { return $false }
        Remove-Item -LiteralPath $D.File -Force -ErrorAction SilentlyContinue; return $true
    }
    if ($Kind -eq 'files') { $ok = $true; foreach ($f in $D) { try { Remove-Item -LiteralPath $f -Force -ErrorAction Stop } catch { $ok = $false } }; return $ok }
    if (-not (Test-Path -LiteralPath $D.Key)) { return $true }              # an earlier uninstaller took it along
    if ($D.Loc -and $D.Loc.Length -gt 10) { $l = $D.Loc.TrimEnd('\') + '\'; Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($l, [StringComparison]::OrdinalIgnoreCase) } | Stop-Process -Force -ErrorAction SilentlyContinue }
    $c = Get-Plan $D; Note ('   ' + $c[0] + ' ' + $c[1])
    if (-not $c[2]) { Tell ($Name + ' opens its own window: click through it'); if ($Auto) { return $false } }
    try { if ($c[1]) { $p = Start-Process -FilePath $c[0] -ArgumentList $c[1] -PassThru -ErrorAction Stop } else { $p = Start-Process -FilePath $c[0] -PassThru -ErrorAction Stop } } catch { Note ('   ' + $_.Exception.Message); return $false }
    $max = 300; if (-not $c[2]) { $max = 600 }
    [void](Wait-For { $p.HasExited -or -not (Test-Path -LiteralPath $D.Key) } $max)
    return (Wait-For { -not (Test-Path -LiteralPath $D.Key) } 60)             # NSIS copies itself away and works on after it "ended"
}

# ------------------------------------------------------------------ the window
$script:W = $null; $script:Phase = 'choose'; $script:Gone = $false
function Pump { if ($null -eq $script:W) { return }; try { $f = New-Object System.Windows.Threading.DispatcherFrame; [void][System.Windows.Threading.Dispatcher]::CurrentDispatcher.BeginInvoke([System.Windows.Threading.DispatcherPriority]::Background, [System.Windows.Threading.DispatcherOperationCallback] { param($a) $a.Continue = $false; return $null }, $f); [System.Windows.Threading.Dispatcher]::PushFrame($f) } catch { } }
function Tell([string]$T) { Note $T; if ($script:W) { $script:W.FindName('Now').Text = $T; Pump } }
$Xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" Title="Clean my PC" Width="940" Height="800" MinWidth="700" MinHeight="520" WindowStartupLocation="CenterScreen" Background="#FF000000" Foreground="#FFF6F5F8" FontFamily="Segoe UI Variable Text, Segoe UI" FontSize="16" UseLayoutRounding="True" TextOptions.TextFormattingMode="Display">
 <Window.Resources>
  <Style TargetType="CheckBox"><Setter Property="Foreground" Value="#FFF6F5F8"/><Setter Property="Cursor" Value="Hand"/><Setter Property="Template"><Setter.Value><ControlTemplate TargetType="CheckBox"><Border x:Name="r" Background="#01000000" CornerRadius="12" Padding="14,9"><Grid><Grid.ColumnDefinitions><ColumnDefinition Width="40"/><ColumnDefinition/></Grid.ColumnDefinitions><Border x:Name="b" Width="24" Height="24" CornerRadius="7" Background="#FF1C1A20" BorderBrush="#FF56525F" BorderThickness="1.5" HorizontalAlignment="Left"><Path x:Name="t" Data="M 5 11 L 9.5 15.5 L 17 6.5" Stroke="#FF140306" StrokeThickness="2.6" StrokeStartLineCap="Round" StrokeEndLineCap="Round" StrokeLineJoin="Round" Visibility="Hidden"/></Border><ContentPresenter Grid.Column="1" VerticalAlignment="Center"/></Grid></Border><ControlTemplate.Triggers><Trigger Property="IsChecked" Value="True"><Setter TargetName="b" Property="Background" Value="#FFFF4A4F"/><Setter TargetName="b" Property="BorderBrush" Value="#FFFF4A4F"/><Setter TargetName="t" Property="Visibility" Value="Visible"/></Trigger><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="r" Property="Background" Value="#FF151318"/></Trigger><Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#FFFFFFFF"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
  <Style TargetType="ScrollBar"><Setter Property="Width" Value="12"/><Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ScrollBar"><Grid Background="Transparent"><Track x:Name="PART_Track" IsDirectionReversed="True"><Track.Thumb><Thumb><Thumb.Template><ControlTemplate TargetType="Thumb"><Border CornerRadius="4" Background="#FF45404E" Margin="2,0"/></ControlTemplate></Thumb.Template></Thumb></Track.Thumb></Track></Grid></ControlTemplate></Setter.Value></Setter></Style>
  <Style TargetType="Button"><Setter Property="FontSize" Value="17"/><Setter Property="FontWeight" Value="SemiBold"/><Setter Property="Cursor" Value="Hand"/><Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button"><Border x:Name="r" Background="{TemplateBinding Background}" CornerRadius="25" MinHeight="50" Padding="28,0"><ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/></Border><ControlTemplate.Triggers><Trigger Property="IsMouseOver" Value="True"><Setter TargetName="r" Property="Opacity" Value=".88"/></Trigger><Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="r" Property="BorderBrush" Value="#FFFFFFFF"/><Setter TargetName="r" Property="BorderThickness" Value="2"/></Trigger></ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter></Style>
 </Window.Resources>
 <Grid x:Name="Root" Background="#FF000000"><Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition/><RowDefinition Height="Auto"/></Grid.RowDefinitions>
  <StackPanel Margin="40,30,40,16"><TextBlock x:Name="Title" Text="Clean my PC" FontSize="34" FontWeight="SemiBold"/><TextBlock x:Name="Sub" Foreground="#FFB6B2BF" Margin="0,4,0,0" TextWrapping="Wrap"/></StackPanel>
  <ScrollViewer x:Name="Scroll" Grid.Row="1" VerticalScrollBarVisibility="Auto" Padding="26,0,26,0"><StackPanel x:Name="List" Margin="0,0,0,24"/></ScrollViewer>
  <Border x:Name="Foot" Grid.Row="2" Background="#FF0D0C10" Padding="40,20"><DockPanel LastChildFill="True"><StackPanel DockPanel.Dock="Right" Orientation="Horizontal"><Button x:Name="No" Content="Not now" Background="#FF24212A" Foreground="#FFF6F5F8" Margin="0,0,12,0"/><Button x:Name="Yes" Content="Clean my PC" Background="#FFFF4A4F" Foreground="#FF140306"/></StackPanel><StackPanel VerticalAlignment="Center"><TextBlock x:Name="Now" FontSize="20" FontWeight="SemiBold" TextTrimming="CharacterEllipsis"/><TextBlock x:Name="Small" Foreground="#FFB6B2BF" FontSize="14.5" TextWrapping="Wrap"/></StackPanel></DockPanel></Border>
 </Grid></Window>
'@
function Brush([string]$C) { return (New-Object System.Windows.Media.BrushConverter).ConvertFromString($C) }
function New-Text([string]$T, [double]$Size, [string]$Color, [string]$Weight = 'Normal') { $x = New-Object System.Windows.Controls.TextBlock; $x.Text = $T; $x.FontSize = $Size; $x.Foreground = (Brush $Color); $x.FontWeight = $Weight; $x.TextWrapping = 'Wrap'; return $x }
function Add-Head([string]$T, [string]$S) { $p = New-Object System.Windows.Controls.StackPanel; $p.Margin = '14,18,14,6'; [void]$p.Children.Add((New-Text $T 21 '#FFF6F5F8' 'SemiBold')); if ($S) { [void]$p.Children.Add((New-Text $S 14.5 '#FFB6B2BF')) }; [void]$script:W.FindName('List').Children.Add($p) }
function Show-Sum { $z = [int64]0; $n = 0; foreach ($r in $script:Rows) { if ($r.Box -and $r.Box.IsChecked) { $z += $r.Size; if ($r.Kind -ne 'junk' -and $r.Kind -ne 'files') { $n++ } } }; $w = 'programs'; if ($n -eq 1) { $w = 'program' }; $script:W.FindName('Now').Text = ('Frees about ' + $(if ($z -ge 1MB) { GB $z } else { '0 GB' })); $script:W.FindName('Small').Text = ("$n $w. Your own files stay.") }
function Open-Window {
    Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase
    $script:W = [Windows.Markup.XamlReader]::Load((New-Object System.Xml.XmlNodeReader ([xml]$Xaml)))
    $wa = [System.Windows.SystemParameters]::WorkArea; $script:W.MinHeight = 400; $script:W.Height = [Math]::Min([double]800, [double]($wa.Height - 16)); $script:W.Width = [Math]::Min([double]940, [double]($wa.Width - 16))      # never under the taskbar
    $script:W.Add_Closed({ $script:Gone = $true; if ($script:Phase -eq 'choose') { $script:Phase = 'no' } elseif ($script:Phase -eq 'done') { $script:Phase = 'closed' } })
    $script:W.FindName('No').Add_Click({ if ($script:Phase -eq 'choose') { $script:Phase = 'no' } else { $script:Phase = 'closed' } })
    $script:W.FindName('Yes').Add_Click({ if ($script:Phase -eq 'choose') { $script:Phase = 'go' } elseif ($script:Phase -eq 'done') { $script:Phase = 'restart' } })
}
function Fill-Window($Facts) {
    $script:W.FindName('Sub').Text = $Facts
    $list = $script:W.FindName('List'); $list.Children.Clear()
    foreach ($g in @(@('go', 'Goes', 'Untick anything you want to keep.'), @('call', 'Your call', 'These stay unless you tick them.'))) {
        $in = @($script:Rows | Where-Object { $_.Group -eq $g[0] } | Sort-Object -Property @{ Expression = { $_.Kind -eq 'junk' } }, @{ Expression = 'Size'; Descending = $true }, Name); if ($in.Count -eq 0) { continue }
        Add-Head $g[1] $g[2]
        foreach ($r in $in) {
            $c = New-Object System.Windows.Controls.CheckBox; $c.IsChecked = $r.On
            $d = New-Object System.Windows.Controls.DockPanel; $z = New-Text (GB $r.Size) 16 '#FFD8D5DF'; $z.VerticalAlignment = 'Center'; $z.Margin = '16,0,0,0'; [System.Windows.Controls.DockPanel]::SetDock($z, 'Right'); [void]$d.Children.Add($z)
            $s = New-Object System.Windows.Controls.StackPanel; [void]$s.Children.Add((New-Text $r.Name 17 '#FFF6F5F8' 'Medium')); if ($r.Why) { [void]$s.Children.Add((New-Text $r.Why 14 '#FFB6B2BF')) }; [void]$d.Children.Add($s)
            $c.Content = $d; $c.HorizontalContentAlignment = 'Stretch'; [System.Windows.Automation.AutomationProperties]::SetName($c, $r.Name); $c.Add_Click({ Show-Sum }); $r.Box = $c; [void]$list.Children.Add($c)
        }
    }
    $st = @($script:Rows | Where-Object { $_.Group -eq 'stay' -and $_.Pub -notmatch $Maker -or ($_.Group -eq 'stay' -and $_.Name -match '(?i)edge$|office|365') } | ForEach-Object { ($_.Name -replace '\s+\(.*$|\s+v?\d+(\.\d+)+.*$', '') } | Sort-Object -Unique)
    Add-Head 'Stays' 'Your trading and money tools, Roblox, and everything Windows needs.'
    if ($st.Count) { $x = New-Text ($st -join ', ') 15.5 '#FFD8D5DF'; $x.Margin = '14,2,14,0'; [void]$list.Children.Add($x) }
    Show-Sum
}
function Save-Shot([string]$File) { $script:W.Show(); $script:W.UpdateLayout(); 1..12 | ForEach-Object { Pump; Start-Sleep -Milliseconds 40 }; $g = $script:W.FindName('Root'); $b = New-Object System.Windows.Media.Imaging.RenderTargetBitmap ([int]$g.ActualWidth), ([int]$g.ActualHeight), 96, 96, ([System.Windows.Media.PixelFormats]::Pbgra32); $b.Render($g); $e = New-Object System.Windows.Media.Imaging.PngBitmapEncoder; $e.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($b)); $s = [IO.File]::Create($File); $e.Save($s); $s.Close() }

# ------------------------------------------------------------------ facts: disk, memory, slots
function Get-Facts {
    $o = @{ free = [int64]0; total = [int64]0; ram = [int64]0; ramfree = [int64]0; slots = 0; used = 0; max = [int64]0; sticks = @() }
    try { $d = New-Object IO.DriveInfo ($env:SystemDrive.Substring(0, 1)); $o.free = $d.AvailableFreeSpace; $o.total = $d.TotalSize } catch { }
    try { $w = Get-CimInstance Win32_OperatingSystem -ErrorAction Stop; $o.ram = [int64]$w.TotalVisibleMemorySize * 1KB; $o.ramfree = [int64]$w.FreePhysicalMemory * 1KB } catch { }
    try { $a = @(Get-CimInstance Win32_PhysicalMemoryArray -ErrorAction Stop)[0]; $o.slots = [int]$a.MemoryDevices; $m = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction Stop); $o.used = $m.Count
        $o.max = [int64]$a.MaxCapacity * 1KB; if ($a.MaxCapacityEx) { $o.max = [int64]$a.MaxCapacityEx * 1KB }
        $o.sticks = @($m | ForEach-Object { @{ gb = [int]([int64]$_.Capacity / 1GB); type = [int]$_.SMBIOSMemoryType; mhz = [int]$_.Speed; form = [int]$_.FormFactor } }) } catch { }
    return $o
}
function Get-MemAdvice($F) {                               # which memory to buy, from what Windows says about the sticks inside
    $have = 'This PC has ' + [Math]::Round($F.ram / 1GB) + ' GB of memory'; if (-not $F.slots) { return $have + '.' }
    $free = $F.slots - $F.used; $s = $null; if (@($F.sticks).Count) { $s = @($F.sticks)[0] }
    if ($s -and (@(30, 35) -contains $s.type)) { return $have + '. It is built in, so it cannot be changed.' }
    $k = ''; if ($s) { $k = @{ 24 = 'DDR3'; 26 = 'DDR4'; 34 = 'DDR5' }[[int]$s.type] }
    if (-not $k) { if ($free -gt 0) { return $have + " and $free empty slot(s). One more stick is the biggest speed-up you can buy. Send Claude a photo of this screen." }; return $have + ' and no empty slot.' }
    $kind = $k + $(if ($s.mhz) { '-' + $s.mhz } else { '' }) + ', ' + $(if ($s.form -eq 12) { 'laptop size (SODIMM)' } else { 'desktop size (DIMM)' })
    if ($free -gt 0) { return "$have and $free empty slot$(if ($free -gt 1) { 's' }). To buy: one more $($s.gb) GB stick, $kind. Nothing has to come out." }
    $each = 2 * $s.gb; if ($F.max -and $each * $F.slots * 1GB -gt $F.max) { return "$have, the most it can take." }
    return "$have and no empty slot. To buy: $($F.slots) x $each GB, $kind. They replace the $($F.used) inside."
}
function Get-BigThings {                                   # read only: what is big in his own folders, for the next decision
    $r = @(); foreach ($n in @('Videos', 'Downloads', 'Documents', 'Pictures', 'Desktop', 'Music')) { $p = Join-Path $Prof $n; if (Test-Path -LiteralPath $p) { $z = Get-Size $p 5000; if ($z -gt 1GB) { $r += (New-Object PSObject -Property @{ Name = $n; Size = $z }) } } }
    return @($r | Sort-Object Size -Descending)
}
function Run-Script([string]$File, [string[]]$A, [int]$Min) {
    $al = @('-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $File + '"')) + $A
    try { $p = Start-Process -FilePath 'powershell.exe' -ArgumentList $al -WindowStyle Hidden -PassThru -ErrorAction Stop } catch { Note $_.Exception.Message; return $false }
    if (-not (Wait-For { $p.HasExited } ($Min * 60))) { Note ('   still working after ' + $Min + ' minutes, left alone: ' + $File); return $false }
    Note ('   ' + (Split-Path -Leaf $File) + ' ended with code ' + $p.ExitCode); return ($p.ExitCode -eq 0)
}
function Get-Script([string]$Name) {                       # next to this file, in the bot folder, or the newest one from the owner's own repository
    foreach ($p in @($(if ($Bot) { Join-Path $Bot ('scripts\' + $Name) }), $(if ($PSScriptRoot) { Join-Path $PSScriptRoot $Name }))) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
    $f = Join-Path $OutDir $Name; try { Invoke-WebRequest -UseBasicParsing -Uri ('https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/' + $Name) -OutFile $f -ErrorAction Stop; return $f } catch { Note ('could not fetch ' + $Name); return '' }
}

# ================================================================== run
if ((Test-Trading) -and -not $ListOnly -and -not $Shot) {
    Write-Host ''; Write-Host '  NinjaTrader or the bot is running in market hours, so nothing was touched. Open this again after 4:05 PM New York time.' -ForegroundColor Red
    if (-not $Auto) { Start-Sleep -Seconds 12 }; exit 2
}
$F0 = Get-Facts
if (-not $ListOnly -and -not $Auto) {
    try { Open-Window } catch { Note ('window: ' + $_.Exception.Message); Write-Host '  The window did not open. Send Claude a photo of this.' -ForegroundColor Red; Start-Sleep -Seconds 20; exit 1 }
    try { Add-Type -Namespace LE -Name Dwm -MemberDefinition '[DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int n);'; $h = (New-Object System.Windows.Interop.WindowInteropHelper $script:W).EnsureHandle(); $on = 1; [void][LE.Dwm]::DwmSetWindowAttribute($h, 20, [ref]$on, 4) } catch { }      # a dark title bar
    $script:W.FindName('Now').Text = 'Looking at your programs...'; $script:W.FindName('Yes').Visibility = 'Hidden'; $script:W.Show(); [void]$script:W.Activate(); Pump
}
$script:Rows = @(Get-Rows)
if ($ListOnly) { @($script:Rows | Select-Object Name, Kind, Group, Why, Size, On, Pub) | ConvertTo-Json -Depth 3; exit 0 }
$facts = ''; if ($F0.total) { $facts = (GB $F0.free) + ' free of ' + (GB $F0.total) + ' on this PC.' }; if ($F0.ram) { $facts += (' Memory: ' + (GB ($F0.ram - $F0.ramfree)) + ' of ' + (GB $F0.ram) + ' in use.') }
if ($script:W) { Fill-Window $facts; $script:W.FindName('Yes').Visibility = 'Visible' }
if ($Shot) { Save-Shot $Shot; $script:W.Close(); exit 0 }
if ($Auto) { $want = @($Pick -split ';' | ForEach-Object { $_.Trim() } | Where-Object { $_ }); $todo = @($script:Rows | Where-Object { $_.Group -ne 'stay' -and $want -contains $_.Name }) }
else {
    while ($script:Phase -eq 'choose') { Pump; Start-Sleep -Milliseconds 25 }
    if ($script:Phase -ne 'go') { Note 'Not now: nothing was changed.'; try { $script:W.Close() } catch { }; exit 0 }
    $todo = @($script:Rows | Where-Object { $_.Box -and $_.Box.IsChecked })
    $script:Phase = 'work'; $script:W.FindName('Yes').Visibility = 'Collapsed'; $script:W.FindName('No').Visibility = 'Collapsed'; $script:W.FindName('Title').Text = 'Cleaning'; $script:W.FindName('Sub').Text = 'Leave this open. You can use the PC, but it will be slow for a while.'; $script:W.FindName('Small').Text = ''; $script:W.FindName('List').Children.Clear()
}
$kept = @(); foreach ($g in @(@('steam', '(?i)^steam$'), @('epic', '(?i)epic games launcher'))) {       # a game he keeps needs its launcher (Steam's uninstaller would take the game along)
    if (@($script:Rows | Where-Object { $_.Kind -eq $g[0] -and $todo -notcontains $_ }).Count) { $l = @($todo | Where-Object { $_.Name -match $g[1] }); if ($l.Count) { $kept += $l; $todo = @($todo | Where-Object { $l -notcontains $_ }) } }
}
$list = $null; if ($script:W) { $list = $script:W.FindName('List') }
function Add-Line([string]$A, [string]$B, [string]$Color) { if ($null -eq $list) { return }; $d = New-Object System.Windows.Controls.DockPanel; $d.Margin = '14,7,14,7'; $z = New-Text $B 16 $Color; $z.Margin = '16,0,0,0'; [System.Windows.Controls.DockPanel]::SetDock($z, 'Right'); [void]$d.Children.Add($z); [void]$d.Children.Add((New-Text $A 17 '#FFF6F5F8')); [void]$list.Children.Add($d); $script:W.FindName('Scroll').ScrollToEnd(); Pump }
if (-not $Auto) { Tell 'Saving a restore point'; try { Checkpoint-Computer -Description 'Before Clean my PC' -RestorePointType 'APPLICATION_UNINSTALL' -ErrorAction Stop -WarningAction SilentlyContinue; Note 'restore point saved' } catch { Note ('no restore point: ' + $_.Exception.Message) } }
$done = @(); $left = @(); $i = 0; foreach ($k in $kept) { Note ('   kept, you kept a game of it: ' + $k.Name); Add-Line $k.Name 'Kept for your game' '#FFD8D5DF' }
$prog = @($todo | Where-Object { $_.Kind -ne 'junk' } | Sort-Object -Property @{ Expression = { @('steam', 'epic', 'files', 'app', 'program').IndexOf($_.Kind) } }, Name)      # games before their launcher
foreach ($r in $prog) {
    $i++; Tell ("Removing $($r.Name) ($i of $($prog.Count))")
    $ok = Remove-Part $r.Kind $r.Data $r.Name; foreach ($a in $r.Also) { if (-not (Remove-Part $a.Kind $a.Data $r.Name)) { $ok = $false } }
    if ($ok) { $done += $r; Note ('   removed: ' + $r.Name); Add-Line $r.Name 'Removed' '#FF6EE7A8' } else { $left += $r; Note ('   NOT removed: ' + $r.Name); Add-Line $r.Name 'Still there' '#FFFF9A9D' }
}
try { $done | ForEach-Object { $_.Name } | Set-Content -LiteralPath (Join-Path $OutDir 'removed programs.txt') -Encoding UTF8 } catch { }
if (-not $NoDeep -and @($todo | Where-Object { $_.Kind -eq 'junk' }).Count) {
    Tell 'Clearing junk (5 to 20 minutes)'; $ok = $false; $cs = Get-Script 'clean_storage.ps1'; if ($cs) { $ok = Run-Script $cs @('-Yes', '-Extras') 30 }
    if (-not (Get-ScheduledTask -TaskName 'LiquidityEngineSleep' -ErrorAction SilentlyContinue)) { & powercfg.exe /h off 2>&1 | Out-Null }      # a PC that sleeps in the evening (scripts\schedule_pc.ps1) needs hibernation
    if (-not $env:LE_T_NODISM) { Tell 'Clearing old Windows updates'; $p = Start-Process -FilePath 'dism.exe' -ArgumentList '/Online /Cleanup-Image /StartComponentCleanup /Quiet' -WindowStyle Hidden -PassThru; [void](Wait-For { $p.HasExited } 1500) }
    Add-Line 'Junk' $(if ($ok) { 'Cleared' } else { 'Partly' }) $(if ($ok) { '#FF6EE7A8' } else { '#FFFF9A9D' })
}
if (-not $NoDeep) { Tell 'Freeing memory'; $pc = Get-Script 'pc_care.ps1'; $ok = $false; if ($pc) { $ok = Run-Script $pc @('-Yes') 15 }; Add-Line 'Programs that start by themselves' $(if ($ok) { 'Turned off' } else { 'Not changed' }) $(if ($ok) { '#FF6EE7A8' } else { '#FFFF9A9D' }) }
$F1 = Get-Facts; $freed = [Math]::Max([int64]0, $F1.free - $F0.free)
Note ('RESULT freed ' + (GB $freed) + '; free now ' + (GB $F1.free) + '; removed ' + $done.Count + '; left ' + $left.Count + '; memory free ' + (GB $F0.ramfree) + ' -> ' + (GB $F1.ramfree) + '; memory slots used ' + $F1.used + ' of ' + $F1.slots + '; ' + (Get-MemAdvice $F1))
@{ t = (Get-Date).ToString('s'); freed_gb = [Math]::Round($freed / 1GB, 1); free_gb = [Math]::Round($F1.free / 1GB, 1); removed = $done.Count; left = @($left | ForEach-Object { $_.Name }); ram_gb = [Math]::Round($F1.ram / 1GB, 1); slots = $F1.slots; slots_used = $F1.used; memory = (Get-MemAdvice $F1) } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $OutDir 'last.json') -Encoding UTF8
if ($Auto) { if ($left.Count) { exit 3 }; exit 0 }
Tell 'Looking for what is still big'; $big = Get-BigThings
$script:W.FindName('Title').Text = 'Your PC is clean'; $script:W.FindName('Sub').Text = ((GB $F1.free) + ' free now. ' + $(if ($freed -ge 1MB) { (GB $freed) + ' more than before.' } else { '' }))
if ($left.Count) { Add-Head 'Still there' 'Open Settings, Apps, Installed apps, and remove these by hand.'; foreach ($r in $left) { Add-Line $r.Name (GB $r.Size) '#FFD8D5DF' } }
if ($big.Count) { Add-Head 'Your biggest folders' 'Your own files. I did not touch them.'; foreach ($b in $big) { Add-Line $b.Name (GB $b.Size) '#FFD8D5DF' } }
Add-Head 'Memory' (Get-MemAdvice $F1)
$script:W.FindName('Now').Text = 'Restart to finish'; $script:W.FindName('Small').Text = 'Restarting frees the memory.'; $y = $script:W.FindName('Yes'); $y.Content = 'Restart now'; $y.Visibility = 'Visible'; $n = $script:W.FindName('No'); $n.Content = 'Later'; $n.Visibility = 'Visible'
$script:Phase = 'done'; if ($script:Gone) { $script:Phase = 'closed' }      # he closed the window while it worked: nothing would ever end the wait
while ($script:Phase -eq 'done') { Pump; Start-Sleep -Milliseconds 25 }
$go = ($script:Phase -eq 'restart'); try { $script:W.Close() } catch { }
if ($go) { Restart-Computer }
exit 0
