# PC SETUP: one double-click, trading-proof PC

**Do:** double-click `tools\bat\PC_SETUP.bat` (TRADE HOME M -> 47). Windows asks once for Administrator: click **Yes**.
**Undo:** `tools\bat\UNDO_PC_SETUP.bat` (M -> 48). Safe to run twice. Code: `tools/pc_setup.py`, diagnostics `tools/pc_diag.py`.

It never arms live, never places an order, never starts or stops the bot or NinjaTrader, never deletes a NinjaTrader file,
never turns Windows Update or the antivirus off, never bypasses a login.

**The flat rule:** network, clock and NinjaTrader changes are REFUSED while a position may be open (the bot's own flat
check, `engine.autoupdate.files_flat_reason`; unreadable = not flat). The network and clock ones also wait on weekdays
01:50-16:00 ET. Power, update and Defender settings never interrupt anything and go ahead any time.

## Every setting: change, purpose, verify, rollback

| Item | The change | Why | Verify by hand | Rollback |
|---|---|---|---|---|
| sleep | plugged in: never sleep | asleep = no bars, no trades | `powercfg /q SCHEME_CURRENT SUB_SLEEP STANDBYIDLE` -> AC index 0x0 | UNDO_PC_SETUP |
| hibernate | plugged in: never hibernate on a timer | hibernation stops NinjaTrader (the planned 16:35 ET hibernate after a flat day stays) | `... SUB_SLEEP HIBERNATEIDLE` -> 0x0 | UNDO_PC_SETUP |
| disk_sleep | plugged in: disk never sleeps | a sleeping disk stalls order-file writes | `... SUB_DISK DISKIDLE` -> 0x0 | UNDO_PC_SETUP |
| usb | USB selective suspend off (plugged in) | Windows can power down a USB network adapter | the USB setting's AC index 0x0 | UNDO_PC_SETUP |
| wifi_power | Wi-Fi adapter at full power | power saving adds lag and drops | the Wi-Fi setting's AC index 0x0 | UNDO_PC_SETUP |
| update | active hours 01:00-19:00 ET (in the PC's clock), auto-adjust off, no automatic restart while signed in. Updates still install | no restart in market hours or the 16:00-17:30 ET bot-update window; restarts land 19:00-01:00 ET or when you choose | Settings > Windows Update > Advanced options > Active hours | UNDO_PC_SETUP (policy keys removed) |
| nic | "Allow the computer to turn off this device" OFF, every physical adapter (flat + off-hours only) | adapter off = NinjaTrader disconnected | `Get-NetAdapterPowerManagement` -> Disabled | UNDO_PC_SETUP |
| wired | detects whether the internet route is Wi-Fi or a cable | a cable drops far less | report `diag.net.wifi` | - |
| defender | Defender exclusions for exactly two folders: the bot folder and Documents\NinjaTrader 8. Protection stays on | scanning every order-file write slows orders and can lock files | `(Get-MpPreference).ExclusionPath` | UNDO_PC_SETUP removes exactly those two |
| clock | `w32tm /resync` when >2 s off, unsynchronized or last sync >7 days (flat + off-hours only) | entries and bars are timed by the clock | `w32tm /query /status` | none needed |
| ntauto | NinjaTrader 'Connect on startup' ON in its config.xml, real connections only, NinjaTrader CLOSED + flat, dated backup first | a restarted NinjaTrader otherwise sits logged out | Connections > Configure: box ticked (his NinjaTrader has no such menu: see that it connects by itself after a reopen) | UNDO_PC_SETUP copies the backup back |
| onedrive | NinjaTrader 8 folder pinned "always keep on this device" | OneDrive can lock a file or make it cloud-only | solid green mark in Explorer | right-click > Free up space |
| onedrive_move | **hand step** (below) | NinjaTrader has no setting to move its files | Documents > Properties > Location is not under OneDrive | OneDrive > Manage back up > Documents on |
| signin | **hand step**: Autologon, once (docs/PC_ALWAYS_ON.md) | after a power cut / restart the bot starts only once Windows is signed in | restart: desktop with no password typed | Autologon > Disable |
| bios | **hand step**: BIOS "Restore on AC Power Loss" = Power On | the PC must switch itself on after a power cut | unplug / replug on a Saturday | set it back to Power Off |
| reboot | **hand step** when Windows waits to restart: restart on Saturday | a pending restart can still come at a bad time | report item gone | - |

## NinjaTrader out of OneDrive: the supported way

NinjaTrader always keeps its files in Windows' Documents folder; it has no setting to move them, and its staff advise
against registry tricks. The supported way is to stop OneDrive backing up Documents, so Documents (and NinjaTrader 8 in it)
goes back to the PC:

1. After 16:00 ET, every account flat, NinjaTrader closed (File > Exit). Copy `Documents\NinjaTrader 8` to a USB stick (backup).
2. OneDrive (cloud icon) > Settings > Sync and backup > Manage back up > turn **Documents** off > Stop backup.
3. Open NinjaTrader: workspaces, Connections and the chart templates must all be there. Then double-click PC_SETUP again:
   its `onedrive` item turns OK (that's the check after the move).

`tools\bat\NT_OFF_ONEDRIVE.bat` (pin, or a junction move with Y) remains for PCs where step 2 is not offered; the junction is a
workaround, not NinjaTrader-supported.

## Login, MFA, the desktop

The bot and NinjaTrader need a signed-in Windows desktop (NinjaTrader is a desktop app; the bot's task runs at logon,
interactive). PC_SETUP never stores a password and never bypasses a login. If the broker / NinjaTrader login asks for a
code (MFA), 'Connect on startup' cannot answer it: that login stays yours after a restart.

## What the cloud sees

- Every run (and once a day off-hours, read only): `logs/pc_setup/report.json`: every item above with its status, plus the
  diagnostics: System / Application critical + errors of 7 days (and which fell within 15 min of an ARGUS outage),
  Reliability Monitor crashes (NinjaTrader / python named), the bot's scheduled tasks (last run, result, missed runs, logon
  type, restarts), disk health (SMART: health, temperature, wear, uncorrected errors), drive space, CPU hogs, memory pressure,
  antivirus state, the internet route (Wi-Fi or cable), OneDrive conflict copies, the bot's autostart. No paths, no names.
- It rides the evening PC data pack (`pc_audit.json.gz` on branch pc-data: `python tools/pc_data.py`), the 15-minute PC
  report's ARGUS line (`w` = `ok` or the keys still needing a look, now incl. `usb` and `ntauto`), and the phone push.

- Plan only: `python -X utf8 tools/pc_setup.py --check --explain`; report only: `--report`
- Tests: `python -X utf8 -m tests.test_pc_setup` (fake Windows, never a real command)
