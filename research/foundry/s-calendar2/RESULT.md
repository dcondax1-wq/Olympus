# s-calendar2 RESULT (wave 2, night 12-22): 0 STRONG, 0 WATCH, 3 FAIL

**Plain words:** the calendar ideas the lead named (turn of the month, pre-holiday, overnight drift, pre-FOMC, OPEX week) were all
already tested and rejected here before, including their published multi-day / overnight versions (PREREG section 1), so they were
not re-run. Three calendar effects never tested here were pre-registered (PREREG 9cb57279) and run as written. None makes money
reliably: the best (Ariel's "first half of the month" long) is just NQ's normal upward drift - random days do as well (placebo p 0.19 / 0.11)
and it loses in the fresh Oct 17 - Dec 17 window. Nothing changes live.

All $ at $250 risk a trade (size follows a 1.0 x ATR14 stop), $1.90 + 1 tick every fill. Periods: 2021-10..2025-12 / 2026 H1 /
2026 Jul 1 - Oct 16 / fresh Oct 17 - Dec 17. Every rule is one session (18:00 -> 15:55 ET): fits every MFFU account.

| id | rule (source) | PF | $/month | tr/wk | max DD (all) | placebo p side / time | DSR (n 12) | ES 2025 | neighbours 2021-25 | verdict / why |
|---|---|---|---|---|---|---|---|---|---|---|
| K1 | long trading days -1..+9 of each month (Ariel 1987) | 1.10 / 1.52 / 1.16 / 0.81 | +100 / +320 / +76 / -226 | 2.3 | $5,499 | 0.19 / 0.11 | 0.29 | +$985 | +$5,087 / +$5,452 | FAIL: loses fresh, PF < 1.15 in 2021-25, placebo, DSR |
| K2 | short the month-end cash-sale day T-3 (T+2) / T-2 (T+1) (Etula et al. 2020 RFS) | 1.40 / 2.91 / 4.77 / 0.00 | +26 / +58 / +93 / -63 | 0.2 | $559 | 0.12 / 0.04 | 0.37 | -$194 | -$1,221 / -$408 | FAIL: fresh loses (2 trades), ES loses, both neighbours lose (knife-edge), DSR |
| K3 | long +-7 days around each new moon (Dichev & Janes 2003) | 1.05 / 1.40 / 0.70 / 0.58 | +55 / +203 / -273 / -487 | 2.5 | $2,595 | 0.44 / 0.55 | 0.06 | -$439 | +$649 / +$2,503 | FAIL: loses Jul-Oct and fresh, placebo, ES, one month = 68% of profit |

Evals (2026 H1 starts, $250 a trade): K1 50K 100% pass but a median 119 trading days, 25K 49% / 33 days; K2 too few trades to finish
an eval; K3 50K 0%, 25K 54% / 73 days. Correlation with live LIT / ATLAS days: all within +-0.05 (unrelated, but nothing to add).
Owner prices for reference: Builder 50K $91.80, 25K $63 / $43, Rapid 25K $97.20.

Honest limits: ES 5m starts 2025-04-14 (ES "2021-25" = 2025 Apr-Dec). Trading days = the NQ day table, which counts Globex holiday
sessions (e.g. Memorial Day) as days, so a month-position can be off by one around a holiday (as pre-registered). K2 is ~12 trades a year.
Variants run: 12 (3 rules x 3 on NQ + 3 on ES). Full table: results.md; numbers: results.json; trades: trades_<id>_<sym>.csv.
Re-run: `python -X utf8 research/foundry/s-calendar2/run.py` (daily holds: the PC's 1m / order-flow pull changes nothing; the fresh window grows).
