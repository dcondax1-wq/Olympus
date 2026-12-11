# freq-a RESULT: REJECT. No all-hours strategy here makes money after costs at 5+ trades a week.
- 12 pre-registered all-hours ideas (sweeps of 1h/15m swing levels, session-open drives, 1h/2h range breaks, Globex-VWAP band fades), $200 risk a trade (Builder 25K), costs in.
- 0 of 12 pass the pick (Jan-Jun 2026: >= 5 trades/week AND PF >= 1.10). 11 of 12 lose money in ALL THREE periods; the sweeps and VWAP fades lose $550-$6,900 a month.
- Nearest: NY/London/Asia/Globex 15-min drive continuation (D-cont), ~7 trades/week: PF 1.03 / 0.95 / 1.09, +$81 / -$152 / +$269 a month (Jan-Jun / Jul-Dec 3 2026 / 2021-25), max DD $3.1k / $3.7k / $10.1k. 25K eval: pass 5% vs fail 21-23% within 10 days, median 14-17 days to pass. Not tradeable.
- Why: before costs every family is ~0 R a trade (sweeps -0.02 to -0.08 R, VWAP fade -0.04 to -0.07 R, range break +0.02 R); frequent small-stop trades pay ~0.1 R a trade in slippage + commission, so more trades = faster losses. The edge LIT has comes from its gates (time window + level + displacement), not from "sweep at any hour".
- Owner: nothing to approve. Honest answer to "trade more, any hour, pass in 7-10 days": these four textbook families can't do it on NQ futures data; more trades only came with negative expectancy.

## Design
Pre-registered in `DESIGN.md` (commit fb546e82) before any result. Variants (12): S1h-1.5R, S1h-2R, S1h-3R, S15-2R, S15-3R,
D-cont, D-fade, B12, B24, V2.0, V2.5, V2.0-noMin1R. NQ 5m 2021-10-18..2026-12-03 (same engine all periods; 1m not used),
entries 18:05-15:30 ET, flat 15:55, 4-h max hold, one position at a time, stop 1 tick beyond the structure,
1 tick slip per fill + $1.90/micro round trip. Size: micros = floor($200 / risk), 1..20, skip if 1 micro risks > $300.

## Every variant (trades/wk | win % | PF $ | net $ | $/month | max DD $)  per period: Jan-Jun 2026 | Jul-Dec 3 2026 | 2021-10..2025
| variant | H1 tr/wk | win | PF | net | $/mo | DD | H2 tr/wk | win | PF | net | $/mo | DD | 21-25 tr/wk | win | PF | net | $/mo | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1h-1.5R | 8.93 | 35.5% | 0.7 | $-8,570 | $-1,441 | $8,960 | 7.76 | 39.3% | 0.82 | $-3,599 | $-702 | $4,788 | 8.36 | 37.7% | 0.69 | $-71,249 | $-1,412 | $71,938 |
| S1h-2R | 8.93 | 32.0% | 0.81 | $-5,702 | $-959 | $6,081 | 7.76 | 33.5% | 0.87 | $-2,829 | $-552 | $4,187 | 8.34 | 32.8% | 0.76 | $-59,588 | $-1,181 | $61,262 |
| S1h-3R | 8.86 | 26.6% | 0.89 | $-3,392 | $-571 | $5,091 | 7.76 | 25.4% | 0.87 | $-3,237 | $-632 | $5,560 | 8.31 | 26.7% | 0.83 | $-47,278 | $-937 | $55,011 |
| S15-2R | 39.83 | 31.2% | 0.75 | $-35,445 | $-5,961 | $35,998 | 40.25 | 31.0% | 0.75 | $-30,876 | $-6,025 | $32,321 | 38.53 | 32.4% | 0.7 | $-348,482 | $-6,906 | $348,839 |
| S15-3R | 38.67 | 24.9% | 0.81 | $-27,790 | $-4,674 | $28,614 | 39.31 | 25.0% | 0.83 | $-21,491 | $-4,193 | $24,172 | 37.43 | 25.6% | 0.74 | $-322,165 | $-6,385 | $323,363 |
| D-cont | 6.85 | 42.9% | 1.03 | $481 | $81 | $3,133 | 6.91 | 40.9% | 0.95 | $-780 | $-152 | $3,715 | 7.25 | 43.7% | 1.09 | $13,551 | $269 | $10,129 |
| D-fade | 8.31 | 22.3% | 0.48 | $-16,306 | $-2,742 | $16,306 | 9.15 | 24.0% | 0.56 | $-12,759 | $-2,490 | $13,304 | 7.54 | 25.1% | 0.53 | $-106,862 | $-2,118 | $106,968 |
| B12 | 22.62 | 35.4% | 0.94 | $-3,676 | $-618 | $6,526 | 23.92 | 35.1% | 0.95 | $-2,826 | $-552 | $7,977 | 23.38 | 34.6% | 0.84 | $-107,658 | $-2,134 | $109,798 |
| B24 | 0.58 | 46.7% | 1.63 | $860 | $145 | $555 | 0.76 | 52.9% | 2.09 | $1,363 | $266 | $577 | 0.53 | 41.9% | 1.15 | $2,028 | $40 | $1,548 |
| V2.0 | 31.52 | 26.9% | 0.85 | $-17,168 | $-2,887 | $19,270 | 37.47 | 25.4% | 0.81 | $-22,068 | $-4,306 | $24,084 | 37.24 | 30.3% | 0.81 | $-218,948 | $-4,339 | $221,300 |
| V2.5 | 10.98 | 25.0% | 0.85 | $-6,300 | $-1,060 | $9,554 | 13.28 | 23.6% | 0.86 | $-5,824 | $-1,137 | $10,920 | 13.89 | 26.8% | 0.84 | $-71,099 | $-1,409 | $75,026 |
| V2.0-noMin1R | 31.48 | 27.9% | 0.84 | $-17,869 | $-3,005 | $19,703 | 37.33 | 26.0% | 0.8 | $-23,165 | $-4,520 | $25,358 | 37.15 | 31.1% | 0.8 | $-225,111 | $-4,461 | $227,404 |
(D-cont by year at $200 risk: 2021 +$4,107 (Oct-Dec), 2022 +$2,642, 2023 -$2,925, 2024 +$1,433, 2025 +$8,294, 2026 -$299.)
B24 is the only variant with PF > 1.1 in every period, but it trades 0.5-0.8 times a week (fails the frequency goal by design)
and earns $40-$266 a month: noted, not picked (the pick rule was fixed before the run).

## Before costs (diagnostic, avg R per trade, Jan-Jun / Jul-Dec / 2021-25)
S1h-2R -0.04 / -0.03 / -0.02; S15-2R -0.07 / -0.08 / -0.03; D-cont +0.08 / -0.01 / +0.11; B12 +0.02 / +0.02 / -0.01;
V2.0 -0.04 / -0.07 / +0.01. Median stop: sweeps 9-12 pts, VWAP 14, range break 19, drive 45 pts.

## Eval (every trading day as a start, real trade order, EOD trailing, open losses count, daily pause) - nearest misses only
| variant | period | 25K pass/fail in 10 d | 25K pass/fail in 30 d | 25K median days | 50K pass/fail in 10 d | 50K pass/fail in 30 d | 50K median days |
|---|---|---|---|---|---|---|---|
| D-cont | Jan-Jun 26 | 4.7 / 22.7 | 21.1 / 55.5 | 17 | 13.3 / 17.2 | 37.5 / 42.2 | 14 |
| D-cont | Jul-Dec 26 | 5.4 / 20.5 | 16.1 / 40.2 | 13.5 | 7.1 / 34.8 | 12.5 / 60.7 | 9.5 |
| D-cont | 2021-25 | 7.4 / 25.7 | 30.4 / 56.2 | 14 | 8.1 / 29.5 | 35.0 / 55.9 | 15 |
| B12 (23/wk) | Jan-Jun 26 | 23.4 / 71.9 | 27.3 / 72.7 | 5 | 21.9 / 71.9 | 22.7 / 77.3 | 4 |
| B12 | Jul-Dec 26 | 15.2 / 71.4 | 18.8 / 79.5 | 6 | 18.8 / 73.2 | 18.8 / 78.6 | 5 |
| B12 | 2021-25 | 13.1 / 84.9 | 13.2 / 86.8 | 4 | 13.5 / 84.6 | 13.8 / 86.2 | 4 |
B12 shows the trap: a high-frequency loser "passes in 4-6 days" when it passes, but fails 72-87% of the time.
(25K: $200 risk, max 20 micros; 50K: $400 risk, max 40 micros.)

## Checks not run
Pass checks 1-5 (Jul-Dec, 2021-25, placebo, stress cost, eval speed) apply to a pick; there is no pick, so the placebo and
the 2.45-tick stress were not needed: at 1 tick the candidates already lose. Variants tried: 12 (correction basis 12).

## For TESTED_AND_REJECTED (lead)
- 2026-12-11 freq-a, all-hours frequency families (research/wave1211/freq-a/, pre-registered fb546e82, 12 variants, NQ 5m, $200 risk, Jan-Jun pick): 1h/15m swing sweeps at any hour (8-40/wk, PF 0.69-0.89 every period), session-open 15-min drives cont/fade at 18:00/20:00/03:00/09:30 (cont PF 1.03 / 0.95 / 1.09, fade 0.48-0.56), 1h/2h compression breaks (B12 PF 0.84-0.95; B24 PF 1.15-2.09 but 0.6/wk), Globex-VWAP 2/2.5 SD fades (PF 0.80-0.86). 0 eligible, REJECT. Gross ~0 R; costs ~0.1 R/trade on small stops sink every high-frequency version.

Code: `python -X utf8 research/wave1211/freq-a/freqa.py` (7 s) -> results.json; nearest_eval.json = eval tables above.
