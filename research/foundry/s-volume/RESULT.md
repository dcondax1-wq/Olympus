# Foundry wave 2, lane S-VOLUME: result (2026-12-22)

**0 STRONG, 0 WATCH, 7 FAIL.** Volume-based setups from bars (Tom Williams VSA, Wyckoff, volume breakout), the canonical rules,
no tuning. PREREG 0b2ec2e1 (committed alone, before any run). 24 variants counted (7 rules x 3 + 3 one-minute looks).
$250 risk a trade, size follows the stop, costs in ($1.90 a micro + 1 tick every fill). Periods: 2021-25 / 2026 H1 / 2026 Jul-Oct 16 / fresh Oct 17-Dec 17.

| rule | trades/wk | PF (4 periods) | net $ (4 periods) | $/month 2021-25 | max DD 2021-25 | ES Apr-Dec 2025 | placebo side / time | DSR | tier |
|---|---|---|---|---|---|---|---|---|---|
| W1 No demand / no supply, 5m | 2.5 | 1.02 / 1.13 / 1.09 / 1.43 | +1,269 / +1,035 / +468 / +1,257 | +$25 | $4,880 | -$3,139 | 0.06 / 0.03 | 0.07 | FAIL |
| W5 Volume breakout, 5m | 2.3 | 1.07 / 0.76 / 1.31 / 2.03 | +4,155 / -2,144 / +903 / +1,549 | +$82 | $5,450 | -$1,342 | 0.11 / 0.07 | 0.08 | FAIL |
| W4 Wyckoff spring / upthrust, daily range | 0.2 | 1.88 / 0.00 / 0.82 / - | +9,768 / -1,042 / -248 / 0 | +$194 | $4,075 | -$3,214 | 0.28 / 0.01 | 0.18 | FAIL |
| W3 Climax / stopping volume, 5m | 1.1 | 0.86 / 0.59 / 0.75 / 1.15 | -4,606 / -2,451 / -695 / +250 | -$91 | $6,886 | -$758 | 0.51 / 0.82 | 0.00 | FAIL |
| W2 No demand / no supply, daily | 0.05 | 0.47 / - / 0.00 / - | -2,009 / 0 / -1,132 / 0 | -$40 | $2,673 | 0 trades | 0.70 / 0.93 | 0.00 | FAIL |
| W5D Volume breakout, daily | 0.04 | 0.21 / 0.00 / 0.00 / 0.51 | -8,220 / -490 / -605 / -2,402 | -$163 | $8,220 | -$2,078 | 0.95 / 1.00 | 0.00 | FAIL |
| W3D Climax, daily | ~0 | 2 trades in 5 years | +591 / 0 / 0 / -787 | - | - | 0 trades | - | - | FAIL |

Closest 3:
1. **W1 No demand / no supply (5m)**: the only rule with money in all 4 periods, but PF 1.02 over 2021-25 (+$25 a month: costs
   eat it), neighbours lose (K=1 -$8,080, K=3 -$961 over 2021-25), ES -$3,139, DSR 0.07. Eval pass 50K 3% / 25K 26%. Corr LIT ~0.
2. **W5 Volume-spike breakout (5m)**: +$4,155 2021-25 and both neighbours positive, but 2026 H1 -$2,144 (PF 0.76), ES -$1,342,
   placebo p 0.11 / 0.07, one month = 59% of the profit. Eval 50K 9% / 25K 19%.
3. **W4 Wyckoff spring / upthrust (daily trading range)**: +$9,768 2021-25 (PF 1.88, time placebo p 0.01) but only 46 trades in
   4 years and 2026 lost (-$1,290 on 6 trades), ES -$3,214, DSR 0.18; it holds overnight, which no MFFU account allows.

The rest lose: VSA climax bars (W3) lose in 2021-25 and both 2026 spans; the daily VSA / climax / breakout rules almost never fire
on NQ (0.04-0.05 a week) and lose when they do.

**1-minute volume-at-price second look (2026 only, descriptive):** requiring the bar's volume to sit at the "right" end of the bar
(Williams: volume on the low = supply absorbed) made W1 worse (131 trades PF 1.15 -> 60 trades PF 0.89) and W3 still loses
(PF 0.72 -> 0.79); W5 with volume at the breakout side PF 1.01 -> 1.08 (97 trades, +$1,025): too small to matter.
Prop: intraday rules (W1, W3, W5) fit every MFFU account; daily rules hold overnight -> no MFFU account allows it.

Verdict: volume read from TradingView bars is not an edge on NQ: the VSA definitions cost money or are flat after costs, the
same as the volume gates tested before (E2 2026-11-13, ICT lab 2 2026-11-25). Nothing adopted.

Caveats: ES data starts 2025-04-14, so "ES 2021-25" = Apr-Dec 2025. Eval odds ignore the soft daily pause. Min 1 micro, so wide
daily stops risk more than $250. Every number: results.json; 1m look: vap_2026.json; trades: trades_*.csv; log: run_full.log.

## Re-run on new data
`python research/foundry/s-volume/run.py` - same rules; the 1m look uses the full 2021-25 NinjaTrader 1m history automatically
once `tools/nt_hist_1m.py build` has made data/ltf/NQNT_1m.csv (then W1/W3/W5-VAP become full tests).
