# s-funded PREREG (night 12-23, written and committed BEFORE any run)

Job (BACKLOG_W4 row 1): account-rule-aware trade management for ATLAS on the MFFU funded 25K and the evals. Entries unchanged.
Research only: nothing in engine/, live_model*.json, server.py touched; no orders, no arming.

## 0. Base
- Simulator + loaders = s-prop's (branch night-1223-s-prop @ 325ea32c), copied unchanged into `sprop/`
  (sha256 mffu_sim.py a96ff059..., run.py 2f954f22... and test_mffu_sim.py 8b44b88d... before one edit each: ROOT path one folder deeper).
- Same bootstrap: stationary blocks, mean 5 trading days, 4,000 paths, seed 7, eval <= 60 days, funded life 126 days.
- Same sizing: $250 a trade on 25K accounts, $500 on the 50K, micros = floor(risk / (stop pts x $2)), cap = account micros.
- Pools: MAIN = all ATLAS days 2021-10-18 .. 2026-12-21; RECENT = 2026 only.
- Accounts: Builder 25K funded from $0 (F25), Builder 25K eval->funded (B25), Builder 50K eval->funded (B50), Rapid EOD 25K
  eval->funded (R25).
- **MAE fix (found while reading, before any run):** research/anatomy/trades_atlas.json stores mae_r as a POSITIVE size; s-prop
  did min(mae_r, 0) = 0, so ATLAS's open losses never counted toward a breach. Here mae = -mae_r (open loss counted). Baseline
  P0 is reported both ways (s-prop as-is = reproduction check; fixed = the comparison base). Refresh trades (10-14..12-21) have
  no MAE/MFE: mae = min(r, -0.5) as in s-prop, mfe = max(final P&L, 0).

## 1. The rule cap X (computed from the account rule, nothing fitted)
Builder funded: a payout needs best day <= c x cycle profit, c = 0.5. Let C = cycle profit at the start of the day, B = the
cycle's best day so far, need = (balance the next request needs) - cycle start (first request: $1,350 on 25K / $2,600 on 50K;
later: $2,100 / $4,100 as the owner's plan). Then a day of size d never makes the rule harder than it already is when
d <= X = max(C x c/(1-c), B, c x need)  (d <= C keeps the day <= 50% at once; d <= B leaves the best day unchanged;
d <= need/2 is inside the rule once the cycle reaches its target).
Rapid EOD eval (best day <= 30% of profit, target $1,500): same formula with c = 0.3, cycle start 0, need 1,500.
Builder evals and Rapid funded have no best-day rule: no policy acts there (plain ATLAS).

## 2. Policies (fixed, one setting each)
- P0 plain ATLAS (s-prop baseline).
- P1 (a) stop for the day: after a trade closes with the day's P&L >= X, no more trades that day.
- P2 (b) exit at the cap: a profit order at the cap. A trade whose best open profit (MFE $) reaches room = X - day P&L closes
  at room minus 1 tick per micro ($0.50 each) slippage; then the day stops as in P1. (MAE is still applied first: conservative.)
- P3 (c) half size near the limit: on a day when B >= 0.8 x max(C x c/(1-c), c x need) (best day within 80% of the cap), every
  trade uses half the micros (floor, at least 1). Otherwise full size.
- P4 (d) no early stop, take every small payout: trade every day in full (plain ATLAS entries and size) and ask for every payout
  MFFU allows (>= $250, up to the max, each cycle) instead of waiting for $2,100 after the first. (Reading of "take every small
  day": nothing is cut, the small days are banked as soon as the rule allows.)
- P5 all of a+b+c.
Variants: 6 policies x 4 accounts x 2 pools = 48, plus the P0 s-prop-as-is reproduction and the 2 situation runs (section 4).

## 3. Reported per policy x account x pool
first-payout odds (within the horizons), median trading days to it, blown before a payout, owner $ per month (80% split, mean
over 6 funded months per account, blown = $0), mean payouts, and the Jan 2027 odds (section 4).

## 4. Now and January 2027
- ATLAS funded today (PC status post 12-22 22:06 ET): profit $429.18, floor -$117.04 (peak $882.96), best day in the cycle
  $676.1 (status line: "best day 158% of the cycle (max 50%): $923 more profit on other days" -> (429.18 + 923) / 2). s-prop's
  "$1,946 profit / $1,434 best day" was a misread of the "$921 to payout" line; this lane uses the real numbers.
- Trading is OFF until Tue Jan 5. January window = 18 sessions (Jan 5-29, MLK Jan 18 left out). From today's state, per policy and
  pool: P(first request in January), P(second = max request in January), P(blown in January), mean owner $ in January.
- Fresh F25 from $0 started Jan 5: P(first payout inside the 18 sessions).

## 5. Verdict rule (fixed now)
A policy earns a yes/no card (WATCH) only if, on BOTH F25 and B25, in BOTH pools: first-payout odds >= P0(fixed) + 5 points,
owner $/month >= P0, and blown-first <= P0 + 2 points. STRONG = that AND it also holds on B50. Otherwise NO.
Nothing changes live either way; a card is the owner's yes/no.
