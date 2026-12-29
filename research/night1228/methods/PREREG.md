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
