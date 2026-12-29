# How much can the same trades pay? Account type, size and number (fixed 2026-12-29 ~11:45 AM ET, before the run)

**Why:** owner 12-29: "176 a month is nothing ... Don't tune it too much ... figure it out now." So the TRADING RULES ARE FROZEN. Nothing about an entry, stop, target or filter is touched.
Only two things move: which MFFU account the trades run on, and how many micros. Goal line: $10,000 a month.

**Trades:** the three books of `research/litcombo29` as they stand: C (big gap + first-hour break), C+L (with LIT), B+L (all three + LIT). Same fills.
**Accounts, MFFU's own rules and the owner's prices** (`research/lit/mffu_rules.json`): Builder 50K $91.80, Builder 25K $63 (80%, capped requests, closed after payout 4), Rapid EOD 50K $165, Rapid EOD 25K $97.20
(eval best day <= 30% of the profit, 4 traded days; funded: 90%, no cap, no payout limit, $500 at least above the buffer, later ones $500 / $250 net since the last; no trade held across a rate decision, its minutes, jobs or CPI).
Lost or finished account = a new one is bought the next day.
**Size:** 1, 2, 3, 4 or 6 micros a rule in the test phase x 1, 2, 3, 4 or 6 once funded (25 pairs). 4,000 one-year paths, 5-day blocks, the same days for every account.
**Choosing the size without fooling ourselves:** for each account and book the pair is picked on **2021-25 days at HALF the edge**, highest $ a month after fees. It is then READ on 2025-26 days. Other pairs are not reported as results.
**Fleet:** MFFU allows five funded at once, at most 1 Builder 50K, 2 Builder 25K, 3 Rapid 50K, 3 Rapid 25K. (1) today's five: Builder 50K, 2 Builder 25K, 2 Rapid 25K, all fresh; (2) the strongest five allowed, by the same picking rule.
All five take the same trades, so they win and lose together.
**Report:** $ a month after fees (average and middle year), months at or above $10,000, losing years, fees a year, chance of any payout; as tested, half the edge, no edge (no edge must be near or under zero, else the money comes from the account rules, said so).
**Own money, the same trades, no prop firm:** micros needed for $10,000 a month and the worst drop at that size, on 2021-25 and on 2026.
**No purchase, live size or arming follows from this.** House rule stands: no new test account until one is lost. The owner decides.

## Addendum, 2026-12-29 ~11:40 AM ET (after the first run, before the second)
1. **Bug, mine:** the news calendar the first run used holds December only, so no trade was left out of the funded Rapids. Fixed with `data/news/events.csv` (decisions, press conferences, jobs, CPI from Oct 2023; minutes = 21 days after a decision;
   earlier jobs reports = first Friday; CPI before Oct 2023 is not on file). Everything is rerun with the same rules; the first run is not used.
2. **New question:** the first run says five accounts end near $1,000 a month, so what would reach $10,000? K = 1, 2, 4, 8 sets as good as C+L but unrelated to each other (K separate draws of days added up), same five accounts, sizes picked the same way.
   This is arithmetic about spreading out, not a strategy we have.
