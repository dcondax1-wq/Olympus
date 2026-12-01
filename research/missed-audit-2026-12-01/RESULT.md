# Missed-trade audit, Nov 1 - Dec 1 2026 (research only, nothing live changed)

Question: every signal the backtest twin of LIT and of each ATLAS member took, did each account that should trade it route it?
Accounts x lanes: Zlarior 50K (LIT + ATLAS combo), ATLAS funded 25K (account B), Zlarior 25K #2 (LIT + combo25 ATLAS lane),
Rapid EOD 25K (LIT + ATLAS lanes). 32 checks (signal x lane), Nov 1 - Dec 1 09:25 ET. $ = live minus the lane's twin at the
lane's own size (minus = money left on the table, plus = the miss dodged a loser). Rows: `rows.json` (`audit.py` rebuilds it).

## The answer by cause
| Cause | Misses | Left on table | Dodged losers | $ a month (this window = 1 month) | Legit? | Fix | Fixed already? |
|---|---|---|---|---|---|---|---|
| Stuck record: torn NinjaTrader state file -> STARTUP DISARMED (Fri Nov 27, S/R LONG +2R on ATLAS funded + 25K #2 combo) | 2 | **-$604.52** | $0 | -$605 | no | day-moneyaudit-bot: `ninjatrader._flat_by_account_row` clears the hold from NinjaTrader's account row + live_guard push | **yes** (proved Dec 1: both accounts took the 03:00 EMA) |
| Not armed (Nov 3: bot re-set up by hand 20:51 ET, after the 15:39 LIT signal) | 1 | -$54.14 | $0 | -$54 | no (owner step) | auto-resume ON + Telegram /resume (hands-free) | yes |
| Bot stopped: PC bot OFF Nov 9 15:55 -> Nov 15 20:39 ET | 7 | $0 | +$1,307.02 | +$1,307 (luck) | no | report task + hang guard + /status + hands-free restart | yes |
| Stuck record: the owner's hand close not booked (Mon Nov 30 11:25 S/R SHORT on ATLAS funded) | 1 | $0 | +$140.40 | +$140 (luck) | no | day-handclose (hand close booked; on the PC since Nov 30 16:00) + **day-handclose-cancel(-rt)** (NinjaTrader's Close button) | **partly**: the Close-button case is NOT on the PC yet (see "Today") |
| Sizing 0 by rule (Rapid: $250 / 30%-of-room ATLAS cap, 30% best-day cap on LIT's far target) | 3 | - | - | $0 | yes | - | - |
| One position by rule (the account's own twin held a trade: LIT vs the combo, first in keeps the account) | 4 | - | - | $0 | yes | - | - |
| Traded (live = twin within $5, or traded and $ not final) | 14 | - | - | $0 | - | - | - |
| **Total misses** | **11** | **-$658.66** | **+$1,447.42** | net +$789 (luck, not a plan) | | | |

Not found in the window (checked): refused order (last one Oct 27, fixed), hedge / one-direction guard, MFFU consistency size 0,
NinjaTrader disconnected, feed stale. Caveat: the PC day folders (gaps.json "not routed" lines, uptime) end Nov 26 in the
cloud, so for Nov 27 - Dec 1 these are "no evidence", not "proved absent".

## Every miss and every by-rule skip (Nov 1 - Dec 1)
| When (ET) | Account / lane | Twin | Live | $ live - twin | Cause |
|---|---|---|---|---|---|
| Tue Nov 3 15:39 | 50K LIT | LONG 2 MNQ, EOD +0.21R | nothing | -$54.14 | not armed |
| Tue Nov 10 03:33 | 50K LIT | LONG 3, stop | nothing | +$347.56 | PC off |
| Tue Nov 10 03:55 | ATLAS 25K (eval) EMA | LONG 2, stop | nothing | +$202.65 | PC off |
| Wed Nov 11 03:56 | 50K LIT | SHORT 1, 15-min cut | nothing | +$42.46 | PC off |
| Wed Nov 11 09:40 | ATLAS 25K MACD | SHORT 2, stop | nothing | +$289.58 | PC off |
| Thu Nov 12 09:45 | ATLAS 25K S/R | SHORT 2, stop | nothing | +$264.66 | PC off |
| Fri Nov 13 03:40 / 08:05 | ATLAS 25K MACD / EMA | LONG 2, stop / BE | nothing | +$156.54 / +$3.57 | PC off |
| Fri Nov 20 03:45 | Rapid ATLAS lane EMA | SHORT +6.6R | nothing | $0 | size 0 by rule (and not armed yet) |
| **Fri Nov 27 10:10** | **ATLAS funded S/R** | **LONG 1, target +1.99R** | **nothing** | **-$302.26** | **torn state -> STARTUP DISARMED** |
| **Fri Nov 27 10:10** | **25K #2 combo S/R** | **LONG 1, target** | **nothing** | **-$302.26** | **same** |
| Mon Nov 30 02:10 | Rapid LIT lane | SHORT, stop -1.01R | nothing | $0 | best-day cap: $632 a micro to target > $427 -> 0 |
| Mon Nov 30 11:25 | ATLAS funded S/R | SHORT 1, stop -1.02R | nothing | +$140.40 | stuck record (owner's 10:05 hand close not booked until 12:54) |
| Mon Nov 30 11:25 | 50K + 25K #2 combo S/R | SHORT 1, stop | nothing | $0 | one position: LIT's 02:10 SHORT open in the twin until 12:54 |
| Tue Dec 1 03:00 | Rapid ATLAS lane EMA | LONG | nothing | $0 | size 0 ("$250 min, 30% of the $853 room") |
| Tue Dec 1 09:04 | 50K LIT (3 MNQ) + 25K #2 LIT (1) | LONG, stop -1.02R (-$306 / -$102) | nothing | $0 | one position: the 03:00 EMA combo still open in the twin |

Traded as the twin: 50K LIT Nov 16 / Nov 30, 25K #2 LIT Nov 30, ATLAS 25K Nov 6 / 17 / 18 / 20 (fills within $4), Rapid ATLAS Nov 27 /
Nov 30, 50K combo Nov 27, Dec 1 03:00 EMA on the 50K (2), ATLAS funded (1), 25K #2 (1), Rapid LIT Dec 1 09:04 (1, -$101.90).

## Not misses, but the books are wrong (hand closes)
- **Mon Nov 30:** the owner closed the 02:10 LIT SHORT by hand (50K ~08:25 ~+$900; 25K #2 / ATLAS funded ~10:05 ~+$180 each). The
  bot kept the records open and booked the 50K / 25K #2 at the stop at 12:54 (-$245.70 / -$81.90 = -$327.60) where NinjaTrader
  made about +$1,260.
- **Tue Dec 1:** the owner closed the 03:00 EMA with NinjaTrader's Close (~06:00-08:05 ET). NinjaTrader: flat, realized today 50K
  +$662, ATLAS funded +$333, 25K #2 +$335 (= +$1,330). The bot still shows all three OPEN at 09:25 (account B: 77 holds "one
  position: EMA 03:00 still open"). Cause: Close cancels our stop + target first, so the adapter took the "bracket leg lost" path
  and the hand-close sync never ran. Fix = day-handclose-cancel + red team #56 (branch day-handclose-cancel-rt, not on pc yet).
- Funded books re-anchor to NinjaTrader's cash at the 18:00 close (day-acctb-anchor, on the PC), so the funded balances heal tonight.

## Today (live risk, for the lead)
The three stuck EMA records will block every later ATLAS signal today (2nd trade, e.g. S/R NY reclaim) on ATLAS funded and both
combos, and LIT on the 50K / 25K #2, once the twin's EMA closes (stop now 27,177.5; heal_stale clears only after 15:55). As of
09:25 no signal has been lost yet: the twin EMA is still open, so the same rule would have skipped them anyway.

## Gaps in the records (honest)
- Cloud bars end **Fri Nov 27 13:14 ET** (data/NQ_1m.csv). Nov 30 / Dec 1 twins come from the PC's own records (model_state,
  its paper ATLAS row, the lanes that did trade) + its 5m chart post (`mnq_5m_pc_chart_2026-11-30_12-01.csv`, Nov 30 10:00 ->
  Dec 1 09:10 ET). Sun Nov 29 18:00 -> Mon Nov 30 10:00 has no cloud bars: an ATLAS member trade there would be invisible.
  The PC's fill check lists an ATLAS-keyed 02:10 SHORT fill (1 micro) on Nov 30; whether that was a twin member trade (then the 11:25 skip was by
  rule, not a stuck record) is settled by the PC's 11-30 gaps.json.
- PC day folders in the cloud end Nov 26 (Nov 27 rows come from the Nov 28 audit). Board events + status posts last 12 h only.
- ATLAS funded's own sizing is not replayed: 1 micro used for Nov 20 on (its live size on Nov 20 and Dec 1).
- Dec 1 09:04 one-position call uses account B's moved stop (27,177.5) for the twin's EMA; the lows stay >= 27,181.25 to 09:10.

Evidence: `evidence_pc_post_2026-12-01.json` (the PC's 09:25 ET post, account numbers removed). Earlier audits:
research/writeups/money-audit-2026-11-27.md, research/writeups/missed-trades-2026-11-27.md, research/moneyaudit/AUDIT.json.

## Fresh data (job 1)
- The PC's data answer topic was empty for the last 12 h (no answer, no ask) and the PC answers only outside 01:50-16:00 ET on
  weekdays; an ask now would expire (6 h) before 16:00. **No ask was sent** (ntfy budget untouched). data/ is unchanged: newest
  committed bar **Fri Nov 27 13:14 ET** (= Friday's full half-day session; Nov 27 day folder came with the Nov 28 audit).
- Pulled read-only from the PC's public chart topic: MNQ 12-26 5m, Mon Nov 30 10:00 -> **Tue Dec 1 09:10 ET** (267 bars, one gap =
  the 17:00 halt) -> `mnq_5m_pc_chart_2026-11-30_12-01.csv`. Not appended to data/ (only whole sessions from the data pipe go there).
- To bring Nov 27 PM - Nov 30 + the day folders (gaps.json, fills, trades) in: after 16:05 ET run `python tools/data_pull.py --latest`
  (one ask, the PC answers in ~5 min), then `python -X utf8 research/missed-audit-2026-12-01/audit.py` to settle the two open rows.
