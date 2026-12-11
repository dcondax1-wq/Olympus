# wave1211 bot-errors: RESULT (verdict FIX)
1. Never-bought Rapid #3 slot: FIXED. The bot now refuses entries on an account NinjaTrader has never listed for 24 h (while it lists other real accounts) - no more orders into a slot that does not exist, no more phantom -$155 bookings. Tests 59/59 (exec_failures, incl. 5 new + 1 stale test fixed), NT selftest OK, lit_live --quick OK, smoke 11/11.
2. Live vs backtest Nov 1 - Dec 3: execution is clean. 10 live trades matched their backtest twin within $29 in total (live $3,322 vs twin $3,293: live was $29 BETTER).
3. Missed trades Nov 1 - Dec 1: 11 (prior audit): -$659 left on the table (Nov 27 torn state file -$605, Nov 3 not armed -$54), +$1,447 dodged by luck (PC off Nov 9-15). Every cause is fixed on pc. Dec 1-3: 0 new misses (Dec 1 09:04 and Dec 2 05:34 LIT were skipped by the one-position rule, as designed; those twins made -$408 and ~$0).
4. Wrong label: Dec 2 02:30 the ATLAS MACD combo trade on Zlarior 50K + 25K #2 (+$1,352) is shown as LIT. Fixed in code Dec 10 (night-pcfix, tests/test_combo_tag), reaches the PC in Friday's update; the 2 old rows stay labelled LIT (LIT's live record looks $1,352 better than it is).
5. Known reds (STATE line 37): 8 of 9 fixed (4 real page bugs incl. Moirai crashing since BLITZ was hidden, 5 stale tests); the privacy red does not reproduce (14/14, 6/6, 14/14).

## 1. Rapid #3 slot fix (engine/ninjatrader.py)
- Cause: `_account_not_listed` refused only an account NinjaTrader listed within 7 days and then lost. A Name that was NEVER
  listed (data/rapid3.json saved, account never bought) counted as "unknown" forever: every LIT/ATLAS entry on that slot went
  out, never filled, waited 45 s, and the lane booked its twin's loss (the phantom -$155 in STATE 'Waiting' item 5).
- Fix `_never_listed`: a fresh accounts.csv that lists other real (non-Sim) accounts but not this one starts a clock
  (`unlisted_since`, saved in the state file, so a restart does not reset it); after `nt_unlisted_block_h` (default 24, 0 = off)
  the entry is refused up front with a phone alert: "NinjaTrader has never listed the <slot> account in N h ... Remove the slot
  on /add-account/ (or fix its Name), or add it to LE_BarFeed's Accounts to write". The alert names no account id.
- Kept safe: a Rapid bought today trades the minute NinjaTrader connects it (24 h grace, and the clock clears on the first
  listing); a Sim-only, stale or missing list never blocks; any read error never blocks.
- Owner step still useful: remove the Rapid #3 slot on /add-account/ (then the lane does not even start).
- Tests (tests/test_exec_failures.py): e4 Sim-only list proves nothing; e5 first look still sends + starts clock; e6 25 h later,
  across a restart, refused, nothing sent, no account id in the text; e7 listed -> sends, clock clears; e8 off switch.
  Also h3 was a stale test since find-bot 2026-12-02 (a withdrawn entry blocks a 2nd entry for 45 s against a double size):
  the test now waits the 45 s. exec_failures 53/54 -> 59/59.

## 2. Live vs backtest, every trade Nov 1 - Dec 3 (match.json; rule in DESIGN.md)
Backtest = the identity-checked live simulators (collect_bt.py, data to 12-03, costs in). Live = trades.json src "live".
| When (ET) | Account | Live | Twin | Live $ | Twin $ at live risk | Diff | Verdict |
|---|---|---|---|---:|---:|---:|---|
| Fri Nov 6 04:00 | ATLAS funded | EMA SHORT stop -0.98R | EMA stop -1.13R | -$168.81 | -$195.14 | +$26 | match |
| Mon Nov 16 06:16 | Zlarior 50K | LIT LONG stop -1.01R | LIT stop -1.02R | -$129.40 | -$130.52 | +$1 | match |
| Tue Nov 17 08:20 | ATLAS funded | EMA SHORT target +6.59R | EMA target +6.84R | +$1,791.89 | +$1,859.91 | -$68 | match (fill 0.25R worse) |
| Wed Nov 18 04:50 | ATLAS funded | MACD SHORT stop -0.92R | MACD stop -1.19R | -$112.80 | -$146.91 | +$34 | match |
| Wed Dec 2 02:30 | ATLAS funded | MACD LONG target +7.77R | MACD target +7.87R | +$676.20 | +$684.74 | -$9 | match |
| Wed Dec 2 02:30 | Rapid 25K | MACD LONG +8.25R | same | +$338.10 | +$322.69 | +$15 | match |
| Wed Dec 2 02:30 | Zlarior 25K #2 | shown "LIT" +8.05R | **ATLAS MACD** | +$338.10 | +$330.57 | +$8 | LABEL wrong (fixed Dec 10) |
| Wed Dec 2 02:30 | Zlarior 50K | shown "LIT" +8.05R | **ATLAS MACD** | +$1,014.30 | +$991.70 | +$23 | LABEL wrong (fixed Dec 10) |
| Thu Dec 3 04:29 | Zlarior 25K #2 | LIT LONG stop -1.02R | LIT stop -1.02R | -$212.80 | -$211.99 | -$1 | match |
| Thu Dec 3 04:29 | Zlarior 50K | LIT LONG stop -1.02R | LIT stop -1.02R | -$212.80 | -$211.99 | -$1 | match |
| **Total 10** | | | | **+$3,321.98** | **+$3,293.06** | **+$28.92** | live = twin |

Twin trades with no live row (19). Nov 1 - Dec 1 causes are research/missed-audit-2026-12-01 (taken as is):
| Twin | Cause | $ (live - twin) | Fixed? |
|---|---|---:|---|
| Nov 3 15:39 LIT EOD +0.2R | not armed (bot re-set by hand after the signal) | -$54 | yes (auto-resume) |
| Nov 10-13: 7 trades (LIT x2, EMA x2, MACD x2, S/R) all losers / BE | PC bot OFF Nov 9 15:55 - Nov 15 20:39 | +$1,307 (luck) | yes (hang guard, restart) |
| Nov 27 10:10 S/R target +1.96R (ATLAS funded + 25K #2 combo) | torn NT state file -> STARTUP DISARMED | -$605 | yes |
| Nov 30 11:25 S/R stop | stuck record (hand close not booked) / one position | +$140 (luck) | yes (Close-button case on pc, ninjatrader.py "11. 2026-12-01") |
| Nov 20 03:45 EMA (Rapid), Nov 30 02:10 (Rapid LIT), Dec 1 03:00 (Rapid EMA) | size 0 by rule (Rapid caps) | $0 | by rule |
| Dec 1 09:04 LIT stop -1.02R | one position (03:00 EMA combo open) | +$408 dodged | by rule |
| Dec 2 05:34 LIT BE +0.005R | one position (02:30 MACD combo open to 07:22) | ~$0 | by rule (new, Dec 1-3) |
| Nov 3 03:05 EMA, Nov 3 11:10 S/R, Nov 17 10:15 S/R, Nov 20 03:45 EMA (ATLAS 25K), Nov 27, Nov 30, Dec 1 03:00 | TRADED per the PC's records (prior audit) but missing from the cloud trades.json: its per-trade daily upload only started Dec 2 | - | data gap, not a bot miss |

Net Nov 1 - Dec 3: execution +$29 vs twin; misses -$659 left on the table / +$1,447 dodged by luck; 0 unfixed causes.
Not measurable from the cloud: Rapid LIT lane on Dec 2 05:34 / Dec 3 04:29 (no row, PC day folders end Nov 26 here).

## Extra (lead): PC status posts stopped 20:30 ET Dec 10, read-only look
- No code path found that silences BOTH posters at once. Two independent senders: the Windows task OlympusPCReport (every 15 min)
  and the bot server's report keeper (engine/report_keeper.py: runs pc_report itself when last.json is > 20 min old, child timeout
  300 s, loop catches every exception). A hung run holds data/pc_report/run.lock at most LOCK_STALE_S = 600 s, then the next run
  takes it over. A hung task run (IgnoreNew) would still be backed up by the keeper while the server lives.
- So "both silent" = the server AND the task stopped together: PC asleep / off / offline. Precedent: owner 2026-10-20, "the Surface
  slept at 20:46 ET" (engine/push.py). engine/keepawake.py holds ES_SYSTEM_REQUIRED only (display may turn off, by design): on a
  Modern Standby laptop (Surface) Windows can still go to standby when the screen turns off; not provable from the cloud.
- The cloud's "PC offline" push only runs 01:30-16:00 ET (PC_OFFLINE_WINDOW), so an evening silence alerts nobody before 01:30.
- No fix shipped (no test possible from here). Check on the PC: Event Viewer > System, Kernel-Power 42 / 506 near 20:30 ET Dec 10,
  or `powercfg /sleepstudy`. If it was standby: `python -X utf8 tools/pc_always_on.py --check`.

## Known reds (STATE line 37), commit "Known reds fixed at the root"
| Suite | Before -> after | Cause | Kind |
|---|---|---|---|
| app_intro | 318/320 + size red -> 320/320 | moirai.js limits() crashed with BLITZ hidden (no blitz in PLAN_ORDER) -> Moirai never started, film never ended; intro-app.js 40,117 -> 39,756 B (comments) | real bug |
| brain3d | 22/24 -> 23/24 | leftover canvas was the kit's .b3d-burst overlay, not brain3d's (left: CLS 0.06 flaky, red before too) | stale test |
| kalshi_page | 346/348 -> 348/348 | calibration counted ox-dot circles; month '—' is right (fixed Nov sample days, now Dec) | stale test |
| nq_accounts_night | 33/34 -> 34/34 | motion3d.css labels 10-11.5 px -> 12 px | real bug |
| mffu_center | 46/49 -> 49/49 | d: last-4 decoder removed on purpose (lead 12-03); e x2: ox tick + vault pushed accounts / next payout off the 390x844 first screen (moved below "Right now") | stale + real |
| trading_page | 70/71 -> 71/71 | fixture "10 days ago" drifted past the funded date | stale test |
| journal_page | 82/86 -> 86/86 | key filter caught olympus.theme.paint.page.journal | stale test |
| olympus_shell | 5/6 -> 6/6 (browser 42/42) | settings/index.html: shell.css not the last stylesheet | real bug |
| privacy repo_secrets | 14/14 before and after | does not reproduce in the cloud (PC-only?) | none |
| (extra) moirai_page | -> 60/60 | expected 3 accounts incl. hidden BLITZ | stale test |
Lead on landing: bump the ?v= tags of moirai.js, intro-app.js, motion3d.css and the mffu / settings pages (not done here).
Still red, same before: motion3d m3-sweep 12/13, dash3d 4 (feeds / apps / ring), brain3d CLS flaky.
