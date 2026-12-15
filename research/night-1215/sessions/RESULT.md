# Night 1215 "sessions": more trades from other NQ hours. Verdict: 0 of 7 PASS. Keep today's hours.

Pre-registered in `DESIGN.md` (commit 81a354a5, written before any number). Code `build.py` (streams) + `sessions.py` (score)
-> `results.json`. NQ1! TradingView 5m 2021-11.. + 1m 2026, to 2026-12-11. Costs in (LIT engine/costs.py; ATLAS incl. the
measured +4.9 ticks an entry). LIT on the Builder 50K, ATLAS on the 25K. PAPER ONLY, nothing live changed.

**Plain words:** the live hours are not an accident. Every extra session slot either loses money on its own added trades
or adds so few trades it doesn't matter. The only one that made money (V4, overnight high/low sweep at the NY open) adds
16 trades in 5 years (~$20 a month) and none in Jul-Dec 2026.

## Today's live set (the bar)
| | span | trades/wk | PF | net $ | $/month | max DD $ | eval pass/fail 30 days | median days to pass |
|---|---|---|---|---|---|---|---|---|
| LIT (50K) | 2021-25 | 2.39 | 1.02 | +1,803 | +35 | -19,345 | 20 / 47 | 15.5 |
| | 2026 H1 | 3.12 | 4.79 | +32,285 | +5,297 | -2,196 | 84 / 17 | 10 |
| | 2026 H2 (to Dec 11) | 2.12 | 2.30 | +8,595 | +1,530 | -1,396 | 51 / 0 | 14 |
| ATLAS (25K) | 2021-25 | 5.05 | 1.04 | +14,504 | +284 | -39,039 | 30 / 69 | 5 |
| | 2026 H1 | 4.26 | 2.87 | +45,287 | +7,430 | -2,439 | 89 / 11 | 7 |
| | 2026 H2 | 3.22 | 2.34 | +23,157 | +4,121 | -3,070 | 78 / 14 | 8.5 |
| Book LIT+ATLAS | 2021-25 / H1 / H2 | | | | +319 / +12,727 / +5,651 | -47,907 / -2,717 / -3,189 | | |

## The 7 variants (each = live set + ONE extra slot)
| # | idea | added trades 2021-25 / H1 / H2 (n, net $, PF) | strategy net $ 2021-25 / H1 / H2 (live above) | book $/month 2021-25 / H1 / H2 | book max DD H1 / H2 | eval fail 30d | verdict |
|---|---|---|---|---|---|---|---|
| V1 | LIT London slot 02-05 (NY trade still allowed after a London trade) | 58 -$2,844 PF 0.77 / 13 -$1,565 PF 0.11 / 6 -$233 PF 0.67 | -1,326 / 30,250 / 8,361 | 258 / 12,393 / 5,609 | -3,356 (+24%) / -3,189 | 50 / 16 / 0 | **FAIL** |
| V2 | LIT NY-afternoon slot 13:30-15:30 | 17 -$1,134 PF 0.35 / 0 / 3 +$30 | 311 / 32,285 / 8,625 | 290 / 12,727 / 5,656 | same | 47 / 17 / 0 | **FAIL** |
| V3 | LIT Asia slot 19-23 (subset of the rejected Asia slot) | 149 -$3,382 PF 0.92 / 27 -$3,139 PF 0.13 / 16 +$5,426 PF 3.49 | 4 / 27,115 / 14,713 | 284 / 11,878 / 6,740 | -3,070 / -3,189 | 67 / 38 / 0 (+20 pts) | **FAIL** |
| V4 | LIT overnight-high/low sweep at the NY open 09:30-11:00 | 13 +$1,008 PF 2.15 / 3 +$412 / 0 | 2,811 / 32,697 / 8,595 | 339 / 12,794 / 5,651 | same | 47 / 14 / 0 | **FAIL** (too rare) |
| V5 | ATLAS S/R in London 02-05 | 96 +$3,324 PF 1.11 / 6 -$79 PF 0.96 / 9 -$2,776 PF 0.25 | 13,477 / 45,208 / 20,381 | 299 / 12,714 / 5,157 | same | 68 / 19 / 34 (+20 pts) | **FAIL** |
| V6 | ATLAS NY afternoon 13:30-15:45 (EMA+MACD+S/R) | 271 -$19,018 PF 0.74 / 20 -$872 PF 0.83 / 13 -$530 PF 0.86 | -5,177 / 44,415 / 22,627 | -66 / 12,583 / 5,556 | -3,617 (+33%) / -4,127 (+29%) | 72 / 23 / 23 | **FAIL** |
| V7 | ATLAS Asia 19-23 (S/R only) | 36 -$6,851 PF 0.51 / 5 -$1,146 PF 0.44 / 5 +$1,629 | 6,734 / 44,141 / 24,787 | 167 / 12,539 / 5,941 | same | 71 / 13 / 14 | **FAIL** |

Holm over 7 on the added trades' mean $: best V4 p 0.10 -> Holm 0.71; all others 1.0. Trades/week: V3 is the only one over 4
(4.02 in H1). Per-span tables with eval pass rates: `results.json`.

## Why each failed (short)
- **V1 London slot:** the 2nd trade after a London trade loses in every span (-$4,642 total) and the weekly 2-stop rule then
  halves later trades; H1 book DD +24%.
- **V2 NY afternoon (LIT):** fires ~4 times a year; loses in 2021-25 (PF 0.35), zero trades in H1.
- **V3 Asia 19-23:** same story as the rejected 18-02 Asia slot: +$5.4k in Jul-Dec but -$3.1k in Jan-Jun and -$3.4k in
  2021-25; the 50K eval fail rate jumps +20 pts in 2021-25 and H1 (Asia losers eat the daily room before the NY trade).
- **V4 ON high/low sweep at the NY open:** the only profitable idea (+$1,420 on 16 trades, 0.06/week) but 0 trades in
  Jul-Dec 2026 and not significant. LIT already takes most of these setups as its normal day trade. Not worth a change.
- **V5 ATLAS S/R London:** +$3.3k in 2021-25, but -$2.9k in 2026 and the 25K eval fail rate H2 14 -> 34%.
- **V6 ATLAS NY afternoon:** clear loser (-$20.4k on 304 added trades, PF 0.74-0.86 every span; books DD +29-33%).
- **V7 ATLAS Asia:** S/R evening reclaims lose in 2021-25 and H1 (win rate 20-22%).

## Logged deviation from DESIGN (forced by the engine, found while checking the streams)
V7: the engine's MACD member exits every evening trade FLAT on its entry bar (flat rule 15:55 has no evening session), and EMA
produces 0 evening trades. So V7 is scored on S/R only; as built with MACD included it is worse (added PF 0.25 in 2021-25).
ATLAS Asia for EMA / MACD is "engine cannot test", not "tested and failed".

## What this means for money
No variant raises the book's $/month in all three spans without breaking the 20% drawdown rule. The live hours (LIT
02:00-15:30 one a day; ATLAS EMA 03:00-09:30, MACD 02:00-05:00 + 09:30-11:00, S/R 09:30-12:00) stay. More trades from these
two edges would have to come from the PC being on more often (missed live signals), not from new hours.
