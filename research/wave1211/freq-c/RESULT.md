# freq-c verdict: REJECT. More trades from what we already have = LESS money. Keep today's LIT + ATLAS stack.
1. LIT all hours: +0.6 trades/week, but the added 286 trades lose -$13,215 (mean -$46); Jan-Jun -$6,430, 2021-25 -$276/month. REJECT.
2. LIT at more levels: live LIT already uses every level it has; the last 3 (08:00 box, Monday, 10/20-day) add ~0 trades and lose (-$236 Jul-Oct). REJECT.
3. ATLAS at all hours: 5 -> 9 trades/week, but the 1,425 added trades lose -$20,572; Jul-Oct goes from +$12,105 to -$5,661, 25K eval fail 10% -> 83%. REJECT.
4. Whole stack (LIT + ATLAS + BLITZ, one position): 6 -> 14 trades/week, +$1.5-5.9k a span, but BLITZ's added trades average +$2.40 (p 0.18) and 25K fails rise (5.0 -> 5.9%, 4.4 -> 7.4%). REJECT.
5. Today's stack S0 (LIT + ATLAS) on a fresh 25K at fixed size: median 5 / 10.5 / 5 trading days to pass (Jan-Jun / Jul-Oct / Oct17-Dec3 2026), passes in 10 days 78 / 47 / 73%; in a 2021-25 market it fails 70%.
6. Order flow (HC + DF) next to the stack: +$3,400 and 10-day pass 72 -> 80% on its 53 days, but those are the in-sample days: forward paper only.

Pre-registered in `DESIGN.md` (commit a17e30f0, L2 fix logged in 2dd0e137a before any L2 number). Code `build_lit.py`, `build_atlas.py`,
`freqc.py` -> `results.json`. Data: TradingView NQ1! to 2026-12-03 (5m 2021-25, 1m 2026). PAPER ONLY, nothing live changed.

## What is new vs the old rejections (notime 2026-11-24, lit-all-hours 2026-10-18, lit-gap-audit 2026-10-20, allstrats 2026-11-28)
Every stream rebuilt to Dec 3 (first time the Oct 17 - Dec 3 slow stretch is scored), LIT all-hours on TODAY's live settings,
the whole stack on ONE fresh eval with the brief's eval-speed numbers, the daily correlation table, and order flow placed in.
Parity: L0 to Oct 16 == stored run lit_live (631 trades, $ identical); A0 2026 == research/notime "today" ($ identical).

## Size and costs
Each stream's own backtest size on the 50K (x1): LIT median risk $277 a trade (2026), ATLAS $462, BLITZ $135, order flow 2 micros.
Builder 25K = x0.5 of the same trades (so 25K and 50K eval numbers are nearly the same: target and floor scale too).
Costs: LIT engine/costs.py, ATLAS backtest cost (main tables) AND the measured +4.9 ticks/entry (table 4), BLITZ stored fills,
OF $2.90 a micro. BLITZ's store ends Oct 16: no BLITZ trades in Oct 17 - Dec 3 (so S1 = S0 there; a data gap, not evidence).

## 1. Streams (50K size; 25K eval = pass% / fail% within 30 trading days, median days to pass)
| stream | span | trades/wk | win % | PF | net $ | $/month | max DD $ | 25K pass/fail 30d | days |
|---|---|---|---|---|---|---|---|---|---|
| L0 LIT today | 2021-25 | 2.38 | 53.8 | 1.01 | +1,265 | +25 | -19,426 | 19 / 47 | 15 |
| | Jan-Jun 26 | 3.12 | 58.8 | 4.98 | +33,901 | +5,562 | -2,196 | 84 / 16 | 10 |
| | Jul-Oct16 26 | 2.56 | 50.0 | 2.91 | +9,919 | +2,670 | -1,396 | 60 / 0 | 14 |
| | Oct17-Dec3 | 1.47 | 30.0 | 0.02 | -1,373 | -848 | -1,374 | 0 / 0 | - |
| L1 LIT all hours | 2021-25 | 2.99 | 51.3 | 0.92 | -12,832 | -251 | -19,368 | 14 / 72 | 8 |
| | Jan-Jun 26 | 3.71 | 61.1 | 3.50 | +27,471 | +4,507 | -3,388 | 75 / 15 | 10 |
| | Jul-Oct16 26 | 3.21 | 44.0 | 2.03 | +9,568 | +2,576 | -1,726 | 74 / 0 | 14 |
| | Oct17-Dec3 | 2.06 | 42.9 | 0.89 | -249 | -154 | -2,190 | 0 / 100 | - |
| L2 LIT more levels | 2021-25 | 2.37 | 52.8 | 1.01 | +583 | +11 | -18,924 | 18 / 49 | 14 |
| | Jan-Jun 26 | 3.12 | 58.8 | 4.98 | +33,901 | +5,562 | -2,196 | 84 / 16 | 10 |
| | Jul-Oct16 26 | 2.63 | 48.8 | 2.78 | +9,683 | +2,607 | -1,396 | 60 / 0 | 14 |
| | Oct17-Dec3 | 1.47 | 30.0 | 0.02 | -1,373 | -848 | -1,374 | 0 / 0 | - |
| A0 ATLAS today | 2021-25 | 5.05 | 37.0 | 1.14 | +44,066 | +863 | -25,831 | 32 / 67 | 6 |
| | Jan-Jun 26 | 4.26 | 54.1 | 3.13 | +49,081 | +8,052 | -2,385 | 94 / 6 | 7 |
| | Jul-Oct16 26 | 3.21 | 54.0 | 2.28 | +12,105 | +3,259 | -2,831 | 77 / 10 | 11.5 |
| | Oct17-Dec3 | 3.24 | 45.5 | 3.21 | +12,403 | +7,661 | -2,355 | 73 / 27 | 5 |
| A1 ATLAS any time | 2021-25 | 9.20 | 31.7 | 1.02 | +9,290 | +182 | -60,403 | 29 / 71 | 4 |
| | Jan-Jun 26 | 8.48 | 35.9 | 1.41 | +21,261 | +3,488 | -7,350 | 44 / 56 | 4 |
| | Jul-Oct16 26 | 8.85 | 34.1 | 0.82 | -5,661 | -1,524 | -10,762 | 17 / 83 | 12 |
| | Oct17-Dec3 | 6.76 | 32.6 | 1.97 | +11,266 | +6,958 | -7,653 | 48 / 52 | 4 |
| B0 BLITZ | 2021-25 | 8.59 | 50.1 | 1.05 | +3,765 | +74 | -5,084 | 0 / 1 | - |
| | Jan-Jun 26 | 8.48 | 56.7 | 1.70 | +5,873 | +963 | -952 | 18 / 0 | 24.5 |
| | Jul-Oct16 26 | 6.79 | 56.6 | 1.62 | +2,478 | +667 | -646 | 0 / 0 | - |
| OF HC+DF (in-sample) | Sep28-Nov26 | 3.07 | - | 2.62 | +5,558 | - | - | 100 / 0 (17 starts) | 11 |

## 2. Stacks on ONE account (one position at a time, LIT > ATLAS > BLITZ > OF)
| stack | span | trades/wk | win % | PF | net $ | $/month | max DD $ | 25K pass/fail 10d | pass/fail 30d | median days to pass |
|---|---|---|---|---|---|---|---|---|---|---|
| S0 LIT + ATLAS (today) | 2021-25 | 6.62 | 41.6 | 1.07 | +25,152 | +493 | -36,593 | 24 / 54 | 30 / 70 | 5 |
| | Jan-Jun 26 | 6.13 | 56.7 | 3.76 | +72,392 | +11,877 | -2,534 | 78 / 5 | 95 / 5 | 5 |
| | Jul-Oct16 26 | 5.06 | 53.2 | 2.55 | +19,683 | +5,299 | -2,210 | 47 / 4 | 94 / 4 | 10.5 |
| | Oct17-Dec3 | 4.12 | 42.9 | 2.97 | +11,967 | +7,391 | -2,580 | 73 / 15 | 73 / 27 | 5 |
| S1 + BLITZ | 2021-25 | 14.70 | 46.3 | 1.07 | +30,482 | +597 | -38,963 | 26 / 57 | 32 / 68 | 5 |
| | Jan-Jun 26 | 14.34 | 56.7 | 3.28 | +78,247 | +12,837 | -2,230 | 82 / 6 | 94 / 6 | 5 |
| | Jul-Oct16 26 | 11.73 | 54.6 | 2.27 | +21,162 | +5,697 | -2,210 | 47 / 7 | 90 / 7 | 10 |
| S2 all at all hours | 2021-25 | 18.84 | 41.6 | 0.99 | -9,343 | -183 | -67,162 | 25 / 70 | 26 / 74 | 3 |
| | Jan-Jun 26 | 18.59 | 48.7 | 1.80 | +49,867 | +8,181 | -4,721 | 55 / 35 | 63 / 37 | 4 |
| | Jul-Oct16 26 | 17.12 | 45.3 | 1.28 | +10,384 | +2,796 | -4,928 | 33 / 45 | 33 / 67 | 5 |
| | Oct17-Dec3 | 8.24 | 35.7 | 1.97 | +12,256 | +7,570 | -7,618 | 46 / 55 | 46 / 55 | 4 |
| S3 + BLITZ, LIT more levels | Jul-Oct16 26 | 11.79 | 54.3 | 2.23 | +20,926 | +5,634 | -2,210 | - | 87 / 10 | 10 |
| S4 = S1 + OF (flag) | Sep28-Nov26 | 7.50 | - | 2.94 | +18,733 | - | - | 80 / 13 | 80 / 21 | 4 |
| S1 same days | Sep28-Nov26 | 6.82 | - | 3.03 | +15,332 | - | - | 72 / 13 | 77 / 23 | 5 |
Builder 50K numbers are within 1-2 points of the 25K ones (same trades x2 vs a target and floor x2): `results.json` stacks.*.evals.

## 3. Pre-registered verdicts (Bonferroni over 6: added trades need p < 0.0083)
| variant | vs | added trades (outside Jan-Jun) | verdict | first reasons |
|---|---|---|---|---|
| L1 LIT all hours | L0 | 286, -$13,215, mean -$46, p 0.80 | REJECT | less $ in Jan-Jun and Jul-Oct, 2021-25 -$276/mo, 25K pass 84 -> 75% |
| L2 LIT more levels | L0 | 14, -$2,766, p 1.0 | REJECT | ~no new trades, less $ Jul-Oct |
| A1 ATLAS any time | A0 | 1,425, -$20,572, p 0.75 | REJECT | less $ in every span; 25K fail 6 -> 56% / 10 -> 83% |
| S1 + BLITZ | S0 | 1,854, +$4,517, mean +$2.4, p 0.18 | REJECT | 25K fail +0.9 / +3.0 pts, pass lower both halves, edge not proven |
| S2 everything all hours | S0 | 3,441, -$18,532, p 0.71 | REJECT | -$22.5k Jan-Jun, -$9.3k Jul-Oct, 25K fail 5 -> 37% / 4 -> 67% |
| S3 + BLITZ + more levels | S0 | 1,862, +$2,723, p 0.29 | REJECT | as S1, slightly worse |

## 4. ATLAS at the measured +4.9 ticks a entry (real fills)
| | 2021-25 | Jan-Jun 26 | Jul-Oct16 26 | Oct17-Dec3 |
|---|---|---|---|---|
| A0 ATLAS today | PF 1.05, +$16,530 | PF 2.95, +$47,258 | PF 2.14, +$11,341 | PF 3.09, +$12,114 |
| A1 ATLAS any time | PF 0.91, -$53,690 | PF 1.30, +$16,518 | PF 0.76, -$8,036 | PF 1.87, +$10,587 |
| S0 LIT + ATLAS | PF 1.00, +$61 | PF 3.59, +$70,780 (25K 89/11) | PF 2.45, +$18,995 (78/19) | PF 2.87, +$11,690 |
| S1 + BLITZ | PF 1.01, +$5,551 | PF 3.17, +$76,635 (94/6) | PF 2.19, +$20,488 (90/7) | same as S0 |
At real fills the 25K 30-day pass/fail of S0 falls to 89/11 and 78/19 in 2026, and S1 (+BLITZ) is BETTER there (94/6, 90/7).
Not a pass (the verdict uses the backtest cost, fixed in DESIGN), but it is the one lead here: BLITZ next to ATLAS when ATLAS
pays the measured slippage. Matches allstrats 2026-11-28 card 1 (BLITZ on the Rapid eval). Owner keeps BLITZ on paper.

## 5. Correlation of daily $ (Pearson)
| pair | 2021-25 | 2026 to Dec 3 | OF days (Sep 28-Nov 26) |
|---|---|---|---|
| LIT ~ ATLAS | 0.11 | 0.08 | -0.01 |
| LIT ~ BLITZ | 0.01 | -0.06 | -0.10 |
| ATLAS ~ BLITZ | 0.05 | 0.02 | -0.04 |
| LIT ~ OF | - | - | 0.05 |
| ATLAS ~ OF | - | - | 0.13 |
| ATLAS members (EMA ~ MACD ~ S/R) | -0.01 to 0.02 | -0.08 to -0.06 | - |
| LIT ~ ATLAS EMA | 0.11 | 0.21 | - |
Everything is close to uncorrelated: stacking does diversify. The problem is not correlation, it is that the added trades
(off-hours LIT / ATLAS, BLITZ) have no proven edge.

## 6. Plain answers to the owner's ask
- "Trade more, not time specific": the time windows ARE the edge. Removing them adds 3-12 trades a week of losing trades
  (confirmed again with 7 more weeks of data and today's LIT settings). More trades must come from NEW strategies (freq-a,
  freq-b) or order flow, not from loosening LIT / ATLAS.
- "Pass evals in 7-10 days": today's LIT + ATLAS on one eval already does it in a 2026-like market (median 5-10.5 trading days,
  73-95% pass within 30). In a 2021-25-like market nothing here passes (70% fail). Sizing plans: lane eval-speed.
- The Oct 17 - Dec 3 stretch: LIT 10 trades, 3 non-losers, -$1,373 (PF 0.02); ATLAS +$12,403 in the backtest. LIT's slump is
  in the backtest too (not a bot bug).
- Order flow HC + DF: best-looking add-on (+$3.4k, 10-day pass +8 pts on 39 eval starts), but on its own 53 discovery days.
  It needs the PC's full-year run (ofcont / of_cands nightly) before it goes near an eval.
