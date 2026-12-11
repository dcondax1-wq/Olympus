# WAVE 1211 atlas-macd: every ATLAS MACD-at-a-sweep trade. RESULT
**Verdict: REJECT, 0 of 36 fixes pass. Keep the MACD member exactly as it is.** Last 12 months: 59 trades (1.1 a week), PF 2.64, +$30,093 (+$2,412 a month) at $500 a trade.
**Why trades lose:** 2 out of 3 losers never get going, or fail at the 15-minute check. Losers cluster in three situations: a late signal (60+ min after the sweep), little room before the next untaken level, and chop (ADX < 18). The trouble is that the big 8R winners come from those same three situations.
**MACD is the edge:** with the divergence test removed, the same sweep + CISD setup has PF 0.75 / 1.21 / 0.78 (H1 / H2 / 2021-25) against 3.21 / 1.85 / 0.94. With the test inverted, PF is 0.36 / 0.87 / 0.80. The divergence is what makes the money.
**Nearest miss, chop skip (ADX14 5m < 18):** H2 +$2,001 and 2021-25 +$20,505 (from -$9,320 to +$11,185). Holm p 0.004, but H1 is -$6,598, because it cuts 3 big winners. That fails gate 1, so it is a 2027 paper shadow, not a change.
**Costs:** at the measured +4.9 ticks a fill, the 2021-25 member is break-even (+$129) rather than -$9,320. 2023 is the only really bad year (PF 0.57).
No live change. Nothing for the owner to decide.

Pre-registered in DESIGN.md (commit 8b96dbf0) before any number. Runner: `python -X utf8 research/wave1211/atlas-macd/run_autopsy.py`
(~10 s): it asserts 0 identity mismatches vs `second_md.sim_x` (2,638 candidates) and base == `atlas_run.md_trades` (395 trades).
Ledger: `ledger.csv` (395 trades, 2021-11-01..2026-12-03, the WAVE 1211 shared columns + cause / path). Raw: `results.json`.
Data NQ1! 5m + 1m to 2026-12-03 (TradingView futures). $500 a trade in micros, live ATLAS costs (12 ticks entry incl. sim, 11 stop, $1.90 RT).

## Base (live member), $500 a trade
| Split | Trades | /wk | Win % | PF | Net $ | $/mo | Max DD | +4.9-tick net | 25K pass/fail 10d | 25K 30d | 25K med | 50K pass/fail 10d | 50K 30d | 50K med |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 2026 | 29 | 1.13 | 37.9 | 3.21 | +20,375 | +3,343 | -3,107 | +20,979 | 41.4 / 19.5 | 67.2 / 25.8 | 7 | 40.6 / 3.1 | 71.9 / 10.9 | 10 |
| H2 2026 | 23 | 1.03 | 30.4 | 1.85 | +6,148 | +1,153 | -2,247 | +6,548 | 22.3 / 22.3 | 23.2 / 71.4 | 5 | 12.5 / 0.0 | 12.5 / 27.7 | 7.5 |
| 2021-25 | 338 | 1.58 | 18.0 | 0.94 | -9,320 | -183 | -41,786 | +129 | 18.2 / 54.4 | 22.7 / 75.5 | 4 | 12.7 / 16.4 | 24.7 / 62.7 | 12 |
| 12 months | 59 | 1.13 | 33.9 | 2.64 | +30,093 | +2,412 | -4,439 | +31,222 | 31.3 / 22.9 | 47.7 / 50.0 | 7 | 26.0 / 5.0 | 41.2 / 24.8 | 10 |

By year: 2021 (Nov-Dec) PF 1.42 +$2,707 · 2022 1.17 +$5,246 · **2023 0.57 -$17,089** · 2024 0.92 -$3,461 · 2025 1.10 +$2,882 · 2026 2.61 +$26,523.
It is a fat-tail member. The win rate is 18-38%, and a winner's median MFE is 5.5-7.5R. Half a year's money is about 5-8 trades that reach the 8R band.

## Why each loser lost (B: fixed causes, first match; full list in ledger.csv `cause` / `path`)
12 months: 39 losers, -$18,324.
- By first cause:
  - into a level < 1R ahead: 16 (-$7,313)
  - against the 1h + daily trend: 11 (-$4,995)
  - late signal: 9 (-$4,226)
  - stop < 1 ATR: 2 (-$1,271)
  - no context cause: 1
- By path:
  - never worked (MFE < 0.5R): 12
  - failed the 15-minute check: 11
  - hit +1R then lost: 9
  - reached +0.5R then lost: 7

The test of a cause is whether it is rarer among winners. Loser % vs winner %:

| Flag | H1 L / W | H2 L / W | 2021-25 L / W | Reading |
|---|---|---|---|---|
| C4 late signal (>= 60 min after the sweep) | 39 / 18 | 31 / 14 | 38 / 30 | Real in all 3 splits, but the skip loses H1 (-$3,553: it cuts a big winner) and 2021-25 is still -$6,823 |
| C6 chop (ADX < 18) | 17 / 27 | 31 / 0 | 24 / 8 | Real in H2 and 2021-25, reversed in H1 |
| C5 room < 1R to the next untaken level | 100 / 73 | 81 / 57 | 93 / 87 | Real everywhere, but nearly every trade has it (LIT levels are dense), so it cannot be a filter |
| C2 against the 1h AND daily trend | 44 / 45 | 19 / 14 | 33 / 33 | **Not a cause**: winners are just as often against the trend (this is a reversal setup) |
| C7 weak divergence (bottom third) | 17 / 27 | 31 / 43 | 33 / 41 | Not a cause (weak divergences win more often) |
| C1 tier-1 news +-30 min | 0 / 0 | 0 / 0 | 0 / 0 | Never fires: the 02:00-05:00 and 09:30-11:00 windows miss the 08:30 / 14:00 releases |
| C3 stop < 1 ATR | 0 / 0 | 13 / 14 | 0.4 / 1.6 | Rare, not a cause |

Medians, winner vs loser. These hold in all three splits but do not turn into money:
- Winners are more stretched against the 1h EMA50 (ema50_1h_dist_x -1.87 / -1.95 / -0.67 vs -0.79 / -0.72 / -0.53).
- Winners have more room to the next level (0.61 / 0.86 / 0.51R vs 0.24 / 0.60 / 0.24R).
- Winners come sooner after the sweep (6-7 vs 8-9.5 bars).

### The 20 biggest losers of the 12 months, read bar by bar (`losers20.json`, 5m bars in R from entry)
Every one is a full stop of -$506 to -$695. Size times the 12-tick entry cost makes them bigger than $500.
- **Stopped, then it went our way (the extreme was run once more):** 4 of 20.
  - 07-21 S and 08-04 S were stopped in the first 1-2 bars, then traded back through entry.
  - 11-13 L was stopped at -0.74R, then ran to +1.74R within 35 min.
  - 11-18 S dipped, ran +1.44R, then came back.
  - Across all stops: 25% (12 months) and 31% (2021-25) reach +1R from the original entry within 2 hours of the stop. This is a re-entry idea, NOT tested here (next round).
- **Hit +1R / +2R, then went back to the full stop:** 6 (01-13, 05-06, 10-21, 11-30 +6.5R, 03-05, 02-16). A breakeven stop was already tested 11-30 and rejected: it kicks out the 8R winners.
- **Late signal into a nearby level, slow bleed:** 6 (01-02, 12-31, 01-09, 01-14, 04-21, 12-12). There were 13-23 bars between the sweep and the signal, room of 0.1-0.3R, and the trade drifted for 1-3 hours before the stop.
- **Straight through:** 4 (09-22, 01-07, 10-09, 02-10). A trend day continued: the sweep was a breakout, not a reversal.

## The fix screen (C): 36 pre-registered skip rules, each one inside the member's own selection, Holm over 36
0 CANDIDATE, 0 KEEP TESTING, 36 REJECT. Four did not fire in a 2026 half (news, stop < 1 ATR, target_R_hi, atr_ratio_lo).
No rule beat base in both H1 and H2.

Nearest misses, net $ change vs base:

| Rule | H1 | H2 | 2021-25 | Holm p | Why it fails |
|---|---|---|---|---|---|
| skip chop: ADX14 5m < 18 (C6) | -6,598 | +2,001 | +20,505 | 0.004 | H1 loses 3 winners (+$4,597 net cut in 2026). 25K 10-day pass 41.4 -> 39.1% |
| skip ADX below the H1 tercile (18.8) | -9,644 | +2,220 | +21,273 | 0.007 | Same rule. 2026 cuts 5 winners |
| skip room to the next level < 0.20R | -1,080 | -615 | +22,614 | 0.61 | Both 2026 halves are a little worse |
| skip VIX below the H1 tercile (17.1) | -5,023 | -1,894 | +29,884 | 0.89 | H2 trades fall from 1.03 to 0.36 a week |
| skip late signals (C4) | -3,553 | +1,764 | +2,497 | 1.0 | H1 cuts a big winner |
| skip RSI on our side (rsi14_5m_x_hi) | +1,065 | -3,594 | +19,292 | 1.0 | H2 is worse |
| skip low VWAP room (vwap_room_R_lo) | +1,637 | -673 | +1,262 | 1.0 | H2 is worse (gates 2-4 pass, gate 1 fails) |

**How to read this:** the filters that fix 2021-25 (chop, VIX, room) all cost 2026. The member's 2026 money comes from big reversals in calm, choppy, low-VIX mornings, and that is the very kind of trade that lost in 2023-24.
The most honest live lever is not a filter. It is the cost line: at the measured +4.9-tick fills, 2021-25 is break-even, so the member's long-run downside is smaller than the backtest says.

## Is MACD the edge? (D)
The copy of the live code with the divergence test kept equals the live member exactly (same trades).

| Version | H1 n / PF / net | H2 n / PF / net | 2021-25 n / PF / net |
|---|---|---|---|
| D0 live (MACD divergence required) | 29 / 3.21 / +20,375 | 23 / 1.85 / +6,148 | 338 / 0.94 / -9,320 |
| D1 no divergence test (sweep + CISD + a prior swing only) | 92 / 0.75 / -10,164 | 72 / 1.21 / +6,120 | 945 / 0.78 / -100,358 |
| D2 divergence inverted (MACD confirms the new extreme) | 83 / 0.36 / -25,075 | 58 / 0.87 / -3,302 | 866 / 0.80 / -81,891 |

Pre-registered reading: **"the divergence is the edge"** (D0 PF > D1 PF in all three splits).
The MACD test is the member's real filter: it removes 2/3 of the sweep + CISD signals, and those are the losing ones.
The owner's "look deeper into MACD" is answered: the MACD part is the part that works. The losses come from the setup's context, and no context filter survives both 2026 halves.

## Columns not built (null in ledger.csv)
- `ema*_1m_side` is null for 2021-25: there are no 1m bars before 2026.
- `es_nq_smt` is null where the ES 5m bars have gaps.
- `news_tier1_within_30m` uses data/news/events.csv high-impact rows (CPI / NFP / PPI / FOMC). It never fires on this member.

## Ideas for the next round (not tested here, need their own DESIGN)
1. **One re-entry after a stop, same level, same day.** 25-31% of stopped trades reach +1R from the original entry within 2 hours.
2. **Chop skip as a forward paper shadow from 2027-01.** No live change: it fails H1 2026.

## Proposed TESTED_AND_REJECTED line (the lead adds it)
- 2026-12-11 WAVE 1211 atlas-macd: every MACD-member trade, with causes and 36 pre-registered skips (`research/wave1211/atlas-macd/`, DESIGN 8b96dbf0, live macd_sweep identity copy, $500, costs in, H1 pick / H2 + 2021-25 check, Holm 36).
  - Features: divergence strength, stop/ATR, sweep-to-signal delay, EMA21 slope, 1h EMA50 distance, RSI, VWAP room, ATR ratio, VIX, prior-day range, ADX, room to the next level, target R, overshoot. Each was tested with both tercile tails, plus cause skips: news, against the 1h+1d trend, stop < 1 ATR, late >= 60 min, level < 1R, ADX < 18, weak divergence, trend-or-level.
  - Result: 0 of 36. Nearest: ADX < 18 skip, H1 -$6,598 / H2 +$2,001 / 2021-25 +$20,505, Holm 0.004.
  - Divergence ablation: removing the MACD test gives PF 0.75 / 1.21 / 0.78 vs 3.21 / 1.85 / 0.94, so the divergence is the edge.
  - Verdict: NO.
