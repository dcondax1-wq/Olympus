# The 15 locked rules on June 2016 - Oct 15 2021, from the free outside file (written 2026-12-29, about 1:05 PM ET, before any rule was run on those years)

**Owner's yes, 12-29 ~5:09 PM ET: "Use it for all"**, the answer to "may I use that same price file, privately, to test all our strategies?". Nothing below was changed after it; the reading follows this commit.

**What changes against the sealed plan (`research/night1228/oldyears/PREREG.md`): only where the bars come from.** That plan named the owner's NinjaTrader first and Databento second. His PC has been silent since Monday and nobody knows whether NinjaTrader has minutes before Oct 2021. The outside file has them from June 2016. Rules, costs, spans, marks and the code that judges them are the sealed files, byte for byte (`run.py` checks the fingerprints).

**Known before writing this:** the file's years after Oct 17 2021 were used this morning for LIT. For the years before, only the number of sessions was counted (about 1,300 full ones). No rule, no profit, no chart of them has been seen.

**Spans:** June 2016-2017 (from the 21st session on) and 2018 to Oct 15 2021. That is the least the sealed plan allows (two spans). 2010-2015 is not in the file and stays unread.

**Contract changes:** the file has one price a minute, so the gap is the jump over the break on Monday 18:00 of expiry week (`load.py`). On our own bars that gave the true gap to the tick at all 17 Monday changes.

**Amendment 1, committed 12-29 5:15 PM ET (57da81b946), before any reading.** The check below stopped the first load: 95.7–96.7% of cash bars within 1 tick, the limit is 97%. Cause: up to 2021 the file changes contract on the Thursday evening 8 days before expiry (00:00 UTC), not on our Monday, and in 2017–19 it flips between both contracts for some hours, which put false 20–30 point jumps into the prices. `contracts.py` puts every quarter on our Monday and measures the gap at the file's own change (one-minute jumps over 20 times normal around the 23 changes: 82 before, 4 after). Only prices were looked at. No rule, cost, span, mark or limit changed.
**Amendment 2, same commit, still before any reading.** After the repair the check reads 97.1 / 97.6 / 97.4 / 96.2%, still a stop. All of the miss sits on two of 54 days, Dec 10 and 13 2021, when the file already held the March contract and ours still December (the spread between two contracts moves a point or two). On the other 52 days 99.7 / 100.0 / 100.0 / 99.0% of bars match and 274 of 275 trades are the same on all days. So the bar check now looks at the days both sides hold the same contract, with the same 97% limit. In exchange a stricter rule, for both readings: **a PASS counts only if it also stands with every such Friday and Monday (two days a quarter) taken out.**

**Check first, no reading without it:** the sealed limits for Oct 18 - Dec 31 2021 against our own bars (99.5% of cash bars there, prices within 1 tick on 97%, volume 0.95-1.05, 90% of the trades the same, 93% of weekdays full), and at most 2 changes without a measurable gap.

**Marks, as sealed.** Deciders: noise area, Book B (big gap + first-hour break + noise area), Book C (big gap + first-hour break). PASS = luck under 0.0167, money made in both spans, better than its own trades moved 1-20 days on a random side (under 0.05). The 12 others need luck under 0.0033. FAIL = money lost in all or in both spans. The rest = NOT PROVEN, which is not a pass. One reading.

**What five years can see** (3,000 redraws of our own years, random check left out, so a little kind):

| | as good as 2021-26: pass | half as good: pass / fail | no edge: pass / fail |
|---|---|---|---|
| Book B | 99% | 51% / 1% | 2% / 50% |
| Book C | 98% | 47% / 1% | 2% / 49% |
| Noise area | 81% | 24% / 7% | 1% / 51% |

**Dry run (`prove.py`, made-up markets):** no edge, 0 of 15 pass; a market with real opening moves, all three deciders pass.

**After it:** PASS changes nothing live. Next is paper, then one small account on the owner's word. FAIL takes the rule off the list for good. Then the rest of the strategy library may be run on the same years, counted as one big family; those years are used up after that.

**Privacy:** the poster names no origin and no terms. The file, its bars and trade lists never enter git; only totals may.
