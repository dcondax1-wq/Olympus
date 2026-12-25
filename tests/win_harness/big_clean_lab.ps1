# The lab for scripts/big_clean.ps1 on a real Windows (GitHub's machine, thrown away after). NEVER run it on the owner's PC: it installs programs.
$ErrorActionPreference = 'Continue'
if (-not $env:GITHUB_ACTIONS) { Write-Host 'Only on the GitHub test machine.'; exit 1 }
$out = Join-Path (Get-Location) 'lab_out'; New-Item -ItemType Directory -Path $out -Force | Out-Null
$S = Join-Path (Get-Location) 'scripts\big_clean.ps1'; $script:bad = 0; $res = @()
function Check([string]$N, [bool]$Ok, [string]$D = '') { $l = $(if ($Ok) { 'PASS ' } else { $script:bad++; 'FAIL ' }) + $N + $(if ($D) { '   ' + $D }); Write-Host $l; Add-Content -LiteralPath (Join-Path $out 'result.txt') -Value $l }
$lint = & pwsh -NoProfile -File tests\win_harness\lint51.ps1 $S 2>&1; Check 'no PowerShell 7 syntax' (-not $lint) ("$lint")
$t0 = Get-Date
& choco install vlc obs-studio steam epicgameslauncher discord 7zip -y --no-progress --ignore-checksums 2>&1 | Select-String 'installed|ERROR|fail' | Select-Object -Last 12 | Out-File (Join-Path $out 'choco.txt')
Write-Host ('installs took ' + ((Get-Date) - $t0).TotalSeconds)
$U = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall'
function Fake([string]$Name, [string]$Pub) { $d = 'C:\Program Files\' + $Name; New-Item -ItemType Directory -Path $d -Force | Out-Null; 'x' | Set-Content (Join-Path $d 'keep.txt'); $k = Join-Path $U ('LAB ' + $Name); New-Item -Path $k -Force | Out-Null; Set-ItemProperty $k DisplayName $Name; Set-ItemProperty $k Publisher $Pub; Set-ItemProperty $k InstallLocation $d; Set-ItemProperty $k UninstallString ('cmd.exe /c rmdir /s /q "' + $d + '"'); Set-ItemProperty $k EstimatedSize 300000 -Type DWord }
Fake 'NinjaTrader 8' 'NinjaTrader, LLC'; Fake 'TradingView' 'TradingView, Inc.'; Fake 'Roblox Player for runner' 'Roblox Corporation'; Fake 'Claude' 'Anthropic, PBC'; Fake 'Obsidian' 'Obsidian'; Fake 'Acer Care Center' 'Acer Incorporated'; Fake 'NVIDIA Graphics Driver 560.1' 'NVIDIA Corporation'; Fake 'Zebra Paint Studio' 'Somebody'
# a real-looking Epic game, and two traps whose manifest points at folders that must never be deleted
$M = 'C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests'; New-Item -ItemType Directory -Path $M -Force | Out-Null
function Epic([string]$Name, [string]$Dir, [bool]$Mark) { New-Item -ItemType Directory -Path $Dir -Force | Out-Null; if ($Mark) { New-Item -ItemType Directory -Path (Join-Path $Dir '.egstore') -Force | Out-Null }; @{ DisplayName = $Name; InstallLocation = $Dir; InstallSize = 41000000000 } | ConvertTo-Json | Set-Content (Join-Path $M ($Name + '.item')) }
Epic 'Fortnite' 'C:\Program Files\Epic Games\Fortnite' $true; New-Item -ItemType Directory 'C:\Program Files\Epic Games\Fortnite\Content\Paks' -Force | Out-Null; fsutil file createnew 'C:\Program Files\Epic Games\Fortnite\Content\Paks\a.pak' 200000000 | Out-Null
$docs = Join-Path $env:USERPROFILE 'Documents'; New-Item -ItemType Directory $docs -Force | Out-Null; 'mine' | Set-Content (Join-Path $docs 'my file.txt'); Epic 'Trap Documents' $docs $true; Epic 'Trap Program Files' 'C:\Program Files' $true; Epic 'Trap no mark' 'C:\Program Files\NoMark' $false
# two Steam games
$st = (Get-ItemProperty 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam' -ErrorAction SilentlyContinue).InstallPath
if ($st) { foreach ($g in @(@('960090', 'Bloons TD 6', 'BloonsTD6'), @('730', 'Counter-Strike 2', 'Counter-Strike Global Offensive'))) { $d = Join-Path $st ('steamapps\common\' + $g[2]); New-Item -ItemType Directory $d -Force | Out-Null; 'x' | Set-Content (Join-Path $d 'game.dat'); ('"AppState" { "appid" "' + $g[0] + '" "name" "' + $g[1] + '" "installdir" "' + $g[2] + '" "SizeOnDisk" "2400000000" }') | Set-Content (Join-Path $st ('steamapps\appmanifest_' + $g[0] + '.acf')) } }
$dl = Join-Path $env:USERPROFILE 'Downloads'; New-Item -ItemType Directory $dl -Force | Out-Null; foreach ($n in @('old_setup.exe', 'NinjaTrader.Install.msi', 'photo.jpg')) { 'x' | Set-Content (Join-Path $dl $n); (Get-Item (Join-Path $dl $n)).LastWriteTime = (Get-Date).AddDays(-90) }
# 1. the list
$t0 = Get-Date; $j = (& powershell -NoProfile -ExecutionPolicy Bypass -File $S -ListOnly) -join "`n"; $j | Set-Content (Join-Path $out 'list.json') -Encoding UTF8; $L = @($j | ConvertFrom-Json | ForEach-Object { $_ }); Check 'the list came' ($L.Count -gt 10) ("$($L.Count) rows in " + [int]((Get-Date) - $t0).TotalSeconds + ' s')
function G([string]$Rx) { return (@($L | Where-Object { $_.Name -match $Rx } | ForEach-Object { $_.Group } | Select-Object -Unique) -join ',') }
foreach ($n in @('^NinjaTrader 8', '^TradingView', '^Roblox', '^Claude', '^Obsidian', '^Acer Care', '^NVIDIA', 'Microsoft Edge', 'Python')) { $g = G $n; Check ('stays: ' + $n) ($g -eq 'stay' -or ($n -match 'Python|Edge' -and $g -eq '')) $g }
foreach ($n in @('^Epic Games Launcher', '^Steam$', '^Fortnite$', '^Bloons TD 6', '^Counter-Strike 2', '^Junk$')) { Check ('goes: ' + $n) ((G $n) -eq 'go') (G $n) }
foreach ($n in @('^OBS Studio', '^VLC', '^Discord', '^Zebra', 'old installers')) { Check ('his call: ' + $n) ((G $n) -eq 'call') (G $n) }
Check 'no trap is offered' ((G '^Trap') -eq '') (G '^Trap')
Check 'nothing on the go list belongs to trading' (@($L | Where-Object { $_.Group -ne 'stay' -and $_.Name -match '(?i)ninja|trading|claude|roblox|python|git\b' }).Count -eq 0)
# 2. the window
& powershell -NoProfile -STA -ExecutionPolicy Bypass -File $S -Shot (Join-Path $out 'window.png') *>&1 | Out-File (Join-Path $out 'shot.txt'); Check 'the window draws' (Test-Path (Join-Path $out 'window.png'))
# 3. market hours with NinjaTrader open: it must stop
Copy-Item "$env:SystemRoot\System32\PING.EXE" "$env:TEMP\NinjaTrader.exe" -Force; $np = Start-Process "$env:TEMP\NinjaTrader.exe" -ArgumentList '-n 600 127.0.0.1' -WindowStyle Hidden -PassThru
$env:LE_T_ET = '2026-12-28 10:00'; & powershell -NoProfile -ExecutionPolicy Bypass -File $S -Auto -NoDeep -Pick 'VLC media player' *>&1 | Out-File (Join-Path $out 'gate.txt'); Check 'stops while NinjaTrader is open in market hours' ($LASTEXITCODE -eq 2) "$LASTEXITCODE"; Stop-Process $np -Force; $env:LE_T_ET = '2026-12-26 10:00'
# 4. the real removal; one Steam game is kept, so Steam must stay with it
$names = @($L | Where-Object { $_.Name -match '^(Epic Games Launcher|Epic Online Services|Steam|Fortnite|Counter-Strike 2|OBS Studio|VLC|Discord|7-Zip)|old installers' } | ForEach-Object { $_.Name }); $pick = ($names + @('NinjaTrader 8', 'Claude', 'Roblox Player for runner')) -join ';'
$t0 = Get-Date; & powershell -NoProfile -ExecutionPolicy Bypass -File $S -Auto -NoDeep -Pick $pick *>&1 | Out-File (Join-Path $out 'remove.txt'); $code = $LASTEXITCODE; Check 'the removal ended' ($code -eq 0 -or $code -eq 3) ("code $code, " + [int]((Get-Date) - $t0).TotalSeconds + ' s')
$j2 = (& powershell -NoProfile -ExecutionPolicy Bypass -File $S -ListOnly) -join "`n"; $j2 | Set-Content (Join-Path $out 'list_after.json') -Encoding UTF8; $L = @($j2 | ConvertFrom-Json | ForEach-Object { $_ })
foreach ($n in @('^Epic Games Launcher', '^Fortnite$', '^Counter-Strike 2', '^OBS Studio', '^VLC', '^Discord', '^7-Zip', 'old installers')) { Check ('gone: ' + $n) ((G $n) -eq '') (G $n) }
Check 'Steam stayed for the kept game' ((G '^Steam$') -eq 'go' -and (G '^Bloons') -eq 'go')
foreach ($n in @('NinjaTrader 8', 'TradingView', 'Roblox Player for runner', 'Claude', 'Obsidian', 'Zebra Paint Studio')) { Check ('untouched: ' + $n) (Test-Path ('C:\Program Files\' + $n + '\keep.txt')) }
Check 'his own file is there' (Test-Path (Join-Path $docs 'my file.txt')); Check 'the photo and the NinjaTrader installer are there' ((Test-Path (Join-Path $dl 'photo.jpg')) -and (Test-Path (Join-Path $dl 'NinjaTrader.Install.msi')))
Check 'the game folder is gone' (-not (Test-Path 'C:\Program Files\Epic Games\Fortnite'))
Copy-Item (Join-Path $env:LOCALAPPDATA 'Olympus\big_clean\*') $out -Force -ErrorAction SilentlyContinue
# the memory advice on his last screen: the exact stick to buy, from what Windows reports (the function alone, made-up PCs)
$ast = [System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path 'scripts\big_clean.ps1').Path, [ref]$null, [ref]$null)
$fn = $ast.Find({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Get-MemAdvice' }, $true); . ([scriptblock]::Create($fn.Extent.Text))
function Mem($Slots, $Sticks, $Max = 64) { return (Get-MemAdvice @{ ram = [int64](7.9GB); slots = $Slots; used = @($Sticks).Count; max = [int64]$Max * 1GB; sticks = @($Sticks) }) }
$d4 = @{ gb = 8; type = 26; mhz = 3200; form = 8 }; $lap = @{ gb = 4; type = 26; mhz = 2666; form = 12 }
$r = Mem 2 @($d4); Check 'memory: one free slot names the stick' ($r -match '8 GB of memory' -and $r -match 'one more 8 GB stick, DDR4-3200, desktop size') $r
$r = Mem 2 @($lap, $lap); Check 'memory: full slots name the pair' ($r -match 'no empty slot' -and $r -match '2 x 8 GB, DDR4-2666, laptop size' -and $r -match 'replace the 2 inside') $r
$r = Mem 2 @($lap, $lap) 8; Check 'memory: already the most it takes' ($r -match 'the most it can take') $r
$r = Mem 1 @(@{ gb = 8; type = 35; mhz = 6400; form = 0 }); Check 'memory: soldered says so' ($r -match 'built in') $r
$r = Mem 2 @(@{ gb = 8; type = 0; mhz = 0; form = 0 }); Check 'memory: unknown type asks for a photo, names no stick' ($r -match 'photo' -and $r -notmatch 'To buy') $r
Write-Host ("$script:bad failed"); if ($script:bad) { exit 1 }; exit 0
