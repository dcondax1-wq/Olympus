# s-prop (wave 12-26) PREREG: the eval business as math. Written and committed before any run.

Research only. No engine, config, sizing or live file is touched. No order, no purchase. Trading stays off.
Earlier work read first: foundry/s-prop, s-funded, s-size, payout-policy, payodds, evalplan. New here: the solved best move from every
account state (size, wait, ask, give up), the edge each plan needs to pay for itself, and accounts trading together or in turns.

## 1. Trades (nothing re-fit)
research/foundry/s-size/inputs/trades.csv.gz: ATLAS (1,316; the main stream) and LIT (656; second stream), $1.90 a micro + 1 tick in.
Worst open loss per trade from research/anatomy/trades_*.json, joined on (bot, entry time); missing = min(result, half the stop).
ATLAS 2026-10-14..10-25 left out (as s-size). Days without a trade are kept. Whole micros only.
Bias stated up front: ATLAS was chosen with 2026 in view, so every 2026 number flatters it.

## 2. Edge levels (the main axis; all numbers are shown for each)
| id | days drawn from |
|---|---|
| Z zero | 2021-25 days, each trade shifted by a constant share of its stop so the average is exactly 0 after costs |
| O old | 2021-25 as tested |
| H1, H2 | 2026 Jan-Jun, 2026 Jul-Dec |
| M10 / M25 / M50 | each 5-day block comes from 2026 with 10 / 25 / 50% chance, else 2021-25 |
| S stress | M25 with $5 a micro worse fills on every trade (the 10-tick allowance in engine/rapid.py) |
| R | control: M25 with every trade's sign of edge removed (shifted to average 0) |

## 3. Plans (research/lit/mffu_rules.json, his prices)
Builder 25K $63, Builder 50K $91.80, Rapid EOD 25K $97.20 ($500 day stop), Rapid EOD 50K $165 (his 40% code; he has never bought one).
Open losses count against the floor. Soft day stop skips the rest of the day. Floor trails at the close, locks at +$100. Builder: best day
<= 50% of the cycle, 2 days, third day at the earliest, min / max request, 80%, closed after payout 4. Rapid: 30% best day and 4 days in the
eval, funded $500 minimum above the buffer, $250 / $500 made since the last, 90%, no maximum. Pass -> funded after 2 sessions; dead -> new eval next session.
Not modelled: news ban on Rapid funded, the live stage, 7-day keep-alive trades, payout refusal, price changes, reset offers.

## 4. Simulator
5-session blocks, 50,000 paths of 252 sessions, seed 26, the same paths for every variant. Two views: one SLOT (always one account running,
rebuy when dead) and one TICKET (one eval bought, followed to its end or 252 sessions). Checks: hand-computed cases + foundry s-funded's
published plain-ATLAS row (funded 25K: 24% all years / 77% 2026) within 3 points with its settings.
Report: $ a month per slot, $ back per $ of fees, pass %, first payout %, losing-year %, worst cash hole.

## 5. Variants
- Size, eval and funded separately: 10 / 20 / 30 / 40 / 60% of the room; fixed 5 / 10 / 15 / 25 / 40% of the max loss.
- LIVE base for ATLAS: Builder eval 20% of the room, 25K funded 20%, 50K funded 30%; Rapid eval min(18.75% of max loss, 30% room), funded min(25%, 30%).
- Give up an eval when the room is under 5% (base) / 10 / 20 / 30 / 50% of the max loss, or after 40 / 80 sessions, and buy a new one.
- Payout, Builder: every time at the minimum / first at the minimum then the maximum (LIVE) / always the maximum / half the maximum.
  Rapid: keep $0 / 25% / 50% (LIVE) / 100% of the max loss above the buffer.
- Accounts: 1 to 5, all taking every trade, or taking turns (trade 1 to account A, trade 2 to B ...), or started a month apart.
- Solved policy (dynamic program, most $ per session for a slot): states = balance, floor, best day, payouts taken; moves = 10 sizes, wait, ask, give up.
  Solved on one edge level, judged on the others (O -> 2026, 2026 -> O, M25 -> all). It is an upper bound first, a candidate second.

## 6. Verdict rule
A rule change is a yes / no card only if, against LIVE on the same paths, it makes more $ a month in O, H1 and H2, loses no more than LIVE
in Z, does not raise the losing-year share by over 1 point in any, and Holm p < 0.05 over all rule variants x plans counted.
A plan "pays" at an edge level when $ back per $ of fees is above 1 there. Statements about real money are given as a range O to M50, never 2026 alone.
Everything run is counted in the report, including failures.
