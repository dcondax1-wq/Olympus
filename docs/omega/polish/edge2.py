# EDGE polish, part 2: LIT/ATLAS structure, families, forward tracking. Plus the atomic-edge research now in progress.
DROP("drive15", "edge_smallroom")
P("lit_streak", plan="Run python tools/win_loss_anatomy.py and save the loss list with date, level type, session and side | Cluster losses by day, level type and session and test whether 3-loss streaks occur more often than the shuffled-order null (1,000 shuffles) | Compare with the path-dependency result of R34 and write any rule candidate as a proposal only",
  accept="Streak-length histogram with the shuffle-null band; streaks beyond the 95% band listed with their common cause, or 'no clustering' stated",
  next="Run python tools/win_loss_anatomy.py")
P("lit_tick_entry", plan="On tick-recorded days, find the first tradable price after each 1m CISD confirmation using the recorded ticks (engine/tickrec.py files) | Compute the gap to the 1m open used by the replay in ticks | Update the cost note by proposal in engine/costs.py terms, without editing it",
  accept="Gap distribution in ticks with median, p90 and a CI over all tick days; cost-model change proposed only if the median gap exceeds 1 tick",
  next="Run python -c \"from engine import tickrec; print(tickrec.days_available())\" to count the tick days")
P("atlas_macd", plan="Read research/handoff/2026-12-07/orbres/REPORT.md for the VIX-floor rule definition | Track the rule on paper next to the live member in engine/second.py, writing one line per day to a forward log | Run research/kit/decay.py monthly as the stop condition",
  accept="Forward record of at least 30 member trades with net $ and PF versus the live member, and a keep/drop verdict written",
  next="Open research/handoff/2026-12-07/orbres/REPORT.md and copy the rule definition")
P("atlas_london", plan="Take the London EMA pullback base from tools/second_ema.py and tools/atlas_members.py | Grid the EMA length and the pullback depth +-50% in 5 steps each and chart net $ per cell | Report the 4-period table for the plateau centre and the live value",
  accept="Net $ within 25% of live over +-20% of both parameters (plateau) for all 4 periods, else flagged fragile with the cell map attached",
  next="Open tools/second_ema.py and find the EMA length constant")
P("atlas_nyreclaim", plan="Take the NY level reclaim base from tools/atlas_deep.py | Grid the level set (which levels count) and the reclaim confirmation bars | Report the 4-period table for the live value and the best neighbour",
  accept="Net $ stable within 25% across neighbouring level sets in 4 periods, else flagged fragile",
  next="Open tools/atlas_deep.py and find the level list")
P("atlas_overlap", plan="Build the daily P&L matrix of the 3 ATLAS members and LIT from the live replays | Compute the correlation and mutual information per pair with bootstrap CIs | Link the result to the portfolio objectives R39 and R36",
  accept="3x3 matrix of correlation and mutual information with CIs; any pair above 0.5 flagged, since it reduces the real diversification",
  next="Run python tools/atlas_members.py to get per-member daily P&L")
P("atlas_new_member", plan="List candidate families absent from docs/TESTED_AND_REJECTED.md and pick at most 10 variants | Pre-register them in new:research/handoff/2026-12-09/atlas_new_member/PREREG.md | Run the kit verdict with Holm correction over 10 variants",
  accept="{SURV} for a new member that also has correlation < 0.5 with existing members, or a REJECTED row for each of the 10 variants",
  next="Search docs/TESTED_AND_REJECTED.md for the family names before choosing candidates")
P("atlas_funded_vs_eval", plan="Replay ATLAS under eval rules and under funded rules using engine/account_b.py | Report net $, rule breaches and days to target in each | Compare with the plan in docs/LIT25_FUNDED.md",
  accept="Table with net $, breach count and days for both rule sets over 4 periods; any breach in a funded replay is explained",
  next="Open engine/account_b.py and find where eval versus funded rules are chosen")
P("atlas_decay_watch", plan="Simulate edges whose mean decays by 25, 50 and 75% over 60 days using research/kit/decay.py | Measure detection delay and false-alarm rate per threshold | Set the production thresholds at a false-alarm rate under 1 per year",
  accept="ROC table (delay in trades vs false alarms per year) and chosen thresholds; detection delay <= 40 trades for a 50% decay at <= 1 false alarm per year",
  next="Open research/kit/decay.py and read the function signature")
P("drivet_overlap", plan="Compute the trade overlap of Drive-T and the 15-minute drive with LIT and ATLAS by day | Compute daily P&L correlation | Use research/kit/mc.py to measure the marginal pass-rate change when added to the LIT eval",
  accept="Marginal eval pass rate change with CI (e.g. +x points); added only if the CI excludes 0 and daily correlation < 0.5",
  next="Open research/kit/mc.py and find the eval simulation entry point")
P("orb_regime", plan="Read research/handoff/2026-12-07/orbres/REPORT.md to see which grid was already rejected | Pre-register at most 8 regime-conditioned ORB variants | Run the kit verdict with Holm over 8",
  accept="{SURV} for a variant, or a REJECTED row for all 8 with the Holm-adjusted p-values",
  next="Open research/handoff/2026-12-07/orbres/REPORT.md")
P("rapid_stack", plan="Read the rules in docs/RAPID_EOD_SETUP.md and encode them (trailing drawdown, EOD, contract cap) | Replay the combined LIT and ATLAS stack with tools/lit_mffu_rapid_stack.py | Report pass speed, breaches and the effect of the news ban from engine/news.py",
  accept="Pass-rate and breach table for 4 periods with CI; stack recommended only if breach rate < 10% and median pass days <= the single-bot result",
  next="Run python tools/lit_mffu_rapid_stack.py --help")
P("rapid_multi", plan="Read research/handoff/2026-11-20/rapid/LEAD_WIRES.md items R2-1 to R2-5 and list the wiring each needs | Write test specs for each item | Estimate the marginal value of each extra Rapid account with research/kit/mc.py",
  accept="Spec with 5 test cases and a $ per extra account table; the build is a weekend job for the lead (no live edit)",
  next="Open research/handoff/2026-11-20/rapid/LEAD_WIRES.md")
P("fam_overnight", plan="Read the rejected wide_overnight_mid_revert result in docs/TESTED_AND_REJECTED.md | Pre-register at most 6 new variants (inventory gap, overnight range, Globex VWAP distance) that differ from it | Run the kit verdict with Holm over 6",
  accept="{SURV}, or a REJECTED row with the 6 Holm p-values; each variant is shown to differ from the rejected one",
  next="Search docs/TESTED_AND_REJECTED.md for wide_overnight")
P("fam_weeklyopen", plan="Add weekly and monthly open levels to a research copy of the liquidity_map level set | Measure hit rate and reversal per level over 2021-26 | Compare with the TIDAL level table from tidal_levels",
  accept="Hit-rate table with n and CI for both levels; kept as a LIT level only if net $ rises in both 2026 halves under the change protocol",
  next="Open engine/liquidity_map.py and find where levels are assembled")
P("fam_postnews", plan="Take events from data/news/events.csv | Enter after the R19 stabilization rule and fade or follow with the stop 1 tick beyond the extreme | Check that funded accounts' news ban in engine/news.py does not forbid the entries",
  accept="{SURV} and the entries are allowed under the funded news rule, or REJECTED",
  next="Run python tools/econ_calendar.py and list the next 10 events")
P("fam_lunch", plan="Read the dead-hours write-up under research/ and extract its 11:30-13:30 ET result | Test an afternoon reversal conditional on a trending morning (> 1 ATR from open) | Apply Holm over the variants and check both halves",
  accept="{SURV}, or the dead-hours result is confirmed as no edge with the 4-period table",
  next="Search research/ for 'dead hours' with grep -ril 'dead hours' research | head")
P("fam_ib", plan="Read the initial-balance result in tools/popular_classic.py output | Define 6 variants with new conditions (IB width in ATR, breakout direction vs overnight) | Run the kit verdict with Holm over 6",
  accept="{SURV}, or REJECTED for all 6 with Holm p-values",
  next="Run python tools/popular_classic.py and read the IB row")
P("fam_gapgo", plan="Bucket opening gaps by size in ATR (<0.25, 0.25-0.5, 0.5-1, >1) | Test follow and fade rules on 5m after the first 15 minutes in each bucket | Apply Holm over the 8 cells and confirm on Jul-Dec 4",
  accept="{SURV} for one cell, or REJECTED with the 8-cell table",
  next="Write the gap bucketing in new:research/handoff/2026-12-09/fam_gapgo/gaps.py")
P("fam_range_contraction", plan="Flag narrow-range days (NR4, NR7) on daily NQ bars | Compare the next day's range with the VIX-implied move | Report LIT target hit rate by flag for 4 periods",
  accept="Next-day range ratio and LIT target hit rate ordered by flag in both 2026 halves with n >= 25, or REJECTED (NR7 was rejected before: state the difference)",
  next="Search docs/TESTED_AND_REJECTED.md for NR7")
P("fam_doubletop", plan="Write a second-touch detector for swept levels (same level within 0.15 ATR within 60 minutes) | Compare net R of second touches with first touches | Use the same stop rule as LIT (1 tick beyond the extreme)",
  accept="{SURV} for second-touch trades, or REJECTED; n >= 30 second touches or marked underpowered",
  next="Open engine/liquidity_map.py and find the level touch event")
P("fam_weekly_range", plan="Place Monday's open relative to the prior week's high and low (PWH, PWL) | Compute net R of LIT and ATLAS by that position | Check the effect against the Monday rule in STRATEGY.md",
  accept="Net R by position (3 buckets) for 4 periods with n; kept only if ordered the same in both 2026 halves",
  next="Open STRATEGY.md and read the Monday rule")
P("fam_halfback", plan="Add the 50% retrace zone as an entry variant of the R23 entry-location study | Compute net $ including observed drift from tools/fill_cost.py | Apply Holm over all R23 variants together",
  accept="{SURV} after the combined Holm over R23 variants, or REJECTED",
  next="Open research/handoff/2026-12-09/r23 once the R23 PREREG.md exists and add the variant")
P("lit_sessions", plan="Take tools/lit_sessions.py as the base and drop one session box at a time from the live replay | Report net $, trades/week and PF for 4 periods per dropped box | Flag boxes whose removal changes net $ by less than 3%",
  accept="Drop-one table for all session boxes over 4 periods; boxes with no effect flagged (n and CI shown)",
  next="Run python tools/lit_sessions.py")
P("lit_lessons", plan="Parse docs/TESTED_AND_REJECTED.md for LIT rows into a table with idea, $ effect, reason | Group by reason (overfit, cost, small n, duplicate) | Link the table from STRATEGY_REGISTRY.md",
  accept="Table of at least 40 LIT filters with $ effect and reason; a one-paragraph shared pattern; link added",
  next="Run grep -c 'LIT' docs/TESTED_AND_REJECTED.md")
P("lit_stophunt", plan="Run tools/stophunt.py and tools/stophunt_audit.py on the live replay | Measure how often price reverses to the original target within 30 minutes after a stop-out | Cost-benefit of two wider stop alternatives with size following the stop",
  accept="Stop-then-reverse rate with CI and the $ cost of the alternatives for 4 periods; no live change",
  next="Run python tools/stophunt_audit.py")
P("lit_rule10", plan="Replay with and without rule 10 (Monday rule, weekly stop) using python tools/lit_losses.py live | Report net $ and max drawdown for both for 4 periods | State whether the rule still earns its keep after the recent months",
  accept="Effect table of net $ and max DD with/without for 4 periods; verdict keep or flag for the owner",
  next="Open STRATEGY.md, find rule 10 and its numbers")
P("lit_uprisk", plan="Re-run tools/uprisk.py including the months since its last run | Compare eval pass speed with and without the up-risk rules | Record the refreshed table in STRATEGY_REGISTRY.md",
  accept="Refreshed table with pass days for both variants; no change proposed without owner approval",
  next="Run python tools/uprisk.py")
P("lit_passspeed", plan="Run tools/lit_2wk.py and tools/lit_2wk_sizing.py for the 50K and 25K rules | Use research/kit/mc.py for 10,000 simulated evals | Write pass rate and median days with CI",
  accept="Pass rate and median days with 95% CI for 50K and 25K at room_f 0.4; compared with the last figure in STATE.md",
  next="Run python tools/lit_2wk.py")
P("lit_25k", plan="Run tools/lit_25k.py for the 25K funded lane | Compare the plan to actual fills and risk per trade | Update the table in docs/LIT25_FUNDED.md",
  accept="Plan vs actual table (risk $, fills, drift) for every 25K trade so far; deviations over 10% explained",
  next="Run python tools/lit_25k.py")
P("combo_forward", plan="Run python engine/combo50k.py status and capture the paper log | Append one line per day to a forward record | Compare with the a50_eval research result monthly",
  accept="Forward paper record with >= 20 trading days; net $ and max DD compared with the research expectation",
  next="Run python engine/combo50k.py status")
P("atlas_v2_shadow", plan="Read the shadow output written by engine/atlas_v2.py | Monthly compare shadow v2 trades with live ATLAS (net $, PF, trades/week) | Decide keep shadowing, promote proposal or drop",
  accept="Monthly table with >= 20 shadow trades before any decision; a promote proposal needs both halves and goes through the change protocol",
  next="Open engine/atlas_v2.py and find the shadow log path")
P("edge_dol_target", plan="Read the results in research/dol-targets-2026-12-01 | Re-run them with research/kit so costs and periods match the standard | Compare with the R25 target variants",
  accept="{SURV} for a draw-on-liquidity target, or REJECTED; numbers comparable to R25 in one table",
  next="Open research/dol-targets-2026-12-01 and list its files")
P("edge_regime_guard", plan="Read the research/regime_guard files and their labels | Re-label with the MORPHEUS regimes when available, otherwise the VIX bands | Replay LIT skipping the bad regime",
  accept="Net $ rises in both 2026 halves with trades/week >= 2 after skipping, or REJECTED",
  next="Open the research/regime_guard folder and read its summary file")
P("edge_handclose", plan="Run python tools/handclose_cost.py and read research/holdclose | Compute net $ lost or gained by every hand close in the live record | Summarize in dollars by month",
  accept="Table of hand closes with net $ difference versus the rule exit; a total in dollars",
  next="Run python tools/handclose_cost.py")
P("edge_mnq_nq", plan="Run python tools/mnq_vs_nq.py to compare fills of MNQ and NQ | Measure basis and spread per session | Report the fill difference in ticks and dollars per round turn",
  accept="Difference table in ticks and $ per round turn with n fills; costs model updated by proposal only if the gap > 0.25 tick",
  next="Run python tools/mnq_vs_nq.py")
P("edge_equity_filter", plan="Run tools/equity_filter_study.py with the kit's cost model | Apply the filter on 4 periods and compare with always-trade | Check both halves",
  accept="{SURV} for an equity-curve filter, or REJECTED with the 4-period table",
  next="Run python tools/equity_filter_study.py")
P("edge_divergence", plan="Re-run tools/div_search.py and tools/div_stack.py with kit costs | Apply Holm over all variants tested | Confirm any survivor on both 2026 halves",
  accept="{SURV}, or a REJECTED row with Holm-adjusted p-values for every variant",
  next="Run python tools/div_search.py --help")
P("lit_gapdays", plan="Flag gap days (gap > 0.5 ATR) | Report LIT and ATLAS net R and n by gap flag for 4 periods | Draft a size rule only if both 2026 halves agree",
  accept="Table with n for 4 periods; a size rule only with the same sign in both halves and n >= 20",
  next="Write the gap flag in new:research/handoff/2026-12-09/lit_gapdays/gaps.py")
# --- tonight: atomic edge research (research/atomic/ on branch night-omega-research) ---
EDGE("atomic_sweep", "Atomic study: sweep contribution", "Break LIT's edge into its atoms and measure how much of the result comes from the sweep itself versus what follows.",
     "Take the live-replay LIT trade list and remove the sweep condition in a research copy to see what remains | Measure net R of the sweep event alone (random entry after a sweep) against random entries without a sweep | Bootstrap the difference with 5-day blocks on 4 periods",
     "@kit", "H: tells us which part of LIT is real", 14,
     "Sweep-only versus no-sweep net R with a block-bootstrap CI for 4 periods; contribution of the sweep stated as $ per trade",
     "research/atomic/ (in progress on branch night-omega-research)", status="in_progress", next="Open research/atomic/ on the branch night-omega-research and read the sweep study script")
EDGE("atomic_displace", "Atomic study: displacement contribution", "Measure what the displacement requirement (0.8 ATR) adds on top of a sweep.",
     "Replay sweeps with displacement thresholds 0, 0.4, 0.8 and 1.2 ATR in a research copy | Net R, PF and trades/week per threshold | Compare with the sensitivity result of lit_displace_thr",
     "@kit", "H: the displacement threshold is a live parameter", 10,
     "Net R by displacement threshold for 4 periods with CIs; the 0.8 ATR value is shown to be on a plateau or flagged",
     "research/atomic/ (in progress on branch night-omega-research)", status="in_progress", next="Open research/atomic/ on the branch night-omega-research and read the displacement study script")
EDGE("atomic_abstain", "Atomic study: abstention value", "Measure the value of days LIT does not trade, since skipping is a decision with a dollar value.",
     "List the days and setups LIT skips (news ban, band limits, filters) from the live replay | Compute what the skipped setups would have returned | Report the $ saved or lost by each abstention rule",
     "@kit", "H: shows which no-trade rules really protect money", 10,
     "Table of every abstention rule with n skipped and $ saved or lost per month, for 4 periods",
     "research/atomic/ (in progress on branch night-omega-research)", status="in_progress", next="Open research/atomic/ on the branch night-omega-research and read the abstention study script")
EDGE("atomic_expire", "Atomic study: opportunity expiration", "Measure how long a setup stays valid, as an atom that feeds R22.",
     "Compute net R of the entry as a function of minutes since the setup formed, 0 to 120 | Fit the decay and find the half-life with a bootstrap CI | Feed the result to r22 as the prior for window lengths",
     "@kit", "M: sets the limit-order window on evidence", 8,
     "Net R by setup age curve with CI for 4 periods and a stated half-life in minutes",
     "research/atomic/ (in progress on branch night-omega-research)", status="in_progress", next="Open research/atomic/ on the branch night-omega-research and read the expiration study script")
P("drivet_forward", plan="Freeze the Drive-T rule exactly as written in research/handoff/2026-12-07/orb/REPORT.md and commit its hash | Log every paper trade daily with entry, stop, exit and costs | Run research/kit/stats.py verdict monthly and compare with the research expectation",
  accept="At least 30 forward paper trades with PF and net $ after costs; a gate decision (promote proposal, keep watching, drop) written with the numbers",
  next="Open research/handoff/2026-12-07/orb/REPORT.md and copy the frozen rule into the forward log header")
P("lit_gapdays", plan="Flag days where the overnight gap exceeds 1 ATR | Report LIT and ATLAS net R and n by gap flag for 4 periods | Draft a size rule only if both 2026 halves agree", accept="Table with n for 4 periods; a size rule only with the same sign in both halves and n >= 20")
