# d-nqflow: pre-registration (night-1225-of-d-nqflow, 2026-12-25)

Written and committed BEFORE any outcome was computed. Description and planning only: no new strategy, no filter for LIT / ATLAS, none of the 23
waiting rules (S01-S11, D01-D12) is run on NQ flow days. Seen before writing: file layouts, bar counts, and the already published result files.

## Data
- FLOW: the 5-minute summaries 2026-07-23..11-26 (store on branch `night-1215-ofdata`, restored into gitignored `data/pc_days`), loaded with the
  frozen loader + thin-day guard of `research/foundry/orderflow/of_lab.py`: **89 sessions** (91 weekdays less those the guard drops), 78 RTH bars each.
  `research/athena/of_bars5m.parquet` alone holds only the 44 weekdays from 09-27. This sample is IN-SAMPLE forever.
- LONG (price only, control): `data/NQ_5m.csv` 2021-10..2026-12, sessions with all 78 RTH bars.
- Prior-day levels are moved by the change in (flow file minus NQ_5m) when the contract rolled between the two sessions.

## Definitions (5-minute RTH bars, everything known at the bar's close)
- Unit U = mean 5m bar range of the same clock hour over the previous 10 used sessions (min 5; earlier sessions only feed history).
- Flow z = bar delta / root-mean-square delta of the same clock hour over the same previous sessions. **Heavy = z >= 1.0** (buying), <= -1.0 (selling).
  Sensitivity only: 1.5.
- High-side levels: RTH high before this bar, prior RTH high, overnight high (18:00-09:29). Low side mirrored. Selling at lows is the mirror of buying at highs.
- Place of the bar (first that applies): **BREAK** = closes beyond a level the previous close (first bar: the open) was not beyond; **TOUCH** = trades
  to within 0.1 U of a level or through it, closes not beyond; **NEAR** = nearest level ahead <= 1 U from the close; **MID** 1-3 U; **FAR** > 3 U; **AIR** = no
  level ahead. "At an extreme" = BREAK or TOUCH.
- Outcome: from the OPEN of the next bar, which comes first, 1 U in the direction of the flow (CONTINUE = 1) or 1 U against (FAIL = 0)? Both in one bar = 0.5
  (count shown). Neither by the 15:59 close = the sign of the close. Events: bar opens 09:30..15:25. A coin gives 50%.
  Also: signed move after 30 minutes in points.
- Break-even: a 1 U / 1 U bet needs 50% + 1.45 / (2 U), 1.45 points = $1.90 commission + 1 tick each side on one MNQ.
- Regimes (causal): day so far WITH / AGAINST / BALANCED (close minus 09:30 open, as a share of the day's range so far: >= +0.6 / <= -0.6 / else, in
  the flow's direction); VIX prior close above / below its previous 252-session median; dealer gamma (GEX_1d prior day) likewise; day range so far above /
  below the average of the previous 10 sessions at the same bar.

## Questions
Primary (6): P1 heavy flow into an extreme, both sides: P(continue) against 50%. P2 the same against the control: bars at the same places with |z| < 1.
P3 buying at highs against 50%. P4 selling at lows against 50%. P5 BREAK minus TOUCH. P6 heavy flow at an extreme minus heavy flow elsewhere.
Secondary (cells, against 50%): 7 hours, 6 places, 9 regime cells, 3 level types, 7 hours x BREAK / TOUCH (14); for all heavy flow and hours: 7 more. = 46.
Long control (3): L1 P(continue) of a strong bar (body z >= 1, same recipe with close - open) at an extreme, all years; L2 the 89 sessions minus the
other sessions; L3 per year (shown, not tested).
**55 tests in all.** Benjamini-Hochberg at 10% inside the lane; raw p reported.

## Error bars
Whole sessions are resampled (4,000 draws): bars of one day share its fate. p = two-sided from the day-clustered z. The naive binomial error is shown
next to it, with the design effect and the effective number of independent events. Smallest visible effect (MDE) = 2.8 x clustered SE
(5% two-sided, 80% power).

## Power study (no flow rule is run)
- Shape of a trade: random entries on `data/NQ_1m.csv` (price only) with each rule's own stop, target, time window and holding time, through the frozen simulator
  `of_lab.sim` ($250 risk, size follows the stop, costs in). The win share is then set so that the true $ profit factor is exactly 1.0, 1.15, 1.3 or 1.5; the
  sizes of wins and losses stay as simulated.
- Trades a session: from published files only: 5-minute smoke run (S01 S03 S04 S05 S10 S11), 1-minute volume proxy (D01 D03 D05 D06 D08 D09 D10 D11).
  No honest rate exists for S02 S06 S07 S08 S09 D02 D04 D07 D12: shown at 1.0 a session (the most the rules allow = best case) and at 0.25.
- "Tell from luck" = one-sided test of mean $ > 0. Bars: (a) one rule alone, 5%; (b) 23 rules together, 5% / 23. Power 80%. Sessions = trades / rate.
- The PC's year: 265 RTH sessions (the PC reported 258-267 in mid December). Order-book rules get the number of book days that exist.
- Pass odds under the lanes' own frozen SURVIVOR gate (halves, windows, placebo, deflated Sharpe, best month, trades a week), simulated, with the ES and neighbour
  checks left out (so an upper bound), and under the CG-1 parts that one year allows; for true PF 1.0, 1.3, 1.5.
- What an observed PF is worth: spread of the measured PF after one year, and the chance that a rule that looks good is good (prior 5% and 20% real).
