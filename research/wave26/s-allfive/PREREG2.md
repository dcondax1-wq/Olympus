# s-allfive part 2: "30% of the room" on the bot's REAL size code, the two Builder evals. PRE-REGISTERED, no run yet

Why: part 1 used a simplified size rule. `research/foundry/s-size-live` answered this for the funded ATLAS account with the real function, and only
measured the two evals (no variants). Same machinery here: `engine/combo50k.atlas_qty`, ATLAS only, $2 slippage a micro, last PC balances, blocks of 5 days.

- Accounts: Builder 50K, Builder 25K #2. Markets: 2026 Jan-Jun, 2026 Jul-Dec 22, 2021-25. 2,000 paths each, the same paths for every version.
- Horizons: 18 sessions (January) and 63 sessions (three months). **The verdict uses 63.**
- Versions: CODED (today) | SKIP30, SKIP40, SKIP50 = no trade when 1 contract (stop + fees + slippage) risks over 30 / 40 / 50% of the room |
  ROOM30 = the approved 40% room share set to 30% | BOTH30 = ROOM30 + SKIP30. 5 versions x 2 accounts = 10 tests.
- Counted per 100: passed, lost or stuck (room under $200, where the bot stops for good), still open.
- **WIN for an account** = fewer lost or stuck in all three markets, AND passes not lower by more than 1 in 100 in any market. Otherwise NO.
  A version that saves the account but passes less is reported as a trade-off, not a win. Path noise only: a pass is then still checked on redrawn histories.
- Nothing live changes. Any yes / no goes to the captain as text.
