# AEGIS lane `regime`: LIT R01 / R02 / R03, results (2026-12-10 night)

PAPER RESEARCH ONLY. Nothing live changed. Rules, windows, thresholds and the pass bar were committed first in
`PREREG.md` (commit 9f132deed) and not changed after the run. Runner: `run_regime.py` (10 s); raw numbers: `results.json`.

## Verdicts

| Rule | What it does | Verdict | Why, in one line |
|---|---|---|---|
| R01 target feasibility | skip a LIT signal when its target is more than 1.5x the move the market usually still offers from that time of day (P75 of the last 60 sessions) | **REJECT** | Costs money in both 2026 halves (H1 -$1,627, H2 -$434), drops to 1.8 trades/week in Jul-Dec, 50K 2-week pass 42.9% -> 36.1%. It does fix 2021-25 (-$4,338 -> +$1,067). |
| R02 efficiency regime | skip a LIT signal that fights a clean 2-hour move (efficiency > 0.55) | **REJECT** | Fires 2 times in 641 trades; both were full-target winners (+$2,545 and +$2,642). |
| R03 sweep exhaustion (order flow) | trade LIT only when the sweep had heavy aggressive flow that faded >= 50% by the CISD and the level was reclaimed | **INSUFFICIENT DATA (keep testing, leaning no)** | Only 9 checkable LIT trades on the 53 order-flow days; 0 of 9 showed the pattern, so it removed all 9 (+$2,862 of profit). |

None is a CANDIDATE. Nothing goes to the owner as a yes/no from this lane. Logged: docs/TESTED_AND_REJECTED.md (three 2026-12-10 lines).

## Base (live LIT, unchanged), costs in, LIT size

641 trades, identity-checked (0 mismatches vs the engine's own exits). Data end 2026-12-03.

| Split | Trades | /week | Win % | PF | Net $ | $/month | Max DD $ | 50K 2-wk pass / fail % | Median sessions to pass |
|---|---|---|---|---|---|---|---|---|---|
| 2026 H1 (Jan-Jun) | 80 | 3.12 | 22.5 | 4.74 | +33,258 | +5,456 | -2,247 | 42.9 / 0.0 (eval path) | 11 |
| 2026 H2 (Jul 1-Dec 3) | 50 | 2.23 | 30.0 | 2.22 | +8,290 | +1,554 | -1,466 | 32.0 / 0.0 (eval path) | 12 |
| 2021-25 (5m-only entries) | 511 | 2.38 | 16.6 | 0.96 | -4,338 | -85 | -22,222 | 5.8 / 13.9 (LIT size) | 20 |

Info rows (no gate): Jul-Oct 43 trades PF 2.57 +$9,196 ($2,195/mo); Nov 1-Dec 3 7 trades PF 0.03 -$907.
Eval = MFFU Builder 50K (+$3,000 target, $2,000 trailing, $1,000 daily), live two-week sizing (room_f 0.4 to session 80),
a fresh eval started on every session of the half. 2021-25 has no eval-path model; the LIT-size eval speed is shown.

## R01 target feasibility (F = target distance / P75 remaining favorable move, reject F > 1.5)

| Split | Mode | Trades | /week | PF | Net $ | $/month | Max DD $ | Stress net $ | 50K eval net $ | 2-wk pass % | Median to pass |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | base | 80 | 3.12 | 4.74 | +33,258 | +5,456 | -2,247 | +32,788 | +34,516 | 42.9 | 11 |
| H1 | A (day stays free) | 60 | 2.34 | 4.58 | +31,631 | +5,189 | -1,874 | +31,176 | +22,692 | 36.1 | 13 |
| H1 | B (pure skip) | 58 | 2.27 | 5.04 | +32,428 | +5,320 | -1,874 | +31,984 | +26,005 | 37.0 | 13 |
| H2 | base | 50 | 2.23 | 2.22 | +8,290 | +1,554 | -1,466 | +8,106 | +8,692 | 32.0 | 12 |
| H2 | A | 40 | 1.79 | 2.24 | +7,856 | +1,473 | -1,465 | +7,684 | +9,468 | 31.1 | 12 |
| H2 | B | 40 | 1.79 | 2.24 | +7,856 | +1,473 | -1,465 | +7,684 | +9,468 | 31.1 | 12 |
| 2021-25 | base | 511 | 2.38 | 0.96 | -4,338 | -85 | -22,222 | -8,195 | n/a | 5.8* | 20* |
| 2021-25 | A | 417 | 1.94 | 1.01 | +1,067 | +21 | -19,217 | -2,557 | n/a | 6.7* | 22* |
| 2021-25 | B | 416 | 1.94 | 1.01 | +1,377 | +27 | -18,907 | -2,244 | n/a | 6.7* | 22* |

\* LIT-size eval speed. Eval fail % in 2 weeks stays 0.0 in both 2026 halves for every row.

Trades removed (base size, their P&L): H1 22 (4 winners, 18 losers) **+$2,615**; H2 10 (4 / 6) **+$433**; 2021-25 95
(25 / 70) **-$4,877**. Mode A replacements: H1 2 trades -$797, 2021-25 1 trade -$310. By year, the removed trades lost
in every year 2021-2025 (-$1,086 / -$683 / -$40 / -$2,490 / -$579) and made +$3,048 in 2026.
17 of 641 signals (Nov-Dec 2021) had fewer than 40 prior sessions and were kept (not evaluable).

Diagnostics: median F = 1.00 (H1), 0.80 (H2), 0.98 (2021-25); 27.5% / 20% / 19% of signals have F > 1.5. Removed signals
aim far (median target 446 / 445 / 270 pts vs kept 244 / 234 / 168) and do reach it less (target hit 9% / 0% / 1% vs kept
22% / 25% / 12%), so F does measure difficulty; but in 2026 the far-target trades still pay through BE / EOD exits.
D (target / 5m ATR14) median 15.1 / 12.0 / 15.0. The signal-time target equals the engine's target in 614 / 641 trades;
the other 27 are trades where the fill-based 8R bank later pulled the target nearer (no look-ahead: R01 uses the signal value).
Permutation p (daily $ difference, Jul-Dec 2026 + 2021-25, Mode A) = 0.060, Holm (R01, R02) = 0.119; the gain is
almost all 2021-25.

Gates: 1 net up H1+H2 FAIL; 2 PF not lower FAIL in A (H1 4.58 < 4.74), pass in B; 3 2021-25 not hurt PASS;
4 2-4 trades/week FAIL (H2 1.79); 5 eval pass/fail FAIL (H1 -6.8 pts A, -5.9 pts B); 6 Holm 0.119 FAIL. **REJECT.**

## R02 efficiency regime (ER of the last 24 completed 5m bars > 0.55 and the signal opposes the 2-hour move)

| Split | Mode | Trades | /week | PF | Net $ | $/month | Max DD $ | 50K eval net $ | 2-wk pass % |
|---|---|---|---|---|---|---|---|---|---|
| H1 | base = A = B | 80 | 3.12 | 4.74 | +33,258 | +5,456 | -2,247 | +34,516 | 42.9 |
| H2 | base | 50 | 2.23 | 2.22 | +8,290 | +1,554 | -1,466 | +8,692 | 32.0 |
| H2 | A | 50 | 2.23 | 1.91 | +6,169 | +1,157 | -1,466 | +5,202 | 31.1 |
| H2 | B | 49 | 2.19 | 1.85 | +5,744 | +1,077 | -1,466 | +4,950 | 30.1 |
| 2021-25 | base | 511 | 2.38 | 0.96 | -4,338 | -85 | -22,222 | n/a | 5.8* |
| 2021-25 | A = B | 510 | 2.38 | 0.93 | -6,980 | -137 | -22,222 | n/a | 5.8* |

Trades removed: 2026-10-01 short, ER 0.73 after a +192 pt 2-hour rally, full target +5.5R **+$2,545** (Mode A replaced it
with a +$424 trade); 2022-01-03 short, ER 0.57, +3.5R **+$2,642**. Nothing else. At a LIT signal the 2-hour ER has a median of
0.11-0.12 and a 90th percentile of ~0.30: LIT signals come after a sweep and a turn, so the 2 hours before them are almost
never a clean one-way move. 0 of 641 windows crossed a data gap (all exactly 120 minutes).
Gates 1, 2, 3 FAIL; permutation p 1.0. **REJECT.**

## R03 sweep exhaustion (order flow), the 53 cloud order-flow days

Data: branch `of-days` (`research/orderflow/real_days`, 53 UTC days 2026-09-27..11-26 = 43 trading sessions with >= 200
bars, 12,028 5m bars). Aggressive buy / sell volume by the quote rule from NinjaTrader ticks. Bar times are bar OPEN times:
matched to the TradingView NQ1! bars at offset 0 (91% of closes within 1 pt, median gap 1 tick; at +-5 min only 5%). The
order-flow volume is ~24% of the TradingView bar volume (reason not checked: the comparison is flow vs flow only).

| | Count |
|---|---|
| LIT trades on order-flow sessions | 17 (all Jul-Dec 2026) |
| not checkable (fewer than 10 prior order-flow sessions: the first 8 trades, Sep 28 - Oct 8) | 8 |
| checkable | 9 |
| 1 heavy sweep flow (> P75 of the same 30-min bucket, previous 20 sessions) | 3 of 9 |
| 2 swept level reclaimed by the CISD close | 4 of 9 |
| 3 sweep-side flow faded >= 50% by the CISD | 1 of 9 |
| all three (the exhaustion pattern) | **0 of 9** (Mode A found 1 more later setup with it on 10-28: breakeven, -$2) |

All 9 checkable trades were rejected: 3 winners (+$3,158, +$578, +$26) and 6 small losers (-$1 to -$354), together
**+$2,862** of profit removed. H2: base 50 trades PF 2.22 +$8,290 -> R03 41-42 trades PF 1.92 +$5,428 (eval 2-week pass
32.0% -> 24.3%). This sample is far too small for any significance claim (pre-declared); the direction agrees with the
three earlier order-flow rejections (LIT wins more when flow is against it, 2026-12-07). The pattern is also so rare
(1 in 10 checkable signals) that as a keep-only filter it would cut LIT to well under 2 trades/week. Verdict per
PREREG: INSUFFICIENT DATA (n 9 < 30), keep testing only on the PC's full order-flow year, leaning no.

## What is fact, math, hypothesis, unverified
- Evidence: all tables above (live LIT re-walk, costs in, futures data only: TradingView NQ1! 5m/1m, NinjaTrader ticks).
- Math: removing trades with positive total P&L can only lower net $ (R01 2026, R02, R03); trades/week falls with every skip.
- Hypothesis: R01 helps 2021-25 because those years trade 5m-only entries with far targets that rarely hit; the
  2021-25 vs 2026 gap may be entry resolution, not regime (the `litbase` lane compares 5m-only on every period).
- Unverified: why the order-flow volume is ~24% of the TradingView volume; whether the PC's full order-flow year changes R03.

## Caveats
- 2021-25 is not apples to apples with 2026 (5m-only entries there, 1m CISD entries in 2026).
- Mode A assumes the live bot would take the next qualifying setup the same day (engine `skip_keys`, fixed point in 3
  iterations for R01, 2 for R02 / R03); Mode B assumes nothing replaces a skip. Verdicts hold in both.
- H2 runs to the data end 2026-12-03 (Nov-Dec 3: 7 base trades, -$907).

## Reproduce
`python -X utf8 research/aegis/regime/run_regime.py --of <dir holding research/orderflow/real_days>` (needs
`research/runs/baseline.json`; the order-flow days: `git fetch --depth 1 origin of-days` then `git archive` the
`research/orderflow/real_days` folder into a scratch dir).
