# Foundry ORB lane: 10 published opening-range / session breakouts (2026-12-21)

Lane `day-1221-f-orb`, pre-registered (`research/foundry/orb/PREREG.md`, 54fe96c06), no tuning, 30 variants, NQ + ES 5m,
$250 risk a trade, $1.90 + 1 tick every fill. Full table: `research/foundry/orb/RESULT.md`.

**0 survivors.** Tested: Zarattini & Aziz 5-min ORB, first-5-min-candle break, Crabel stretch / NR7 / ID-NR4 ORB, Fisher
ACD A and C, Asia box -> London break, London 30-min open range, Dual Thrust. Each loses in at least one 2026 period.

Closest: Fisher ACD A (+$449/month 2021-25, +$369 H1, -$743 Jul-Oct, +$1,605 fresh; placebo p 0.005; every year 2021-26
positive; ES 2025 -$830). Real but too weak and too frequent (4.25/wk) for the evals: 50K pass 12% in 40 sessions.

The 5-minute bar cannot tell a stop-order fill from a same-bar stop; even the optimistic bound fails every strategy, and the
1m bars that exist (Dec 2025 on) agree. Re-run when the 1m history lands: `python -X utf8 research/foundry/orb/orb_run.py --tf 1m`.
