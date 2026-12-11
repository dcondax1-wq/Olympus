# eval-speed (WAVE 1211): pre-registered BEFORE any result was looked at (2026-12-11)

Paper research only. No live config, no bot code, no live_model*.json. Proposal only (owner-approved today: two_week room_f 0.4).

## Question
Can the evals be passed in 7-10 trading days, at what odds, and which eval sizing plan gives the most $ per month per eval fee
(fail fast + rebuy counted), for each strategy and the combined stack, on MFFU Builder 25K / 50K and Rapid EOD 25K?

## Inputs (fixed)
- Trades: the shared kit's golden 12-07 file `research/kit/golden/mc_trades_1207.csv.gz` (LIT 631 + ATLAS 1,288 backtest trades per
  1 MNQ, costs in: 1 tick every fill + $1.90/micro RT; 2021-10-19..2026-10-14) and its session list. Same file every eval MC since
  12-07 used. No new trades are generated. BLITZ / order-flow HC per-trade lists are not in the cloud: the stack here is LIT + ATLAS;
  order-flow HC is a SENSITIVITY only (synthetic, from the PC's full-year summary: 96 trades / 265 sessions, PF 1.22, 2R target,
  win p = PF/(PF+2) per 1R loss), never used to pick anything.
- Engine: research/kit/mc.py rules + 5-day block bootstrap. Added (this lane): stop trading once the eval target is reached today;
  the 50% best-day rule and 2 traded days per payout cycle on Builder funded; Rapid EOD 30% best-day + 4 traded days in the eval;
  owner's payout plan (first at MFFU's minimum, then the max request; close after payout 4, never take #5); rebuy after a fail.
- Splits: 2026H1 (Jan-Jun) = PICK, 2026H2 (Jul-Oct 14) = CHECK, 2021-25 = CHECK (required for ATLAS and the stack; reported for LIT).
- Paths: 2,000 per cell, common random numbers (the same paths for every plan of a combo), seed 11.

## Combos (strategy x account): 9
LIT-50K, LIT-25K, ATLAS-25K, ATLAS-50K, STACK-50K, STACK-25K (STACK = LIT + ATLAS same account, LIT first in a day),
LIT-R25, ATLAS-R25, STACK-R25 (Rapid EOD 25K: $97.20, +$1,500, $1,000 EOD trailing to +$100, $500 soft day stop, 20 micros,
best day <= 30% of profit, >= 4 traded days; funded: daily payouts >= $500 above $1,100 buffer + $500 bot cushion, $250 net since
last, 90% split).

## Eval sizing plans: 11 (risk $ of one trade; then the account's micro cap and the soft daily loss left; target stop)
- E0  TODAY: 40% of the room to the floor, capped by the bot's base qty, and sized down when one median winner would pass
      ("one winner passes" approximation: winner = the strategy's 2026H1 median winning R; no look-ahead per trade)
- E1  25% of the room              - E2  55% of the room            - E3  70% of the room            - E4  90% of the room
- E5  fixed $: 25K $200 / 50K $400 a trade                          - E6  fixed $: 25K $400 / 50K $800 a trade
- E7  anti-martingale: 30% of the room; after a winning trade x2 (cap 80%), back to 30% after a losing trade
- E8  sprint: 70% of the room for eval sessions 1-10, then 40%
- E9  fail-fast: E0 + voluntary reset (rebuy) when the room falls under 40% of the max loss
- E10 sprint + fail-fast: E3 + the same voluntary reset
E1-E10 drop the base-qty cap (else they cannot size up) but keep E0's one-winner size-down near the target.
Funded sizing = today's live for every plan (25K 40% of the room, 50K 60% <= $1,500 a trade, Rapid 40%): only the eval changes.

## Measured per cell
Eval (fresh eval, 60-session horizon): pass % within 7 / 10 / 30 sessions, fail % within 10 / 30, median sessions to pass.
Pipeline (one slot, 126 sessions = 6 months): buy, trade, rebuy on a fail (25K reset $43 after the first $63, 50K $91.80,
Rapid $97.20), 5 sessions wait after a pass, funded with payouts, rebuy after a blow-up or after payout 4.
PRIMARY = net $/month = (payouts after split - all fees) / 6. Also $ returned per $1 of fees, fees spent, P(no payout in 6 mo).
Strategy stream (1 MNQ and at E0 size): trades/week, win %, PF, net $, $/month, max DD per split.

## Decision rule (fixed now)
Per combo, the candidate = the plan with the best 2026H1 net $/month (E0 excluded). It is PROPOSED only if, vs E0 on the same
paths, it is better on net $/month in 2026H2 (and in 2021-25 for every non-LIT combo), its 30-session fail % in 2026H2 is at
most 5 points worse, and the paired path-difference p (one-sided) is < 0.05 / 90 (Bonferroni: 10 plans x 9 combos) in EVERY
required split. Honest limit stated in RESULT: MC paths resample the same few hundred trades, so path p-values overstate
certainty; the split agreement is the real test. An H1-only win = REJECT.
"Speed" answer: for each combo, the plan with the highest 2026H2 P(pass <= 10 sessions) among plans that pass the rule above
(or E0 if none) is what we tell the owner; the raw 7-10 day odds of every plan are reported anyway.
