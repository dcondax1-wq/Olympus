# Empire news: trade the second move / drift (2026-11-30). Verdict: REJECTED, 0 of 4 pass.
Pre-registered in DESIGN.md (commit 5abf5d94) before any run. NQ 5m, $250 risk a trade, costs $1.90 + 4 ticks slippage on
entries and stop / market exits (stress 8 + 6). PF / net $ (n). Placebo = same clock on non-event days, 2021-25.
| Variant | 2021-25 | 2026 H1 (pick) | 2026 Jul-Nov20 (check) | Placebo PF | Walk-fwd |
|---|---|---|---|---|---|
| E1 CPI/NFP second move (pullback, continue) | 0.32, -$10,134 (69) | 0.12, -$2,830 (14) | 0.00, -$1,849 (8) | 0.45 | 3/19 |
| E2 fade a failed first move | 0.37, -$1,280 (13) | 1.69, +$187 (3) | no trades | 0.99 | 6/17 |
| E3 FOMC drift after 14:30 | 0.91, -$210 (21) | 0.99, -$5 (3) | 3.23, +$292 (2) | 0.92 | 9/17 |
| E4 FOMC second move | 1.05, +$146 (21) | 0.00, -$517 (2) | 0.00, -$706 (3) | 0.46 | 7/19 |
Read: E1 loses everywhere (tight pullback stop gets hit by news noise; 2R rarely reached). E2 / E3 are coin flips on n = 2-3
trades per half-year. E4 flat in 2021-25, loses both 2026 spans. ~0.1-0.3 trades a week (news days only), so none could stand
alone (rule: 2-4 a week). Stress costs make every row worse. Nothing to adopt.
Legal accounts (docs/ACCOUNT_RULES.md): Builder 50K / 25K evals (Zlarior) and Builder 25K sim funded (ATLAS): news allowed.
Rapid EOD eval: allowed. Rapid EOD funded: banned -2 / +2 min around FOMC / jobs / CPI; all entries here are 5+ min after the
release (FOMC drift enters 14:30, after the +2 min), so they would clear the window, but nothing is worth running anyway.
