# s-combo: an equal-risk book of every-year-positive, uncorrelated foundry rules (wave 4, lane s-combo, branch night-1223-s-combo)

Written 2026-12-23 BEFORE any book run. Committed alone; its commit hash is the proof. Paper research only.
Briefs: research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md (everything applies; wave 2 wins where they differ).

## Idea and source
Grinold's fundamental law of active management (IR ~ IC x sqrt(breadth); Grinold & Kahn, "Active Portfolio Management", 1995/2000):
many weak but independent edges add up to a strong one. Carver, "Systematic Trading" (2015) ch. 4-5: equal-risk "handcrafted"
portfolios of uncorrelated rules, no optimiser. Question: do the foundry's weak-but-steady rules, picked on 2021-25 ONLY for
(a) a profit in EVERY year and (b) low correlation with each other, make a book that passes in 2026?

## How this differs from s-book (night-1222-s-book: FAIL, Jul-Oct 2026 -$404)
s-book took the wave-1 near-misses with 2021-25 PF >= 1.15, no correlation screen, no per-year check. s-combo: (1) universe = every
lane of waves 1-3 (not wave 1 only); (2) a member must be net > 0 in EACH 2021-25 year (steadiness, not one big year); (3) a greedy
correlation cap keeps members unrelated; (4) PF floor only 1.05 (weak is allowed, that is the point).

## Honesty note
The author has seen research/foundry/leaderboard.json and the lanes' results.json (all periods) and s-book's result while writing
this. Rule M below reads NO 2026 number: every input is a 2021-10..2025-12 number. The member list is produced by code (pick.py)
and printed in RESULT.md; any member the rule picks is kept, any it rejects stays out, whatever 2026 says.

## Universe U
Every row of research/foundry/<lane>/results.json for these lanes as present on branch night-1223-s-combo at this commit:
auction, calendar, ict, orb, revert, trend, xmarket, s-atlasx, s-calendar2, s-dailyrev, s-events, s-leadlag, s-momentum,
s-overnight, s-raschke, s-trend, s-volbreak, s-volume, s-vwap, whose row
- is an NQ rule (not ES-only), with a "2021-10..2025-12" period row, and verdict is not REFERENCE / diagnostic / ES-check;
- is NOT itself a book or switch of other rules (s-book, s-regime RG-*, s-ml meta-labels are out: their trades are other rules');
- is NOT order-flow or 1-minute-only (no 2021-25 data); live ATLAS / LIT are not in U (variant B adds ATLAS).

## Screen S (the lane's stored 2021-25 numbers)
S1. 2021-25 net $ > 0 and PF >= 1.05 (lane's own sizing, as stored).
S2. 2021-25 trades >= 40 (about 10 a year: a per-year check on fewer trades is noise).

## Trades (every member trade is real)
Per-trade lists come from the lane's own output: research/foundry/<lane>/trades_<id>[_NQ|_main].csv written by the lane's code.
Lanes that wrote no trade file (auction, ict, orb) are re-run from their own code (the s-book runner, extended to the rule ids).
A rule whose trades cannot be produced is dropped and named in RESULT.md (not replaced).

## Equal risk
Every trade counts at $250 risk: $ = net $ / $ at risk x 250, $ at risk = risk_pts x $ per point x qty (costs in as the lane
simulated them: $1.90 per micro round trip + 1 tick every fill). Book = all member trades, overlaps allowed (max open reported).

## Rule M (members, 2021-10..2025-12 equal-risk numbers ONLY)
M1. Net $ > 0 in EACH year block: 2021-10..2022-12 (Q4-2021 joins 2022), 2023, 2024, 2025.
M2. PF >= 1.05 over 2021-10..2025-12 at equal risk.
M3. Order the rules passing M1+M2 by daily Sharpe over 2021-10..2025-12 (equal-risk $ per trading day, zero days included),
    highest first. Walk the list: add a rule iff its daily-P&L correlation (Pearson, 2021-25, all trading days) with EVERY member
    already in is < 0.30.
M4. Stop at 8 members.
No weights, no optimiser, no family caps.

## Variants (4; the lead adds them to the wave count)
- A  MAIN: rule M as above.
- B  MAIN + live ATLAS at $250 a trade (ATLAS trades = s-prop's load_atlas: research/anatomy/trades_atlas.json + s-book refresh).
- A- correlation cap 0.20 (sensitivity only)   - A+ correlation cap 0.40 (sensitivity only). Verdict uses A (and B reported).

## Judging (2026 H1, 2026 Jul 1-Oct 16, FRESH Oct 17-Dec 17, plus 2021-25 shown as the selection window)
- Gauntlet of WAVE_BRIEF / WAVE2_BRIEF tiers (STRONG / WATCH / FAIL) on the book's equal-risk trades.
- Placebo: a trade-replay null per member (each member trade rebuilt as a harness signal: same entry time, stop distance,
  target distance and exit time; stopped / targeted trades get the member's median hold of its time-exited trades), random side
  and random day (+-20 calendar days, same time of day; H.placebo's method), 200 draws; book null = sum of member nulls per draw.
  The rebuild's fidelity (rebuilt vs stored net, 2021-25) is reported per member. p = (1 + #null >= actual) / (n + 1).
- Deflated Sharpe on the book's daily $, n_variants = 4 (the lead re-checks with the wave total).
- ES: each member's own ES trade file where the lane made one (2021-25 net at equal risk); members with no ES version listed.
- Neighbours = A- and A+ (both must be net > 0 in 2021-25). No month > 40% of total profit. Trades/week shown.
- MFFU: research/foundry/s-prop/mffu_sim.py via s-prop run.py's sim_cell (4,000 block-bootstrap paths, seed 7, $250 a trade on
  25K, $500 on 50K): first-payout odds, median days, blow-up odds, owner $/month, $ per account bought; MAIN (all years) and
  RECENT (2026) pools; for A and B (and ATLAS alone as the reference).
- Correlation with live LIT / ATLAS days (H.corr_with_current).

## Outputs
research/foundry/s-combo/{pick.py, combo.py, results.json, RESULT.md, book_trades.csv}; a dated line in docs/TESTED_AND_REJECTED.md
if FAIL; research/writeups/ note. Re-run: `python -X utf8 research/foundry/s-combo/combo.py`.
