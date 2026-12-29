# Lane methods: rules written before the runs (night 12-28 to 12-29)

Paper research only. Every version run is counted in results.json. Clock times below are the container clock in ET.

## Part A. Can the nightly idea mill pass anything real? (written before any run)
Known already, not redone: the 12-23 gate check (`research/foundry/s-gatecheck/`) showed the FOUNDRY gauntlet passes 0% of planted
edges, and built CG-1. Nobody has measured the IDEA MILL gate (`tools/ideamill.py`: BH over every idea ever, deflated Sharpe, three
hold-outs) or the house rule in CLAUDE.md. That is this part.

**Planted edges.** Real NQ 5-minute sessions Oct 2021 - Dec 23 2026. A made-up strategy trades 1, 3 or 5 times a week (one a day) at a
random half hour 10:00-14:30, enters at the next bar's open, holds to 15:55. With chance q it takes the side that really won that day,
else a coin flip. q is solved so the TRUE profit factor after costs is 1.00 / 1.10 / 1.20 / 1.30 / 1.50; q = 0 is a plain random entry.
Shape H (a day trade): stop 0.25 x the 14-day average session range, no target. Shape T (the mill's own): stop 1 x 5m ATR14, target 2R.
Costs, shape H: 4 ticks worse in, 2 ticks worse on a stop, 1 tick at the close, $1.90. Shape T: the mill's own 1.45 points.
**Scored with the mill's own functions** (daily_series, boot_p, bh, dsr, span_stats imported, not re-written) and the mill's own real list of
34,000+ scored ideas as the crowd the new idea is judged against.
**Whole families.** The same planted edge is also pushed through the mill's v3 path as a complete 1,080-variant family built by the mill's own
grammar (its windows, filters, stops, exits and three timeframes), the kindest case for it.
**Noise.** (a) random entries, (b) true PF 1.00, (c) the best of 10 / 50 / 200 no-edge strategies picked on 2021-25 (= tuning),
(d) an edge that is real in 2021-24 and dead from 2025.
**Known rules, textbook settings, one version each:** noise area (noise27 rule P), 5 / 15 / 30-minute opening range (stop other side, hold to
close; the 5-minute one with the paper's stop of 10% of the 14-day ATR), Gao first-half-hour to last-half-hour, RSI(2) < 10 above the
200-day average (out above the 5-day average), IBS < 0.2 (out next close), overnight drift, turn of the month (last day to +3),
and simply owning NQ. Known-good means published evidence outside our data, not "good on our data".
**Gates compared:** mill v2 (G1 BH, G2 deflated Sharpe, G3 three hold-outs), mill v3 (families), the house rule (net > 0 in 2021-25, Jan-Jun
and Jul-Dec 2026), CG-1 (its numbers from 12-23), and the new standard (Part B). For each: how often a real edge is thrown away, how
often noise gets in, and which step does it. 400 strategies a cell (whole families: 40 a cell).

## Part B. The new standard (chosen on made-up strategies only, frozen before any real rule is scored)
Two stages. Stage 1 = allowed onto the paper log. Stage 2 = a yes/no card for the owner. Candidates for stage 1, all measured at real fills:
- t-value of the daily $ over 2021-25: at least 1.0 / 1.5 / 2.0 / 2.5
- 2026 taken as ONE period, net > 0: yes / no
- years: at least 3 of the 4 full years 2022-25 positive / all 4 / not asked
- plateau: at least 80% of the neighbours positive in 2021-25: yes / no
- random twins (same days, stop, exits; random side): p <= 0.05: yes / no
- without its 10 best trades still positive: yes / no
= 4 x 2 x 3 x 2 x 2 x 2 = 192 gates. **Choice, fixed now:** (1) no-edge strategies (a) and (b), one try, pass at most 2.5% in the worst cell;
(2) the best of 10 no-edge tries passes at most 20%; (3) among those, the highest average pass rate on true PF 1.20 and 1.30 at 3 and 5 trades a week;
(4) ties within 1 point go to the gate with fewer rules. If none meets (1) and (2), say so and report the closest.
Stage 2 (paper forward) is measured the same way at 30 / 60 / 100 / 150 trades: how often a dead rule and a real rule clear it.

## Part C. Ten ideas thrown out for the wrong reason
Written here later, as an addendum, BEFORE any of the ten is run and AFTER the standard is frozen.

## Addendum 1 (after the made-up strategies, BEFORE any real rule is scored)
**What the written rule picked:** 4 gates tie within 1 point; fewest rules = t >= 1.5 + random twins + "without the 10 best" (3 rules, 71.2% of
PF 1.2-1.3 edges kept, worst noise 2.4%). **Changed, openly:** it has no 2026 check and lets 43% of edges through that died in 2025. The tied gate
with a 2026 check keeps the same number of real edges (70.8%), the same noise (2.4%) and lets 27% of dead edges through. That one is frozen.

**STANDARD-1 (frozen).** One micro, real fills (4 ticks in, 2 out, 1 at the close, $1.90). Stage 1 passes only if all four hold:
1. 2021-25: t-value of the daily $ (every session counted, zeros too) at least **1.0 for a rule run once**, 2.3 when it is the best of up to 10 tries,
   2.7 up to 50, 3.0 up to 200.
2. 2026 as one period: net > 0.
3. Random twins on 2021-25: same days, bars, stop size and exits, random side: p <= 0.05 (exact: each trade against its own mirror image).
   Long-only rules also against random days, same exits; the worse of the two counts.
4. Still positive over all the data without its 10 best trades.
Shown, never scored: neighbours positive (%), worst fills 8 / 4, one bar late, ES, each year, both 2026 halves, trades a week (under 1 a week = "cannot be
proven on 5 years", not "bad"), evals. A pass = paper log only. Known rules in Part A are scored the same way, one try each.

## Addendum 2: the ten ideas (written before any of them is run here, after the standard was frozen and Part A's known rules were scored)
**How they were picked:** flat by 15:55 so an MFFU account can hold them; money in 2021-25 in their old test (or most variants of the family
positive); thrown out by a rule that cannot be passed, by one window of 10-15 weeks, for too few trades, or because the mill only tried
one-candle stops with 1-3R exits. Not picked: what other lanes own tonight (5 / 15 / 30-minute opening range, NR7, RSI2, IBS, Turtle, Gao, sweeps)
and what is already on paper (noise area, first-hour break with the gap, Power of Three).
**Honest count:** I have seen their old results, out of 179 foundry rules, 66 quant ideas and the mill. So their try bar is **t >= 3.0**, not 2.3.
Verdicts: PASS = all four rules with t >= 3.0. WATCH = the other three rules hold and t is 1.0 to 3.0: worth a free paper log, no claim. NO = the rest.
**Common form, all ten:** 09:30-16:00 NQ 5-minute bars, 1 micro, decide on a closed bar, enter at the next open, first signal of the day only, one structural
stop, no target, no filter, out 15:55, latest entry 15:00. Stops closer than 10 points are widened to 10. ATR = 14-day average true range of the day session.

| # | Idea (old verdict) | Rule | Neighbours (shown, never picked) |
|---|---|---|---|
| R1 | Fisher ACD A (lost Jul-Oct 2026) | 5m close beyond the 09:30-09:45 range by 0.10 x the 30-day average range; stop the other side of the range | A 0.05 / 0.15 / 0.20; range 10 / 20 / 30 min |
| R2 | Dual Thrust (lost $458 and $990 in two windows) | 5m close beyond the open +- 0.5 x the 4-day range (max of HH-LC, HC-LL); stop the opposite line | K 0.3 / 0.4 / 0.6 / 0.7; 3 / 5 days |
| R3 | Raschke trend day after the first hour (lost $263 in one window) | 10:30: open within 15% of one end of the first hour, price within 15% of the other -> go; stop beyond the open's end | 10 / 20 / 25 / 30% |
| R4 | New day high / low made at lunch (lost H1 2026) | first close beyond the day's range so far, 12:00-13:25; stop beyond the last hour's far end | to 13:00 / 14:00; stop 30 / 90 min |
| R5 | Lunch-range break (lost two windows) | first close outside the 12:00-13:30 range after 13:30, either side; stop the other side | lunch to 13:00 / 14:00; from 11:30 / 12:30 |
| R6 | London continues into New York (placebo) | 03:00 to 09:25 move >= 0.25 ATR -> with it at 09:30; stop beyond the 03:00-09:30 far end | 0.15 / 0.20 / 0.30 / 0.35 ATR |
| R7 | Keltner break on 1-hour bars (the mill's best family, never past G1) | 1h close crosses EMA20 +- 2 x ATR14, bar closing 10:00-15:00 -> with it; stop at the EMA20 | EMA 10 / 30 / 50; 1.5 / 2.5 / 3 ATR |
| R8 | Prior-week high / low break (67% of its mill variants "too few") | first 5m close beyond last week's day-session extreme after opening inside; stop 0.25 x the 14-day average range | stop 0.15 / 0.20 / 0.30 / 0.40 |
| R9 | Dalton acceptance (green in all 6 years, "too few") | two 30-min closes in a row beyond yesterday's high / low, opened inside or not; stop beyond the two bars' far end | 1 / 3 closes; stop at the level -0.10 / -0.20 ATR |
| R10 | VWAP 2-sigma break (the mill's second family) | first 5m close from 10:00 beyond the day-session VWAP +- 2 sd -> with it; stop at VWAP | 1.5 / 2.5 / 3 sd; from 10:30 / 11:00 |

Checks on each: worst fills 8 / 4, one bar late, random bar + random side on the same days with the same stop size and exit (400 draws), ES from Apr 2025, without the
10 best, correlation with the noise-area rule, Builder 50K eval at 1 micro (one year, 5-day blocks) beside the same trades with their average removed.

## Addendum 3 (22:55 ET, after the first report; written before any of these runs): which coin-flip test is honest?
Asked by the lead (momentum and audit lanes): do same-day random entries punish breakouts and flatter fades? Do past rejections rest on that? Did the added points in old prices (back-adjustment) wrongly reject %-based ideas?
**Fake markets.** Real NQ day sessions, but every 5-minute bar is flipped up / down by a fair coin (bar shape, size and the gap before it kept). No direction can be predicted there, so an honest 5% test calls a rule
"good" in 5% of worlds. 400 worlds. Rules: R1 breakout, and the same signal faded (same stop distance). Second set: the same worlds with a real edge planted in the breakout (rest of the day turned the winning way on a share of days,
PF about 1.25). Judges, each on the $ total before and after costs: (M) mirror: same bar, other side, exact; (SD) same day, random bar, random side; (SS) same day, random bar, same side; (LS) 1 to 20 trading days later, same bar, same side;
(LR) 1 to 20 days later, random bar, random side; (BS) 1 to 20 days earlier or later, same bar, same side. **Honest = 3% to 7% on both rules.** Among the honest ones the best is the one that finds the planted edge most often.
**Past verdicts.** Listed from the stored results only. A rule is re-run only if it made money after costs in 2021-25 and in 2026 as a whole, and its only failure was a judge found dishonest here.
**%-based ideas.** Listed by reading; re-run with raw prices only where a % of price or a round number sets the trade, once, old settings, STANDARD-1 bar t >= 3.0 (old results were seen).

**Follow-up, added after seeing the first 400 worlds (said openly):** R1 trades on 92% of days, so it cannot test the claim "the day was picked because it was big". Same worlds test again with a choosy breakout (A = 0.60 x the average range instead of 0.10),
and the first test repeated on 400 new worlds. On real bars: what each judge's random trades make before costs for R1 to R10.
