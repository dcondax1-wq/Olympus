# Foundry wave 2, lane s-momentum (intraday momentum + dealer gamma) - RESULT

**0 STRONG, 0 WATCH, 5 FAIL (15 variants).** Nothing for the owner to decide. Paper research only; nothing live touched.
Rules fixed first: PREREG.md, commit f376e04a (pushed before any run). Re-run: `python -X utf8 research/foundry/s-momentum/run.py` (~10 min).

## Plain words
- The famous versions of this family were already rejected and were NOT re-run (PREREG table): Gao's plain "first half hour ->
  last half hour", Baltussen's end-of-day hedging flow and its low-GEX subsets, GEX day-type switches.
- The 5 never-tested versions all lose money over 2021-25 at $250 a trade (-$4k to -$88k), and none beats random sides or random
  days (best placebo p 0.22). The "last 30 minutes follows the day" idea made money in 2026 H1 and lost before and after: no edge.
- GEX as the regime (M4: momentum when dealer gamma is below its 1-year median, reversal when above) is the closest, and it still
  loses: -$7,732 over 2021-25, -$1,613 in the fresh window, ES -$2,706.
- Bug found and fixed before the full run: half-day sessions blanked 40 days of afternoon signals in M5 (and the M2/M3 60-day
  thresholds). Fix = averages skip days without that half hour; the rule itself is unchanged.

## Numbers ($250 risk a trade, size follows the stop, max 20 micros, costs in: $1.90 + 1 tick every fill)
P1 2021-10..2025-12 / P2 2026 H1 / P3 Jul1-Oct16 / P4 fresh Oct17-Dec17. Eval = rolling starts in 2021-25 (pass % / median days).

| id | rule (source) | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 | tr/wk | $/mo | max DD | p side / time | DSR (n 15) | ES 2025 | neighbours P1 | 50K / 25K pass (2021-25) | corr LIT / ATLAS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 | first + second-to-last half hour agree (Gao et al. 2018 eta) | 0.74 / 1.32 / 1.17 / 0.32 | -12,196 / +1,197 / +362 / -1,626 | 2.4 | -198 | 15,105 | 0.88 / 0.93 | 0.00 | +755 | -4,237 / -14,191 | 1.7% / 5.1% | 0.01 / 0.00 |
| M2 | Gao r1 on high-volatility days (Gao sec. 4) | 0.79 / 1.34 / 1.38 / 0.73 | -7,507 / +1,072 / +483 / -777 | 1.6 | -109 | 8,506 | 0.79 / 0.79 | 0.00 | -2,974 | -10,672 / -5,052 | 0% / 4.2% | 0.01 / -0.02 |
| M3 | Gao r1 on high-volume days (Gao sec. 4) | 0.80 / 1.62 / 1.05 / 0.47 | -7,311 / +1,599 / +80 / -1,694 | 1.7 | -118 | 10,576 | 0.71 / 0.81 | 0.00 | -1,105 | -8,013 / -5,357 | 18.1% / 14.5% | 0.01 / 0.01 |
| M4 | GEX regime switch, last 30 min (Baltussen et al. 2021) | 0.92 / 1.18 / 1.07 / 0.61 | -7,732 / +1,510 / +291 / -1,613 | 4.5 | -122 | 9,384 | 0.22 / 0.37 | 0.00 | -2,706 | -1,348 / -4,057 | 9.8% / 19.6% | 0.05 / 0.03 |
| M5 | same half hour repeats (Heston-Korajczyk-Sadka 2010) | 0.92 / 0.96 / 0.81 / 0.95 | -88,302 / -4,615 / -13,914 / -2,092 | 62 | -1,757 | 113,354 | 0.43 / 1.00 | 0.00 | -35,443 | -108,347 / -74,747 | 17.6% / 19.1% | 0.02 / 0.02 |

Per 1 micro the picture is the same (P1 net: M1 -$3,528, M2 -$3,061, M3 -$1,695, M4 -$1,735, M5 -$34,072).
Prop note: all intraday, flat at 16:00 (MFFU auto-close 16:10): fits every MFFU account; the live bot's own 15:55 flat rule would need a 16:00 exit.
Full table: results.md; every number: results.json (wave schema); trades: trades_M*_NQ/ES.csv.
