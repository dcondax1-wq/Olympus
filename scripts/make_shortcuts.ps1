<#
Desktop icons for the owner (2026-10-26: "start from the dashboard only"; 2026-12-19: + Olympus full screen): three icons.
  LE START     opens the dashboard's Start page (START_DASHBOARD.bat starts the bot server first when it is not running);
               the page's one "Start trading" button does every step (update, NinjaTrader, live bars, Sim test, start)
  LE STOP BOT  stops the bot and the dashboard (asks first)
  Olympus      (owner 12-19: "how do I get olympus as full screen?") the phone site's Home in its own window, full screen
               (F11 leaves it): Edge (Chrome when there is no Edge) --app=<Home> --start-fullscreen with ITS OWN profile folder
               %LOCALAPPDATA%\Olympus\app. Without that folder Windows hands the click to the Edge already running in the
               background (Startup boost), which drops --start-fullscreen (tested 12-19 on Chromium: an already running browser
               opened a normal window, its own folder opened full screen). No browser found = no icon, never an error.
The older icons it made before (LE START BOT, LE UPDATE, LE DASHBOARD, LE HEALTH CHECK) are removed: the Start page does
what they did. The .bat files stay in the project folder. Safe to run again: it replaces what it made.

  powershell -ExecutionPolicy Bypass -File .\scripts\make_shortcuts.ps1          (tools\bat\SETUP_SHORTCUTS.bat runs this)
  powershell -ExecutionPolicy Bypass -File .\scripts\make_shortcuts.ps1 -DryRun  (show what it would make)
  powershell -ExecutionPolicy Bypass -File .\scripts\make_shortcuts.ps1 -Remove  (delete the icons)
#>
param(
    [switch]$DryRun,
    [switch]$Remove
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Desktop = [Environment]::GetFolderPath('Desktop')      # follows a OneDrive-moved desktop
$Icons = Join-Path $env:SystemRoot 'System32\shell32.dll'

$items = @(
    @{ Name = 'LE START';    File = 'START_DASHBOARD.bat'; Icon = 137; Tip = 'Open the Start page: one Start trading button does every step' },
    @{ Name = 'LE STOP BOT'; File = 'STOP_BOT.bat';        Icon = 27;  Tip = 'Stop the bot and the dashboard (asks first)' }
)
$retired = @('LE START BOT', 'LE UPDATE', 'LE DASHBOARD', 'LE HEALTH CHECK')

$shell = $null
if (-not $DryRun -and -not $Remove) { $shell = New-Object -ComObject WScript.Shell }

foreach ($name in $retired) {
    $old = Join-Path $Desktop ($name + '.lnk')
    if (-not (Test-Path -LiteralPath $old)) { continue }
    if ($DryRun) { Write-Host "would remove the old icon $name"; continue }
    Remove-Item -LiteralPath $old -ErrorAction SilentlyContinue
    Write-Host "removed the old icon $name (the Start page does it now)"
}

foreach ($it in $items) {
    $target = Join-Path $Root $it.File
    $lnk = Join-Path $Desktop ($it.Name + '.lnk')
    if ($Remove) {
        if ($DryRun) { Write-Host "would delete $lnk" }
        else { Remove-Item -LiteralPath $lnk -ErrorAction SilentlyContinue; Write-Host "removed $($it.Name)" }
        continue
    }
    if (-not (Test-Path -LiteralPath $target)) {
        Write-Host "[FIX] $($it.File) not found in $Root (run UPDATE first)"
        continue
    }
    if ($DryRun) {
        Write-Host "would create $lnk -> $target"
        continue
    }
    $s = $shell.CreateShortcut($lnk)
    $s.TargetPath = $target
    $s.WorkingDirectory = $Root
    $s.IconLocation = "$Icons,$($it.Icon)"
    $s.Description = $it.Tip
    $s.Save()
    Write-Host "[OK]  $($it.Name) is on the desktop"
}

# Olympus: the phone site full screen in its own window (see the top). A missing browser or icon file never stops this script
# (engine/go.py ensure_shortcuts runs it after an update and wants exit 0).
$olyUrl = 'https://dcondax1-wq.github.io/renaissance/home.html'
$olyLnk = Join-Path $Desktop 'Olympus.lnk'
if ($Remove) {
    if ($DryRun) { Write-Host "would delete $olyLnk" }
    else { Remove-Item -LiteralPath $olyLnk -ErrorAction SilentlyContinue; Write-Host "removed Olympus" }
}
else {
    $browser = $null
    $bases = @(${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:LOCALAPPDATA) | Where-Object { $_ }
    foreach ($rel in @('Microsoft\Edge\Application\msedge.exe', 'Google\Chrome\Application\chrome.exe')) {
        foreach ($b in $bases) {
            if (-not $browser -and (Test-Path -LiteralPath "$b\$rel")) { $browser = "$b\$rel" }
        }
    }
    if (-not $browser -or -not $env:LOCALAPPDATA) {
        Write-Host "[..]  Olympus icon skipped: no Edge or Chrome found (open $olyUrl and press F11)"
    }
    else {
        $olyDir = Join-Path $env:LOCALAPPDATA 'Olympus\app'
        $olyArgs = "--app=$olyUrl --start-fullscreen --user-data-dir=`"$olyDir`" --no-first-run --no-default-browser-check"
        if ($DryRun) { Write-Host "would create $olyLnk -> $browser $olyArgs" }
        else {
            try {
                $s = $shell.CreateShortcut($olyLnk)
                $s.TargetPath = $browser
                $s.Arguments = $olyArgs
                $s.WorkingDirectory = Split-Path -Parent $browser
                $ico = Join-Path $Root 'scripts\olympus.ico'
                if (Test-Path -LiteralPath $ico) { $s.IconLocation = "$ico,0" } else { $s.IconLocation = "$browser,0" }
                $s.Description = 'Olympus full screen (F11 leaves full screen)'
                $s.Save()
                Write-Host "[OK]  Olympus is on the desktop (opens full screen; F11 leaves it)"
            }
            catch { Write-Host "[..]  Olympus icon skipped: $($_.Exception.Message)" }
        }
    }
}
