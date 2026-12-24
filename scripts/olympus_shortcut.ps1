<#
OLYMPUS PC icon (owner 2026-12-23: "Everything needs to be more simple"): ONE Desktop icon that opens the OLYMPUS menu
(tools\bat\OLYMPUS.bat -> scripts\olympus_menu.ps1: 5 big buttons + More). The menu offers it once ("Put the OLYMPUS PC icon on
the Desktop? Y/N"); More > I or tools\bat\OLYMPUS.bat -MakeIcon runs this again. Safe to repeat: it replaces only its own icon.

  Name      "OLYMPUS PC" (Windows names ignore case, so a plain "OLYMPUS" would overwrite the "Olympus" site icon that
            scripts\make_shortcuts.ps1 makes, and that script would take it back after the next update)
  Target    tools\bat\OLYMPUS.bat, working folder = the bot folder, opens maximized
  Picture   the PC page icon (tools\web_public\pc\icon-512.png) turned into %LOCALAPPDATA%\Olympus\olympus_pc.ico (256 px, the
            PNG kept inside the .ico); if that cannot be made, a built-in Windows icon (shell32.dll)
Nothing else is touched: no other icon, no .bat file and no bot file is changed, moved or deleted.

  powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\olympus_shortcut.ps1           make the icon
  ... -DryRun    say what it would make, change nothing
Tests: tests\test_olympus_menu.py (static).
#>
param([switch]$DryRun)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Name = 'OLYMPUS PC'
$Target = Join-Path $Root 'tools\bat\OLYMPUS.bat'
$Png = Join-Path $Root 'tools\web_public\pc\icon-512.png'
$Fallback = (Join-Path $env:SystemRoot 'System32\shell32.dll') + ',15'

if (-not (Test-Path -LiteralPath $Target)) {
    Write-Host '  [FIX] tools\bat\OLYMPUS.bat is not in this bot folder yet: double-click UPDATE.bat first, then this again.' -ForegroundColor Red
    exit 1
}
$Desktop = [Environment]::GetFolderPath('Desktop')      # follows a OneDrive-moved Desktop
if (-not $Desktop -or -not (Test-Path -LiteralPath $Desktop)) {
    Write-Host '  [FIX] Windows did not say where the Desktop is. Tell Claude.' -ForegroundColor Red
    exit 1
}
$Lnk = Join-Path $Desktop ($Name + '.lnk')
$Ico = $null
if ($env:LOCALAPPDATA) { $Ico = Join-Path (Join-Path $env:LOCALAPPDATA 'Olympus') 'olympus_pc.ico' }

if ($DryRun) {
    Write-Host "  would make $Lnk -> $Target"
    Write-Host "  picture: $Ico (from $Png), else $Fallback"
    exit 0
}

# the picture: PNG -> a 256 px PNG inside a one-image .ico (Windows Vista and later read that)
$IconLocation = $Fallback
if ($Ico -and (Test-Path -LiteralPath $Png)) {
    try {
        Add-Type -AssemblyName System.Drawing
        $src = [System.Drawing.Image]::FromFile($Png)
        $bmp = New-Object System.Drawing.Bitmap 256, 256
        $g = [System.Drawing.Graphics]::FromImage($bmp)
        $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.DrawImage($src, 0, 0, 256, 256)
        $g.Dispose()
        $src.Dispose()
        $ms = New-Object System.IO.MemoryStream
        $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
        $bytes = $ms.ToArray()
        $ms.Dispose()
        $null = New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Ico)
        $fs = [System.IO.File]::Create($Ico)
        $bw = New-Object System.IO.BinaryWriter($fs)
        $bw.Write([UInt16]0)                 # reserved
        $bw.Write([UInt16]1)                 # 1 = icon
        $bw.Write([UInt16]1)                 # one image
        $bw.Write([Byte]0)                   # width 0 = 256
        $bw.Write([Byte]0)                   # height 0 = 256
        $bw.Write([Byte]0)                   # no palette
        $bw.Write([Byte]0)                   # reserved
        $bw.Write([UInt16]1)                 # planes
        $bw.Write([UInt16]32)                # bits per pixel
        $bw.Write([UInt32]$bytes.Length)     # image size
        $bw.Write([UInt32]22)                # image offset (6 + 16)
        $bw.Write($bytes)
        $bw.Close()
        $IconLocation = $Ico + ',0'
    }
    catch {
        Write-Host '  [..] The picture could not be made; the icon uses a built-in Windows picture.' -ForegroundColor DarkGray
        $IconLocation = $Fallback
    }
}

try {
    $shell = New-Object -ComObject WScript.Shell
    $s = $shell.CreateShortcut($Lnk)
    $s.TargetPath = $Target
    $s.WorkingDirectory = $Root
    $s.IconLocation = $IconLocation
    $s.WindowStyle = 3                       # maximized
    $s.Description = 'OLYMPUS: 5 big buttons for this PC (trading on, pause, check and fix, send data, help) + More'
    $s.Save()
}
catch {
    Write-Host '  [FIX] Windows did not make the icon. Take a photo of this window and send it to Claude.' -ForegroundColor Red
    exit 1
}
Write-Host "  [OK]  The $Name icon is on the Desktop. Double-click it any time." -ForegroundColor Green
exit 0
