# atlas-levels: does ATLAS get better if its S/R member ignores one level + side? (written BEFORE any run, 2026-12-25)

Research only. engine/, server.py, live_model*.json, second_model.json, sizing and arming are read only. No orders, nothing armed.

## Why, and what was already seen (stated plainly)
A preview page counted S/R trades since 2021: overnight low buys 28 of 59 won (made money), first half hour's low buys 25 of 66
(break-even), first half hour's HIGH shorts 18 of 67 (lost money after heavy fills). So "drop the first half hour's high shorts" was
found AFTER looking at all the years: it is in-sample everywhere and can never be proof by itself. Nothing else per level was seen
before this file was committed. Earlier related tests: S/R alone (s-atlas-sr), dropping whole members (atlas-revive),
"S/R level count" (edge night), break-and-retest of PDH/PDL/ONH/ONL (wave 1211 V09): all rejected.

## The cells: 12 levels x 2 sides = 24
Levels as `tools/second_sr.levels` (kinds "all_or"): pdh pdl (yesterday's 09:30-16:00 high / low), onh onl (18:00-09:30), ash asl (Asia
20:00-24:00), loh lol (London 02:00-05:00), orh orl (first half hour 09:30-10:00), pwh pwl (last week). Side = buy or short.
- A trade's cell = the name the bot gives it. Two names at exactly the same price (e.g. the London low IS the overnight low), reclaimed on
  the same bar, are one level: the first name in the bot's order (pd, on, as, lo, or, pw) owns it and both go when it is dropped.
- "Dropped" = the bot does not watch that level on that side: a later setup the same day may be taken (S/R is 1 a day), and the freed
  account slot may go to EMA / MACD.
- MACD also uses levels (its own sweep list). Its levels are NOT tested here.

## The whole ATLAS, live switches
EMA + MACD from the stored live-route run (`s-live-cg1/runs/atlas_NQ_1.0.json`, 2021-10-18..2026-12-22), S/R re-run per variant with the
same live code (must first reproduce the stored 383 S/R trades). Then the live account rules: never opposite LIT (LIT trade open or LIT
setup armed the other way = no entry; LIT enters the other way = closed, HEDGE), one position at a time, max 2 entries a day, each
member's own one target / 15-minute check / breakeven. LIT's trades and armed windows are replayed over the same dates.
Size for the $ table: $250 a trade, micros = max(1, floor(250 / (stop x $2))), max 20. Futures data only.
- **Costs A (the protocol, main):** $1.90 a micro + 1 tick a side on market fills.
- **Costs B (heavy fills, `engine/costs.py`):** ATLAS entry 12 ticks, stop / market exits 10 ticks, targets 0, $1.90.

## Splits
Pick 2021-10-18..2023-12-31. Check: 2024-01-01..2025-12-31, 2026 Jan-Jun, 2026 Jul 1-Dec 22.

## Variants (all counted)
1. **The rule (one, fixed now):** drop a cell only if its trades in the live ATLAS book lose money (net $ < 0, costs A) in the pick split
   with at least 20 trades there. Every picked cell is tested alone, plus all picked cells together if there are two or more.
2. **ORH-SHORT:** drop the first half hour's high shorts. Label: FOUND AFTER LOOKING (in-sample). Also tested if the rule does not pick it.
3. For the record only: the other single-cell drops (all 24 are run and printed). They cannot pass, whatever they show.
Count of tries = 24 single drops + the "all picked" one.

## Report per variant vs live, each split, costs A and B
trades a week, PF, net $, $ a month, max drawdown $. Then the funded 25K with the bot's real size function (`engine.account_b.qty`, today's
code), the method of `s-size-live/run.py`: start +$429.18, peak +$882.96 (floor -$117), best day $676.10, two losses in a row, $2 more
slippage a micro, blocks of 5 sessions, 2,000 runs, seed 24, the same day paths for every variant, first payout at $1,350. January =
18 sessions: first payout and account lost per 100. 6 months = 126 sessions: account lost per 100, $ to him minus $63 a lost account.
Pools: 2021-25, 2024-25, 2026 Jan-Jun, 2026 Jul-Dec.

## Noise check
For each picked variant and ORH-SHORT: 1,000 times drop random S/R setups instead: in every split the same number of taken trades and of
not-taken setups as the real cell. How often is the gain ($250 a trade, costs A, whole ATLAS) over the three check splits together as big
or bigger? (ORH-SHORT also over all years.) Because ORH-SHORT is the worst-looking cell of many: 1,000 shuffles of the level names over the
setups (cell sizes kept per split) and each time the BEST single drop: how often is that best gain as big as ORH-SHORT's?

## Verdict (fixed now)
A yes/no card only if a variant from rule 1 has more net $ than live in ALL three check splits at costs A AND at costs B, and on the
funded 25K neither the January first payout is lower nor the 6-month lost odds higher than live by more than 1 point in any pool. The noise
check is printed next to it: above 5 in 100 = the card must say "not told apart from luck". ORH-SHORT passing the same bars while the
rule did not pick it = "paper watch" at most, never a card. Everything else = REJECTED, dated line in docs/TESTED_AND_REJECTED.md.
Known limit before we start: 59-67 trades a cell in 5 years, about 6 a half year in 2026: one trade can flip a 2026 split.
