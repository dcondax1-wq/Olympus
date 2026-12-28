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

**Amendment A, 2026-12-27 ~22:25 ET, still before any price or result was read:** sample by the second a combo was CREATED, not by when it closed (losers close early and in
clumps; by creation every combo has the same chance to be picked). 5-second windows, 24 random ones a day, 2026-11-18 to 2026-12-20 (33 days). Dec 21-26 stays unread as a last check.
Combos without a result yet are counted and left out. Kalshi's fee type for combos is `quadratic_with_combo_maker_fees`: the seller pays a fee too (size to be read from the official schedule).

**Amendment B, 2026-12-27 ~22:39 ET, before any result was read:** the seller's real fee is 0.035 x P x (1-P) since 2026-08-20 (Kalshi's API change log, found by the web lane), not 0.0175. The middle column uses it;
the pass rule above (after the buyer-size fee 0.07) stays as the hard line, and the result after the seller's real fee is shown beside it.

(Clock note: the times first written in this file were guesses that ran up to two hours fast; corrected 2026-12-27 22:40 ET. The order of the steps is right, and the git commit time is the proof.)

**First look, 2026-12-27 ~22:47 ET:** Nov 18 - Dec 20, 60,002 traded combos: 10 of the 13 cells pass the rule above at equal weight (all but 40c and up, mixed at 99% is thin, other). Weighted by money the seller keeps only 0.3% of what is locked,
which is what the public totals say too. Then the sizes were looked at (small tickets, $10-50 locked, 5-40c: seller +6% per $1 locked after the fee).

**Part 2, written 2026-12-27 ~22:52 ET before any leg price was read: would OUR offer have made money?** Being the seller is worth nothing if we only get the bets the fast sellers do not want. So:
- Combos of 2 to 6 legs, every leg from a different game (the date-and-teams part of the ticker differs), price paid 5c to 40c. Each leg's bid and ask from the last full minute BEFORE the combo was created (public 1-minute history), spread at most 10c.
- Fair price = product of the legs' mid prices (1 - mid for a "no" leg). Our offer = fair x (1 + m), rounded up to 0.1c. We get the bet only when our offer is at least 0.1c cheaper than what the buyer really paid, and we sell at OUR price.
- Profit a contract = our offer - settlement - 0.035 x P x (1 - P). Per $1 locked, equal weight per ticket. Small account = tickets that lock $25 or less; all sizes shown beside it.
- m = 3, 5, 10, 15, 20%. The m with the most profit per ticket-dollar locked on even days (200 fills or more) is picked, then checked once on odd days, then once on Dec 21-26 (still unread).
- Pass = odd days above zero, all days' 95% day-range above zero, Dec 21-26 above zero. Also shown: is the fair price right on average (all combos), and is it still right on the bets we would win (the winner's curse).
- Known tilt: the price on record is the LAST trade. If a combo traded again after its legs moved up, this test hands us that bet at our old price, so it leans against us.
