# s-prop PREREG (night 12-23, written before any run)

Job: judge strategies by PAYOUTS on MFFU accounts, not by PF. Research only (no engine/ or live file touched, no orders).

## 1. The simulator (mffu_sim.py), numbers from research/lit/mffu_rules.json / docs/ACCOUNT_RULES.md
| account | target | max loss (EOD trailing, open losses count) | floor lock | daily loss | contracts | consistency | min days |
|---|---|---|---|---|---|---|---|
| Builder 50K eval | +$3,000 | $2,000 | start + $100 | $1,000 soft (rest of day skipped) | 40 micros | none | 1 |
| Builder 25K eval | +$1,500 | $1,000 | start + $100 | $600 soft | 20 micros | none | 1 |
| Rapid EOD 25K eval | +$1,500 | $1,000 | start + $100 | $500 soft (our DLL option) | 20 micros | best day <= 30% of profit (keep trading until true) | 4 |
| Builder 50K funded | from $0 | $2,000 | +$100 | $1,000 soft | 40 | best day <= 50% of the cycle | 2 traded days / cycle |
| Builder 25K funded | from $0 | $1,000 | +$100 | $600 soft | 20 | best day <= 50% of the cycle | 2 traded days / cycle |
| Rapid EOD 25K funded | from $0 | $1,000 | +$100 | $500 soft | 20 | none | - |

- EOD trailing: floor = max EOD balance - max loss, moves up only at the close, stops at the lock. Breach = equity at/below the floor
  at any moment: before each trade's close the equity dips by the trade's MAE; at or below the floor = blown.
- Soft daily loss: once the day's realized P&L <= -limit, the rest of that day's trades are skipped (never a fail).
- Payouts (owner's plan, ACCOUNT_RULES "Bot extras"):
  - Builder 25K funded: first request the day MFFU allows it: profit >= $1,350 ($250 above the $1,100 buffer), 48 h after the first
    trade (trading day 3+), >= 2 traded days in the cycle, best day <= 50% of the cycle profit; amount = min($1,000, profit - $1,100).
    Later requests wait for the max: $1,000 when profit >= $2,100 (same cycle checks). 80% split. Stop after payout #4 (never #5).
  - Builder 50K funded: first at >= $2,600 (=$500 above $2,100), amount min($2,000, profit - $2,100); later $2,000 at >= $4,100;
    80%; stop after #4. After the first payout the floor is +$100 (lock) on both Builders.
  - Rapid EOD 25K funded: daily, 24 h after the first trade (day 2+), the bot keeps $500 above the $1,100 buffer: request when
    profit - $1,600 >= $500, amount = profit - $1,600; each later request needs $250 net since the last; 90% split.
  - Eval -> funded: the funded account starts the next trading day (1-day activation gap, no trade that day).
- Not modelled (stated, not hidden): Rapid funded news ban (-2/+2 min), the 7-day inactivity rule (keep-alive covers it), the
  Rapid $10,000-day live move (impossible at these sizes), overlapping trades are applied in entry order.

## 2. Sizing (fixed, pre-registered, never tuned)
- $ risk a trade: **$250 on every 25K account, $500 on the 50K** (ATLAS's live $250 on a 25K; 25% of the max loss on both).
- Micros = floor(risk / (stop points x $2)), at least 1, capped at the account's micros, when the stop is known (ATLAS, LIT,
  s-atlasx); otherwise P&L = r x risk (continuous).
- MAE when the trade list has none: mae_r = min(r, -0.5). Sensitivity row: mae_r = min(r, -1.0) (every trade touches its stop).

## 3. The strategies (trade lists that already exist; nothing re-fit)
1. ATLAS live (EMA + MACD sweep + S/R): research/anatomy/trades_atlas.json (to 2026-10-13) + s-book atlas_refresh replay to 12-21.
2. LIT live: research/anatomy/trades_lit.json (2021-11 .. 2026-10-14), r x risk.
3. The s-book near-miss book (8 members, research/foundry/s-book/book_trades.csv) and each of its 8 members alone.
4. s-atlasx X1, X2, X3 (research/foundry/s-atlasx/trades_X*.csv, ATLAS members in other sessions / ES).
Leaderboard misses without a saved trade list are not re-run here (listed as not simulated).

## 4. The bootstrap
- Day list = every NQ trading day 2021-10-18 .. the strategy's last data day (zero-trade days kept). Each day keeps its own trades.
- Stationary block bootstrap, mean block 5 trading days, 4,000 paths, seed 7.
- Pools: MAIN = the whole history; RECENT = 2026 only (second row, never the verdict alone).
- Horizons: eval up to 60 trading days; funded life 126 trading days (6 months) after the funded start.
- Reported per strategy x account: P(first payout) from a fresh eval (pass AND funded first payout within the horizons), median
  trading days from the eval start to it, P(blown first), owner $ per month per account (after split, 6-month funded life, blown = $0
  from then), EV per eval bought = mean owner $ in 6 months - the price (50K $91.80, 25K $63, Rapid $97.20).
- December 23-31: 6 sessions (Dec 23, 24 half day: trades exiting after 13:00 ET dropped, 26, 29, 30, 31). (a) bootstrap 6 days,
  (b) the real Dec 23-31 P&L of 2021-2025 for each strategy; for ATLAS's funded account from its real state ($1,946 profit on the
  board 12-22, best day in the cycle inferred $1,434 from the "$921 to payout" line), and for a fresh eval.
- Variants: (strategies x 2 pools) + 1 MAE sensitivity pass; counted in RESULT.

## 5. Labels (payout view)
- PAYS = MAIN pool: P(first payout) >= 50% on at least one account AND EV per eval > 0.
- MAYBE = only the RECENT pool reaches that.
- NO = neither.
