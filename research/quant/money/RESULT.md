# RESULT: the January money plan (lane day-1220-quant-money, 2026-12-20)

Pre-registered: `PREREG.md` (commit b74174d5, before any scored run). 7 plans x 4 markets x 1,000 paths + 2 sensitivity runs.
Owner summary: `JANUARY.md`. Every number: `TABLES.md` / `results.json`. Code: `tools/quant/money_plan.py`, test
`tests/test_quant_money_plan.py`. Paper research only: no live file, sizing, order or account touched.

## Method
- Engine: `research/aegis/fleet/fleet_sim.py` (12-10) reused as is: all accounts on the SAME resampled market path (5-session
  blocks), the live sizing functions (two_week room_f 0.4 kept to session 80, one winner covers the rest of the target, combo ATLAS
  x0.5 on Builder evals, ATLAS funded 40% room + 2-loser shrink, Rapid ATLAS $250 / 30% room, Rapid best-day guard, Rapid news
  rule), every MFFU rule, one position per account, ATLAS never against an open LIT trade, CME calendar (Dec 24 half day, Dec 25,
  Jan 1, Jan 18, Feb 15, Mar 26 shut), first payout $250 at $1,350 (25K) / $500 at $2,600 (50K), then the max request, bots stop
  after payout 4.
- The three 12-07 shortcuts are fixed in that engine and kept: (1) open losses: each trade's worst open excursion is checked
  against the floor during the day (an open dip through the floor fails the account); (2) the floor locks at start + $100 and is
  never reset by a payout; (3) eval size = "one winner covers what is left to the target" (engine/sizing.lit_qty two_week).
- Parity: on the extended data `fleet_sim` still gives its published Jul-Oct / Jan-Jun / 2021-25 fleet $2,975 / $5,302 / -$108 a
  month exactly; my plan stepper = fleet_sim's cash and fees path by path on its 12-10 fleet (test_parity_with_aegis, 60 paths).
- New here: bot trades to 2026-12-17 (LIT re-run with live_model.json = 13 trades Oct 19-Dec 17 incl. one 12-18 partial dropped;
  ATLAS live engine/second refresh = 32 trades, LIT-opposite skip, priced at engine/costs ATLAS slippage); the FRESH market
  (Oct 19-Dec 17, never used by any fit); today's balances from the board (12-20 10:45 ET); MFFU funded-seat limits (Builder 50K x1,
  25K x2, 5 in all) with spare evals that wait for a seat; money windows Jan 4-29 and Jan 4-Mar 31 2027.

## Answer (Jul-Oct-like market = the base case; the others in JANUARY.md)
| Plan | Jan net | Jan-Mar net | Jan-Mar worst 5% | P(Jan-Mar < $0) | 6-mo cash paid / mo | Fees per pass | Funded blown in 6 mo |
|---|---|---|---|---|---|---|---|
| A today | $1,077 | $5,213 | $41 | 4.8% | $1,750 | $64 | 43% |
| A + Rapids saved | $1,189 | $7,510 | $141 | 4.6% | $2,766 | $42 | 68% |
| B3 (+3 evals) | $1,053 | $5,351 | $273 | 3.9% | $1,912 | $81 | 41% |
| C ATLAS full on 50K | $1,239 | $5,496 | $258 | 4.1% | $1,821 | $68 | 43% |

Eval odds today (Jul-Oct-like): the 50K passes 85% within 6 months (median 7 sessions, 80% by Jan 29); the 25K #2 75% (median
13, 59% by Jan 29). Fresh market: 57% (median 31) and 26%. 2021-25: 34% and 15%.

## Decision rule (as pre-registered)
- Beat A in BOTH Jul-Oct and fresh: B3 (+$138 / +$204 over Jan-Mar) and C (+$283 / +$154). B1 loses in Jul-Oct (-$35), B2 in
  fresh (-$62). A+R wins both (+$2,297 / +$407) but is not a purchase (it is saving two accounts already bought).
- Risk gates (each <= 5 points above A in every market): C fails (fresh blow-up 77.2% vs 70.2%). B3 passes (blow-up +2.5 / -1.8 /
  +2.2 / +0.3 points; P(<0) within 0.3). A+R fails the blow-up gate (+13.7 / +24.8 / +15.8 points: two more funded accounts that
  can die), though its money and worst-5% are never worse than A's.
- Tie line: B3's gain is $46-68 a month (< $100) -> tie -> fewer accounts wins -> **plan A (today's setup) is the answer.**
- Most money per month at an acceptable ruin risk: A (+ the Rapids if they can be saved at $0). Worst case in plain $: in a
  2021-25-like market Jan-Mar ends at -$98 on average, -$556 in 1 path of 20, -$740 in the worst path (fees only: the sim
  accounts' losses are not your money).

## Sensitivity: MFFU's stricter page (one Builder funded account per person)
A: Jan-Mar $5,213 -> $1,434 (Jul-Oct), $6,704 -> $1,902 (Jan-Jun), $865 -> $668 (fresh). The 50K's funded account would wait for
ATLAS's 25K to die or finish. This one rule moves more money than any plan choice: ask MFFU before the 50K passes.

## Cards (owner yes / no; Claude changes nothing live)
1. **Save the two Rapid accounts before Tue 12-22** (hands-only, already on the to-do: put them back in NinjaTrader). Recommend
   YES: +$2,300 Jan-Mar Jul-Oct-like, $0 cost; more blow-ups, but each costs nothing (no re-buy).
2. **Buy more evals for January?** Recommend NO: the funded seats are full; +$46-68 a month at best, worse 2021-25 worst case.
3. **ATLAS at full size on the 50K (plan C)?** Recommend NO: +$51-94 a month, blow-up odds +7 points in the fresh market.
4. **Ask MFFU support** "can I hold 1 Builder 50K + 2 Builder 25K sim-funded at once?" (hands-only). Worth ~$3,800 Jan-Mar.

## Honest limits
- The fresh market has only 42 sessions (LIT 12 trades, ATLAS 28): its numbers are thin. LIT went 1 win in 12 there
  (-$760 a micro, PF 0.03); ATLAS +$1,214 a micro, PF 1.65. Public live record (trades.json, Oct 28-Dec 15): LIT -$992 on 5 trades,
  ATLAS +$2,800 on 23: the same picture.
- The ATLAS refresh after 10-13 lacks LIT's armed-setup block (no record in the cloud), as tools/refresh_backtests.
- LIT's re-run differs from the stored 631-trade book by 1 moved + 1 extra trade (2022, data seam); the 2021-25 market uses the
  ledger's 5m-entry LIT, as every money study since 11-22.
- A spare eval that passes is assumed to wait for a seat at no cost; MFFU may instead close it after 7 days without a trade.
- 2021-25 eval and funded numbers rely on LIT/ATLAS trades that were never traded live; 2026 makes most of both bots' profit.
- Resampled 5-day blocks keep losing streaks only up to a week; the 1m bar data after 10-16 is the PC's NinjaTrader MNQ chart.
- No placebo / deflated Sharpe: no new trading rule was tested (7 plan variants, counted).
