# LIT slump, 2026-12-15 night: bug, normal drawdown, or a new market?

Paper research only. No live file, size or setting touched. Data: TradingView NQ1! 5m + 1m to Fri 2026-12-11 (futures), the live
LIT settings, run regenerated with `tools/edge_health.lit_trades` (reproduces run lit_live trade for trade to 10-16), costs in.
Files: `get_trades.py` -> `lit_trades_to_1211.json`, `analyze.py` -> `results.json`, `forward.py` -> `forward.json`, rules
pre-registered in `PREREG.md` (commit b7abadd4) before they were run.

## Plain answer

**Not a bug. A real slump, in a much wilder market, that is rare for 2026's LIT but ordinary for LIT's 2021-25 self.
No pause rule passes. Keep trading at today's size; pausing is the owner's call only if the next 10 LIT trades lose 4.19R+.**

## 1. Bug? No (the -$1,760 is a mixed number)

The "-$1,760 on the LIT accounts since 10-19" (trading/trades.json, acct zlarior) is made of three different things:

| Part | $ | What it is |
|---|---|---|
| Paper rows 10-19, 10-27, 10-28 | -$1,538 | paper twin rows, sized bigger; 10-28 is the SAME trade as the real 10-28 fill (counted twice) |
| ATLAS signals on the LIT accounts | +$770 | 12-02 MACD target +$1,352, 12-04 hand close +$90, 12-09 EMA -$361 and MACD -$311 |
| Real LIT signals | **-$992** | 10-28 -$437, 11-16 -$129, 12-03 -$426 (both accounts) |

Each real LIT fill matches the backtest twin to the R (-1.03 / -1.01 / -1.02 R vs twin -1.02 / -1.02 / -1.02). The twin itself is the
pure backtest (same code, same bars). 12-04..12-11: the backtest has no LIT trade and the PC took none (match). Roll: the data
is on one price basis (shift 0.0, roll 12-11 00:00 ET); after 12-13 the PC runs the roll fix, but the cloud has no bars after
12-11, so 12-14+ is not checkable yet. Sizing: live sizes = twin sizes (1-5 micros, $130-$440 a loss). The board shows the
Zlarior 50K at $51,565 (+$1,565 on the eval).

## 2. How deep is it? (R = one stop)

| Measure | Now | 2026 Jan-Jun | 2026 Jul-Oct | 2021-25 (5m only) |
|---|---|---|---|---|
| Last 10 trades, R | **-6.21** | worse than 98.8% of windows | worse than 100% | worse than 96.4% (11 such slumps) |
| Last 40 sessions, R a week | **-0.78** | worse than 100% | worse than 100% | 17th percentile (ordinary) |
| Chance of a 10-trade run this bad (bootstrap) | | 1.0% | 1.5% | 5.8% |
| Deepest drop from a peak, R | -6.2 | -7.7 | -5.1 | -41.7 |
| Avg R a trade | -0.62 | +0.85 | +0.74 | +0.01 |
| Trades a week | 1.32 | 3.12 | 2.56 | 2.38 |
| Net $ (run sizing) | -$1,373 | +$33,901 PF 4.98 | +$9,919 PF 2.91 | +$1,265 PF 1.01, DD -$19,426 |

What came AFTER the earlier deep slumps (10 trades <= -5R): 2026 twice, next 10 trades +2.5R and +1.7R a trade; 2021-25
eleven times, next 10 trades -0.07R a trade on average (no edge, as always in 2021-25). By year: 2022 +0.29R, 2023 -0.22R,
2024 +0.05R, 2025 +0.01R, 2026 +0.70R a trade. (2021-25 had no 1-minute bars: LIT's 2026 edge is 99% 1m entries, never tested
before 2026; AEGIS litbase.)

## 3. What changed in the market (descriptive, no rule picked from it)

| | 2026 Jan-Jun | Jul-Oct | Slump (10-17..12-11) |
|---|---|---|---|
| VIX median | 18.3 | 15.8 | **20.8** |
| NQ daily ATR, % of price | 1.80 | 1.56 | **3.12** (days of 6-8%) |
| LIT setups a week | 3.12 | 2.56 | **1.32** |
| Trades that reached +1R | 59% | 50% | **20%** |
| Stop / daily ATR | 0.10 | 0.10 | 0.07 (stops small vs the day's swing) |
| With the 20-day trend | 55% | 48% | 60% |
| Before 09:30 ET | 91% | 92% | 80% |

The losing trades share one thing: they never got going (median best move 0.73R; 2 of 10 reached +1R vs 59% in Jan-Jun).
NQ fell 30,200 -> 26,900 with daily swings twice the 2026 norm, so LIT's 40-80 pt stops sit inside normal noise and its
setups halved. Side, trend and hour look like H1. Gating on VIX / ATR / trend was already rejected (sign flips between periods).

## 4. Pause / size-down rules (pre-registered, 3, need ALL periods better)

| Rule | 2026 Jan-Jun | 2026 Jul-Dec 11 | 2021-25 | Verdict |
|---|---|---|---|---|
| Keep trading (today) | +$33,901, DD -$2,196, 3.12/wk | +$8,546, DD -$1,396, 2.16/wk | +$1,265, DD -$19,426, 2.38/wk | |
| P1 pause while light RED | same (never fires) | +$7,280 (-$1,266) | -$1,656 (-$2,921), 1.20/wk | NO |
| P2 half size while RED | same | +$7,913 (-$633) | -$195 (-$1,460) | NO |
| P3 pause after 10 trades <= -4.19R | +$29,033 (-$4,868) | same (fires too late) | -$2,197 (-$3,462) | NO |

All three cost money in every period where they act; none would have skipped a slump trade (they fire after the damage).
In 2021-25, trades after a RED light made +0.04R vs -0.05R after GREEN (edge_health): the light does not predict.
Holm not needed: 0 of 3 pass on raw $.

## 5. $ answer: keep trading vs pause (next ~8 LIT trades, ~$250 a stop, Zlarior 50K now +$1,435 to pass / $1,486 room)

| If LIT from here is like... | Keep trading, next 8 trades | 50K eval: pass / fail | Pause |
|---|---|---|---|
| 2026 Jan-Jun | +$1,696 (10-90%: -$749..+$4,254) | 94% / 6%, ~6 trades | $0, eval waits |
| 2026 Jul-Oct | +$1,475 | 94% / 6%, ~7 trades | $0 |
| 2021-25 (no edge) | +$35 (-$1,274..+$1,530) | 44% / 46%, ~12 trades | $0 |
| The slump goes on (no precedent in 5 years) | -$1,245 | 0% / 100% | $0 |

Weighing by how likely a slump this deep is under each (1-1.5% vs 5.8%, even odds to start): about 80% "2021-25-like, no
edge", 20% "2026 edge on a bad run". Keep trading = about +$340 expected over the next 8 trades, with roughly a 1-in-3 chance
the 50K eval fails ($91.80 to restart); pausing = $0 and no chance to pass. Pausing would only pay if LIT now LOSES on average,
which it never did over any year of 2021-25 except 2023 (-0.22R).

## What would settle it
1. The NQ 1-minute 2021-25 pull on the PC (research/aegis/litbase/DATA_REQUEST.md): tells if LIT's 1m edge existed before 2026.
2. Fix the trades ledger: paper rows and ATLAS-combo fills on LIT accounts should not count as "LIT" (the -$1,760 card).
3. Watch line unchanged: next 10 LIT trades below -4.19R (about -$1,050 at $250) = owner yes/no on pausing LIT.
