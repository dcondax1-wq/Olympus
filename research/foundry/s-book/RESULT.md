# s-book result (2026-12-22): FAIL — the near-miss book loses in Jul-Oct 2026; adding it to ATLAS makes ATLAS's 2026 evals worse

**Plain words.** Rule M (PREREG 7ae9eb15, 2021-25 numbers only) picked 8 wave-1 near-misses: Power of Three (S4-5m), Fisher ACD A
and C, Dual Thrust, macro-day premium (C1), POC magnet, Open-Drive, Open-Test-Drive. Each was re-run from its lane's own code (native
2021-25 trades and $ match the leaderboard exactly for all 8) and sized at $250 risk a trade. The book is real money-making on 2021-25
(placebo p 0.005, deflated Sharpe 0.998) but that is the selection window. On the test windows it made +$4,233 (2026 H1), **-$404
(Jul 1-Oct 16)**, +$2,598 (fresh Oct 17-Dec 17): one losing period = FAIL (not WATCH either). 2026 as a whole: +$6,427, PF 1.17,
about $560 a month at $250 a trade with ~9 trades a week. Eval odds in 2026 are poor (50K 23%, 25K 30%).
Next to live ATLAS it is nearly uncorrelated (daily corr 0.016) but it is much weaker: ATLAS + book in 2026 passes the 50K eval 79%
vs ATLAS alone 91%, the 25K 56% vs 72%. **Do not add it.**

## The book (equal risk $250 a trade, costs in)
| period | trades | /wk | PF | net $ | $/month | max DD $ | win % |
|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 (selection, not proof) | 2,326 | 10.6 | 1.27 | +59,336 | +1,176 | 6,010 | 49.8 |
| 2026 H1 | 226 | 8.7 | 1.23 | +4,233 | +712 | 3,144 | 51.3 |
| 2026 Jul 1-Oct 16 | 144 | 9.3 | **0.97** | **-404** | -114 | 4,760 | 46.5 |
| FRESH Oct 17-Dec 17 | 82 | 9.3 | 1.39 | +2,598 | +1,276 | 1,254 | 53.7 |

Gauntlet: periods FAIL (Jul-Oct) | placebo side 0.005 / time 0.005 (book null = sum of member nulls, 200 draws) | DSR 0.998
(n_variants 4) | ES 2025 (Apr-Dec) +$1,044, PF 1.02 | neighbours PF floor 1.10 = same 8 (+$59,336), 1.20 = drops OTD (+$54,980) |
top month 16% | 50K pass 39.6% (18 days median), 25K 31.2% (6 days); 2026 starts only: 23.3% / 30.2% | corr LIT -0.007, ATLAS 0.03 |
up to 5 positions open at once | prop_note: flat by 16:00 ET, fits every MFFU account by time; C1 holds through CPI/PPI/NFP/FOMC,
which the Rapid funded news window bans.
Native lane sizes (check row, not equal risk): 2026 H1 +$2,765, Jul-Oct -$244, fresh +$6,264: same verdict.

## Members (equal risk; 2021-25 / 2026 H1 / Jul-Oct / fresh net $; own placebo p side / time)
| id | 2021-25 | H1 | Jul-Oct | fresh | p | ES |
|---|---|---|---|---|---|---|
| S4-5m Power of Three | +11,179 | +3,590 | +236 | +1,477 | 0.01 / 0.01 | +4,885 |
| ACDA Fisher ACD A | +18,957 | +2,367 | -1,973 | +865 | 0.005 / 0.005 | -1,180 |
| ACDC Fisher ACD C | +3,815 | +12 | +289 | +910 | 0.15 / 0.03 | +1,504 |
| DUAL Dual Thrust | +3,122 | +42 | -197 | +144 | 0.02 / 0.01 | +707 |
| C1 macro-day premium | +4,429 | -231 | +136 | -521 | 0.15 / 0.07 | -1,041 |
| auction-POC | +6,715 | +74 | +609 | -192 | 0.13 / 0.02 | -778 |
| auction-OD Open-Drive | +6,764 | +462 | +1,301 | +101 | 0.01 / 0.01 | -353 |
| auction-OTD Open-Test-Drive | +4,356 | -2,082 | -805 | -185 | 0.49 / 0.39 | +1,015 |
The Jul-Oct loss is ACDA (-$1,973) plus OTD (-$805). Without OTD (the PF 1.20 neighbour) every period is positive (Jul-Oct +$401,
PF 1.04): a knife-edge on one member, so it does not rescue the verdict (neighbours are sensitivity only).

## Book + live ATLAS ($250 a trade; ATLAS = research/anatomy/trades_atlas.json to 2026-10-13 + engine/second.py replay to 12-21, parity OK)
| period | ATLAS alone net / PF | book + ATLAS net / PF | max DD together |
|---|---|---|---|
| 2021-25 | +15,162 / 1.09 | +74,498 / 1.19 | 12,599 |
| 2026 H1 | +25,737 / 3.02 | +29,970 / 1.95 | 2,037 |
| Jul-Oct | +8,228 / 2.73 | +7,825 / 1.44 | 5,560 |
| fresh | +3,940 / 1.77 | +6,538 / 1.56 | 1,963 |
Eval pass (2026 starts): ATLAS alone 50K 90.7% / 25K 72.1%; with the book 79.1% / 55.8%. More money in 2021-25, worse evals in 2026.

## Notes
- Variants: 4 (book main, PF-floor 1.10, 1.20, book + ATLAS). The rule file is pick.py (PREREG said select.py: renamed only because
  that name hides Python's own `select` module; the rule is unchanged).
- Re-run: `python -X utf8 research/foundry/s-book/book.py` (~30 s). Members are 5m; the lanes' 1m versions are out by rule M.1 until
  the 2021-25 1m history lands, then the leaderboard and this rerun pick them up.
