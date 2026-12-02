# Fleet money plan Dec 3 2026 - Mar 31 2027 (helper research, paper only, nothing bought)

**Best plan (K): buy 2 Rapid EOD 25Ks on Dec 3 (so you hold 3 Rapids), keep 3 Rapids open all winter (a Rapid that dies is
replaced the next morning), and re-buy any Builder that dies (25K $63, 50K $91.80). Never take a Builder's 5th payout.
Brake: stop buying when the W3 tripwire is red (LIT's last 40 trades < 0R, card stop-buying-tripwire), not on "3 dead in a row".**

Expected cash to you by Mar 31, net of the new eval fees: **+$9,072** if the winter trades like Jul-Oct 2026, **+$13,806** like
Jan-Jun 2026, **-$845** like 2021-25 (all with a 2021-25-like Christmas, see "How"). Worst 10% (Jul-Oct-like): **+$222**.
Fees: about $609 on average, **at most $1,305** in a 2026-like winter, $2,547 in a 2021-25-like one (worst single path).

**Phone card line:** `Buy the next Rapid when you hold fewer than 3 Rapids (eval or funded) and the W3 tripwire is green.`

## Owner table (2,000 runs each, same market path for every account; Christmas = past Christmases)

Net = payouts to you (after MFFU's split) minus NEW fees (today's 4 accounts are already paid for).
Jul-Oct-like = 2026 H2 (the honest base case); Jan-Jun-like = 2026 H1; 2021-25-like = the bad market.

| Plan | 30 d (Jan 1) | 60 d (Jan 31) | 90 d (Mar 2) | **120 d (Mar 31)** Jul-Oct / Jan-Jun / 2021-25 | worst 10% (Jul-Oct) | fees avg / max | net below $0 | 3+ accounts dead in 2 weeks |
|---|---|---|---|---|---|---|---|---|
| A hold: buy nothing | $66 | $831 | $2,568 | $4,717 / $7,891 / $204 | $0 | $0 / $0 | 0% | 22% |
| B 1 Rapid now, +1 per Rapid pass | -$83 | $783 | $3,180 | $6,488 / $10,824 / $115 | -$97 | $188 / $389 | 18% | 42% |
| C 2 Rapids now, +1 per Rapid pass | -$128 | $800 | $3,345 | $6,681 / $11,521 / $41 | -$194 | $201 / $389 | 18% | 47% |
| D max Rapids: 2 now, keep 3 | -$220 | $666 | $3,391 | $7,771 / $13,391 / -$478 | -$486 | $405 / $778 | 13% | 47% |
| F = D, stop after 3 dead in a row | -$136 | $763 | $3,318 | $6,829 / $11,700 / $19 | -$194 | $272 / $778 | 17% | 47% |
| G Builder 25Ks only (re-buy Builders) | $14 | $853 | $3,274 | $6,865 / $8,854 / -$158 | **$582** | $150 / $590 | 7% | 25% |
| I wait to Jan 6, then keep 3 Rapids + re-buy Builders | $66 | $648 | $3,448 | $8,590 / $12,893 / -$699 | $450 | $492 / $1,111 | 6% | 28% |
| J wait to Jan 6, keep 3 Rapids, stop after 3 dead | $66 | $659 | $2,683 | $6,255 / $12,015 / $29 | $0 | $222 / $583 | 9% | 25% |
| **K 2 Rapids now, keep 3 + re-buy Builders (BEST)** | -$272 | $633 | $3,780 | **$9,072 / $13,806 / -$845** | $222 | $609 / $1,305 | 7.5% | 47% |
| L = K, stop after 3 dead in a row | -$179 | $747 | $3,658 | $7,872 / $11,910 / -$35 | -$286 | $396 / $869 | 14% | 47% |

Other rows in results.json (E = D + a spare eval: never better than D; H = wait to Jan 6, Rapids only: $6,896 Jul-Oct-like).
Pick rule (written before the pick, the repo's usual one): highest Jul-Oct-like 120-day net with a worst-10% above $0 and a
2021-25 loss no bigger than 2x its fees. K passes (loss $845 vs fees $1,160); I is the runner-up and the safer choice
(worst 10% $450, 6% chance of ending below $0, $146 less 2021-25 loss) for $482 less on average.

**If Christmas trades like 2026 instead of like past Christmases** (no seasonal overlay): K +$11,856 / +$20,131 / -$658,
worst 10% +$2,402; hold +$9,103. Same order, K still first.
**If MFFU's Risk team moves a Rapid live once it has paid $7,000** (all sims then dormant, live valued at $0): K +$8,827 /
+$10,785; the order does not change (it rarely triggers before March on a 25K).

## Pass / fail rates per eval (a fresh eval bought that day, alone; by Mar 31)

| Eval (bot) | bought | Jul-Oct-like pass / fail | Jan-Jun-like | 2021-25-like | median to pass |
|---|---|---|---|---|---|
| Rapid EOD 25K (LIT + ATLAS, Rapid preset) | Dec 3 | 64% / 35% | 55% / 39% | 9% / 88% | 23-41 sessions |
| Rapid EOD 25K | **Jan 6** | **92% / 2%** | 79% / 1% | 8% / 80% | 27-33 sessions |
| Builder 25K (LIT + ATLAS) | Dec 3 | 72% / 25% | 77% / 21% | 16% / 84% | 6-7 sessions |
| Builder 50K (LIT eval) | Dec 3 | 93% / 7% | 68% / 30% | 31% / 64% | 5-23 sessions |

A Rapid bought Dec 3 has to live through the holiday stretch with a $1,000 drawdown and the 30% best-day rule: about 1 in 3
die over Christmas. Bought Jan 6 it almost never fails by March, but it passes late (median ~6 weeks), so less cash by Mar 31.
Buying now still wins on average (+$9,072 vs +$8,590) because the survivors are funded by mid-January; waiting is the
lower-variance choice. That trade-off is the owner's call; the numbers say "now" by ~$500.

## Correlation (copies win and lose together)
- Every account steps the same market day. In the Jul-Oct-like base case, plans that buy Rapids now have a **47% chance that 3 or
  more accounts die within the same 2 weeks** (the Christmas stretch), vs 22% if you buy nothing. That is why "stop after 3 dead
  in a row" is a bad brake here: it fires in about half of the GOOD winters (51% of Jul-Oct-like runs) and costs ~$1,200.
- Ruin in money terms is small: the most K can lose is its fees ($1,305 worst 2026-like path, $2,547 worst 2021-25-like path),
  never more than that. P(Mar 31 net below $0): 7.5% Jul-Oct-like, 4.8% Jan-Jun-like, 90% 2021-25-like.
- Builder 5th payout = live move = every sim sleeps: the plan closes each Builder after payout 4. No run reached a live move
  by Mar 31 (Rapid $10k day: 0%).

## The order of moves (K)
| When | Move |
|---|---|
| Dec 3 | Buy 2 Rapid EOD 25K ($194.40). Rapids run LIT + ATLAS (Rapid preset). You then hold 3 Rapids (the cap of funded Rapids). |
| A Rapid fails or its funded account is lost | Buy a new one the next morning (keep 3), if the W3 tripwire is green |
| A Builder fails / is lost / closes after payout 4 | Re-buy it (25K $63 LIT + ATLAS; 50K $91.80 LIT eval, LIT + ATLAS funded) |
| Payouts | Rapid: daily, above the buffer + the bot's $500 keep, 90%; Builders: payouts 1-4 only |
| Funded slots | MFFU allows 5 sim funded in all: with 3 Builders funded, only 2 Rapids can be funded; a passed Rapid waits for a slot (modelled: wasted after 10 sessions, ~1.2 evals a run, ~$120: included) |

## How (and what is assumed)
- Code: `research/fleetplan-2026-12-02/plan.py` (results.json, tables.md via tables.py, run.log). Engine = research/fleet/fleet.py ->
  research/onebook/book.py -> research/plans/rank.py: real fills, costs in, MFFU rules from research/lit/mffu_rules.json.
- Calendar: the 83 real CME sessions Dec 3 - Mar 31 (Dec 25, Jan 1 closed; Dec 24, Jan 18, Feb 15, Mar 26 early closes: entries
  stop 20 min before the halt). Contract roll weeks (Dec 7-11, Mar 8-12) and Dec 15 - Jan 5 are filled with real days from the same
  windows of past years (one whole window of one year, in order; roll weeks from the same span when it has them), because there is no
  December 2026 sample and 2021-25 says those windows were weak. All other days: 5-session block bootstrap from the span.
- Start = the board at 12:49 ET today: 50K eval $921 to pass (floor +$77), 25K #2 eval $618 to pass (LIT only), ATLAS funded +$883
  (floor -$117), Rapid eval $1,131 to pass (best day $304 assumed, the Nov ATLAS day). Peaks = today's balance (unknown on the board).
- Prices: only the owner's (Rapid EOD 25K $97.20, Builder 25K $63, Builder 50K $91.80). MFFU only (other firms: research/empire).
- Not modelled: the hedge guard skipping an opposite trade across accounts (slightly generous), payout processing days, the ATLAS
  first payout at MFFU's minimum (modelled at the $1,000 ask: slightly slow), the open "one Builder funded" conflict (we follow the
  limits article). The plan grid (A-L) is post-hoc (H-L were added after A-G were seen); every plan run is reported.
