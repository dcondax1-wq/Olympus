# x-team: five accounts, one ATLAS trade. Together, in turns, or bench the weak one? (written and pushed BEFORE the first variant run, 2026-12-24 ET)

Paper research only. Nothing live changes, trading stays off. LIT is off, so ATLAS trades only.
Run before this file: one existing cell of `s-size-live/evals.py` (50K, 2026 = 36.4 / 2.0, matches live_odds.json) and trade counts. No variant.

**Already rejected nearby** (TESTED_AND_REJECTED, 12-07 payodds B, 11-18b stagger, 11-30 fleet sizing): over 6 months with LIT + ATLAS every stagger paid
less. New here: ATLAS alone, today's balances, January, the real size functions, and the "bench" rule.

## Accounts and size (the bot's own functions, imported, never copied)
| Account | Start (12-23 books, as in s-size) | Size function |
|---|---|---|
| ATLAS funded 25K | +$429, room $546 | `engine.account_b.qty` (spec of s-size-live/run.py) |
| Builder 50K eval | +$1,238, room $1,159 | `engine.combo50k.atlas_qty` |
| Builder 25K #2 eval | +$155, room $273 | `engine.combo50k.atlas_qty` |
| Rapid EOD 25K, Rapid #2 | +$238 / -$114, room $852 / $866 | `engine.rapid.RapidAtlas.size` (the $187.50 cap, 10 ticks slippage, best-day cap) |
A passed eval waits 5 sessions, then trades as funded with the same functions' funded stage and MFFU's payout rules (s-size `Funded`). No re-buys.
Fees in, $2 slippage a micro. Open loss counts against the floor. Lost = floor hit, or stuck (room under $200 Builder eval, under $100 the others).

## Gate 0: reproduce live_odds.json
One path, five accounts together, raw trade list, the settings live_odds used (its two Rapid rows came from the s-jan-start table: x0.75, no slippage,
not the bot function). Every one of the 20 numbers must match within 0.1 point (1.0 for the Rapid rows: 1,000 or 2,000 runs is not recorded). Else stop.
Then two corrections go in for EVERY variant, A included, and are shown separately: the Rapids get their real function + $2 slippage, and the trade
list gets the bot's own one-ATLAS-trade-at-a-time rule (`combo50k.atlas_pick`: 118 of 1,316 raw trades start while the last one is open). With it no two
accounts can ever be in opposite trades, so turns cannot break the hedging ban.

## Variants (6, no others)
- **A** all together, as now.
- **B1** turns, one account a trade: order funded, 50K, Rapid, Rapid #2, 25K #2; the first living account in turn whose size is 1+ takes it.
- **B2** turns, two teams alternate a trade: {funded, Rapid} and {50K, 25K #2, Rapid #2}. The turn passes when a team member took a trade.
- **C200 / C300 / C500** bench: any account whose room at the open is under $200 / $300 / $500 takes no ATLAS trade that day (keep-alive only).
  A benched account's room does not move, so it stays parked; parked is reported on its own line, never hidden inside "not lost".

## Runs
2,000 runs, blocks of 5 sessions, seed 24, the same paths for every variant. 18 sessions (Jan 5-29) for the January table; 126 sessions for 6-month $.
Splits: 2026 Jan-Jun (pick), 2026 Jul-Dec 22 (check), 2021-25 (check).
Report per variant: odds of at least one payout or pass; average $ to him in January (after the split) and the same minus the replacement price of each lost
account ($63 / $91.80 / $63 / $97.20 / $97.20); chance to lose 2+ and average lost; parked; 6-month $ minus replacements.

## Rule fixed now
Pick on 2026 H1: among variants with 6-month net $ at least 95% of A's and a 2+ loss chance no higher than A's, the highest January odds of a payout or pass
(tie within 1 point: fewer 2+ losses; still tied: the simpler, A first). Card = YES only if the pick is not A and, in H2 and in 2021-25 too, its January odds are
at least A's minus 1 point, its 2+ loss chance is at least 5 points lower or already under 5, and its 6-month net $ is at least 95% of A's (A's minus $25 where
A is under $500). Otherwise the card is NO (keep A).

## MFFU rules (docs/ACCOUNT_RULES.md, mffu_rules.json, MFFU's fair-play, copy-trading and hedging pages re-read tonight)
- A: copy trading is allowed "across all account types"; our rulebook reads that as your own accounts. OK.
- C: no rule makes an account trade every signal; only the 7-day inactivity rule, met by the owner's keep-alive. OK.
- B: the pages say NOTHING about rotating trades between your own accounts. Not banned, not clearly allowed -> **measured, but it cannot be the recommendation**
  (if B1 or B2 wins, the pick is the best of A and C, and the B result is written as "ask MFFU first").

## Known limits (before the run)
112 ATLAS trades in H1 and 79 in H2: a block bootstrap reuses few real weeks, so the real uncertainty is much wider than the Monte Carlo's. Not modelled:
news bans on funded Rapids, the 7-day rule and keep-alive P&L, MFFU's review time beyond 5 sessions, LIT coming back, NinjaTrader's fresh balances.
