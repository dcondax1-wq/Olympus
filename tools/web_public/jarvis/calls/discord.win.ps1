# JARVIS and Discord on a Windows PC (PowerShell 5.1, no admin). Fixed text; what changes comes as JSON in the environment value OLY_G, never into this text.
# in   { job: "call" | "video" | "open" | "hangup" | "answer" | "decline" | "mute" | "deafen", url, find, expect: [names], anyway, keys: { call, ... }, buttons: { call: [...], hangup: [...] }, wait: { ... } }
# out  one line of JSON { ok, state, why, title }    state: open | rings | pressed | over       why: address | app | front | who | busy | nobutton | failed
# No login, no password, no typed message: a key goes down only while Discord is in front and its title names the right person.
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; [Console]::OutputEncoding = New-Object Text.UTF8Encoding $false
function Out-Say([hashtable]$O) { Write-Output (ConvertTo-Json $O -Compress) }
function Get-Plain([string]$S) { return ([regex]::Replace($S.Normalize([Text.NormalizationForm]::FormKC).ToLowerInvariant(), '[^\p{L}\p{N}]+', '')) }
# "(3) @Nova_7 - Discord", "Discord | @Nova_7" -> Nova_7
function Get-Bare([string]$T) {
    $T = $T -replace '^[\s\u2022*]*(?:\(\d+\+?\)\s*)?', ''; $T = $T -replace '\s*[-|\u2013]\s*Discord(?: PTB| Canary)?\s*$', ''; $T = $T -replace '^Discord(?: PTB| Canary)?\s*[|\u2013-]\s*', ''
    $T = $T -replace '^[\s\u2022]*(?:\(\d+\+?\)\s*)?@?', ''; $T = $T -replace '^Discord(?: PTB| Canary)?(?: Updater)?$', ''; return $T.Trim()
}
# "ctrl+shift+m" -> what SendKeys understands
function Get-Keys([string]$K) {
    $p = $K.ToLowerInvariant().Split('+'); $key = $p[$p.Length - 1]; $m = ''
    foreach ($x in $p[0..([Math]::Max(0, $p.Length - 2))]) { if ($p.Length -gt 1) { switch ($x) { 'ctrl' { $m += '^' } 'shift' { $m += '+' } 'alt' { $m += '%' } } } }
    switch ($key) { 'enter' { return $m + '{ENTER}' } 'esc' { return $m + '{ESC}' } default { if ($key -match '^[a-z0-9'']$') { return $m + $key } return $m + '{' + $key + '}' } }
}
function Initialize-Hands {
    Add-Type -AssemblyName System.Windows.Forms, UIAutomationClient, UIAutomationTypes
    Add-Type -Namespace Oly -Name Win -MemberDefinition '[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n); [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);'
}
function Get-App { return (Get-Process -Name 'Discord', 'DiscordPTB', 'DiscordCanary' -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero -and $_.MainWindowTitle -notmatch 'Updater' } | Select-Object -First 1) }
function Test-Door { foreach ($r in 'HKCU:\Software\Classes\discord\shell\open\command', 'HKLM:\Software\Classes\discord\shell\open\command') { if (Test-Path -LiteralPath $r) { return $true } } return $false }
function Open-Door([string]$U) { Start-Process -FilePath $U }
function Test-Front($P) { return ([Oly.Win]::GetForegroundWindow() -eq $P.MainWindowHandle) }
function Set-Front($P) { if ([Oly.Win]::IsIconic($P.MainWindowHandle)) { [void][Oly.Win]::ShowWindow($P.MainWindowHandle, 9) }; [void][Oly.Win]::SetForegroundWindow($P.MainWindowHandle); if (-not (Test-Front $P)) { try { [void](New-Object -ComObject WScript.Shell).AppActivate($P.Id) } catch { } } }
function Send-Keys([string]$K) { [System.Windows.Forms.SendKeys]::SendWait($K) }
function Get-Button($P, $Names) {
    if (-not $Names) { return $null }
    try {
        $A = [System.Windows.Automation.AutomationElement]; $root = $A::FromHandle($P.MainWindowHandle)
        foreach ($n in $Names) {
            $c = New-Object System.Windows.Automation.AndCondition((New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)), (New-Object System.Windows.Automation.PropertyCondition($A::NameProperty, [string]$n, [System.Windows.Automation.PropertyConditionFlags]::IgnoreCase)))
            $b = $root.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $c); if ($b) { return $b }
        }
    } catch { }
    return $null
}
function Push-Button($B) { $B.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() }

function Invoke-Discord($G) {
    $W = @{ start = 25000; chat = 9000; still = 500; rings = 6000 }; if ($G.wait) { foreach ($x in $G.wait.PSObject.Properties) { $W[$x.Name] = [int]$x.Value } }
    $job = [string]$G.job; $url = [string]$G.url; $find = [string]$G.find; $chat = $job -match '^(?:call|video|open)$'; $rings = $job -match '^(?:call|video)$'
    if ($job -notmatch '^(?:call|video|open|hangup|answer|decline|mute|deafen)$') { return @{ ok = $false; why = 'address' } }
    if ($url -and $url -cnotmatch '^discord://-/channels/@me/[0-9]{15,22}\z') { return @{ ok = $false; why = 'address' } }
    if ($find -and $find -cnotmatch '^[\w.# -]{2,40}\z') { return @{ ok = $false; why = 'address' } }
    if ($chat -and -not $url -and -not $find) { return @{ ok = $false; why = 'address' } }
    $want = @($G.expect | Where-Object { $_ } | ForEach-Object { Get-Plain ([string]$_) } | Where-Object { $_ }); $key = ''; $names = @(); $hang = @()
    if ($G.keys) { $key = [string]$G.keys.$job }; if ($G.buttons) { $names = @($G.buttons.$job | Where-Object { $_ }); $hang = @($G.buttons.hangup | Where-Object { $_ }) }
    Initialize-Hands; $p = Get-App; $had = [bool]$p; $limit = $W.start; if ($had) { $limit = $W.chat }
    if (-not $chat -and -not $p) { return @{ ok = $false; why = 'app' } }
    if ($chat -and (-not $p -or $url)) { if (-not (Test-Door)) { return @{ ok = $false; why = 'app' } }; $to = $url; if (-not $to) { $to = 'discord://-/channels/@me' }; Open-Door $to }
    $clock = [Diagnostics.Stopwatch]::StartNew(); $t = ''
    while ($clock.ElapsedMilliseconds -lt $limit) { $p = Get-App; if ($p) { if (Test-Front $p) { break }; Set-Front $p }; Start-Sleep -Milliseconds 200 }
    if (-not $p) { return @{ ok = $false; why = 'app' } }; if (-not (Test-Front $p)) { return @{ ok = $false; why = 'front' } }; if (-not $had) { Start-Sleep -Milliseconds 1500 }
    if ($chat) {
        if (-not $url) {
            Send-Keys '^k'; Start-Sleep -Milliseconds 350; if (-not (Test-Front (Get-App))) { return @{ ok = $false; why = 'front' } }
            Send-Keys ('@' + $find); Start-Sleep -Milliseconds 900; if (-not (Test-Front (Get-App))) { return @{ ok = $false; why = 'front' } }; Send-Keys '{ENTER}'
        }
        $clock.Restart(); $same = 0          # the title has to name him and stand still
        while ($clock.ElapsedMilliseconds -lt ($limit / 2)) {
            $p = Get-App; $n = ''; if ($p) { $n = Get-Bare $p.MainWindowTitle }
            if ($n -and $n -ceq $t) { $same += 150; if ($same -ge $W.still -and (-not $want.Count -or $want -ccontains (Get-Plain $n))) { break } } else { $t = $n; $same = 0 }
            Start-Sleep -Milliseconds 150
        }
        if ($job -eq 'open') { return @{ ok = $true; state = 'open'; title = $t } }
        if (-not ($want -ccontains (Get-Plain $t)) -and -not ($G.anyway -eq $true -and $url)) { return @{ ok = $false; why = 'who'; title = $t } }
    }
    if ($rings -and (Get-Button $p $hang)) { return @{ ok = $false; why = 'busy'; title = $t } }
    $p = Get-App; if (-not $p -or -not (Test-Front $p)) { return @{ ok = $false; why = 'front' } }          # the last look, right before the key
    if ($chat) { $n = Get-Bare $p.MainWindowTitle; if ($n -cne $t) { return @{ ok = $false; why = 'who'; title = $n } } }
    if (-not $rings) {
        if ($key) { Send-Keys (Get-Keys $key); return @{ ok = $true; state = 'pressed' } }
        $b = Get-Button $p $names; if (-not $b) { return @{ ok = $false; why = 'nobutton' } }; Push-Button $b; return @{ ok = $true; state = 'over' }
    }
    for ($try = 0; $try -lt 2; $try++) {          # once with the key; once with the phone button itself, only if it still says "start", so nobody is rung twice
        if ($try -eq 0) { if (-not $key) { continue }; Send-Keys (Get-Keys $key) }
        else { $p = Get-App; if (-not $p -or -not (Test-Front $p) -or (Get-Bare $p.MainWindowTitle) -cne $t) { break }; $b = Get-Button $p $names; if (-not $b) { break }; Push-Button $b }
        $clock.Restart(); while ($clock.ElapsedMilliseconds -lt $W.rings) { Start-Sleep -Milliseconds 400; $p = Get-App; if ($p -and (Get-Button $p $hang)) { return @{ ok = $true; state = 'rings'; title = $t } } }
    }
    if (-not $key -and $try -lt 2) { return @{ ok = $false; why = 'nobutton'; title = $t } }
    return @{ ok = $true; state = 'pressed'; title = $t }
}
if (-not $env:OLY_TEST_CALLS) { try { Out-Say (Invoke-Discord (ConvertFrom-Json $env:OLY_G)) } catch { Out-Say @{ ok = $false; why = 'failed'; note = ([string]$_).Substring(0, [Math]::Min(120, ([string]$_).Length)) } } }
