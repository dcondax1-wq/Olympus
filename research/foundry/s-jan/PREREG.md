# s-jan PREREG (2026-12-24, written and committed before any run). Research only, paper only.

Question: does adding an already-researched intraday strategy next to ATLAS on the ATLAS funded 25K (MFFU Builder 25K sim funded,
today +$429.18, peak $882.96, first payout at +$1,350) raise P(first payout by the end of January) without raising P(blown)?
Also: P(pass by end of January) of the 4 evals with ATLAS only (LIT stays paused) vs ATLAS + the same add-on.
Nothing in engine/, server.py, live_model*.json, sw.js or config changes. No orders.

## Engine (reused, not copied)
- `research/foundry/s-size/run.py` imported as a module: `load()`, `day_table()` inputs, `Funded`, `Eval`, `Gate`, `NOW`,
  `JAN_POOLS`, evalspeed `ACCTS`, kit `block_indices` (5-day blocks), seed 23+1 (same January paths as s-size `run_jan`).
- 18 sessions from Tue Jan 5. 2,000 paths per cell, the SAME paths for every candidate. Costs in ($1.90 a micro + the lanes' tick).
- Funded = A20 (live funded sizing: 0.4 x 0.5 = 20% of the room a trade), from today's state exactly as s-size `run_jan`.
- Evals = LIVE eval sizing (f 0.4, the owner-approved eval sizing), from today's balances (`NOW`), **ATLAS only (LIT paused)**.
- Baseline check first: the unchanged s-size `run_jan` A20 ATLAS-funded cell must come out at ~30% / 0% / ~$72-76 (2026 pool) and
  ~7-8% / ~0% / ~$16-18 (2021-25 pool). My event engine with ATLAS only must equal the unchanged engine on the funded cell.

## How the add-on trades enter
- Trades logged at $250 risk are converted to per-micro P&L (usd / qty for s-freq / s-opendrive / d-native lists; r x stop x $2
  for s-combo) and sized exactly like an ATLAS trade by the same `want()` (funded: 20% of the room, room = balance - floor; evals:
  ATLAS's eval rule; Rapid: ATLAS's Rapid lane rule). Base size cap = the $250-risk qty of the log (min 1 micro).
- Live-like limits: 1 position at a time per strategy, max 2 trades a day per strategy (first two kept), flat by 15:55 (all lists
  already are). A book counts as one strategy (BOOK-B); A- counts as 3 strategies (O5, S4-5m, ACDC).
- Event order inside a day: entries and exits by time. P&L is realised at the exit. A trade opened while another is open is sized
  on the room minus the open trades' full stop risk. Open-loss check (s-funded fix): worst open loss of all open trades together
  must stay above the floor, else the account is lost. Lists without MAE use s-size's default open loss min(P&L, -0.5 x stop).
- Candidate trades on sessions outside s-size's session list are dropped (counted). ATLAS's own data gap (Oct 14-25) stays as in s-size.

## Candidates (decision set, 5)
1. BOOK-B: `s-freq/trades_BOOK-B_250.csv.gz` (CG-1 pass, ~3.6 a week, 2026 thin).
2. A-: O5 + S4-5m + ACDC from `s-combo/book_trades.csv` (WVB excluded: holds overnight).
3. R2-A + R5-B: `s-freq/trades_R2-A_250.csv.gz` + `trades_R5-B_250.csv.gz` (the managements that passed CG-1), two strategies.
4. Opening drive OD-N template: `s-opendrive-fwd/trades_od.csv.gz` (fragile).
5. Crabel native ORB: `discretion/d-native/trades/ORB-C_native.csv.gz` (near-miss, fails Jul-Oct).
Sensitivity only (not decided on): R2-A alone, R5-B alone; every cell again with 4 ticks ($2 a micro) slippage per trade on
ATLAS and the add-on (s-fills measured ~4 ticks per ATLAS signal).

## Metrics per cell, per pool (2026 = 2026-01-01..2026-12-22; 2021-25 = 2021-10-18..2025-12-31)
ATLAS funded: P(first payout by end of January), P(blown), owner $ (mean payout x 80% over the 18 sessions), add-on trades taken.
Evals (B50 +$1,238, B25 #2 +$155, Rapid EOD 25K +$238, Rapid EOD 25K #2 -$114): P(pass), P(blown) in the 18 sessions.

## Decision rule (fixed now)
A candidate is **"worth a card"** only if, vs ATLAS alone on the same paths:
- P(first payout in January) rises by **>= 5 points in BOTH pools**, AND
- P(blown) is **not higher in either pool** (blown paths <= baseline blown paths), AND
- owner $ **rises in both pools**.
Otherwise: no card. Eval P(pass) is reported, not a gate (LIT-paused evals are secondary). Sensitivity rows cannot create a card;
they are reported so a card that dies at 4 ticks is flagged. A card is an owner yes/no only, never a live change from this lane.
