<#
Removes the "LiquidityEngine" scheduled task created by install_autostart.ps1. Does not stop a running server
(use stop_bot.ps1 for that).   -DryRun prints what would be removed.
#>
param([switch]$DryRun)

$ErrorActionPreference = 'Stop'
$TaskName = 'LiquidityEngine'
$t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (-not $t) { Write-Host "Task $TaskName is not installed; nothing to do"; exit 0 }
$acts = ($t.Actions | ForEach-Object { "$($_.Execute) $($_.Arguments)" }) -join ' | '
if ($DryRun) {
    Write-Host "DRY RUN - would remove task $TaskName (state $($t.State)): $acts"
    exit 0
}
try { Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction Stop }
catch { Write-Host "[FIX] Windows did not remove the task ${TaskName}: open PowerShell as Administrator and run this again ($($_.Exception.Message))"; exit 1 }
Write-Host "REMOVED scheduled task $TaskName ($acts)"
Write-Host "A server already running keeps running; stop it with scripts\stop_bot.ps1"
