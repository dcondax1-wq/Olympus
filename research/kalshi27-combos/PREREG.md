# Kalshi combos (parlays): what does the seller earn? Rules fixed 2026-12-27 before any result was read

**Why it could be real:** combos are bought by the public for a small chance at a big win and are sold on request by whoever quotes best. Sportsbooks keep
far more on parlays than on single bets. No earlier lane tested this (k-maker left KXMVE out: no resting book).

**Data:** Kalshi's public list of settled markets (`mve_filter=only`), random 60-second closing windows spread evenly over every day from 2026-11-18 to 2026-12-26.
Every combo in a window with volume over 0 counts. Price = last traded YES price, result = settlement value (0 to 1), size = contracts traded.
Seen before writing this: five rows of one window (field names only).

**Numbers:** seller's profit a contract = price - settlement. Per $1 of the buyer's stake = (price - settlement) / price. Per $1 the seller locks up = (price - settlement) / (1 - price).
Reported per market (equal weight), per $1 of stake (weighted by money) and capped (no combo counts for more than $50 of stake), because one big winner can carry a day.
95% ranges: bootstrap over whole days. Seller's fee: shown at 0, and at Kalshi's maker (0.0175 x P x (1-P)) and taker (0.07 x P x (1-P)) formulas.

**Cells, 13 in all:** price bands under 2c, 2-5c, 5-10c, 10-20c, 20-40c, over 40c; legs 2-3, 4-6, 7+; sports only / mixed / other; all together.
**Split:** even calendar days = pick, odd calendar days = check. A cell passes when the seller's profit per $1 locked is above zero on both halves,
its range is above zero on all days together after the taker fee, and the range holds at 99% (13 cells).

**What a pass would and would not mean:** it says what the sellers who got the trade earned on average. We would only get trades where our price is the best, so our own
number would be lower. A pass earns a paper desk that answers real requests on paper, nothing more. No order, no key, no account.

**Amendment A, 2026-12-27 22:45 ET, still before any price or result was read:** sample by the second a combo was CREATED, not by when it closed (losers close early and in
clumps; by creation every combo has the same chance to be picked). 5-second windows, 24 random ones a day, 2026-11-18 to 2026-12-20 (33 days). Dec 21-26 stays unread as a last check.
Combos without a result yet are counted and left out. Kalshi's fee type for combos is `quadratic_with_combo_maker_fees`: the seller pays a fee too (size to be read from the official schedule).

**Amendment B, 2026-12-28 ~00:35 ET, before any result was read:** the seller's real fee is 0.035 x P x (1-P) since 2026-08-20 (Kalshi's API change log, found by the web lane), not 0.0175. The middle column uses it;
the pass rule above (after the buyer-size fee 0.07) stays as the hard line, and the result after the seller's real fee is shown beside it.
