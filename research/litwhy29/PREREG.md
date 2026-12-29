# Why LIT wins, why it loses (fixed 2026-12-29 ~11:55 AM ET, before the run)

**Why:** owner 12-29: "take one lit strategy and figure out why it loses sometimes, why it wins without tuning." One strategy: LIT as the bot trades it (`live_model_lit.json`), **not one number changed**, 1 MNQ, real fills
(4 ticks in, 2 on market exits, $1.90), VIX target on the price the contract really had. Data to 2026-12-23. Nothing found here changes the bot.

**Known before:** no fact at the entry separates winners from losers (Nov 18, Dec 11, 86 facts); a few big winners pay for everything; the same 2026 days make +$6,305 with the 1-minute entry and +$854 on 5-minute bars; 2021-25 only has 5-minute bars.
**Never explained:** where that gap comes from, and which part of a trade holds the edge.

**Q1. Where do the dollars come from?** Every trade by how it ended (target, end of day, breakeven, stop, 15-minute cut): number and $, per period.
**Q2. Which step holds the edge?** Two steps: price goes +1R before the stop; then, from +1R, the target or the close pays. Both against twins: the same trade 1-20 sessions later, same clock time, both sides, same stop and target distance, LIT's own exits (`exam_b.py`, used as it stands).
**Q3. What makes the 1-minute entry so much better than the 5-minute one in 2026?** Setup by setup: taken by both, only by the 1-minute one, only by the 5-minute one; $ of each group.
**Q4. What would the real entry have made in 2021-25?** Real minutes are missing. Each 5-minute bar is cut into five minutes that rebuild it exactly (open, high, low, close), with the shape of a real 2026 five-minute window picked at random from the 25 most alike
(where it opened and closed inside its range, and its size), never one from the same session. 100 versions of all five years. These minutes are made up: they carry nothing the 5-minute bar does not carry.
- **The method is checked first, on 2026, where the truth is known.** USABLE only if the real 2026 result lies between the 5th and 95th percentile of the 100 versions AND their average closes at least half the gap between the 5-minute result and the real one. If not, 2021-25 is printed as a hint only.
- **Reading, if usable** (average of the 100 versions for every session): WORKED BEFORE = above $0 with luck under 5% (5-day blocks, 20,000 draws) and up in at least 3 of 2022-2025. DID NOT = at or below $0. Else NOT PROVEN.
**Q5. Is it the market?** $ of each quarter against how far NQ moved a day in it (known only afterwards: an explanation, not a filter), the stop and the costs as a share of the risk.
This does not use up exam B: that one reads real minutes.
