<#
THE FIVE LOOKS ON THE PC (2027-01-02). One line for the owner, in PowerShell:
  irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/looks/win/go.ps1 | iex
It fetches the source (this folder) and the pictures, films and logos, builds one small program with Windows' own compiler on this PC, and starts it.
Everything lives in %LOCALAPPDATA%\Olympus\looks. Nothing of his is deleted, every change is saved first, one click in "Olympus Looks" puts the old
desktop back. Safe to run again. NinjaTrader open in market hours = nothing is changed. Tests set LE_LOOKS_SRC / LE_LOOKS_FILES (address or folder).
#>
$Files = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/looks-files/win/'          # where the pictures, films and logos are
$Src = 'https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/looks/win/'
$First = 'blackout'                                                                         # the look on the first install
function Install-Looks {
    $ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
    if ($env:LE_LOOKS_FILES) { $Files = $env:LE_LOOKS_FILES }; if ($env:LE_LOOKS_SRC) { $Src = $env:LE_LOOKS_SRC }; if ($env:LE_LOOKS_FIRST) { $First = $env:LE_LOOKS_FIRST }
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
    Write-Host ''; Write-Host '  Your five new desktops. About two minutes. The screen blinks once.' -ForegroundColor Cyan
    $e = [TimeZoneInfo]::ConvertTimeFromUtc([DateTime]::UtcNow, [TimeZoneInfo]::FindSystemTimeZoneById('Eastern Standard Time')); if ($env:LE_LOOKS_ET) { $e = [DateTime]::Parse($env:LE_LOOKS_ET) }; $m = $e.Hour * 60 + $e.Minute
    if ([string]$e.DayOfWeek -notmatch '^S' -and $m -ge 75 -and $m -lt 965 -and @(Get-Process -Name 'NinjaTrader*' -ErrorAction SilentlyContinue).Count) { Write-Host '  NinjaTrader is open in market hours, so nothing was changed. Do this again after 4:05 PM New York time.' -ForegroundColor Red; Start-Sleep -Seconds 8; return }
    $d = Join-Path $env:LOCALAPPDATA 'Olympus\looks'; $fd = Join-Path $d 'files'; $sd = Join-Path $d 'src'; $exe = Join-Path $d 'OlympusLooks.exe'
    foreach ($p in @($fd, $sd)) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
    function Fetch([string]$From, [string]$Name, [string]$To) {
        if ($From -notmatch '^https?:') { Copy-Item -LiteralPath (Join-Path $From $Name.Replace('/', '\')) -Destination $To -Force; return }
        for ($i = 1; ; $i++) { try { Invoke-WebRequest -UseBasicParsing -Uri ($From + $Name) -OutFile $To; return } catch { if ($i -ge 5) { throw }; Start-Sleep -Seconds (2 * $i) } }          # GitHub answers "503" now and then
    }
    try {
        Write-Host '  1 of 3  Pictures, films and logos'
        Fetch $Files 'files.json' (Join-Path $fd 'files.new'); $want = @((Get-Content -LiteralPath (Join-Path $fd 'files.new') -Raw -Encoding UTF8 | ConvertFrom-Json).files); $fresh = @()
        $wide = [int](@(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | ForEach-Object { $_.CurrentHorizontalResolution }) | Measure-Object -Maximum).Maximum; if ($wide -le 2000) { $want = @($want | Where-Object { $_.name -notmatch '-2880\.mp4$' }) }          # the sharper films only for a sharper screen
        foreach ($f in $want) {
            $to = Join-Path $fd $f.name; if ((Test-Path -LiteralPath $to) -and (Get-Item -LiteralPath $to).Length -eq $f.size -and (Get-FileHash -LiteralPath $to -Algorithm SHA256).Hash -eq $f.sha256) { continue }
            Fetch $Files $f.name ($to + '.part'); if ((Get-FileHash -LiteralPath ($to + '.part') -Algorithm SHA256).Hash -ne $f.sha256) { throw ('The file ' + $f.name + ' did not arrive whole.') }; $fresh += $f.name
        }
        Write-Host '  2 of 3  Building the program on this PC'
        $cs = @('Native', 'Film', 'Look', 'Facts', 'Scene', 'Names', 'Icons', 'Desk', 'Dock', 'Picker', 'App'); foreach ($n in $cs) { Fetch $Src ('src/' + $n + '.cs') (Join-Path $sd ($n + '.cs')) }; foreach ($n in @('looks.manifest', 'yes.ps1')) { Fetch $Src $n (Join-Path $sd $n) }
        $fw = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'; $wpf = Join-Path $fw 'WPF'; $new = Join-Path $d 'new.exe'
        $a = @('/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/unsafe', '/warn:0', ('/win32manifest:' + (Join-Path $sd 'looks.manifest')), ('/out:' + $new)); foreach ($r in @('PresentationCore', 'PresentationFramework', 'WindowsBase')) { $a += '/r:' + (Join-Path $wpf ($r + '.dll')) }; $a += @('/r:System.Xaml.dll', '/r:System.Drawing.dll'); foreach ($n in $cs) { $a += (Join-Path $sd ($n + '.cs')) }
        $ErrorActionPreference = 'Continue'; $o = & (Join-Path $fw 'csc.exe') $a 2>&1 | Out-String; $ErrorActionPreference = 'Stop'; if ($LASTEXITCODE -or -not (Test-Path -LiteralPath $new)) { throw ('The program could not be built. ' + $o) }
    } catch { Write-Host ('  It did not work: ' + $_.Exception.Message) -ForegroundColor Red; Write-Host '  Nothing was changed. Wait a minute, then paste the line again.' -ForegroundColor Red; Start-Sleep -Seconds 8; return }
    # the running copy steps aside, then the new files take their places
    if (Test-Path -LiteralPath $exe) { $q = Start-Process -FilePath $exe -ArgumentList '--quit' -PassThru; [void]$q.WaitForExit(15000); Start-Sleep -Milliseconds 800 }; Get-Process -Name 'OlympusLooks' -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 300
    foreach ($n in $fresh) { Move-Item -LiteralPath (Join-Path $fd ($n + '.part')) -Destination (Join-Path $fd $n) -Force }
    foreach ($f in $want) { if ($f.name -match '\.zip$') { $t = Join-Path $fd ($f.name -replace '\.zip$', '' -replace '^icons-', 'icons\'); if ($fresh -contains $f.name -or -not (Test-Path -LiteralPath $t)) { New-Item -ItemType Directory -Path $t -Force | Out-Null; Expand-Archive -LiteralPath (Join-Path $fd $f.name) -DestinationPath $t -Force } } }
    Move-Item -LiteralPath (Join-Path $fd 'files.new') -Destination (Join-Path $fd 'files.json') -Force; Move-Item -LiteralPath (Join-Path $d 'new.exe') -Destination $exe -Force
    Write-Host '  3 of 3  Dressing your desktop'          # (-Wait would also wait for the program it starts, which never ends)
    Remove-Item -LiteralPath (Join-Path $d 'said.txt') -Force -ErrorAction SilentlyContinue; $p = Start-Process -FilePath $exe -ArgumentList '--install', $First -PassThru; [void]$p.WaitForExit(300000); $said = Join-Path $d 'said.txt'
    if (-not (Test-Path -LiteralPath $said)) { Write-Host '  The program did not start. Nothing was changed. Send Claude a photo of this.' -ForegroundColor Red; Start-Sleep -Seconds 12; return }
    foreach ($l in @(Get-Content -LiteralPath $said -Encoding UTF8)) { Write-Host ('  ' + $l) }
    Write-Host ''; Write-Host '  Done. Change the look with Ctrl + Alt + L, or right-click the dock.' -ForegroundColor Green; Start-Sleep -Seconds 3
}
Install-Looks
