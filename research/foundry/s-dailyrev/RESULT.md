# Foundry wave 2 lane s-dailyrev: result (2026-12-22)

**0 STRONG, 0 WATCH, 4 FAIL.** Daily mean reversion (Connors RSI(2), Double 7s, 3-Day High/Low, IBS) does not make steady money
on NQ in 2021-26. Each one loses at least one period, no placebo passes on both side and time, and every deflated Sharpe is
0.18 or lower (0.95 needed). They also hold overnight / for days, which **no MFFU account allows** (all accounts auto-close
at 16:10 ET). The MFFU-legal form (hold 18:00 -> 15:55, re-enter each evening) loses at least one period too.

PREREG `875084d4` (committed before any run). 20 variants (4 strategies x main + 2 neighbours + brief stop S + MFFU-legal L).
$250 per 1 x ATR(10) of daily range (= 1 micro on NQ), $1.90 + 1 tick every fill. Cells: PF / net $ / $ a month.

| strategy | tr/wk | 2021-25 | 2026H1 | Jul-Oct16 | FRESH Oct17-Dec17 | placebo side / time | DSR | 50K / 25K pass (days) | verdict |
|---|---|---|---|---|---|---|---|---|---|
| D1 Connors RSI(2) < 5 / > 95, SMA200, exit SMA5 | 0.11 | 2.48 / +3,933 / +78 | 0.79 / -872 / -147 | 1.84 / +330 / +93 | all wins / +1,286 / +631 | 0.22 / 0.015 | 0.18 | 4% (95) / 23% (79) | FAIL |
| D2 Double 7s (long > SMA200) | 0.17 | 2.13 / +10,708 / +212 | 4.21 / +3,057 / +514 | 0.04 / -7,948 / -2,240 | no trade | 0.29 / 0.075 | 0.12 | 20% (81) / 50% (57) | FAIL |
| D3 3-Day High/Low, exit SMA5 | 0.11 | 1.20 / +1,154 / +23 | all wins / +941 / +158 | 0.18 / -324 / -91 | no trade | 0.25 / 0.14 | 0.09 | 0.3% / 9% | FAIL |
| D4 IBS < 0.2 long / > 0.8 short, 1 day | 1.62 | 1.22 / +12,973 / +257 | 0.73 / -2,670 / -449 | 1.25 / +2,041 / +575 | 0.58 / -2,433 / -1,195 | 0.14 / 0.040 | 0.14 | 33% (52) / 40% (20) | FAIL |

Max drawdown (main, 2021-25 / 2026H1 / Jul-Oct16): D1 $2,517 / $4,182 / $373; D2 $3,706 / $952 / $7,948; D3 $2,647 / 0 / $394;
D4 $5,223 / $7,449 / $3,612 (FRESH $4,098). Correlation with live LIT / ATLAS days: all between -0.08 and +0.04 (no overlap,
but nothing to add). Month share max: D1 0.30, D2 0.58, D3 0.53, D4 0.42.

## Why each failed (the 3 closest first)
1. **D4 IBS** (closest, the only one that trades often): +$257 a month 2021-25 and +$575 Jul-Oct, but loses 2026H1 (-$2,670) and
   FRESH (-$2,433); 2024 and 2026 are losing years. Random-side placebo p 0.14 = mostly long-NQ beta. Neighbours both make money
   2021-25 (+$1,165 / +$11,955), so not a knife-edge, but the edge is gone in 2026. Same answer as 12-07 IBS_A / IBS_B.
2. **D1 RSI(2)**: right on 3 of 4 periods and time placebo p 0.015, but 0.11 trades a week (30 trades in 5 years), loses 2026H1
   (-$872), side placebo 0.22, DSR 0.18. Too few trades to be evidence; the 11-17 test (RSI2 < 10) also lost a half-year.
3. **D2 Double 7s**: +$10,708 in 2021-25 and +$3,057 in 2026H1, then ONE long held from Oct 12 to Nov 30 2026 through NQ's
   31,170 -> 25,400 drop cost -$7,632 on 1 micro. No stop is the source rule; with the brief's stop (S) it loses every period.
- D3 3-Day High/Low: 31 trades in 5 years, loses 2022, 2023, 2025 and Jul-Oct.

## Extra forms (reported, never used to pick)
- **S (brief default stop 1 tick past the setup extreme):** loses in 2021-25 for all four (D4 -$26,343): a stop just past a
  daily low is hit by normal overnight noise. These systems only work without a tight stop.
- **L (MFFU-legal 18:00 -> 15:55 legs):** D1 +$1,856 / -$463 / +$780 / +$2,200; D2 +$5,818 / +$6,271 / -$3,373 / -$6,215;
  D3 -$127 / +$863 / -$1,044 / +$1,129; D4 +$8,953 / -$3,366 / +$1,605 / +$2,866. Each loses at least one period.
- **ES:** ES 5m starts 2025-04-14, so the SMA200 rules (D1-D3) only trade ES from 2026; D4 ES 2025 +$446, 2026H1 -$3,034,
  FRESH -$2,754.

## Limits
- Daily bars = the RTH 09:30-16:00 session from 5m (the sources use cash ETF data). SMA200 needs 200 days: D1-D3 trade from
  about 2022-08. Positions are forced out at quarterly roll seams (harness rule) and not re-entered (20 of 544 main trades).
- The eval odds use closed daily P&L; MFFU counts open losses intraday, so multi-day holds would fail evals more often.

Re-run (adds ES 2021-25 when the PC history is in `data/ltf/<SYM>NT_1m.csv`):
`python -X utf8 research/foundry/s-dailyrev/run.py`
