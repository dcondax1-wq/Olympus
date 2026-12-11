# WAVE 1211 exits: RESULT
**Verdict: REJECT. 0 of 8 pass. Keep every exit as it is (LIT and all three ATLAS members).**
The new idea (lock a share of the target once price gets most of the way there) never beat today on Jan-Jun 2026 for LIT or ATLAS, so the protocol stops there.
LIT today: +$5,456/mo Jan-Jun, +$1,554/mo Jul-Dec 3 (PF 4.74 / 2.22, 3.1 / 2.2 trades a week). Best lock: -$80/mo vs today on Jan-Jun.
ATLAS today ($500 a trade): +$7,705 / +$3,828 a month (PF 2.58 / 1.98). Best Jan-Jun lock: -$142/mo. The 75%->50% lock earns +$598/mo on Jul-Dec but loses Jan-Jun (-$680) and 2021-25 (-$383).
Exits are not where the money leaks. LIT's +1R-first losers already exit at breakeven (-$213 in all of 2026). The losses are full-stop trades that never got going (LIT Oct 17-Dec 3: 10 trades, 1 winner, -$1,400): that is an entry question for the autopsy and filter lanes.

Pre-registered in `DESIGN.md` (commit aec6d7e2, pushed before any number). Code: `lit_run.py`, `atlas_run.py` (research copies
of the 12-01 owner-targets harness, identity-checked: LIT 0 of 641, EMA 0 of 652, S/R 0 of 380, MACD 0 of 2,638 differ), `autopsy.py`.
Numbers: `lit_results.json`, `atlas_results.json`, `autopsy.json`, ledger `ledger_exits.json` (shared columns). Data end 2026-12-03. Paper only.

## The rules tested (new: target-relative, all earlier locks were in R)
Once the best price reached a share `a` of the planned target distance, the stop moves to share `b` of it (BE and target unchanged).
TL50_25 (a .50, b .25), TL75_25, TL75_50, TL90_50. Units: LIT, ATLAS-all. Holm over 8.

## LIT (live size + weekly stop; costs engine/costs.py +1 tick entry and non-target exits)
| rule | Jan-Jun $/mo (PF) | Jul-Dec 3 $/mo (PF) | Oct17-Dec3 $/mo | 2021-25 $/mo | max DD Jan-Jun / Jul-Dec | 50K eval net H1 / H2 | 50K 2-wk pass H1 / H2 (fail) | median sessions to pass | p |
|---|---|---|---|---|---|---|---|---|---|
| **today** | **5,456 (4.74)** | **1,554 (2.22)** | -865 | -85 | -2,247 / -1,466 | 34,516 / 8,692 | 42.9 / 32.0 (0 / 0) | 11 / 12 | - |
| TL50_25 | 4,726 (4.24) | 1,538 (2.21) | -667 | -13 | -2,058 / -1,466 | 26,139 / 7,590 | 45.4 / 33.0 | 10 / 12 | 0.32 |
| TL75_25 | 5,376 (4.68) | 1,554 (2.22) | -865 | -128 | -2,247 / -1,466 | 33,353 / 8,692 | 42.9 / 32.0 | 11 / 12 | 0.65 |
| TL75_50 | 4,577 (4.14) | 1,315 (2.04) | -865 | -47 | -2,247 / -1,596 | 32,225 / 5,186 | 35.3 / 27.2 | 15 / 14 | 0.46 |
| TL90_50 | 5,104 (4.50) | 1,315 (2.04) | -865 | -257 | -2,247 / -1,596 | 32,996 / 5,186 | 42.0 / 27.2 | 11.5 / 14 | 1.00 |
Trades/week the same in every row (3.12 / 2.23). Win % 22.5 / 30.0 today. No pick (none beats today Jan-Jun) -> REJECT.

## ATLAS-all ($500 risk a trade; model costs: entry 12 ticks, stop/market exits 10; targets limits)
| rule | Jan-Jun $/mo (PF) | Jul-Dec 3 $/mo (PF) | Oct17-Dec3 $/mo | 2021-25 $/mo | max DD Jan-Jun / Jul-Dec | measured-cost (+4.9 t) Jan-Jun / Jul-Dec | 25K 2-wk pass H1 / H2 | 25K pass / fail in 60 sessions H1 / H2 | p |
|---|---|---|---|---|---|---|---|---|---|
| **today** | **7,705 (2.58)** | **3,828 (1.98)** | 6,171 | -1,514 | -3,064 / -5,367 | 8,188 / 4,154 | 57.1 / 42.7 | 82.8/15.6, 67.9/13.2 | - |
| TL50_25 | 5,088 (2.07) | 3,489 (2.03) | 5,255 | -1,844 | -3,249 / -3,810 | - | 39.5 / 37.9 | 71.9/21.1, 84.9/0 | 0.87 |
| TL75_25 | 6,416 (2.32) | 4,110 (2.15) | 6,241 | -1,501 | -3,148 / -4,551 | - | 48.7 / 41.7 | 81.2/13.3, 84.9/0 | 0.41 |
| TL75_50 | 7,025 (2.45) | 4,426 (2.24) | 6,506 | -1,897 | -3,064 / -4,129 | 7,508 / 4,753 | 51.3 / 42.7 | 80.5/12.5, 90.6/5.7 | 0.87 |
| TL90_50 | 7,563 (2.55) | 3,407 (1.87) | 4,007 | -1,732 | -3,064 / -5,367 | 8,046 / 3,734 | 56.3 / 33.0 | 82.8/15.6, 67.9/22.6 | 0.94 |
Trades/week 4.6 / 3.7 (2021-25 5.7). Win % 35.6 / 32.9 today. No pick -> REJECT. Stress (+1 tick a side) keeps the ranking.
Per-member rows (information only, not tested) are in `atlas_results.json`; the only member that is better in both 2026 halves is
none (MACD TL75_50 Jan-Jun $3,182 vs $3,343).

## Autopsy: where the exit money goes (live exits; LIT at its size, ATLAS at $500)
| | LIT Jan-Jun | LIT Jul-Dec 3 | LIT 2021-25 | ATLAS Jan-Jun | ATLAS Jul-Dec 3 | ATLAS 2021-25 |
|---|---|---|---|---|---|---|
| trades / net $ | 80 / +33,258 | 50 / +8,290 | 511 / -4,338 | 118 / +46,963 | 82 / +20,414 | 1,227 / -77,953 |
| full-stop losers | 23 | 22 | 226 | 49 | 34 | 672 |
| losers that were +1R first ($) | 29 (-$173, all BE exits) | 8 (-$40) | 189 (-$1,394) | 30 (-$5,513) | 21 (-$4,274) | 362 (-$110,922) |
| reached 75% of target, no hit ($ they ended at) | 2 (+$2,917) | 0 | 25 (+$6,830) | 4 (+$1,107) | 8 (-$1,185) | 53 (-$3,984) |
| BE exits that had reached +2R | 9 | 4 | 63 | 9 | 6 | 78 |
| target exits ($) | 15 (+$38,317) | 10 (+$14,020) | 50 (+$84,980) | 38 (+$74,314) | 21 (+$37,813) | 202 (+$359,204) |
| median target (R) / banked at 8R | 6.1 / 18 | 5.5 / 4 | 4.7 / 8 | 6.1 / 42 | 5.5 / 26 | 6.2 / 475 |
Plain words:
- LIT: the breakeven rule already makes the +1R-then-reverse trades free (-$213 in all of 2026). Almost no LIT trade gets near the
  target and then misses it. The losses are trades that never reach +1R. That is entries, not exits.
- ATLAS: the +1R-first losers are the MACD and S/R members (no BE). The 11-30 test of BE for MACD lost $1.1-1.7k a month in Jan-Jun,
  because breakeven also kicks out the 8R winners. Locks pay off in Jul-Dec 2026 and cost money in Jan-Jun and 2021-25. That is
  the same split as every earlier exit test. The far target pays for the reversals.
- 8R bank: 42 of 118 ATLAS Jan-Jun trades have targets banked at 8R. The bank was already tested from 3R to 12R and is not
  re-tested here.
- Partials, trails, time stops, BE moves and R-based locks were tested before (DESIGN.md list). None was re-run.

## Caveats
- The 25K combined scorer uses the cached LIT units from 2026-11-27 (night-2026-11-30) for the no-hedge lock. LIT trades from
  Nov 28 to Dec 3 are not in that lock. They do not change the ATLAS member $.
- The scorer has 10 / 20 / 60-session windows. 30 trading days is not available, so it is not reported.
