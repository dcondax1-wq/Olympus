# MFFU rules for the combine step (from repo docs/ACCOUNT_RULES.md + research/lit/mffu_rules.json, last MFFU re-check 2026-12-02)
All accounts: day opens 18:00 ET, MFFU flattens 16:10 ET (bots flat 15:55). Max loss = END-OF-DAY trailing: floor moves up only at the close
(from the EOD balance high), but OPEN losses breach it intraday. Floor locks at start + $100. Inactivity: 7 calendar days no trade = closed.
No hedging across ALL accounts (NQ + MNQ one market). Limits: 10 evals; sim funded Builder50K x1, Builder25K x2, RapidEOD25K x3, 5 in all.

| Account (owner price) | Target | Max loss (EOD trail) | Daily loss | Size cap | Consistency | Min days |
|---|---|---|---|---|---|---|
| Builder 50K eval ($91.80) | +$3,000 | $2,000, locks $50,100 | $1,000 SOFT (pause rest of day) | 40 MNQ | none | 1 |
| Builder 25K eval ($63; one at $43) | +$1,500 | $1,000, locks $25,100 | $600 soft | 20 MNQ | none | 1 |
| Rapid EOD 25K eval ($97.20) | +$1,500 | $1,000, locks +$100 | none at MFFU; ours: $500 soft option | 20 MNQ | best day <= 30% of total profit | 4 |
| Builder 25K sim funded | - | $1,000 from $0 (floor -$1,000 -> stops +$100) | $600 soft | 20 MNQ | best day <= 50% of cycle profit (payout gate, not a breach) | 2 traded days/cycle |
| Builder 50K sim funded | - | $2,000 (floor -$2,000 -> +$100) | $1,000 soft | 40 MNQ | best day <= 50% of cycle | 2 traded days/cycle |
| Rapid EOD 25K sim funded | - | $1,000, keep >= $100 | $500 option | 20 MNQ | none | - |

Payouts
- Builder 25K funded: buffer $1,100 stays in; 1st payout when profit >= $1,350 and 48 h after 1st funded trade; each request $250 min / $1,000 max,
  >= $250 made since last payout, every 2 days at most often; split 80%. Builder 50K: buffer $2,100, 1st at buffer + $500, $500-$2,000 a request.
- Builder: 5th approved sim payout = forced to LIVE and every other sim account goes dormant -> bots stop after payout #4 (owner rule).
- Rapid EOD 25K funded: DAILY payouts, $500 min, no max, above the $1,100 buffer, each later one needs $250 net since the last, 90% split.
  News BANNED in Rapid funded: flat 2 min before to 2 min after FOMC / minutes / jobs / CPI (bot: -3 / +2.5 min).
  One $10,000 net day = automatic live (that day's excess forfeited) -> bot alerts at $6,000.
- Live breach = 21 days no sim trading / no new evals anywhere.

Current bot sizing (engine/sizing.py, live_model.json lit_sizing; owner-approved)
- LIT base size engine/lit.qty_for: $800 risk up to a 20-pt stop, then 800*20/stop, max 40 micros (25K: 20).
- Eval (two_week): micros so ONE winner's target covers what is left to the target, capped at room_f 0.4 x (balance - floor) / (stop $),
  full stop-out must fit inside the soft daily loss; kept to session 80; stuck (no trade) when room < $100.
- Funded: 40% of the room (ATLAS 25K funded_room_pct 0.4, streak_shrink 2), 50K funded 60% room, <= $1,500 a trade.
- Rapid bot extras: $500 soft day stop (25K), winning day kept < 30% x $1,500 x 0.95 in eval, keeps $500 above buffer, ATLAS $250 a trade.
- Costs used everywhere: $1.90 / micro round trip, MNQ $2/pt; stop/market exits 1 tick in stored backtests (engine/costs says 2 live).
