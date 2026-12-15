# PC SETUP: one double-click, trading-proof PC

`tools\bat\PC_SETUP.bat` (TRADE HOME M -> 47). Windows asks once for Administrator: click **Yes**. Safe to run twice.
Never arms live, never places an order, never starts or stops the bot or NinjaTrader, never deletes a NinjaTrader file.

| What | Fixed by itself | When it waits | Your hand step |
|---|---|---|---|
| Sleep / hibernate / disk sleep (plugged in) | yes, set to never | - | - |
| USB selective suspend, Wi-Fi power saving (plugged in) | yes, off | - | - |
| Windows Update restarts | active hours 01:00-19:00 ET (in the PC's clock), auto-adjust off, no restart while signed in | - | restart yourself on Saturday when Windows waits |
| Network adapter "turn off to save power" | yes, off on every physical adapter | weekday 01:50-16:00 ET, or a trade may be open (it can blink the network) | Device Manager, only if Windows refuses |
| Wi-Fi only | - | - | plug in a network cable |
| NinjaTrader "Connect on startup" | yes, in its `config.xml`, only for real connections (never Simulation/Playback), dated backup first | NinjaTrader open: file left alone | Connections > Configure > your MFFU connection > tick it, when the file does not say |
| NinjaTrader folder in OneDrive | pinned "always keep on this device" | - | `NT_OFF_ONEDRIVE.bat`, Y, after 16:00 ET |
| Auto sign-in after a restart | - | - | Autologon, once (docs/PC_ALWAYS_ON.md) |

After it runs: the checklist prints, the same short list goes to your phone (private ntfy topic), and the read-only audit
(`tools/win_audit.py`, now also `usb` and `ntauto`) is saved, so the next 15-minute PC report tells the cloud
(`reporter.ag.w` = `ok` or the keys still needing a look).

- Plan only: `python -X utf8 tools/pc_setup.py --check`
- Put everything back: `python -X utf8 tools/pc_setup.py --undo` (old values in `logs/pc_setup/state.json`; NinjaTrader's file from its backup)
- Tests: `python -X utf8 -m tests.test_pc_setup` (fake Windows, never a real command)
