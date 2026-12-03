# Funded 50K (and 25K #2) after the pass: first payout at the minimum, or the max every time? (WORKLIST #24, 2026-12-03)

Paper research only; nothing live changed. `fan50k.py` re-runs `payoutmax.py`'s engine (same rules, same 1,000 paths a period,
same seeds: it reproduces RESULT.md's numbers exactly) with two timings on a FRESH funded account (profit $0 on the funded day):

- **min first** = the first request on the first day MFFU allows one, at its minimum: **50K $500 at $2,600** MFFU profit (25K $250
  at $1,350), 48 h after the first trade, best day <= 50%; after it the max every time. (ATLAS's rule today, `first_at_min`.)
- **max every time** = wait for **$2,000 at $4,100** (25K $1,000 at $2,100) from the first payout on.

Both close the account after payout 4 (5 = live). Cash = to you after MFFU's 80%. Sessions -> calendar days x 1.4.
2026 H1 = Jan-Jun, H2 = Jul-Oct 16, 2021-25 = the bad-market check. +/- = paired standard error.

## Builder 50K funded (LIT)

| | 2026 H1 | 2026 H2 | 2021-25 |
|---|---|---|---|
| 30 days: min first / max | $612 / $539 | $732 / $666 | $53 / $45 |
| 60 days | $1,622 / $1,557 | $1,695 / $1,616 | $145 / $126 |
| **90 days** | **$2,596 / $2,538 (+$58 +/-15 min first)** | **$2,680 / $2,627 (+$52 +/-14)** | $222 / $213 (+$9 +/-5) |
| 12 months | $5,766 / $5,869 (-$103 +/-16) | $5,742 / $5,856 (-$114 +/-17) | $441 / $424 (+$17 +/-8) |
| First payout (median) | 26 vs 29 sessions (~5 vs 6 weeks) | 23 vs 26 | 44 vs 48 |
| No payout in 90 days | 16.2% vs 18.9% | 15.0% vs 16.9% | 86.8% vs 87.9% |
| Dies before payout 1 | 5.1% vs 5.2% | 5.2% vs 5.2% | 47.3% vs 47.3% |

**Min first wins the 90 days in all three periods** (2021-25 at 1.8 SE), pays the first cash about 3 sessions (~4 days) sooner and
never raises the death rate. Cost: a full-year survivor in 2026 ends ~$110 lower (one of the 4 payout slots is a $500 one, 2% of the
year's $5,800); in 2021-25 min first is ahead even at 12 months.

## Builder 25K #2 funded (ATLAS)

| | 2026 H1 | 2026 H2 | 2021-25 |
|---|---|---|---|
| 30 days: min first / max | $427 / $378 | $204 / $178 | $63 / $47 |
| **90 days** | $1,894 / $1,907 (-$13 +/-9) | $1,180 / $1,190 (-$9 +/-9) | $167 / $154 (+$13 +/-5) |
| 12 months | $2,955 / $3,101 (-$146 +/-8) | $2,917 / $3,107 (-$190 +/-10) | $304 / $301 (+$3 +/-7) |
| First payout (median) | 19 vs 24 sessions | 29 vs 35 | 29 vs 36 |
| No payout in 90 days | 4.4% vs 5.3% | 12.1% vs 16.8% | 78.2% vs 83.1% |

On the 25K the 90 days are a tie; min first brings the first cash **5-7 sessions (1-1.5 weeks) sooner** and costs ~$150-190 over a full
2026-like year (a $250 slot instead of a $1,000 one: 5-6% of the year).

## Owner yes/no
**YES = first payout at MFFU's minimum on the funded 50K ($500 at $2,600) and the funded 25K #2 ($250 at $1,350), like ATLAS today.**
Over 90 days: +$52 to +$58 on the 50K, about even on the 25K #2; first cash ~4 days (50K) / 1-1.5 weeks (25K) sooner; same risk.
The price: about $250-300 less over a full year if both accounts live that long in a 2026-like market. Claude's pick: **yes on the
50K** (more money in every period at 90 days); the 25K #2 is the owner's "cash sooner to buy accounts" trade (+$0 at 90 days,
-$170 a year). Card `first-payout-min-50k-25k2` in tools/web_public/business/decisions.json. Wiring after a yes: engine/funded_life
`first_at_min` on those two plans (the push line + payout alert only; no sizing, no strategy).

## Limits
Same as RESULT.md: H2 has 78 sessions, the bootstrap reuses days (true uncertainty wider). The 50K is modelled with LIT alone (no
ATLAS combo lane on the funded 50K: WORKLIST #4 is open); a combo would reach both thresholds sooner, the ordering should hold.
