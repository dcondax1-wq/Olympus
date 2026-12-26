# s-own PREREG (committed before the first run; claims the lane)

Question: if he had $1,000, $5,000 or $10,000 of his OWN money: honest $ and risk of ruin for ATLAS on micros, an index fund and simple swing rules, after costs and tax;
and when does own money beat buying evals? Research only. No account, no sign-up, no order, no advice to start: numbers only.

## Money streams
- A ATLAS live rules, 1 position at a time, max 2 a day (tools/quant/money_plan.py streams: live costs, 12 ticks in, 10 ticks non-target exits), $1.90 a micro. Size: 1 micro when the full stop
  costs <= 5% of the balance, more only at 2% risk a trade (floor), else no trade. Variant: always 1 micro. Broker rule: trading stops for good under $150 (cannot hold 1 MNQ intraday).
  Intraday margin $100 a micro and flat by the close, so no overnight margin is needed. A broker may ask for more: shown at $500 a micro.
- L LIT live rules, same sizing (shown for completeness).
- I index fund: buy and hold the Nasdaq-100 / S&P through data/NQ_1d.csv and ES_1d.csv returns 2021-26 (futures carry noted: back-adjusted futures return = index return minus cash rate, so the
  cash rate is added from FRED DTB3) and the Nasdaq Composite daily since 1971 (FRED NASDAQCOM, price only, no dividends) for the long view.
- S swing rule on the same series, one canonical rule from the literature: hold only while the close is above its 200-day average (checked daily, traded next close, 0.02% cost), cash rate otherwise.
- E evals: his real prices and plans; result taken from the fleet engine for ONE Builder 25K ATLAS account bought and re-bought with the same starting cash (stops when the cash is gone).

## Periods and draws
ATLAS / LIT / evals: 2021-25, 2026 Jan-Jun, 2026 Jul-Oct 16, Oct 19-Dec 17, and "all" (every session, real mix by length). 12 months = 252 sessions, 20,000 draws of 5-session blocks (evals 2,000).
The headline is "all" and 2021-25. 2026 alone is a tuned stretch and never the headline.
Index and swing: 252-day block draws in 21-day blocks plus every real rolling 12 months.

## Reported per start amount
Middle result, 10th and 90th percentile, chance of losing money, chance of losing half, chance of being knocked out, mean, after tax. Tax: federal, single filer, a rate he can change; shown at
12% and 22% ordinary with the 60/40 rule for futures (Section 1256: 60% long-term, 40% short-term), long-term rate for an index fund held over a year (0% / 15%). Prop payouts are taxed as ordinary
self-employment income (rate + 15.3% x 0.9235). State tax not included. A sketch, not tax advice.

## Verdict rule
"Own money beats evals" at an amount only if the mean AND the 10th percentile after tax are both better in "all" and in 2021-25. "ATLAS on own money beats the index fund" needs the same.
Variants counted: ATLAS 2 sizes x 2 margins, LIT 1, index 2, swing 1, eval 1 = 9, x 3 amounts.

## Addendum A (before the first run)
FRED does not answer tonight, and lane s-swing already ran the long view (1972-2026) and the 200-day rule: both are quoted from its report, not re-run (its answer: holding won after tax, 0 of 54
rules passed). The index line here is NQ 2021-26 on true (un-back-adjusted) price levels; without the cash rate and dividends it is UNDERSTATED by a few % a year, which favours ATLAS.
s-truth and s-prop own the questions "is ATLAS real" and "which plan"; this lane only compares uses of the same cash. Eval line: 1 account and 2 accounts at once (same trades).
Futures and eval losses get no tax credit (conservative). ATLAS costs are the engine's measured live ones (12 ticks in, 10 out).

## Addendum B (after the first run; a fix, not a new idea)
The first run grew the index line by futures returns (+50% over the period), which leaves out the cash rate. A fund holder gets the index level itself (+82%). Now the day-to-day change of the
real front-contract level is used; dividends (under 1% a year) are still left out. This moves the index line only, and in its favour.

## Addendum C (after the second run; a bug fix)
Evals came out as 1.4 bought a year with 96% of ATLAS signals refused. Cause: `fleet_sim.Acct` calls an eval stuck under $100 of room, but its own sizing refuses every ATLAS trade under $200, so a
25K eval between the two sat frozen for ever and was never replaced. The live bot's own eval line is $200 (`engine/account_b.py`, `eval_min_room`). Fixed here: under $200 at the close = stuck, a new
one is bought next session. The first two eval lines are void. Each amount now also runs with its own cash limit.

## Addendum D (after the results, post hoc)
`extra.py`: the real 12-month windows promised above; the frozen-eval bug measured on the shared plan simulator; and "how sure must 2026 go on" (the chance of a Jul-Oct-like year, against a
2021-25-like year, at which the average after 22% tax equals the index fund's). That last one was thought of after seeing the results: a way to read them, not a test.

## Addendum E (correction)
Addendum C holds for ATLAS-only evals, which is what this lane runs. A 25K eval that also runs LIT is NOT frozen between $100 and $200 (LIT still takes some trades there), and $200 is the ATLAS account's
line, not LIT's. The first `extra.py` applied $200 to every 25K eval and overstated the effect (plan A -$592 instead of -$389); rerun with ATLAS-only evals.
