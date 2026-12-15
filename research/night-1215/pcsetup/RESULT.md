# night-1215 pcsetup: one double-click that makes the Windows PC trading-proof

Branch `night-1215-pcsetup`. Paper only: nothing here arms, trades, or touches live_model*.json / live config.

## What changed
| File | What |
|---|---|
| `tools/pc_setup.py` (new) | The fixer. Reads the PC, makes a plan, fixes what is safe, prints a checklist ([DONE] / [OK] / [LATER] / [YOU] / [FIX]), pushes the same short list to the owner's private ntfy topic (`engine/alert_bus.send_ntfy`), then runs the read-only audit and saves `logs/argus/win_audit.json` so the next 15-min PC report carries it to the cloud (`reporter.ag.w`). `--check` = plan only, `--undo` = put every value back. |
| `tools/bat/PC_SETUP.bat` (new) | The double-click. Self-elevates (`fltmc` check, then `Start-Process -Verb RunAs`), prefers `.venv\Scripts\python.exe`, ASCII + CRLF, LE_HOME header. TRADE HOME M -> 47. |
| `tools/win_audit.py` | 2 new read-only checks: `usb` (USB selective suspend, AC) and `ntauto` (NinjaTrader 'Connect on startup' via `engine/pc_checklist.nt_autoconnect`). The cloud now sees them in the "w" line. |
| `engine/trade_home.py` | One menu line: M -> 47 PC setup. |
| `docs/PC_SETUP.md` (new), `docs/BAT_FILES.md` | Owner-facing table of fixed vs hand steps; the bat listed. |
| `tests/test_pc_setup.py` (new, 53 checks), `tests/test_win_audit.py`, `tests/test_bat_menu.py`, `tests/run_area.py` | New suite in area pc; audit now 8 checks; tools/bat count 49; M -> 46 test no longer assumes it is the last entry. |

## What it fixes (each idempotent; the old value saved first, first-seen wins, `--undo` restores)
- Plugged-in (AC only, battery untouched) on the current plan: never sleep, never hibernate, disk never sleeps, USB selective suspend off, Wi-Fi adapter full power.
- Windows Update: active hours 01:00-19:00 ET converted to the PC's own clock (max 18 h; tested NY/Chicago/LA/India, summer and winter), auto-adjust off, policy SetActiveHours + NoAutoRebootWithLoggedOnUsers=1.
- Network adapter "Allow the computer to turn off this device" -> Disabled on every physical adapter. Can blink the network, so ONLY outside weekday 01:50-16:00 ET and only when `engine.autoupdate.files_flat_reason` says flat (fails closed); otherwise [LATER].
- NinjaTrader 'Connect on startup' in `config.xml`: ONLY with NinjaTrader closed (checked again right before the write), dated `.pcsetup-<date>.bak` first, a text edit of just `false`->`true` (every other byte kept, BOM kept), only for connections with a real name (never Simulation / Playback / Replay), valid XML before and after, aborts if a comment confuses the count.
- NinjaTrader folder in OneDrive: pinned (existing `scripts/nt_off_onedrive.ps1`, no move).

## Hand steps it prints (with the clicks)
Wi-Fi only -> plug a cable; Windows waiting to restart -> restart Saturday; auto sign-in -> Autologon once; NinjaTrader open or file silent -> the 1-minute tick; OneDrive move -> NT_OFF_ONEDRIVE.bat Y; bot folder in OneDrive -> MOVE_BOT.bat.

## Tests
- `tests.test_pc_setup` 53/53 (fake Windows: powercfg / reg / PowerShell / tasklist; apply, 2nd run issues zero set-commands, undo, main end to end, static: never arms / kills / deletes, AC only).
- `tests.test_win_audit` 45/45, `tests.test_argus` 134/134, `tests.test_bat_shortcuts` 8/8.
- `tests.test_bat_menu` 17/18: the 1 FAIL (part d, old top-folder bat names in nocmd.py / web_public etc.) fails the same on the clean tree, none of it mine.
- `tests/smoke.py` 10/11: `test_atlas_deep` fails the same on the clean tree (ATLAS sizer, not this lane).
- `run_area.py pc`: see the bottom line below.

## Risks / for the lead
1. **NinjaTrader's key name is not verified on a real PC.** It uses the same tag names `engine/pc_checklist` already reads (ConnectOnStartup / IsConnectOnStartup / AutoConnect / ConnectAtStartup). If NT8 stores it elsewhere, the fixer edits nothing and prints the hand tick: safe, just not automatic. Worth one look at the owner's real `Documents\NinjaTrader 8\config.xml` (via the PC report) before relying on it.
2. Setting the Policies\WindowsUpdate keys makes Settings show "Some settings are managed by your organization". Harmless; `--undo` removes them.
3. `Set-NetAdapterPowerManagement` is refused by some drivers: it then prints the Device Manager step ([FIX]).
4. Merge note: `engine/trade_home.py` MORE_TOOLS and `tests/test_bat_menu.py` (bat count 49) may clash if another helper also adds a bat tonight.
5. Never run on a real Windows PC here (no Windows in the cloud); `tests.test_win_scripts` not run (Windows-only).
