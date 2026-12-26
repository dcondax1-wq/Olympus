# s-book (wave 12-26): the best honest book of many small edges, walk-forward only (PRE-REGISTRATION)

Written 2026-12-26 ~17:25 ET, committed BEFORE any book run. Paper research only; nothing live changes. NQ 5m futures from `data/`.

## What was tried before, and why this is a new question
- `research/foundry/s-book` (12-22, FAIL) and `research/foundry/s-combo` (12-23, "BROKEN" by its red team) each picked ONE member list from
  the whole of 2021-25, then looked at 2026. The candidates had been called near misses after all periods were seen.
- `research/portfolio` (11-24, FAIL) picked once from 1,983 tuned runs.
- New here: the list is re-picked EVERY MONTH from 2023-01 to 2026-12 with only trades closed before that month, from EVERY published rule
  the foundry tested (losers included, so no survivorship), the null re-runs the whole pick-and-trade machine, and the book is traded as one
  MFFU account trades it: whole micros, never long and short at once, a cap on open trades, flat by 15:55 ET.
- I have read the old leaderboards and results (all periods). No rule below names a member; code picks them.

## Pools
- **P (main)**: the main parameter set, NQ, of every published-source rule with 5m data over 2021-26: auction, calendar, ict (5m), orb, revert,
  trend, xmarket (single leg), s-calendar2, s-dailyrev, s-events, s-leadlag (single leg), s-london, s-momentum, s-overnight, s-raschke, s-tod,
  s-trend, s-vix, s-volbreak, s-volume, s-vwap, s-atlasx. One version of a rule: the day version when a lane has both. No neighbours.
- **NM**: only the 25 "closest misses" of `research/foundry/LEADERBOARD.md` that are single rules in P (hindsight pool: flatters itself, said so).
- **P+M**: P plus rules mined from this same data (s-ibext main, s-freq R1-R5 A). Also flattered by hindsight.
- A rule whose trades cannot be rebuilt is dropped and named.

## Trades
Lane's own entries, stops, targets, exits. Costs $1.90 a micro round trip + 1 tick each fill. Every trade is cut at the 15:55 ET open (1 tick) if it is
still open; an entry from 15:55 to 18:00 is dropped. So a swing rule is judged in its one-day form, the only one an MFFU account allows.

## The machine (MAIN)
On the 1st of each month 2023-01..2026-12, for each rule, from all trades before that day (from 2021-10-18, at $250 exact risk):
1. needs 40+ trades, net > 0, PF >= 1.05;
2. order by t = mean / sd x sqrt(days) of its daily $ (zero days in);
3. walk down; take a rule if its daily correlation with every rule taken is < 0.30; stop at 8;
4. trade those for the month, equal risk.
Account book: $250 a trade on a 25K ($500 on a 50K), micros = floor(risk / $ at the stop), 0 micros = no trade; a trade against an open
position is skipped (hedging ban); at most 2 open; same-minute ties go to the higher t. 

## Variants (all counted: 10)
MAIN | K4, K12 (neighbours: 4 or 12 rules) | R24 (last 24 months only) | ALL (every rule with 40+ trades, no pick) | MV (shrunk best-Sharpe weights, 50%
to the diagonal, no shorting of rules, weight <= 2x equal, same total risk, on the MAIN members) | NM | P+M | MAIN+ATLAS | NM+ATLAS (ATLAS always on, $250 a trade).
Sizing grid shown for MAIN only: 25K $125 / $250 / $375, 50K $250 / $500 / $750.
References, never candidates: ATLAS alone; HINDSIGHT (MAIN's rule fed the whole of 2021-26); RANDOM-8 (8 random rules each month, 500 draws).

## Periods (all out of sample for the pick): 2023-25, 2026 H1, 2026 Jul 1-Oct 16, 2026 Oct 17-Dec. 2021-10..2022-12 = learning only, never scored.
Caveat fixed now: the foundry's rules were chosen from books in Dec 2026, so "published" is itself mild hindsight.

## Pass marks for a book (all)
1. account book net > 0 and PF >= 1.15 in all four periods;
2. two nulls that re-run the WHOLE machine (pick + trade, 500 draws each), p < 0.05 both: SIDE = per day a coin decides whether all that day's trades take
   the opposite side (same stop / target distance and clock); DAY = each day's trades are moved to one random other day within +-20 trading days, same
   clock. Trades are rebuilt for this, the real book is rebuilt the same way, and the rebuild error is reported. Net $ of the $250 exact-risk book.
3. K4 and K12 net > 0 over all scored months; no month > 40% of the profit; still > 0 without its 5 best days;
4. ES: the months' NQ picks traded on the same rules' ES trades (2025-04 on) net > 0.
Next to ATLAS: a yes only if first-payout odds from a fresh Builder 25K rise by 5+ points on BOTH pools of days (2023-25 and 2026) with no higher blow-up odds.

## Does picking on the record work at all? (the question under every book)
Each month, rank correlation across rules between the t so far and the next 1, 3, 6 months' $; block bootstrap 95% range. And MAIN against RANDOM-8.

## MFFU
`research/foundry/s-prop/mffu_sim.py` unchanged, fed with day results: P&L and the worst 5-minute equity of the whole book that day (all open trades marked at
their worst price together: pessimistic); soft daily loss cuts the day there. 5-day block bootstrap, 5,000 paths, same day draws for every book.
Plans: Builder 50K, Builder 25K, Rapid EOD 25K, funded 25K. $ a month, first payout odds, blow-up odds, $ per account after its price.

## Amendments made BEFORE the first run (17:40 ET; only trade counts and stop sizes had been looked at)
- $250 exact risk is capped at 20 micros (a few rules have stops under a tick; 20 is MFFU's 25K limit).
- Rules with no stop: risk unit = ATR14 of the cash session known the day before. s-dailyrev D4 and other 16:00-18:00 entries fall out (not allowed).
- xmarket S1 (two legs) and S4 (monthly, two markets) are out. s-trend uses its base trades cut at 15:55 of the entry day.
- MAIN+ATLAS / NM+ATLAS: ATLAS always trades; an open book trade the other way is closed at ATLAS's entry; the 2-open cap counts book trades only.
