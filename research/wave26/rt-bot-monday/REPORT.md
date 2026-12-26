# Red team: Monday's bot (12-26 evening)

Simulation only. Nothing was armed, sent or changed on the PC.

## `night-1226-bot-monday` (9403d8b0): FIX FIRST. The fixes are on this branch

| # | Exact input | What happened | Cost if it happens | Now |
|---|---|---|---|---|
| 1 | One account's keep-alive check raises (tried in six places), or one row of `keepalive_state.json` is `null` | **0 of 5 accounts kept alive.** With the `null` row, or an error in the stand-down or plan step, he was not told either | All five accounts miss Monday. For ATLAS and one Rapid, Monday is MFFU's last day | 4 of 5 traded and he is told about the fifth; 5 of 5 with the `null` row |
| 2 | Trading off, and any of the 50K's own guards raises (here: a damaged ledger row) | **The 50K's entry goes out.** The other four gates held | One LIT trade at full size on the 50K | Blocked |
| 3 | The pause file is lost AND `trading_off.json` is cut, zero bytes or saved by Notepad (BOM) | Trading is on, silently | All five accounts can trade | Off, keep-alive still allowed |
| 4 | Trading resumed, then paused again to Jan 5, then the pause file is lost | Trading is on: the old resume still counted | Same | Off |
| 5 | The PC clock falls behind 12-22 (dead battery after a power cut) and the pause file is lost | The pause does not hold (the bot's clock check is a second net, not tested here) | Same | Off |
| 6 | Pause file with a 400-digit time | The check raises and the entry is let through | Same, very unlikely | Off |
| 7 | He resumes while the pause file is locked, or `data/` cannot be written | Locked: the command broke without an answer. Not writable: the answer was "no pause was running" while trading stayed off | Missed trades | Tried 4 times, then "the pause is NOT lifted" |

**Decision for the lead, not changed:** on **Tue Jan 5 at 00:00 ET both pauses end by themselves**, so strategies may trade that night with no word from him. The brief says only his own words turn trading back on. Renew both dates before Mon Jan 4, or get his word.

**The rehearsal's "0 strategy trades" proves nothing.** It polls every 5 minutes before 15:25, and its control with no pause also takes 0. `gates.py` puts an entry to the real gate of all five accounts instead: without a pause it goes out, with trading off it is blocked.

**A pause from the PC dashboard always blocks the keep-alive** (it never sends the keep-alive flag). So does a phone pause without that flag. Do not use either on Monday before 15:50. This was so before the branch.

**Changed on purpose:** the branch's own test said an unreadable `trading_off.json` must not block. I turned that around: unreadable = off. His resume still lifts it.

Held: pause file missing, UTF-16, a folder in its place, NaN, BOM; the last second of Jan 4; the keep-alive's file lost with a trade open, between trades and after the last one (exactly one trade per account each time).

## `night-1226-q-engine` (05e81c18): FIX FIRST, one hole. Lands after Mon 12-28 16:10 ET

| Exact input | What happened | Cost | Fix |
|---|---|---|---|
| **Stop** pressed while START is still building the accounts | He is told "stopped", the bot runs on and traded (4 accounts in one run, 1 in the other) | Trades he believes are off | `q-engine.patch`: the start gives up and says it is NOT running |
| **Kill** pressed in the same moment | Told "stopped", but the bot kept running; the kill flag did block every order | None seen | Same patch |

Held: its own 84 checks, before and after the patch; no two locks taken in opposite order over a day with a kill and a flatten from a second thread; a broken guard cannot pass the pause there (the same fix, one level up, so both can land).

## Not tested
Real Windows file locks, a real NinjaTrader, the updater replacing files under a running bot (I only read that it refuses 01:50-16:00 ET on weekdays), a renamed `data/` folder, Windows path case.

All 39 rehearsal scenarios still end as they should with the patches in. Also passed: trading_off, extra_guards, guards, keepalive (124), keepalive_pause (34), entry_pause_view, remote_ctl (79).

Rerun: `pause_attack.py`, `attack.py`, `gates.py [repo]`, `start_stop.py <q-engine repo>`, `python -X utf8 -m tests.test_w26_rt_bot_monday`.
