# Lane factory-1 result (2026-12-01, batch night-f1, PAPER ONLY)

**Verdict: NO. None of the 4 ideas passes.** The factory gave NO to all 4 and so do I. The closest miss is the Williams
volatility breakout. Pre-registration: `DESIGN.md` (written before the run). Cards: `cards/<spec>/CARD.md`. Batch:
`cards/_batch/night-f1.md`. Every variant, the +1-tick cost run, the 2x-risk run and the scaled portfolio check: `results.json`
(`robustness.py`). Look-ahead trips: 0 for all 4 specs, so no spec bugs needed fixing. I also checked by reading the code
that the RVOL table only uses earlier dates. The shared checkout stayed clean: cards went to this folder through
`run_lane.py`.

Picked variant per idea. $ figures are at the spec's own risk per trade. NQ 5m history runs 2021-11 to 2026-11.

| idea (risk/trade) | picked | Jan-Jun $/mo (PF) | Jul-Nov $/mo (PF) | 2021-25 $/mo (PF) | trades/wk | max DD Jul-Nov / 21-25 | 50K pass % Jul-Nov | Holm p |
|---|---|---|---|---|---|---|---|---|
| 1 Williams VBO ($1,000) | k 0.5, 3R | +$2,386 (1.97) | +$330 (1.08) | +$983 (1.27) | 2.64 | -$7,821 / -$9,532 | 20.4 | 0.024 |
| 2 Raschke Pinball ($1,000) | 30/70, 2R | +$374 (1.91) | -$389 (0.50) | +$82 (1.10) | 0.79 | -$2,690 / -$6,688 | 0 | 0.57 |
| 3 Zarattini ORB5 + RVOL ($500) | r 1.15, floor 0.1 ATR | -$188 (0.85) | -$579 (0.69) | +$448 (1.32) | 1.53 | -$3,387 / -$7,959 | 0 | 0.37 |
| 4 Williams Oops ($1,000) | g 0.1, gap fill | -$151 (0.64) | +$320 (10.75, 5 trades) | +$161 (1.49) | 0.23 | -$169 / -$2,385 | 0 | 0.37 |

## Findings
- **Williams VBO (nearest miss, paper lead only):** this is a real effect in 2021-25. All 6 variants have PF 1.27-1.36
  there, the placebo p is 0.006 (Holm 0.024) and most of the money comes from the short side. It also works in 2026 Jan-Jun
  (PF 1.97). In Jul-Nov, though, only the picked variant is positive (PF 1.08). The other 5 variants lose $237-$1,845 a month
  there, so the hold-out result is fragile. It does not improve LIT+ATLAS on Jul-Nov, even scaled down to the books' $250 risk.
  Extra costs barely matter: +1 tick each side moves $330 to $303 a month. Doubling the risk doubles the $ but not the PF.
  The idea is to re-check it monthly; there is nothing to adopt.
- **Zarattini ORB + RVOL:** strong in 2021-25 (all 4 variants PF 1.17-1.32), and the ungated r 1.0 variants make
  +$1,276-1,347 a month in Jul-Nov. But every variant loses in Jan-Jun, so the honest pick loses Jul-Nov. No variant wins
  in both 2026 halves.
- **Oops:** positive in 2021-25 for all 4 variants (PF 1.36-1.49), but it loses in 2026 Jan-Jun. It also trades only
  0.2-1.1 times a week, below the owner's 2-4.
- **Raschke Pinball:** wins Jan-Jun on 18 trades, then loses Jul-Nov (PF 0.5). It trades 0.5-0.8 times a week, and 2021-25
  is about flat (PF 1.01-1.27).
- Pattern: all 4 classics hold in 2021-25 but none holds across both 2026 halves. Same story as the 2026-11-23
  popular-classic batch.

## Ready lines for docs/TESTED_AND_REJECTED.md
See `cards/_batch/night-f1.md` (section "Ready lines"). Add to the VBO line: "2021-25 real (placebo p 0.006, all 6 variants
PF >= 1.27) but 5 of 6 variants lose Jul-Nov; paper lead, re-check monthly."
