<#
THE DESKTOP (2026-12-25; owner: "Install it"). His own wallpaper stays as it is. This puts on: the chrome logos on the shortcuts he
already has (desktop, taskbar pins, Recycle Bin), the widgets (widgets.ps1, also at sign-in), dark taskbar and apps, loose pictures and
documents from the desktop into one folder "My files". Nothing is deleted; every shortcut is copied first, and -Undo puts all of it back.
Never touches the bot, NinjaTrader or its files. Started by scripts/desk/go.ps1 (one line for the owner) from %LOCALAPPDATA%\Olympus\desk.
  -Public   what needs the Windows Yes: the shortcuts of all users, no little arrows on the logos   -Bar   only restart the taskbar      -Undo   the old desktop back (Start menu: "Old desktop back")
  -NoRestart   do not restart the taskbar (tests)
Tests: tests/test_desk_install.py, tests/win_harness/desk_lab.ps1 (a real Windows).
#>
param([switch]$Undo, [switch]$Public, [switch]$Bar, [switch]$NoRestart)
$ErrorActionPreference = 'Continue'
$Here = $PSScriptRoot; $StateFile = Join-Path $Here 'state.json'; $Bak = Join-Path $Here 'backup'
function Say([string]$T, [string]$C = 'Gray') { Write-Host ('  ' + $T) -ForegroundColor $C }
function Prop($O, [string]$N) { if ($null -eq $O) { return $null }; $p = $O.PSObject.Properties[$N]; if ($null -eq $p) { return $null }; return $p.Value }
$S = @{ links = @(); regs = @(); moves = @(); folder = ''; arrow = '' }
if (Test-Path -LiteralPath $StateFile) { try { $j = Get-Content -LiteralPath $StateFile -Raw -Encoding UTF8 | ConvertFrom-Json; foreach ($k in @('links', 'regs', 'moves')) { $v = Prop $j $k; if ($null -ne $v) { $S[$k] = @($v | Where-Object { $null -ne $_ }) } }; $S.folder = [string](Prop $j 'folder'); $S.arrow = [string](Prop $j 'arrow') } catch {
    # keep the unreadable file: the next save would write over the only record of the old desktop
    $keep = $StateFile + '.unreadable-' + (Get-Date -Format 'yyyyMMdd-HHmmss'); try { Copy-Item -LiteralPath $StateFile -Destination $keep -Force -ErrorAction Stop } catch { $keep = $StateFile }
    Say ('The record of your old desktop could not be read. Kept as ' + $keep + '; send it to Claude.') 'Red'; if ($Undo) { exit 1 } } }
function Save-State { $S | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $StateFile -Encoding UTF8 }

# first match wins; the names are the ones on his desktop and taskbar
$Map = @(@('ninja', 'ninja ?trader'), @('tradingview', 'trading ?view'), @('jarvis', 'jarvis'), @('start', '^LE[ _-]*START|START[ _]BOT'), @('stop', '^LE[ _-]*STOP|STOP[ _]BOT'), @('olympus', 'olympus'),
    @('chatgpt', 'chat ?gpt'), @('claude', '^claude'), @('obsidian', 'obsidian'), @('obs', '^obs\b'), @('notion', '^notion'), @('discord', 'discord'), @('spotify', 'spotify'), @('zoom', '^zoom'), @('epic', 'epic games'),
    @('chrome', '^(google )?chrome'), @('edge', 'microsoft edge|^edge'), @('files', '^my files|file explorer'), @('settings', '^settings'))
function Get-Key([string]$Name) { if ($Name -match '(?i)uninstall|widgets|old desktop') { return '' }; foreach ($m in $Map) { if ($Name -match ('(?i)' + $m[1])) { return $m[0] } }; return '' }
$Shell = New-Object -ComObject Shell.Application
function Get-Goal($L) { $t = ''; try { $t = [string]$L.Target.Path } catch { }; return ($t + '|' + [string]$L.Path + '|' + [string]$L.Arguments + '|' + [string]$L.WorkingDirectory) }
function Set-Logo([string]$File, [string]$Key) {            # -> 'ok', 'same', 'admin' (needs the Yes) or 'no'
    $ico = Join-Path $Here ('ico\' + $Key + '.ico'); if (-not (Test-Path -LiteralPath $ico)) { return 'no' }
    if (-not (@($S.links | Where-Object { $_.file -eq $File }).Count)) {
        New-Item -ItemType Directory -Path $Bak -Force | Out-Null; $b = Join-Path $Bak ([Guid]::NewGuid().ToString('N') + [IO.Path]::GetExtension($File))
        try { Copy-Item -LiteralPath $File -Destination $b -Force -ErrorAction Stop } catch { return 'no' }
        $S.links = @($S.links) + @([pscustomobject]@{ file = $File; bak = $b }); Save-State
    }
    try {
        if ($File -match '(?i)\.url$') {
            $t = @(Get-Content -LiteralPath $File -ErrorAction Stop | Where-Object { $_ -notmatch '^(IconFile|IconIndex)=' }); $o = @(); foreach ($l in $t) { $o += $l; if ($l -match '^\[InternetShortcut\]') { $o += ('IconFile=' + $ico); $o += 'IconIndex=0' } }
            Set-Content -LiteralPath $File -Value $o -Encoding Default -ErrorAction Stop; return 'ok'
        }
        $l = $Shell.NameSpace((Split-Path -Parent $File)).ParseName((Split-Path -Leaf $File)).GetLink; $was = Get-Goal $l
        $l.SetIconLocation($ico, 0); $l.Save()
        $l = $Shell.NameSpace((Split-Path -Parent $File)).ParseName((Split-Path -Leaf $File)).GetLink
        if ((Get-Goal $l) -ne $was) { $e = @($S.links | Where-Object { $_.file -eq $File })[0]; Copy-Item -LiteralPath $e.bak -Destination $File -Force; return 'no' }
        return 'ok'
    } catch { if ($_.Exception.ToString() -match '(?i)denied|0x80070005|UnauthorizedAccess') { return 'admin' }; return 'no' }
}
function Set-Logos([string]$Dir) { $n = 0; $adm = 0; if ($Dir -and (Test-Path -LiteralPath $Dir)) { foreach ($f in @(Get-ChildItem -LiteralPath $Dir -File -Force -ErrorAction SilentlyContinue | Where-Object { $_.Extension -match '(?i)^\.(lnk|url)$' })) { $k = Get-Key $f.BaseName; if ($k) { $r = Set-Logo $f.FullName $k; if ($r -eq 'ok') { $n++ } elseif ($r -eq 'admin') { $adm++ } } } }; return @($n, $adm) }
function Set-Value([string]$Path, [string]$Name, $Value, [string]$Kind) {
    $had = $false; $old = $null; try { $k = Get-Item -LiteralPath $Path -ErrorAction Stop; if (@($k.GetValueNames()) -contains $Name) { $had = $true; $old = $k.GetValue($Name, $null, 'DoNotExpandEnvironmentNames') } } catch { }
    if (-not (@($S.regs | Where-Object { $_.path -eq $Path -and $_.name -eq $Name }).Count)) { $S.regs = @($S.regs) + @([pscustomobject]@{ path = $Path; name = $Name; had = $had; old = $old; kind = $Kind }); Save-State }
    if (-not (Test-Path -LiteralPath $Path)) { New-Item -Path $Path -Force | Out-Null }
    $n = $Name; if (-not $n) { $n = '(default)' }; New-ItemProperty -LiteralPath $Path -Name $n -Value $Value -PropertyType $Kind -Force | Out-Null
}
function Stop-Widgets { try { Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction Stop | Where-Object { $_.CommandLine -match '(?i)-File\s+"?[^"]*\\Olympus\\desk\\widgets\.ps1' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } } catch { } }
function Restart-Bar { if ($NoRestart) { return }; try { & ie4uinit.exe -show } catch { }; Get-Process explorer -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 4; if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer.exe } }

$Desk = [Environment]::GetFolderPath('Desktop'); $PubDesk = [Environment]::GetFolderPath('CommonDesktopDirectory')
$Pins = Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'
$StartLnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Olympus widgets.lnk'; $UndoLnk = Join-Path ([Environment]::GetFolderPath('Programs')) 'Old desktop back.lnk'
$Vbs = Join-Path $Here 'hidden_run.vbs'; $WArgs = '//B //Nologo "' + $Vbs + '" powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "' + (Join-Path $Here 'widgets.ps1') + '"'
$Files = Join-Path $Desk 'My files'

$ShIc = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons'   # value 29 = the little arrow on shortcuts
if ($Bar) { Restart-Bar; exit 0 }
if ($Undo) {
    Say 'Putting your old desktop back' 'Cyan'; Stop-Widgets
    $adm = @(); foreach ($l in $S.links) { if ((Test-Path -LiteralPath $l.bak) -and (Test-Path -LiteralPath $l.file)) { try { Copy-Item -LiteralPath $l.bak -Destination $l.file -Force -ErrorAction Stop } catch { $adm += $l } } }
    if (($adm.Count -or $S.arrow) -and -not $Public) { try { Start-Process powershell.exe -Verb RunAs -Wait -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $PSCommandPath + '"'), '-Undo', '-Public', '-NoRestart') -ErrorAction Stop } catch { Say 'A few shared shortcuts keep the new logo, because Windows did not get its Yes.' } }
    if ($Public) { if ($S.arrow -eq 'none') { Remove-ItemProperty -LiteralPath $ShIc -Name '29' -Force -ErrorAction SilentlyContinue } elseif ($S.arrow) { Set-ItemProperty -LiteralPath $ShIc -Name '29' -Value $S.arrow }; exit 0 }
    $bad = 0
    foreach ($r in $S.regs) { $n = $r.name; if (-not $n) { $n = '(default)' }; try { if ($r.had) { New-ItemProperty -LiteralPath $r.path -Name $n -Value $r.old -PropertyType $r.kind -Force -ErrorAction Stop | Out-Null } else { Remove-ItemProperty -LiteralPath $r.path -Name $n -Force -ErrorAction SilentlyContinue } } catch { $bad++ } }
    foreach ($m in $S.moves) { if ((Test-Path -LiteralPath $m.to) -and -not (Test-Path -LiteralPath $m.from)) { try { Move-Item -LiteralPath $m.to -Destination $m.from -ErrorAction Stop } catch { $bad++ } } }
    if ($S.folder) { $ini = Join-Path $S.folder 'desktop.ini'; Remove-Item -LiteralPath $ini -Force -ErrorAction SilentlyContinue; if ((Test-Path -LiteralPath $S.folder) -and -not (Get-ChildItem -LiteralPath $S.folder -Force -ErrorAction SilentlyContinue)) { Remove-Item -LiteralPath $S.folder -Force -ErrorAction SilentlyContinue } }
    if ($bad) { Say ("$bad things could not be put back (a file may be open). Close your programs, then open 'Old desktop back' in the Start menu again.") 'Red'; Restart-Bar; if (-not $NoRestart) { Start-Sleep -Seconds 8 }; exit 1 }
    Remove-Item -LiteralPath $StartLnk, $UndoLnk, $StateFile -Force -ErrorAction SilentlyContinue; Restart-Bar; Say 'Done: the old desktop is back.' 'Green'; if (-not $NoRestart) { Start-Sleep -Seconds 4 }; exit 0
}
if ($Public) {
    $r = Set-Logos $PubDesk
    try { if (-not $S.arrow) { $old = [string](Get-ItemProperty -LiteralPath $ShIc -ErrorAction SilentlyContinue).'29'; if (-not $old) { $old = 'none' }; $S.arrow = $old; Save-State }; if (-not (Test-Path -LiteralPath $ShIc)) { New-Item -Path $ShIc -Force | Out-Null }; New-ItemProperty -LiteralPath $ShIc -Name '29' -Value ((Join-Path $Here 'ico\blank.ico') + ',0') -PropertyType String -Force | Out-Null } catch { }
    Restart-Bar; exit 0
}

# 1. logos
$a = Set-Logos $Desk; $c = Set-Logos $Pins
$binKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\CLSID\{645FF040-5081-101B-9F08-00AA002F954E}\DefaultIcon'; $bin = (Join-Path $Here 'ico\bin.ico') + ',0'; foreach ($n in @('', 'empty', 'full')) { Set-Value $binKey $n $bin 'ExpandString' }
Say ("Logos: $($a[0]) on your desktop, $($c[0]) on the taskbar") 'Green'
# 2. loose files into one folder (pictures, films, songs, documents; never shortcuts, programs, .bat, .csv, .zip, .txt, .json or anything from the last day)
$wall = ''; try { $wall = [string](Get-ItemProperty 'HKCU:\Control Panel\Desktop').Wallpaper } catch { }
$n = 0; foreach ($f in @(Get-ChildItem -LiteralPath $Desk -File -ErrorAction SilentlyContinue)) {
    if ($f.Extension -notmatch '(?i)^\.(jpe?g|png|gif|webp|heic|bmp|tiff?|svg|mp4|mov|avi|mkv|wmv|m4v|webm|mp3|wav|m4a|flac|aac|pdf|docx?|xlsx?|pptx?|rtf|odt)$' -or $f.Name -match '(?i)^(OLYMPUS|LE_)' -or $f.FullName -eq $wall -or $f.LastWriteTime -gt (Get-Date).AddDays(-1)) { continue }
    if (-not (Test-Path -LiteralPath $Files)) { New-Item -ItemType Directory -Path $Files -Force | Out-Null }
    $to = Join-Path $Files $f.Name; $k = 2; while (Test-Path -LiteralPath $to) { $to = Join-Path $Files ($f.BaseName + ' (' + $k + ')' + $f.Extension); $k++ }
    try { Move-Item -LiteralPath $f.FullName -Destination $to -ErrorAction Stop; $S.moves = @($S.moves) + @([pscustomobject]@{ from = $f.FullName; to = $to }); Save-State; $n++ } catch { }
}
if (Test-Path -LiteralPath $Files -PathType Container) { $ini = Join-Path $Files 'desktop.ini'; if (-not (Test-Path -LiteralPath $ini)) { Set-Content -LiteralPath $ini -Value @('[.ShellClassInfo]', ('IconResource=' + (Join-Path $Here 'ico\files.ico') + ',0')) -Encoding Unicode; (Get-Item -LiteralPath $ini -Force).Attributes = 'Hidden, System'; $d = Get-Item -LiteralPath $Files; $d.Attributes = $d.Attributes -bor [IO.FileAttributes]::ReadOnly; $S.folder = $Files } }
Save-State; if ($n) { Say ("$n loose files are now in My files") 'Green' }
# 3. dark taskbar and apps
$P = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'; Set-Value $P 'AppsUseLightTheme' 0 'DWord'; Set-Value $P 'SystemUsesLightTheme' 0 'DWord'
# 4. widgets now and at every sign-in, and the way back
$sh = New-Object -ComObject WScript.Shell; $l = $sh.CreateShortcut($StartLnk); $l.TargetPath = Join-Path $env:SystemRoot 'System32\wscript.exe'; $l.Arguments = $WArgs; $l.WorkingDirectory = $Here; $l.Save()
$l = $sh.CreateShortcut($UndoLnk); $l.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'; $l.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Undo'; $l.IconLocation = (Join-Path $Here 'ico\bin.ico') + ',0'; $l.Save()
Stop-Widgets; Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\wscript.exe') -ArgumentList $WArgs -WorkingDirectory $Here
Start-Sleep -Seconds 6; $w = $null; try { $w = Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match '(?i)widgets\.ps1' -and $_.CommandLine -match '-File' } | Select-Object -First 1 } catch { }
if ($w) { Say ('Widgets are on. They use ' + [int]((Get-Process -Id $w.ProcessId).PrivateMemorySize64 / 1MB) + ' MB of memory.') 'Green' } else { Say 'The widgets did not start. Send Claude a photo of this.' 'Red' }
Restart-Bar; exit 0
