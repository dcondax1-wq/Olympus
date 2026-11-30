# Empire sizing levers: RESULT (2026-11-30). Design: DESIGN.md (committed 1b229357 before the run). 0 of 6 pass. Nothing changes.

Engine: research/empire/sizing/fleet_sizing.py, all 4 MFFU accounts stepped together on the SAME 1,000 paths x 126 sessions
(real fills, every MFFU rule, today's balances from the board 2026-11-30). Fleet = 6-month net $ (payouts to the owner - fees).
"Pass/fail" = first eval of the 3 eval accounts (mean). "2+ same day" = % of paths where 2+ accounts fail / are lost on one session.

| variant | H1 net / pass / fail / 1st pay | Jul-Oct net / pass / fail / 1st pay | 2025 net / pass / fail | 2+ same day H2 / 2025 | verdict |
|---|---|---|---|---|---|
| V0 today | $24,664 / 91.9 / 7.7 / s19 | $16,123 / 88.7 / 11.0 / s28 | -$427 / 18.7 / 79.9 | 10.9 / 80.9% | - |
| A1 fleet -$1,500 drawdown -> all x0.5 | $21,559 / 93.1 / 6.2 / s21 | $13,837 / 90.5 / 8.9 / s31 | -$230 / 18.1 / 77.6 | 4.7 / 48.7% | REJECT (-$2.3-3.1k, payout +3 sessions, 2025 pass down) |
| A2 inverse-vol per strategy (down only) | $22,588 / 91.8 / 7.7 / s19 | $16,011 / 88.7 / 11.0 / s28 | -$400 / 18.6 / 79.8 | 10.6 / 80.3% | REJECT (costs $, no pass gain) |
| B1 eval lock x0.5 within 20% of target | $24,476 / 91.8 / 7.7 / s19 | $16,047 / 88.7 / 11.0 / s28 | -$420 / 18.8 / 79.6 | 10.5 / 80.3% | REJECT (no effect: the one-winner need cap already sizes it) |
| B2 funded x0.5 within $300 of the payout line | $23,417 / 91.9 / 7.7 / s21 | $14,969 / 88.7 / 11.0 / s29 | -$435 / 18.7 / 79.9 | 10.8 / 80.5% | REJECT (payout later, -$1.2k) |
| C1 after 2+ red accounts, next day all x0.5 | $21,051 / 94.4 / 5.2 / s21 | $15,145 / 91.3 / 8.3 / s31 | -$263 / 18.2 / 78.4 | 4.2 / 66.2% | REJECT, nearest miss (fewer fails, but -$1.0-3.6k, payout +3 sessions) |
| D1 time of day x1.25 (picked: LIT London; ATLAS none) | $25,109 / 91.1 / 8.5 / s19 | $15,985 / 87.3 / 12.3 / s28.5 | -$427 / 18.6 / 79.9 | 11.0 / 82.1% | REJECT (more fails in Jul-Oct) |

REF (2021-25) fleet net: V0 -$650, A1 -$411, A2 -$644, B1 -$630, B2 -$672, C1 -$516, D1 -$665.

## What we learned
- The accounts ARE one bet: same-day P&L correlation Zlarior 50K vs 25K #2 0.85-0.91 in 2026 (0.59 in 2025), others 0.47-0.78.
  In a 2025-like market 81% of 6-month paths have 2+ accounts die on the SAME session (2026: 8-11%).
- Every "cut size when it goes bad" rule (A1, C1) halves the same-day joint deaths and trims eval fails 2-3 points in 2026, but
  pays for it with $1,000-3,600 less per 6 months and the first payout 3 sessions later, and does not rescue a 2025 market
  (the fleet still loses money there). Same answer as the per-account versions already rejected: the edge, not the sizing,
  decides a bad market. The real protection for a 2025-like market stays the stop-buying tripwire (Decide card) + not buying evals.
- Profit locks do nothing on the eval (B1) because the need cap already shrinks size near the target; on funded (B2) they only delay the payout.
- Time-of-day: LIT London is its proven window (2021-24 +0.02R vs NY -0.03R; H1 +0.83R vs +0.43R) but x1.25 there adds fails in Jul-Oct.
