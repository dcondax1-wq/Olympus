# ATLAS eval size factor 0.5 vs 0.75 vs 1.0 (PRE-REGISTERED, committed before any run)

Paper research only (trading is OFF; STATE.md 'Next for Claude' M2). No live file, no live_model*.json, no engine edit.
Today's settings are NOT changed by this file; a survivor becomes one owner Decide card, never a live change.

## Checked first (strategy-test step 1)
- night-1215 atlasmore Part C (report only, from the 12-14 account states, Jul 1-Dec 11 H2): 50K combo ATLAS x1.0 / x0.5 / x0.25
  = $1,357 / $1,338 / $1,313 a month (Jan-Jun), fail in 40 days (2021-25-like) 58.6% / ? / 9.2%. NOT tested there: x0.75, the 25K #2
  combo, the Rapid EOD 25K, FRESH evals (pass % / days / deaths per eval bought). That is what is new here. Not a re-run.
- Smart money management 12-08 (size rules on streams) and BLITZ streak size are other ideas (in-day size changes), not this.

## Question
In the EVAL stage only, what share of its normal size should ATLAS trade when it shares an account with LIT (Zlarior)?
- Builder 50K combo (engine/combo50k atlas_size_factor eval): ATLAS need size x f. Built value today: 0.5 (switch OFF).
- Builder 25K #2 combo (engine/combo25 same rule on builder25k): built value 0.5 (switch OFF).
- Rapid EOD 25K (engine/rapid ATLAS lane): ATLAS risks min($250 x f, 30% of the room, day loss left). Live value today: f = 1.0
  ($250). Interpretation (fixed now): f multiplies the lane's $ cap.
Funded stage unchanged in every row (factor 1.0, today's funded rules).

## Factors (3 per account, 2 comparisons per account, 6 comparisons in all; Holm over 6)
f = 0.5, 0.75, 1.0. Reference = the built / live value: Builders 0.5, Rapid 1.0.

## Engine (fixed; reused, not re-tuned)
- Trades: research/night-1215/atlasmore/fleet.load() (12-07 golden LIT + ATLAS book to 10-14 + the live-param twins to 12-11,
  ATLAS 10-19..10-25 left out). Futures only (CME NQ1! + PC NinjaTrader bars).
- Accounts: research/wave1211/eval-speed/evalspeed.py ACCTS (MFFU rules = research/lit/mffu_rules.json numbers), owner prices:
  Builder 50K $91.80 (rebuy $91.80), Builder 25K $63 first / $43 rebuy, Rapid EOD 25K $97.20.
- Eval sizing: LIT and ATLAS E0 (two_week room_f 0.4, capped by base qty, one-winner size-down), ATLAS x f on the Builders
  (risk and base-qty cap both x f, min 1 micro, = atlasmore Eval2). Rapid: LIT E0, ATLAS lane min($250 f, 0.3 room, day left)
  / one full stop-out, the 30% best-day guard and 4 days. Funded: evalspeed Funded (+ atlasmore's $100 stuck stop).
- Day order inside a session: LIT first, then ATLAS (as atlasmore/eval-speed). One eval start at $0 (FRESH, not today's state).
- Monte Carlo: 5-session block bootstrap, 2,000 paths, seed 22, common random numbers across factors; account slot 126 sessions
  (6 months): eval -> 5 sessions wait -> funded -> payouts / lost -> rebuy at the owner's price.
- Costs: kit (1 tick every fill + $1.90/micro RT) = MAIN; "measured" (+4.9 ticks/micro on ATLAS golden rows) = sign check.

## Splits
2026H1 = Jan 1-Jun 30 | 2026H2 = Jul 1-Oct 31 | 2021-25 = Oct 2021-Dec 2025 | RECENT = Nov 1-Dec 11 (stress only, never picks).

## Reported per account x factor x split (all rows shown)
- Historical walk (no bootstrap, sessions in order, rebuy on fail/loss): trades/week taken, PF of the sized $, net $, $/month
  (after the 80/90% split and every eval fee), max DD $ of that equity, evals bought, eval deaths.
- Monte Carlo (fresh eval): pass % within 60 sessions, median sessions to pass, eval deaths (first eval fails within 60 %,
  and mean evals failed per 6-month slot), slot $/month net of fees, expected $ per eval bought = (6-mo payouts - fees) / evals bought.

## Decision rule (fixed now)
A non-reference factor is an owner card only if, on that account: slot $/month > reference in 2026H1 AND 2026H2 AND 2021-25
(paired path difference, Holm p < 0.05 over 6), first-eval deaths within 60 sessions not more than 5 points above the reference in
any of the three splits, and the 2026 gains keep their sign at the measured cost. Otherwise: keep today's value, no card.
A reference that beats both others = "today's value confirmed".

## Not modelled (stated)
Intraday open-loss path; cross-account no-hedge skips; MFFU 7-day inactivity; LIT is paused today (the owner's pause, to 01-05):
every row assumes both bots trade.
