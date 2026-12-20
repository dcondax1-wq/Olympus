# PREREG: the January money plan (lane day-1220-quant-money, 2026-12-20)

Committed BEFORE the first scored run. Paper research only: no live file, no sizing, no orders.

## Question
Owner: "How much do you think we can start making a month in January? I'm ready to go all in."
Answer = for each plan below: eval pass odds, median sessions to pass, eval fees per pass, funded $ a month paid to the owner
(after MFFU's 80% / Rapid 90% split), blow-up odds within 6 months, expected net $ for January and for Jan-Mar 2027
(payouts minus eval fees), and the worst case in $.

## Engine (reused, not rewritten)
`research/aegis/fleet/fleet_sim.py` (12-10, pre-registered there, parity-checked): every account stepped trade by trade on
the SAME resampled market path (5-session blocks, 1,000 paths), live sizing functions (engine/sizing two_week room_f 0.4 kept
to session 80 for LIT evals, combo ATLAS x0.5 on Builder evals, account B funded pct 0.4 + 2-loser shrink, Rapid ATLAS $250 /
30% room), every MFFU rule in docs/ACCOUNT_RULES.md, one position per account, ATLAS never against an open LIT trade, CME
calendar (Dec 24 half day, Dec 25 / Jan 1 / Jan 18 / Feb 15 / Mar 26 closed). It already fixes the three 12-07 shortcuts:
open losses (each trade's worst open excursion) are checked against the floor intraday; the floor locks at start + $100 and
never resets after a payout; eval size = "one winner covers the rest of the target" (sizing.lit_qty two_week).
Wrapper: `tools/quant/money_plan.py` (adds trades to 12-17, the fresh window, today's balances, the plans, slot limits).

## Data
- LIT: COMPLETE_TRADE_LEDGER (as every money study since 11-22) to 2026-10-16, then the live LIT re-run (tools/lit_final with
  live_model.json, = tools/refresh_backtests.lit) for 2026-10-19..12-17. Costs: $1.90 a micro + engine/costs exit slippage.
- ATLAS: tools/atlas.account_units to 2026-10-13, then tools/refresh_backtests.atlas (live engine/second code, LIT-opposite
  skip) for 10-14..12-17, priced at engine/costs ATLAS slippage (12 ticks entry, 10 ticks non-target exits) as atlas_risk.T_costs.
  Worst open excursion of the new trades from data/NQ_1m.csv.
- Conditions (market drawn from): 2026 Jan-Jun (H1), 2026 Jul 1-Oct 16 (H2), FRESH 2026 Oct 19-Dec 17 (never fitted),
  2021-25 (REF, LIT with 5m entries = the 2021-25 ledger).

## Start state (board 2026-12-20 10:45 ET, PC live)
Z50 Builder 50K eval +$1,456 (room $1,377); A25 ATLAS Builder 25K funded +$532 (floor -$117, 0 payouts, best day $676);
Z25 Builder 25K #2 eval +$338 (room $457); Rapid #1 eval +$231; Rapid #2 eval -$111 (both missing from NinjaTrader, MFFU
inactivity deadline Tue 12-22). Path day 1 = Mon 2026-12-21; horizon 126 sessions (6 months).

## Plans (7 variants, counted)
1. A      today: Z50 LIT + ATLAS x0.5 (the live combo lane), A25 ATLAS funded, Z25 LIT + ATLAS x0.5; Rapids closed 12-22.
2. A+R    A, both Rapids survive (LIT + Rapid ATLAS lane, as live).
3. A-LIT  the brief's literal A: LIT only on Z50 and Z25 (combo lanes off).
4. B1     A + 1 new Builder 25K eval, ATLAS (bought 12-21, $63).
5. B2     A + 1 new Builder 50K eval, LIT + ATLAS x0.5 ($91.80).
6. B3     A + 2 new Builder 25K evals (ATLAS) + 1 new Builder 50K eval (LIT + ATLAS x0.5).
7. C      A with ATLAS at FULL eval size on the 50K (both bots fully on one 50K).
Every plan re-buys a dead account of the same kind the next session (owner prices: 50K $91.80, 25K $63, Rapid not re-bought).
Funded-slot limits (MFFU limits article): Builder 50K x1, Builder 25K x2, 5 sim funded in all. A spare eval that passes while
its slot is taken WAITS (no trading) until the slot frees (the account dies or takes payout #4). Sensitivity (not a variant):
the stricter Builder 50K guide (one Builder funded account per person) on A and on the winner.

## Decision rule (fixed now)
"Best plan" = highest mean Jan-Mar net $ (payouts minus fees) under H2 AND FRESH conditions, with P(Jan-Mar net < $0) and the
6-month blow-up odds each no more than 5 points above plan A in every condition. Ties within $100 a month: fewer accounts wins.
A plan that only wins in H1 is not the answer. The worst case reported = the 5th-percentile and the minimum Jan-Mar net over
the 1,000 paths in the 2021-25 condition. Anything that would change live accounts / sizing = a yes/no card for the owner.
No placebo / DSR: no new trading rule is tested here (plans re-use today's live bots); the variant count (7) is reported.
