# EDGE polish, part 1: research-program studies, TIDAL, VECTOR. Every study: pre-register first (new:research/handoff/<date>/<study>/PREREG.md), then run.
def N(key, nxt):
    P(key, next=nxt)

N("r03", "Write new:research/handoff/2026-12-09/r03/PREREG.md freezing the displacement and retrace definitions, then run the detector over 2026 Jan-Jun first")
N("r04", "Run python tools/popular_classic.py to list the rejected squeeze trades, then write the R04 PREREG.md with the compression index frozen")
N("r05", "Open research/kit/stats.py, confirm the block-bootstrap helper name, then write the R05 PREREG.md")
N("r06", "Run python -c \"import pandas as pd; print(pd.read_csv('data/ES_5m.csv').shape)\" to count ES bars, then size the study before writing PREREG.md")
N("r08", "Open tools/lit_losses.py, find where LIT setups are replayed, and write the prior-day value-area labeller as new:research/handoff/2026-12-09/r08/label.py")
N("r11", "Open engine/lit.py, find the displacement leg, and write the slope-ratio feature function in new:research/handoff/2026-12-09/r11/slope.py")
N("r12", "Run python tools/atlas_members.py to print per-member PF, then write the trend-day classifier in new:research/handoff/2026-12-09/r12/classify.py")
N("r16", "Write the three London-vs-Asia state definitions into new:research/handoff/2026-12-09/r16/PREREG.md, then build the states from data/NQ_5m.csv")
N("r20", "Copy tools/lit_1m_manage.py to new:research/handoff/2026-12-09/r20/replay.py and add the failure-exit hook")
N("r23", "Run python tools/fill_cost.py to print the observed drift per fill, then write it into the R23 PREREG.md as the cost model")
N("r24", "Open tools/lit_t_stops.py and list the stop variants it already covers, then write the missing ones into the R24 PREREG.md")
N("r25", "Open docs/ACCOUNT_RULES.md and copy the consistency rule into the R25 PREREG.md before defining target variants")
N("tidal_levels", "Run python tools/liquidity_draws.py --help to see how levels are exported, then write the touch exporter as new:tools/omega/tidal_touches.py")
N("tidal_strength", "Write the four features (age, touches, volume rank, distance) as columns in new:research/handoff/2026-12-09/tidal_strength/features.py using the touch table from tidal_levels")
N("tidal_decay", "After tidal_levels exists, bucket its touches by age with a 4-line pandas groupby in new:research/handoff/2026-12-09/tidal_decay/age.py")
N("tidal_equal", "Open engine/liquidity_map.py, find the equal-highs tolerance constant, and copy it into the TIDAL equal PREREG.md as the baseline")
N("tidal_heat", "Write new:tools/omega/tidal_map.py that reads data/NQ_1m.csv for one day and prints volume-at-price, then compare its POC to a hand check")
N("vector_data", "Open tools/import_tv.py to read the expected CSV header, then export ZN 5m from TradingView in that format")
N("vector_leadlag", "Write the 1m return cross-correlation in new:research/handoff/2026-12-09/vector_leadlag/xcorr.py")
N("vector_roll", "Run python tools/roll_report.py and copy the roll weeks for 2021-26 into the VECTOR roll PREREG.md")
N("helios_events", "Open data/news/events.csv, count Tier-1 rows per year, and write the mapping function in new:research/handoff/2026-12-09/helios_events/map.py")
N("helios_fomc", "Run python tools/econ_calendar.py to dump FOMC dates, then count how many fall inside the LIT trading window")
N("lit_induce", "Open engine/lit.py, find where the inducement level is chosen, and add a logging-only copy in new:research/handoff/2026-12-09/lit_induce/replay.py")
N("lit_be15", "Run python tools/lit_losses.py live to get the current live-code trade list, then replay it with the 15-minute check on and off")
N("lit_scalein", "Open tools/lit_big_ideas.py and read the scale-in result it already printed, then write the replay with real fills")
N("atlas_fills", "Run python tools/atlas_fills.py and python tools/fill_check.py and save both outputs under new:research/handoff/2026-12-09/atlas_fills/")
N("edge_pipeline_gate", "Open CLAUDE.md and the strategy-test skill, and merge the two rule lists into new:docs/omega/EDGE_GATE.md as a numbered checklist")

P("r09", plan="Label 1-, 2- and 3-bar rejections at prior-day high, low and value edges on NQ 5m with research/kit/bars.py and freeze the definitions in the PREREG.md | Join the labels to the live-replay trades from python tools/lit_losses.py live and compute net $, hit rate and PF per bucket for 2026 Jan-Jun | Check the winning ordering on 2026 Jul-Dec 4 and 2021-25, then regress it against sweep size (R10) to see whether it is the same signal",
  accept="Net $ per trade rises monotonically with rejection speed in both 2026 halves (n >= 30 in the top bucket) and Spearman rho with sweep size < 0.5, or a REJECTED row with the numbers",
  next="Write new:research/handoff/2026-12-09/r09/PREREG.md with the 1/2/3-bar rejection definitions, then run tools/lit_losses.py live to get the trade list")
P("r10", plan="Count levels taken per sweep from engine/liquidity_map.py for every pre-filter LIT setup and bucket them 1, 2, 3+ | Compute net R, hit rate and PF per bucket on 2026 Jan-Jun, then check Jul-Dec 4 and 2021-25 | Add overshoot depth in ATR as a second score and test whether it adds to the count after a regression on both",
  accept="Net R ordering 1 < 2 < 3+ holds in both 2026 halves with at least 30 trades in the top bucket and a block-bootstrap CI that excludes 0 for the top-minus-bottom gap, or a REJECTED row",
  next="Open engine/liquidity_map.py and find the function returning the levels swept by one candle")
P("r14", plan="Measure the 1m candles between the sweep extreme and the 5m CISD for every LIT trade from the live replay | Bin the latency 0-3, 4-12 and 13+ candles and report net R, hit rate and n per bin on 2026 Jan-Jun, then on Jul-Dec 4 | If a bin differs beyond bootstrap noise in both halves, draft a size rule as a proposal under the LIT change protocol and stop (no live edit)",
  accept="Net R differs between the fastest and slowest bin by a bootstrap CI that excludes 0 in both 2026 halves, or a REJECTED row; any rule is a written proposal only",
  next="Run python tools/lit_losses.py live and check whether the output lists the sweep and CISD timestamps per trade")
P("r17", plan="Classify each 09:30 open by gap size in ATR, gap direction into or away from the nearest level, and whether Tier-1 news hit at 08:30 (data/news/events.csv) | Report LIT NY net $ and trade count per class on 2026 Jan-Jun, keeping only cells with n >= 20 | Check the surviving classes on Jul-Dec 4 and measure overlap with the Drive-T trades",
  accept="At least one class differs from the rest in both 2026 halves with n >= 20 per cell and Holm-adjusted p < 0.05, or a REJECTED row listing the cells tested",
  next="Open data/news/events.csv and list the Tier-1 events with an 08:30 ET timestamp for 2026")
P("r18", plan="Bucket every LIT entry by minutes to 16:00 ET and compute net R and trade count per bucket | Replay LIT with entry cut-offs at 15:30 and 15:00, handling half-days through engine/cme_calendar.py | Check both cut-offs on Jul-Dec 4 and report dollars lost from removed winners",
  accept="A cut-off raises net $ in both 2026 halves while removing < 5% of total profit, or a REJECTED row; the result states trades/week before and after",
  next="Open engine/cme_calendar.py and confirm it returns the early-close times for 2026 half-days")
P("r19", plan="Build the Tier-1 event list from tools/econ_calendar.py and define stabilization as 3 consecutive 1m bars with range under 1 ATR(5m)/5 | Measure time-to-stabilize per event type and its coefficient of variation | Replay LIT entries inside versus after the engine/news.py blackout and compare net $ on both 2026 halves",
  accept="Time-to-stabilize has CV < 1 for at least 3 event types and entries after stabilization beat entries inside the window in both halves, or a REJECTED row; no live change",
  next="Run python tools/econ_calendar.py and save the next 30 days of Tier-1 events as a sample")
P("r21", plan="Label every LIT confirmation by delay in 1m bars and by the rank of the 1m volume at the confirming candle, using the 1m data (since 2025-12-28) and flagging 5m-fallback days separately | Compute loss rate per bucket on the days that have 1m data | Replay a skip rule for the worst bucket and report net $ and trades/week",
  accept="Loss-rate gap between best and worst bucket has a bootstrap CI that excludes 0 and the skip rule raises net $ on a held-out period; sample size stated (1m exists since 2025-12-28 only)",
  next="Run python -c \"import pandas as pd; d=pd.read_csv('data/NQ_1m.csv'); print(len(d), d.iloc[0,0], d.iloc[-1,0])\"")
P("r22", plan="Replay LIT with the setup limit window set to 10, 15, 20, 30, 45 and 60 minutes using the replay in tools/lit_losses.py | Report net R, fill rate and trades/week per window, then repeat for the 2 hour sweep window | Split the result by session (Asia, London, NY) and check Jul-Dec 4",
  accept="A window other than the current one holds net $ up in both 2026 halves with fill-rate loss under 10%, or the current window is confirmed in a table of 6 windows x 4 periods",
  next="Open engine/lit.py and find the constant holding the limit window length")
P("r28", plan="Compute Kaplan-Meier survival of time-to-target and time-to-stop from the live-replay trades (python tools/lit_losses.py live) | Test no-progress cuts at 30, 45 and 60 minutes without +0.5R and report net $ and winners removed | Add eval pass speed with research/kit/mc.py for the best cut",
  accept="A cut raises net $ in both 2026 halves and removes < 15% of eventual winners, or a REJECTED row; eval pass-day shift reported",
  next="Run python tools/lit_losses.py live and save the trade list with entry and exit times")
P("r31", plan="Compute rolling 60-minute NQ/ES and 5-day NQ/VIX correlations on the ES overlap period (2025-04 on) | Compare LIT and ATLAS net R in the lowest correlation decile with the rest, excluding roll dates from data/NQ_rolls.json | Regress out the VIX level so the flag adds beyond it",
  accept="Low-correlation decile net R differs from the rest with a bootstrap CI excluding 0 after controlling for VIX, or REJECTED; the report states the ES sample length (about 8 months)",
  next="Open data/NQ_rolls.json and list the roll dates inside the ES overlap")
P("r32", plan="List what NinjaTrader can deliver for free: index internals TICK, ADD and VOLD, via the ninjatrader/ add-on folder | Record one session of each through the existing tick recorder pattern in engine/tickrec.py and save the file size and row count | Write the yes/no note with reasons in new:research/omega/breadth-feasibility.md",
  accept="A note stating which of TICK, ADD, VOLD can be recorded for free with one sample session attached (rows > 0), or 'not obtainable' with the reason for each",
  next="Open ninjatrader/ and list the add-ons that already subscribe to instruments")
P("r33", plan="List every fixed-point threshold in engine/lit.py (8-80 stop band, displacement, sweep size) in a table | Build a vol-normalized copy in new:research/handoff/2026-12-09/r33/lit_norm.py without touching the live path | Compare PF standard deviation across 2021-25, 2026 H1 and H2 for fixed versus normalized",
  accept="PF standard deviation across the 3 periods falls by at least 20% without lowering net $, or REJECTED; the live files are unchanged (git diff on engine/ is empty)",
  next="Run grep -n 'ATR\\|points\\|_PTS' engine/lit.py to list the thresholds")
P("tidal_draw", plan="Rebuild the ranked draw-on-liquidity pool list per day from engine/dol_map.py and tools/liquidity_draws.py | Score 'price reaches the top-ranked pool before the opposite one' per day and compare it with the base rate and with engine/draw_learner.py | Use walk-forward fitting only and report the hit-rate gap with a 5-day block-bootstrap CI",
  accept="Hit rate exceeds the base rate with a CI that excludes 0 in both 2026 halves and beats draw_learner, or REJECTED",
  next="Open engine/dol_map.py and find the function that ranks the pools")
P("tidal_gaps", plan="Remove NWOG and NDOG from the level set in a research replay following the pattern of tools/lit_ablation.py | Report net $, trades/week and PF with and without them for 4 periods | Split the gap-fill outcomes by day of week to see if one weekday carries it",
  accept="Table of net $ and trades/week with and without gap levels for 4 periods; keep or drop justified by both 2026 halves, else status 'keep, no evidence either way'",
  next="Run python tools/lit_ablation.py --help to see how a level family is ablated")
P("tidal_book", plan="Wait until engine/depthrec.py has recorded at least 60 sessions of depth (today data/depth is empty; recording is forward only) | Rebuild resting depth by price and time for each session | Compare the nearest-heavy-node magnet to the bars-only map from tidal_heat on the same days",
  accept="60 or more recorded sessions exist and the comparison table (hit rate of nearest node, proxy vs book) is written; before that the item stays blocked",
  next="Run python -m engine.depthrec status and note how many sessions exist")
P("vector_rates", plan="Pull ZN 1m around each Tier-1 release in data/news/events.csv once ZN data exists (vector_data) | Bucket the first-5-minute ZN move by size and compute NQ's next-30-minute return per bucket | Compare against NQ's own first-5-minute move as the baseline predictor",
  accept="ZN bucket predicts NQ forward return with t-stat >= 2 after block bootstrap in both halves and beats the NQ-only baseline, or REJECTED",
  next="After vector_data lands ZN, join it to data/news/events.csv in new:research/handoff/2026-12-09/vector_rates/join.py")
P("vector_dollar", plan="Compute 60-minute z-scores of DX and GC at every LIT trigger once both series exist (vector_data) | Report LIT long net R by DX-GC divergence quartile for 2026 Jan-Jun | Check the ordering on Jul-Dec 4 and compare the gold series quality with the Kalshi gold clock data already in the repo",
  accept="Quartile ordering of long net R is monotone in both halves with n >= 25 per quartile, or REJECTED",
  next="Check which GC series the Kalshi gold clock reads: grep -rn 'GC' tools/web_public/kalshicity/*.js | head")
P("vector_smt", plan="Export older ES 5m (2021-2025-04) from TradingView in tools/import_tv.py format, or write the limit into the report | Mark divergence between NQ and ES at each swept level and compute net R by divergence state | Compare with the 18-month result in the ICT study study_ict_results files",
  accept="Either the ES export exists with first and last dates in docs/data_catalog.json and the divergence test ran on >= 3 years, or the report states the 8-month limit and the study is marked underpowered",
  next="Run python tools/data_catalog.py and read the ES row dates")
P("vector_vix_intraday", plan="Export VIX and VXN 5m from TradingView (futures-based index series only, no CFD) and import with tools/import_tv.py | Compute the NQ-versus-VIX divergence at each LIT sweep | Report net R by divergence tercile for 2026 Jan-Jun then Jul-Dec 4",
  accept="Divergence terciles ordered in both halves with n >= 30 per tercile, or REJECTED; intraday VIX file catalogued with first and last dates",
  next="Check which free intraday VIX source TradingView provides: open tools/import_tv.py and read the supported symbols")
P("chronos_map", plan="Compute LIT and ATLAS net R per 15-minute bucket of the ET clock from the live-replay trades | Build shuffle-null bands by permuting trade times within day (tools/lit_walkforward.py pattern) 1,000 times | Write new:docs/omega/chronos_map.md listing buckets outside the 95% band, split by session",
  accept="Map covers all 96 buckets with null bands; each outside bucket is confirmed or rejected on Jul-Dec 4 and 2021-25 and listed; no live change",
  next="Open tools/lit_walkforward.py and find the shuffle function")
P("chronos_dow", plan="Compute LIT and ATLAS net R by weekday and VIX band (4 bands) for 2026 Jan-Jun | Apply Holm correction over the 20 cells and keep only survivors | Confirm survivors on Jul-Dec 4, and check them against LIT rule 10 (Monday) so nothing duplicates it",
  accept="A cell passes Holm at p < 0.05 in both halves with n >= 20, or a REJECTED row listing all 20 cells",
  next="Open STRATEGY.md and read LIT rule 10 on Monday before pre-registering")
P("chronos_holiday", plan="Build the CME holiday and half-day list from engine/cme_calendar.py for 2021-26 | Compare LIT and ATLAS net R and fill quality in holiday weeks with ordinary weeks | Check the risk register entry R09 about auto-liquidation at half-time in docs/RISK_REGISTER.md and decide the stand-down rule",
  accept="Table of holiday-week results with n and a yes/no on a stand-down rule; the rule only proposed if both halves agree",
  next="Run python -c \"import engine.cme_calendar as c; print([n for n in dir(c) if not n.startswith('_')])\"")
P("chronos_open", plan="Take the post-close move study base in tools/third_strategy.py and compute the 18:00-19:00 ET range and direction for each day | Relate first-hour range and direction to the next NY session's LIT outcome | Verify all times in ET across the two DST changes per year",
  accept="Relationship reported with CI for 2021-25 and 2026 halves; DST check shows 0 mis-timed days; verdict row; no live change",
  next="Open tools/third_strategy.py and find the function that computes the post-close move")
P("chronos_cycle", plan="Label each day with its position (1-5) in a rolling 5-day block of the trading calendar | Compute LIT net R per label for 2026 Jan-Jun and compare with week-of-month, since turn-of-month was rejected (docs/TESTED_AND_REJECTED.md) | Apply Holm over the 5 cells and confirm on Jul-Dec 4",
  accept="A cell passes Holm in both halves, or a REJECTED row; the report shows the 5-cell table for 4 periods",
  next="Search docs/TESTED_AND_REJECTED.md for 'turn of month' and copy the rejection numbers into the PREREG.md")
P("chronos_clock", plan="Build volume bars from data/NQ_1m.csv (since 2025-12-28) at the median 5-minute volume | Re-express the ATR window and the 2-hour sweep window in volume time and rerun the LIT replay | Compare PF dispersion across periods against R33 and the time-clock baseline",
  accept="Table of PF per period for time-clock vs volume-clock; verdict stated; the sample limit (1m only since 2025-12-28) is in the report",
  next="Write the volume-bar builder as new:research/handoff/2026-12-09/chronos_clock/vbars.py")
P("helios_gamma", plan="Join data/GEX_1d.csv with each LIT trade by date, using the prior day's GEX only | Report net R by GEX tercile, and by OpEx week, using engine/gamma.py as the existing feature | Check the best split on Jul-Dec 4 and 2021-25",
  accept="Tercile ordering holds in both 2026 halves with n >= 30 per tercile, or a REJECTED row; the join uses the prior day's value (lookahead audit passes)",
  next="Run head -3 data/GEX_1d.csv and confirm the date column and units")
P("helios_cot", plan="Align the weekly COT file data/cot/nq_tff.json to the Friday release for Tuesday positions so no trade sees data before release | Bucket net leveraged-fund positioning by percentile and report net R per bucket | Run python tools/lookahead_audit.py on the join",
  accept="lookahead_audit exits 0 and the bucket table (4 periods) is written; verdict row either way",
  next="Run python tools/lookahead_audit.py --help and copy the invocation for a custom join")
P("helios_vol_surface", plan="Compute the VIX9D / VIX / VIX3M slope buckets (contango, flat, backwardation) from data/CBOE_vol_1d.csv using the prior day's close | Report LIT net R and VIX-band target hit rate per bucket | Confirm the best bucket on Jul-Dec 4",
  accept="Net R and target hit rate ordered by bucket in both 2026 halves with n >= 30 per bucket, or REJECTED",
  next="Run head -3 data/CBOE_vol_1d.csv and check the column names")
P("helios_quarter", plan="Flag the last 3 trading days of each month and quarter from the CME calendar | Compare LIT and ATLAS net R on flagged days with the rest, per half | Compare with the turn-of-month rejection in docs/TESTED_AND_REJECTED.md and the 12-07 calendar lane",
  accept="Flagged-day net R difference with a bootstrap CI in both halves; a REJECTED row if the CI includes 0 in either",
  next="Search docs/TESTED_AND_REJECTED.md for the 12-07 calendar lane row")
P("helios_earn", plan="Build the megacap earnings calendar for 2021-26 from free public earnings dates and save it as new:data/earnings_megacap.csv | Flag the weeks with 3 or more of the top-7 index names reporting | Compare LIT and ATLAS net R and next-morning gaps inside flagged weeks",
  accept="Calendar file with >= 20 quarters and a table of net R inside versus outside flagged weeks for 4 periods; verdict row",
  next="List the 7 names in the PREREG.md and find their dates for the last 8 quarters")
P("spectrum_mtf", plan="Compute 15m, 1h and 4h trend alignment at each sweep using engine/mtf.py | Report net R by alignment count 0-3 on 2026 Jan-Jun | Re-run the earlier study_mtf*.py results through research/kit and compare them with the new table",
  accept="Net R ordering by alignment count holds in both halves with n >= 30 per bucket, or REJECTED; old and new numbers reconciled in one table",
  next="Open engine/mtf.py and list its public functions")
P("spectrum_fractal", plan="Parametrize the time scale of engine/lit.py in a research copy (new:research/handoff/2026-12-09/spectrum_fractal/lit_scale.py) | Run it on 1m, 5m and 15m bars with costs in | Compare trades/week, PF and net $ per scale on 4 periods",
  accept="{SURV} on at least one new scale, or REJECTED; trades/week reported and must be 2-4 to count as usable",
  next="Open engine/lit.py and find where the bar timeframe is hardcoded")
P("spectrum_variance", plan="Compute variance ratios VR(q) of NQ returns for horizons from 1 minute to 1 day, by session, from data/NQ_1m.csv and NQ_5m.csv | Add block-bootstrap confidence intervals | Mark the horizons of LIT's typical hold time on the profile",
  accept="Profile table by session and horizon with CIs; horizons where VR differs from 1 beyond the CI listed; no trading claim",
  next="Write the VR function as new:research/handoff/2026-12-09/spectrum_variance/vr.py with a unit test on a random walk (VR near 1)")
P("spectrum_wavelet", plan="Implement a discrete wavelet decomposition of 1m returns in numpy only (no paid libraries) | Compute energy per scale per session | Correlate energy at each scale with LIT outcome per day",
  accept="Energy table by scale and session plus correlation with LIT day net R with a CI; unit test reconstructs a signal to 1e-9; no trading claim",
  next="Write the Haar transform and its inverse in new:research/handoff/2026-12-09/spectrum_wavelet/haar.py and test reconstruction")
P("spectrum_htfbias", plan="Read research/lab/BIAS_REPORT.md and list every numeric claim | Re-run the alignment study with research/kit on four periods | Update the registry row with old versus new numbers",
  accept="Each claim in BIAS_REPORT.md marked confirmed or not with the 4-period number beside it; registry row updated",
  next="Open research/lab/BIAS_REPORT.md")
P("lit_longshort", plan="Split LIT net R, PF and hit rate by side for 4 periods with bootstrap CIs | Run long-only and short-only portfolios through the eval simulation in tools/lit_2wk.py | Compare pass rate and days to pass with the combined bot",
  accept="Per-side table for 4 periods and pass-rate comparison; a one-sided variant is only proposed if it keeps >= 2 trades/week and wins both halves",
  next="Run python tools/lit_2wk.py --help")
P("lit_cisd", plan="Implement close-based, body-based and wick-based CISD definitions in a research copy of engine/lit.py | Run trades/week, PF and net $ for each on 4 periods | Compare stability across periods and the number of fills",
  accept="{SURV} for a variant over the current definition, or the current definition is confirmed with a 3x4 table",
  next="Open engine/lit.py and find the CISD trigger function")
P("lit_ob", plan="Join each LIT trade to the order-block and FVG context from engine/lit_ob.py and engine/ict_features.py | Compare net R for trades overlapping a block with trades that do not, on 2026 Jan-Jun | Confirm on Jul-Dec 4 and relate to the earlier ICT study results (study_ict_results files)",
  accept="Overlap flag changes net R with a bootstrap CI excluding 0 in both halves, or REJECTED",
  next="Open engine/lit_ob.py and list its output columns")
P("lit_displace_thr", plan="Run tools/lit_sensitivity.py over the 0.8 ATR displacement and 0.5 ATR sweep thresholds at +-50% in 5 steps each | Plot net $ against threshold and flag a spike versus a plateau | Report 4 periods for each grid cell",
  accept="Net $ stays within 25% of the live value over +-20% of each threshold (plateau) or the rule is flagged fragile in STRATEGY.md notes",
  next="Run python tools/lit_sensitivity.py --help")
P("lit_vixband", plan="Compute the current VIX-move target and alternatives (VXN, VIX9D, 20-day realized) at 18:00 ET | Replay LIT with each target and report target hit rate and net $ | Check calibration: hit rate against band width in 5 buckets",
  accept="{SURV} for an alternative, or the current VIX rule confirmed with a 4x4 table; calibration plot data written",
  next="Open STRATEGY.md and copy the VIX-band target formula into the PREREG.md")
P("lit_band", plan="Count setups excluded by the 8 and 80 point stop limits per period | Replay the excluded setups with their natural stops and report net R | Test band edges at 6, 10, 60 and 100 points",
  accept="Table of excluded-setup count and net R for 4 periods plus 4 alternative band edges; keep-or-change verdict that states trades/week",
  next="Open engine/lit.py and find the stop-size limit constants")
P("lit_reentry", plan="Find same-level re-triggers after a stop-out in the replay | Compute net R of the second attempts only | Check the effect on the 8-entries-a-day cap",
  accept="{SURV} for the re-entry rule, or REJECTED; second-attempt n >= 30 or marked underpowered",
  next="Run python tools/lit_losses.py live and filter trades with the same sweep id")
P("lit_bigday", plan="Select the top 5% range days from NQ 5m (for example the 2026-11 move from 25,128 to 26,037) | Report LIT and ATLAS outcomes, stop-outs and MFE of missed continuation | Propose a size rule only if both halves agree",
  accept="Table of big-day results for 4 periods; a size rule is proposed only with the same sign in both 2026 halves",
  next="List the top 5% range days from data/NQ_5m.csv in new:research/handoff/2026-12-09/lit_bigday/days.py")
P("lit_firstweek", plan="Re-run the inputs of study_night_4_firstweek.py through research/kit | Report eval pass rate by start day of week | Compare against the approved eval two_week room_f 0.4 sizing without changing it",
  accept="Start-day table with n and pass rate with CI; no change to approved sizing proposed without owner approval",
  next="Open study_night_4_firstweek.py and note its input file")
P("lit_es", plan="Run engine/lit.py on ES 5m (2025-04 on) in a research copy | Compare net R and trades/week with the 2026-11-26 rejection in docs/TESTED_AND_REJECTED.md | Export older ES from TradingView if possible (see vector_smt)",
  accept="Verdict row with n and the sample limit; if the result differs from the 11-26 rejection the reason is named",
  next="Search docs/TESTED_AND_REJECTED.md for the 2026-11-26 ES row")
P("lit_vol_regime", plan="Join every LIT trade to data/VIX_1d.csv by the prior close | Table net R, hit rate and n for VIX buckets <15, 15-20, 20-30, 30+ for 4 periods | Compare with the ATLAS MACD VIX-floor result",
  accept="4-period table by VIX bucket with n and CI; a bucket is flagged only if the sign is the same in both 2026 halves",
  next="Run head -3 data/VIX_1d.csv and check the date format")
