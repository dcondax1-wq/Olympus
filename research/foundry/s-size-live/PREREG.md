# s-size-live: what ATLAS's funded 25K does when even 1 contract is too big (written before the run, 2026-12-24 ~17:15 ET)

**Why.** The 12-23 card (risk 20% of the room) was tested with `research/foundry/s-size/run.py`, where a trade is SKIPPED when one
micro's stop costs more than 20% of the room (`int(base / su)` can be 0). The live code (`engine/sizing.py funded_qty`,
`q = max(1, ...)`) takes 1 micro anyway. Two quick looks tonight already showed the two differ; this is the proper test.

**Versions (4, no others).** All use the REAL live size function (`engine.account_b.qty`, today's funded block):
- CODED: exactly what the bot does today (20% target, never below 1 micro).
- MAX20: same, but no trade when 1 micro's full stop-out (stop + $1.90 fee + $2 slippage) is more than 20% of the room (= what was approved).
- MAX30 / MAX40: same with 30% / 40%.

**Start.** Balance +$429.18, peak +$882.96, best day $676.10, two losses in a row (his real account on 12-23).
**Data.** `s-size/inputs/trades.csv.gz` (ATLAS, futures, fees in), minus $2 slippage per micro per trade. Blocks of 5 sessions, 2,000 runs, seed 24.
**Splits.** 2026 Jan-Jun, 2026 Jul-Dec, 2021-25. **Lengths.** 18 sessions (Jan 5-29), 33 (to Feb 22), 126 (6 months).
**Report.** First payout in 100, account lost in 100, average $ to him (after the 80% split), and that minus $63 per lost account.
**Pick (fixed now).** Highest average, over the three splits, of ($ to him minus $63 per lost account) at 126 sessions, among versions that
lose the account in at most 15 of 100 runs by session 18 in every split. Within 5% of each other = the one that loses fewer accounts.
**Known limits.** News-day blocks, the 7-day rule and the weeks a replacement account needs are not modelled; a lost account's future
payouts are gone in these numbers only until session 126. Whatever wins needs his yes: it is live sizing.
