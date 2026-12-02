# PAYOUT-MAX: how do we pull the most cash out of each funded account before it dies? (2026-12-02)

Paper research only. Nothing live was changed: no live_model*.json, second_model.json, sizing or strategy file. Code: `payoutmax.py`
(the Monte Carlo) and `tables.py` (the full tables are in `tables.md`). Raw numbers are in `results.json`.

## Owner table: cash to you (after the split), today's policy, mean of 1,000 paths

| Account | 30 d | 60 d | 90 d | P(dies before 1st payout) | P(dies before payout 4) | Best policy | Change? |
|---|---|---|---|---|---|---|---|
| **ATLAS Builder 25K, now +$883** | $494-$737 | $1,022-$1,507 | **$1,552-$2,205** (2021-25: $392) | 0.6-0.7% (2021-25: 41%) | 1-2% (2021-25: 61%) | today's, or wait for $1,000 every time (+$270-290 a lifetime in 2026) | **no** (2021-25 flat) |
| Builder 25K, fresh (ATLAS) | $204-$427 | $637-$1,157 | $1,180-$1,894 (2021-25: $167) | 1-3% (2021-25: 64%) | 2-4% (2021-25: 70%) | today's | no |
| Builder 50K, fresh (LIT, Zlarior once it passes) | $612-$732 | $1,622-$1,695 | **$2,596-$2,680** (2021-25: $222) | 5% (2021-25: 47%) | 6-7% (2021-25: 48%) | today's | no |
| Rapid EOD 25K, fresh (LIT + ATLAS $250) | $980-$1,689 | $2,774-$4,500 | **$4,646-$7,280** (2021-25: $398) | 9-14% (2021-25: 80%) | 12-17% (2021-25: 93%) | **today's + 1 micro under $100 room** | **YES/NO proposal below** |

Ranges are the low and high of 2026 H1 and H2. "2021-25" is the bad-market check; its 30/60-day figures are $53-$216 / $128-$341. tables.md has every period.

## Owner yes/no (the only policy that beats today's in both 2026 halves AND 2021-25)
**Rapid EOD 25K funded: when the room to the floor drops under $100, keep trading 1 micro instead of stopping.** ATLAS's Builder
already does this (owner yes). Same paths, paired:

| | 2026 H1 | 2026 H2 | 2021-25 |
|---|---|---|---|
| 90-day cash vs today | +$83 ±19 | +$65 ±16 | +$6 ±3 |
| 12-month cash vs today | +$2,334 ±222 | +$1,071 ±135 | +$16 ±7 |
| P(dies before 1st payout) | 9.4% -> 6.5% | 13.9% -> 11.8% | 80.1% -> 78.0% |

The account dies less often in every period and makes more money in every period. In 2021-25 the 90-day gain is small
(+$6, at the 2-SE edge). **Proposal: YES = Rapid funded 1-micro mode under $100 room.** The lead wires it only after the owner says yes.

## What else the Monte Carlo says, in $
1. **Payout #1 at the minimum costs lifetime cash on the Builders.** Only 4 sim payouts are taken, so a $250 first payout uses
   up one of the 4 slots. Waiting for the $1,000 max every time (first payout included) gives **+$286 / +$268 per ATLAS
   lifetime** (2026 H1 / H2, ±10). In 2021-25 it is +$4 ±10. The cost is a later first payout: median 13 vs 7 sessions from
   today on ATLAS (H2: 21 vs 11), and in 2021-25 P(dies before 1st) goes from 41% to 49%. It does not pass the all-three test,
   so there is **no proposal**. Note that CLAUDE.md ("first payout goal = the max request") and ACCOUNT_RULES.md ("first payout
   at MFFU's minimum", owner 2026-11-23) disagree. These numbers are what that decision trades: about $280 more per account,
   paid out about 1-2 weeks later.
2. **More risk (120%) = more 90-day cash, the same lifetime cash, more dead accounts.** ATLAS +$73/+$38/+$10 in 90 days, but
   P(dies before 4) goes up in every period. On the 50K, +$47/+$111/+$24 for +2-9 points of dead accounts. No.
3. **Less risk (60%) on the 50K** cuts dead accounts from 47% to 20% in 2021-25 (5% to 2% in 2026), with the same 12-month
   cash. But 90-day cash drops by $281-$829. That is worth it only if eval re-buys are the bottleneck. No proposal.
4. **ATLAS streak shrink (1 micro after 2 losses) off:** +$61/+$142/+$28 in 90 days, but P(dies before 4) in 2021-25 goes from
   61% to 70% and the 12-month cash is the same. Keep it.
5. **ATLAS 1-micro mode under $100 (today):** confirmed. Turning it off is worse in every period (-$7/-$1/-$6 in 90 days, more
   dead accounts).
6. **Payout timing on the Rapid:** today's "keep $500 above the buffer, daily" is best. Keep $0, weekly and wait-for-$1,000 all
   lose $195-$645 in 90 days in 2026. Keeping $0 doubles P(dies before payout 4).
7. **Taking payout #5 (MFFU moves you to live):** about +$140 in 90 days on ATLAS in H1. The 12-month numbers ($7-11k on a
   25K) rest on ASSUMED live rules (start at $0, the plan's MLL trailing to $0, daily payouts above a 1x MLL cushion, $150 a
   month in data costs). The same step **puts every other sim account to sleep**, and a live breach means 21 days with
   nothing. Not proposed. It needs MFFU's real live terms and a fleet-level count first.

## Method (rules modelled)
- Trades: the stored ATLAS / LIT backtests with costs ($1.90 a micro + 1 tick), sized by the engine's own `funded_qty`
  (today's ATLAS = 40% of room, <= $750, 1 micro after 2 losses; 50K = UP50; Rapid = LIT UP25 + ATLAS $250).
- Paths: 1,000 per period, 5-session blocks bootstrapped by day, from ONE period each: 2026 H1 (Jan-Jun), 2026 H2 (Jul-Oct 16),
  2021-11..2025. 90 days = 63 sessions. Every policy runs on the same paths, so the ± is the paired standard error.
- Builder (tools/uprisk.Funded, self-checked vs engine/funded_life): EOD trailing floor (open losses count), stops at +$100 and
  sits there after payout 1, buffer $1,100 / $2,100, first request 48 h after the first trade, $250-$1,000 / $500-$2,000 a
  request, 2 traded days a cycle, best day <= 50% of the cycle, soft daily loss, 80%. Today's rule = close after payout 4.
- Rapid EOD 25K: $1,100 buffer, $500 minimum, no maximum, daily, not on the first funded day, no consistency rule, 90%, $500
  soft day, floor stops at +$100.
- "Dies" = the floor is hit, or the account is under $100 of room at that point (stuck, or 1 micro at best).
- ATLAS "now": +$883, floor -$599 (board 2026-12-02). Assumed: the 48 h has passed and the current cycle's best day is within 50%.
- Pass test: the mean gain is > 2 SE in H1, H2 AND 2021-25, with no more than +2 points of P(dies before payout 4).

## Limits
- 2026 H2 has only 78 sessions and H1 has 128. The bootstrap re-uses the same days, so the true uncertainty is wider than the ±.
- The news-window ban on the Rapid funded account is not applied (trades in the 2-minute window are kept). The Rapid "today"
  for funded accounts assumes it stops under $100 of room (the funded-extra default, engine/account_b MIN_ROOM).
- Live after payout #5 uses assumed rules (see 7).
