<#
ONE LINE FOR THE OWNER (2026-12-25, "Install it" + "clean my pc"):
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/go.ps1 | iex"
1. his new desktop (desk.ps1: chrome logos, widgets, his own wallpaper stays)  2. one Windows Yes  3. the Clean my PC window
(scripts/big_clean.ps1), which removes nothing before he presses its button. Everything is fetched from his own repository into
%LOCALAPPDATA%\Olympus\desk. While NinjaTrader is open in market hours it stops at once.   Tests: another branch in LE_REF.
#>
param([switch]$After, [string]$Sid = '', [string]$Prof = '')
$ErrorActionPreference = 'Stop'
if ($After) { Write-Host ''; Write-Host '  Your cleaning list opens in a moment. Leave this window open: it is the cleaner at work.' -ForegroundColor Cyan; & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'desk.ps1') -Public; & (Join-Path $PSScriptRoot 'big_clean.ps1') -Elevated -Sid $Sid -Prof $Prof; exit $LASTEXITCODE }
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
Write-Host ''; Write-Host '  Your new desktop: about a minute. The screen blinks once.' -ForegroundColor Cyan
$e = [TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, [TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')); $m = $e.Hour * 60 + $e.Minute
if ([string]$e.DayOfWeek -notmatch '^S' -and $m -ge 75 -and $m -lt 965 -and @(Get-Process -Name 'NinjaTrader*' -ErrorAction SilentlyContinue).Count) { Write-Host '  NinjaTrader is open in market hours, so nothing was changed. Do this again after 4:05 PM New York time.' -ForegroundColor Red; Start-Sleep -Seconds 12; return }
$ref = 'pc'; if ($env:LE_REF) { $ref = $env:LE_REF }; $raw = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/' + $ref + '/scripts/'
$d = Join-Path $env:LOCALAPPDATA 'Olympus\desk'; New-Item -ItemType Directory -Path $d -Force | Out-Null; $ProgressPreference = 'SilentlyContinue'
try {
    foreach ($f in @('desk/look.zip', 'desk/widgets.ps1', 'desk/desk.ps1', 'desk/go.ps1', 'desk/next.json', 'hidden_run.vbs', 'big_clean.ps1')) {
        for ($i = 1; ; $i++) { try { Invoke-WebRequest -UseBasicParsing -Uri ($raw + $f) -OutFile (Join-Path $d (Split-Path -Leaf $f)); break } catch { if ($i -ge 5) { throw }; Start-Sleep -Seconds (2 * $i) } }   # GitHub answers "503" now and then
    }
    try { Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match '(?i)-File\s+"?[^"]*\\Olympus\\desk\\widgets\.ps1' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force } } catch { }
    Expand-Archive -LiteralPath (Join-Path $d 'look.zip') -DestinationPath $d -Force
} catch { Write-Host ('  The download did not work: ' + $_.Exception.Message + ' Nothing was changed. Wait a minute, then paste the line again.') -ForegroundColor Red; Start-Sleep -Seconds 12; return }
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $d 'desk.ps1') -NoRestart
Write-Host ''; Write-Host '  Now Windows asks one question: click Yes. Then your cleaning list opens.' -ForegroundColor Cyan
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
try { Start-Process powershell.exe -Verb RunAs -ArgumentList @('-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass', '-File', ('"' + (Join-Path $d 'go.ps1') + '"'), '-After', '-Sid', $sid, '-Prof', ('"' + $env:USERPROFILE + '"')) } catch { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $d 'desk.ps1') -Bar; Write-Host '  You clicked No: the desktop is done, and nothing was cleaned.' -ForegroundColor Red; Start-Sleep -Seconds 8 }
