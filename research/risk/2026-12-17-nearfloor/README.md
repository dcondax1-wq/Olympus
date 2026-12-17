# Near-floor check, 2026-12-17 05:30 ET (owner: "2 of our accounts were like 500 away from blowing ... maximize what we have")

Research only: nothing live changed.

## Where the accounts stood (PC report Thu 04:29 ET)
| Account | To pass / payout | Floor away | Today |
|---|---|---|---|
| Zlarior 25K #2 (eval) | $1,162 | **$457** | -$103 |
| ATLAS 25K funded | $818 to the $250 first payout | **$649** | -$99 |
| Zlarior 50K (eval) | $1,544 | $1,377 | -$97 |
| Rapid EOD 25K (eval) | $1,269 | $845 | $0 |
| Rapid EOD 25K #2 (eval) | $1,611 | $869 | $0 |

The losses were the strategies' normal exits: a -0.5R 15-minute cut (LIT short 02:11 ET) and -1R stops. Every account copies the
same signals, so one losing signal hits 3-5 accounts at once (Dec 9: about -$1,190 across 5 accounts; Dec 2: about +$2,370 across 4).

## Test (new variants, decided before the run)
`nearfloor_mc.py`: the 3 ATLAS members' research trades (costs in), 1 micro (what these two accounts trade at this room), one
position at a time, at most 2 entries a day, MFFU EOD trailing $1,000 floor (locks at +$100), "stuck" under $100 room = out;
20,000 paths, days drawn from 2026 Jan-Oct and from 2021-25, 120 weekdays.
Policies while the floor is under $600 away: **now** (no change), **1/day** (one entry a day), **stop_after_loss** (no new entry
after a losing trade that day).

| Account | Span | now: target / blow | 1/day | stop after a loss |
|---|---|---|---|---|
| 25K #2 (+$1,162 to pass, $457 room) | 2026 Jan-Oct | **87.4% / 12.6%** | 82.8% / 17.2% | 82.8% / 17.2% |
| 25K #2 | 2021-25 | 33.2% / 62.8% | 33.1% / 61.3% | 33.7% / 61.6% |
| ATLAS funded (+$818 to the 1st payout, $649 room) | 2026 Jan-Oct | **95.0% / 5.0%** | 92.8% / 7.2% | 92.9% / 7.1% |
| ATLAS funded | 2021-25 | 49.9% / 47.4% | 49.8% / 46.0% | 50.0% / 46.2% |

Median to target (2026 days): 20 weekdays (25K #2), 15 (ATLAS), the same under every policy.

**Verdict: NO.** Slowing down near the floor lowers the pass / payout odds in 2026 (the edge is the rare +6-8R winner; skipping
signals skips some of them) and changes nothing that matters in 2021-25. Same answer as the pre-registered tests before it
(docs/TESTED_AND_REJECTED.md 2026-11-30 fleet levers, 2026-12-03 small-room 25K, 2026-12-10 AEGIS per-signal caps): keep
today's sizing. The real risk is the market turning 2021-25-like (25K #2 about 1 in 3, ATLAS about 1 in 2); AEGIS's
early-warning switch (ATLAS on one account when it trades like 2021-25) covers that, and ATLAS's edge light is GREEN today.

Limits: ATLAS signals only (the 25K #2 also takes LIT copies; LIT's light is RED), closed-trade P&L (stops bound the open loss),
days drawn independently (no regime runs).
