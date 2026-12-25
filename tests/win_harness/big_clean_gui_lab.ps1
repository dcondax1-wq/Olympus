# The whole Clean my PC window on a real Windows, pressed like the owner does (UI Automation): tick VLC, press the button, wait for the end.
$ErrorActionPreference = 'Continue'; if (-not $env:GITHUB_ACTIONS) { Write-Host 'Only on the GitHub test machine.'; exit 1 }
$out = Join-Path (Get-Location) 'lab_out'; New-Item -ItemType Directory -Path $out -Force | Out-Null; $script:bad = 0
function Check([string]$N, [bool]$Ok, [string]$D = '') { $l = $(if ($Ok) { 'PASS ' } else { $script:bad++; 'FAIL ' }) + $N + $(if ($D) { '   ' + $D }); Write-Host $l; Add-Content -LiteralPath (Join-Path $out 'result.txt') -Value $l }
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
function Snap([string]$F) { $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height; $g = [System.Drawing.Graphics]::FromImage($i); $g.CopyFromScreen(0, 0, 0, 0, $i.Size); $i.Save((Join-Path $out $F)); $g.Dispose(); $i.Dispose() }
& choco install vlc epicgameslauncher -y --no-progress --ignore-checksums | Out-Null
$env:LE_T_ET = '2026-12-26 10:00'; $env:LE_T_NODISM = '1';       # Windows' own update clean-up takes over 20 minutes on this machine
 $p = Start-Process powershell.exe -PassThru -ArgumentList '-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass', '-File', 'scripts\big_clean.ps1', '-Elevated'
$A = [System.Windows.Automation.AutomationElement]; $T = [System.Windows.Automation.TreeScope]
function Get-Win { return $A::RootElement.FindFirst($T::Children, (New-Object System.Windows.Automation.PropertyCondition $A::NameProperty, 'Clean my PC')) }
function Find([string]$Name, $In = $null) { if ($null -eq $In) { $w = Get-Win; if ($w) { $script:Win = $w }; $In = $script:Win }; return $In.FindFirst($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition $A::NameProperty, $Name)) }
Start-Sleep 45       # let it list the programs first: a robot that grabs the window while it is busy gets an empty shell from Windows for good
$script:Win = $null; for ($i = 0; $i -lt 90 -and -not $script:Win; $i++) { Start-Sleep 1; $script:Win = $A::RootElement.FindFirst($T::Children, (New-Object System.Windows.Automation.PropertyCondition $A::NameProperty, 'Clean my PC')) }
Check 'the window opened' ($null -ne $script:Win); $v = $null; for ($i = 0; $i -lt 90 -and -not $v; $i++) { Start-Sleep 1; $v = Find 'VLC media player' }; Check 'VLC is on the list' ($null -ne $v); Snap 'gui1.png'
$wr = $script:Win.Current.BoundingRectangle; $wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea; Check 'the window fits above the taskbar' ($wr.Bottom -le $wa.Bottom + 1 -and $wr.Top -ge -1) ("$wr / $wa")
$tg = $v.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern); Check 'VLC starts unticked' ([string]$tg.Current.ToggleState -eq 'Off'); $tg.Toggle(); Start-Sleep 1
$btn = @($script:Win.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition $A::ControlTypeProperty, ([System.Windows.Automation.ControlType]::Button))) | Where-Object { $_.Current.Name -eq 'Clean my PC' })[0]; Check 'the button is there' ($null -ne $btn); $t0 = Get-Date
$btn.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); Start-Sleep 12; Snap 'gui2.png'
$end = $null; for ($i = 0; $i -lt 660 -and -not $end -and -not $p.HasExited; $i += 3) { Start-Sleep 3; $end = Find 'Your PC is clean'; if ($i % 60 -eq 57) { Snap 'gui-work.png'; Copy-Item (Join-Path $env:LOCALAPPDATA 'Olympus\big_clean\*.txt') $out -Force -ErrorAction SilentlyContinue } }; Check 'it reached the end' ($null -ne $end) ([string][int]((Get-Date) - $t0).TotalSeconds + ' s'); Start-Sleep 2; Snap 'gui3.png'
$l = Find 'Later'; if ($l) { $l.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() }; [void]$p.WaitForExit(20000); Check 'Later closes it' $p.HasExited
$left = @(Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall' | ForEach-Object { $_.GetValue('DisplayName') } | Where-Object { $_ -match 'VLC|Epic Games Launcher' }); Check 'VLC and Epic are gone' ($left.Count -eq 0) ($left -join ', ')
Copy-Item (Join-Path $env:LOCALAPPDATA 'Olympus\big_clean\*') $out -Force -ErrorAction SilentlyContinue; if ($script:bad) { exit 1 }; exit 0
