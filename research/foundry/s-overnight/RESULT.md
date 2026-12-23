# s-overnight (Foundry wave 3, night 12-23): the Globex session - RESULT

**Plain words: 0 STRONG, 0 WATCH, 7 FAIL.** Nothing here makes money in every period. The overnight session gives no edge that holds
from 2021-25 into 2026 once costs are in. Nothing changes live. PREREG commit 2dd69549 (committed alone, before any run); 35 variants.

All $ at $250 risk a trade (size follows the stop), costs in ($1.90 a micro round trip + 1 tick every fill), NQ 5m.
Periods: 2021-10..2025-12 / 2026 H1 / 2026 Jul1-Oct16 / fresh Oct17-Dec17. Every trade opens and closes inside RTH: fits every MFFU account.

| id | rule (source) | net $ by period | $/month by period | PF by period | trades/wk | max DD | placebo p side / time | DSR | ES 2025 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| O5 | Open drive vs fade after a gap >= 0.5 ATR (Dalton, Mind Over Markets) | +19,339 / -1,046 / +654 / -872 | +383 / -176 / +184 / -428 | 1.66 / 0.81 / 1.23 / 0.57 | 1.1-1.8 | $3,110 | 0.09 / 0.01 | 0.67 | +$2,931 | FAIL |
| O1 | London continuation into NY (Kathy Lien 2008) | +2,741 / +1,905 / +1,059 / +1,059 | +54 / +320 / +299 / +520 | 1.06 / 1.42 / 1.55 / 1.77 | 1.7-1.8 | $4,491 | 0.33 / 0.29 | 0.08 | -$834 | FAIL |
| O2 | Full gap and go at 10:00 (Andrews; Reznicek) | -1,798 / +59 / -1,655 / +3,224 | -36 / +10 / -466 / +1,583 | 0.96 / 1.01 / 0.65 / 2.26 | 1.3-1.9 | $9,954 | 0.10 / 0.29 | 0.17 | -$8,571 | FAIL |
| O3 | Partial gap fill to the prior close (Reznicek / Andrews) | -7,325 / +1,779 / +21 / +31 | -145 / +299 / +6 / +15 | 0.86 / 1.39 / 1.01 / 1.02 | 1.8-2.1 | $10,060 | 0.64 / 0.74 | 0.00 | -$691 | FAIL |
| O4 | Fade the overnight return, stop beyond the ON extreme (Branch & Ma 2012) | +7,446 / -6,517 / -4,266 / -5,774 | +148 / -1,096 / -1,202 / -2,834 | 1.04 / 0.73 / 0.67 / 0.39 | ~5 | $20,876 | 0.59 / 0.59 | 0.04 | +$14,413 | FAIL |
| O6 | Oops! (Larry Williams 1999) | -4,282 / -3,961 / -2,153 / -1,020 | -85 / -666 / -607 / -501 | 0.89 / 0.34 / 0.25 / 0.36 | 1.2-1.5 | $12,521 | 0.14 / 0.37 | 0.02 | -$2,034 | FAIL |
| O7 | Nearer overnight extreme as the NY target (ShadowTrader / Andrews) | -5,213 / +876 / -1,955 / -993 | -103 / +147 / -551 / -488 | 0.88 / 1.15 / 0.58 / 0.67 | 1.5-2.1 | $9,405 | 0.81 / 0.93 | 0.00 | -$6,737 | FAIL |

Eval (Builder 50K $91.80 / 25K $63-$43, 2026 H1 start every day, pass % / median days): O1 100% / 79 and 36.7% / 33; O3 14% / 94 and
52% / 48; O7 2% / 70 and 58% / 40; the rest 0-19%. Correlation with live LIT / ATLAS days: all between -0.03 and +0.06.

## The 3 closest and why they fail
1. **O5 open drive vs fade after a big overnight move:** +$19.3k (PF 1.66) in 2021-25, both neighbours +$18.3k / +$12.7k, ES +$2.9k,
   time placebo p 0.01 - but it LOSES 2026 H1 (-$1,046, PF 0.81) and the fresh window (-$872, PF 0.57); DSR 0.67. A 2021-25 edge that
   stopped working this year (the same flip as the 11-17 London fade and the 12-07 gap fades).
2. **O1 London continuation:** positive in all four periods (+$54 / +$320 / +$299 / +$520 a month) but 2021-25 is break-even (PF 1.06),
   placebo p 0.33 / 0.29 (no better than random sides / times), ES 2025 -$834, the 0.35 ATR neighbour -$2.8k. Not WATCH (needs PF >= 1.10
   in 2021-25 and p < 0.10).
3. **O2 full gap and go:** only the fresh window wins (+$3.2k); 2021-25 -$1.8k, Jul-Oct -$1.7k, ES -$8.6k.

O4 is the mirror lesson: fading the night won 2021-25 (and ES 2025 +$14k) but lost every 2026 window badly; going with the night
would be the same coin with costs on both sides. The 1-minute second look (2026 only) gives the same fills as the 5-minute run for
every rule (market entries at bar opens, exits on stop / target prices).

## Skipped (already tested, not re-run; see PREREG section 1)
Asia range breakout and fade at the London open, London fade at the NY open, overnight high / low sweep fade, overnight inventory
correction, unconditional Dalton open types, ATR-bucket gap fades, ADX Gapper, weekend gaps, overnight drift, Gao momentum.

## Re-run
`python -X utf8 research/foundry/s-overnight/run.py` (60 s). When the PC's 1-minute 2021-25 history lands, the 1m second look covers
2021-25 by itself (H.load_bars "1m").
