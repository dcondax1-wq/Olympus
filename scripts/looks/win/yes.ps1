<#
The one thing that needs the Windows Yes. Started by Olympus Looks (src/Desk.cs), never by hand.
-On: no little arrows on shortcut logos (one value in the registry), and the right for him to change the shared shortcuts on the desktop, so a new look never asks again.
-Off: both back to how they were. Reads yes.json: who he is (Windows' own id for the account), the shared shortcuts, the old arrow value.
#>
param([switch]$On, [switch]$Off, [string]$Dir)
$ErrorActionPreference = 'Stop'
try {
    $j = Get-Content -LiteralPath (Join-Path $Dir 'yes.json') -Raw -Encoding UTF8 | ConvertFrom-Json; $k = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Icons'; $pub = [Environment]::GetFolderPath('CommonDesktopDirectory')
    if ($On) { if (-not (Test-Path -LiteralPath $k)) { New-Item -Path $k -Force | Out-Null }; New-ItemProperty -LiteralPath $k -Name '29' -Value ($j.blank + ',0') -PropertyType String -Force | Out-Null }
    if ($Off -and $j.arrow) { if ($j.arrow -eq 'none') { Remove-ItemProperty -LiteralPath $k -Name '29' -Force -ErrorAction SilentlyContinue } else { Set-ItemProperty -LiteralPath $k -Name '29' -Value $j.arrow } }
    foreach ($f in @($j.files)) {       # only shortcuts that lie directly on the shared desktop
        if (-not $f -or (Split-Path -Parent $f) -ne $pub -or $f -notmatch '(?i)\.(lnk|url)$' -or -not (Test-Path -LiteralPath $f)) { continue }
        if ($On) { & icacls.exe $f /grant ('*' + $j.sid + ':(M)') /q | Out-Null } else { & icacls.exe $f /remove:g ('*' + $j.sid) /q | Out-Null }
    }
    if ($Off) { foreach ($b in @($j.back)) { if ($b -and (Split-Path -Parent $b.file) -eq $pub -and $b.file -match '(?i)\.(lnk|url)$' -and (Test-Path -LiteralPath $b.file) -and (Test-Path -LiteralPath $b.bak)) { Copy-Item -LiteralPath $b.bak -Destination $b.file -Force } } }
    exit 0
} catch { exit 1 }
