# s-leadlag RESULT (foundry wave 3, night 12-23): ES / NQ intermarket. 0 STRONG, 0 WATCH, 4 FAIL.

**Plain words:** none of the 4 ES/NQ rules makes money. ES does not lead NQ at the 5-minute scale (no lag effect in any period),
SMT at the overnight high/low loses, the overnight NQ/ES gap fade is a handful of trades, and "both break together" does not
rescue the prior-day-high/low breakout. Nothing goes to paper or live.

PREREG 465b6c2d (committed before any run). 14 variants. $250 risk a trade (size follows the stop), costs in ($1.90 + 1 tick
every fill, both legs for the spread). **ES 5m only from 2025-04-14: the "2021-25" slot = 2025-04-14..12-31; 2021-10..2025-03 cannot
be tested today, and the 1-minute lead-lag cannot be tested at all (no ES 1m file).**

| rule | net $ 2025-Apr..Dec / 2026H1 / Jul-Oct16 / fresh | PF same | tr/wk | max DD | placebo p side / time | DSR | ES check | verdict |
|---|---|---|---|---|---|---|---|---|
| L1 SMT at the overnight high/low (NY AM, reclaim) | -2,582 / +1,356 / -2,459 / -27 | 0.67 / 1.41 / 0.30 / 0.98 | 1.4 | $4,606 | 0.87 / 0.83 | 0.002 | -1,541 | FAIL |
| L2 ES-leads-NQ 15-min residual catch-up | -4,348 / +4,983 / +951 / -2,125 | 0.87 / 1.20 / 1.10 / 0.70 | 10 | $7,140 | 0.17 / 0.15 | 0.03 | -16,286 | FAIL |
| L3 overnight NQ/ES gap z, fade, MNQ+MES spread | -483 / +734 / +1,538 / -559 | 0.44 / 1.75 / inf / 0.24 | 0.3 | $945 | 0.39 / 0.20 | 0.14 | n/a (2 legs) | FAIL |
| L4 PDH/PDL breakout only when ES also broke | -225 / +2,604 / -2,842 / +239 | 0.98 / 1.33 / 0.52 / 1.06 | 2.5 | $4,604 | 0.34 / 0.33 | 0.04 | -1,145 | FAIL |

- L4 control (same breakout, no ES condition): +201 / +1,327 / -1,947 / -472. The ES filter changes which days trade, not the result.
- L3 continuation mirror: -2 / -431 / -1,307 / +872. Neither direction works.
- Neighbours (2025-Apr..Dec net): L1 -1,971 / -2,476; L2 -6,133 / -2,779; L3 -836 / +87; L4 -1,212 / -703.
- Eval odds (2026H1 starts, $250 risk): L1 50K 0% / 25K 9%; L2 65% / 55% (from its 2026H1 run only; it loses 2025); L4 61% / 48%;
  L3 too few trades to mean anything. Correlation with live LIT / ATLAS days: all between -0.04 and +0.14.
- Lead-lag diagnostic (diag.json), OLS of NQ 5m return on ES's previous 5m return, Newey-West t: +0.24 / -0.31 / -0.66 / -0.87
  across the 4 periods (and ES on NQ's lag: +0.16 / -0.17 / -0.23 / +1.08). Same-bar correlation 0.89-0.96. Any ES lead is faster
  than 5 minutes; a 5m bot cannot use it. 1-minute needs an ES 1m file (none in the repo).

Closest 3 FAILs: L4 (2025 nearly flat, PF 0.98, but Jul-Oct PF 0.52 and placebo p 0.33), L2 (2026H1 +$4,983, but 2025 -$4,348,
fresh -$2,125, ES -$16k), L3 (2 of 4 periods up, but only ~0.3 trades a week and p 0.20-0.39).

Prop: every rule is intraday and flat 15:55 = fits every MFFU account; L3 holds MNQ and MES in opposite directions at once
(check MFFU's hedging rule before any use; moot since it fails).

Re-run (when the PC's ES history lands in data/ES_5m.csv or QUANT_DATA): `python -X utf8 research/foundry/s-leadlag/run.py`

Note: one bug fixed before the full run (code only, no rule change): L3's 20-session history counted days without a value, so
each holiday blanked 20 days of signals; the history now takes the last 20 sessions that have a value, as PREREG says.
