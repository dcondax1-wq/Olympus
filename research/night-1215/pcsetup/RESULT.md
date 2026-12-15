# night-1215 pcsetup: one double-click that makes the Windows PC trading-proof (+ ASCENDANCY s6 "Windows hardening")

Branch `night-1215-pcsetup`. Paper only: nothing here arms, trades, or touches live_model*.json / live config.

## What changed
| File | What |
|---|---|
| `tools/pc_setup.py` (new) | The fixer. Reads the PC, plans, fixes what is safe, prints a checklist ([DONE]/[OK]/[LATER]/[YOU]/[FIX]), saves `logs/pc_setup/report.json` (cloud report), pushes a short list + verdict to the owner's private ntfy topic. `--check`, `--explain` (purpose/verify/rollback per item), `--report` (read only), `--undo`. |
| `tools/pc_diag.py` (new) | Read-only diagnostics, ONE PowerShell call: System/Application critical+errors 7 days (+ those within 15 min of an ARGUS outage), Reliability Monitor crashes, the bot's scheduled-task history (last run/result/missed/logon type/restarts), SMART (health, temp, wear, uncorrected errors), drive space, CPU hogs (% of whole PC), memory pressure, antivirus state, internet route Wi-Fi vs cable, last boot; Python: OneDrive conflict copies, bot autostart. Counts/flags only, no message text, no paths/names. |
| `tools/bat/PC_SETUP.bat`, `tools/bat/UNDO_PC_SETUP.bat` (new) | Self-elevating double-clicks (`fltmc` check -> `Start-Process -Verb RunAs`), ASCII/CRLF, LE_HOME header. TRADE HOME M -> 47 / 48. |
| `tools/win_audit.py` | +2 read-only checks `usb`, `ntauto` (ARGUS "w" line now shows them). Its once-a-day off-hours run also refreshes the cloud report read-only (`pc_setup.report_only`, `LE_PC_DIAG=0` = off). |
| `engine/pc_dock.py` | The evening PC data pack carries `pc_audit.json.gz` (the report, <= 8 days old) to branch pc-data -> `python tools/pc_data.py`. |
| `engine/trade_home.py`, `docs/BAT_FILES.md`, `docs/PC_SETUP.md` (new) | Menu 47/48; owner doc with change / purpose / verify / rollback for every setting. |
| tests | `tests/test_pc_setup.py` (new, 87 checks, in area pc), `test_win_audit` (8 checks, M->46 not assumed last), `test_bat_menu` (50 files, allow-list). |

## Settings (each: change, purpose, verify, rollback in META + docs/PC_SETUP.md; old value saved first, first-seen wins)
- Fixed any time (never interrupt): AC sleep/hibernate/disk-sleep 0, USB selective suspend off, Wi-Fi full power; Windows Update
  active hours 01:00-19:00 ET in the PC's clock (covers trading + the 16:00-17:30 ET bot-update window; restarts land 19:00-01:00
  ET), auto-adjust off, NoAutoRebootWithLoggedOnUsers=1. Updates are NOT disabled. Defender exclusions for exactly the bot folder
  + NinjaTrader 8 (never disables protection; another AV = hand note).
- THE FLAT RULE: NIC power saving off, `w32tm /resync`, NinjaTrader 'Connect on startup' are REFUSED while a position may be
  open (`engine.autoupdate.files_flat_reason`, fails closed; a [STOP] banner), NIC/clock also weekdays 01:50-16:00 ET.
  'Connect on startup': config.xml text edit (false->true only), real connections only, NinjaTrader closed (re-checked
  right before the write), dated backup, valid XML before/after.
- Hand steps printed with clicks: cable if Wi-Fi only, BIOS "Restore on AC Power Loss" (instructions only), Autologon, restart
  on Saturday when Windows waits, clock source missing -> FIX_CLOCK.bat, NinjaTrader out of OneDrive.
- NinjaTrader out of OneDrive, the supported way (researched): NinjaTrader has no setting to move its folder (staff: always
  Windows Documents; registry moves not recommended). Supported = OneDrive > Manage back up > Documents off, with a USB backup
  first and a post-move check (rerun PC_SETUP: onedrive item OK). Never automatic. NT_OFF_ONEDRIVE's junction = workaround.
- Login/MFA: never stores a password, never bypasses a login; a broker code prompt stays the owner's.

## Tests
- `tests.test_pc_setup` 87/87 (fake Windows: apply, a 2nd run sends zero set-commands, undo incl. Defender + NT backup, flat
  rule sends no network/clock command, report scrubbed of tmp path / computer / user names, pc_diag on fixed JSON, pc_dock
  carries it, daily refresh read-only, --report changes nothing).
- `test_win_audit` 45/45, `test_argus` 134/134, `test_pc_dock` 43/43, `test_bat_shortcuts` 8/8.
- `test_bat_menu` 17/18 and smoke 10/11 (`test_atlas_deep`): the same failures on the clean tree, not this lane.
- `run_area.py pc`: many reds, all from this container (no fastapi / psutil / playwright) or other lanes (no_flash's git list,
  alert_audit LEAD_WIRES, deadman psutil); none name a file of this lane.

## Risks / for the lead
1. **NinjaTrader's 'Connect on startup' key is not verified on a real PC** (same tag names engine/pc_checklist reads). If NT8
   stores it elsewhere, nothing is edited and the 1-minute tick is printed: safe, just not automatic.
2. Policies\WindowsUpdate keys make Settings say "managed by your organization". Harmless; undo removes them.
3. pc_diag's PowerShell (Get-WinEvent + Win32_ReliabilityRecords) can take up to ~1-2 min; it runs inside the daily off-hours
   audit of the 15-min PC report task (10-min limit). Off switch: LE_PC_DIAG=0.
4. Merge clash risk: engine/trade_home.py MORE_TOOLS (47, 48), test_bat_menu count (50), engine/pc_dock.py build_day.
5. Never run on real Windows here; test_win_scripts not run (Windows-only, per rules).
