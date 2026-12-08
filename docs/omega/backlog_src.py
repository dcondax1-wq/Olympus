"""Project Omega backlog: SOURCE OF TRUTH (edit this, then run `python tools/omega/backlog_build.py`).

Every objective is one call: D(key, title, purpose, plan, deps, value, effort_h, accept, evidence, status=..., next=..., program=...)
  key      short unique name other objectives can depend on as "@key" (or None)
  plan     "step | step | step" (2-4 steps); a path that does not exist yet is written new:path
  deps     "@key @key" or ""
  value    "H: why" / "M: why" / "L: why"
  effort_h planning ESTIMATE in build + run hours (the stored value adds VALIDATION_FACTOR; never hours already worked)
  status   todo | in_progress | blocked: <why> | done (done ONLY with an existing repo path in evidence)
  program  research program id (R01..R40) and / or named project (HELIX, ...), for the coverage check
Macros expanded by the builder: {SURV} survivor rule, {REG} registry row, {PROTO} the pre-registration protocol.
Departments: EDGE edge discovery, MICRO microstructure / order flow, AI adaptive research, GFX graphics / HUD / interface,
DATA data engineering (and security), RISK risk / capital / payouts / scaling, SIM simulation / validation / criticism (and testing), INV inventions.
Paper only: nothing in this file changes live trading; any strategy change still goes through the LIT / ATLAS change protocol in CLAUDE.md.
"""
OBJECTIVES = []
_N = {}
# Hours in each call below are BUILD + RUN hours. The stored effort_h adds 40% for what the development protocol requires on every objective:
# independent validation (SIM), red-team review (NEMESIS), and the registry / doc upkeep. One uniform factor, no per-department tuning.
VALIDATION_FACTOR = 1.4
PROGRAM_BY_PREFIX = {"cit_": "CITADEL"}


def _mk(dept):
    def f(key, title, purpose, plan, deps, value, h, accept, evidence, status="todo", next=None, program=""):
        _N[dept] = _N.get(dept, 0) + 1
        if not program:
            for pre, name in PROGRAM_BY_PREFIX.items():
                if key and key.startswith(pre):
                    program = name
        OBJECTIVES.append(dict(id="%s-%03d" % (dept, _N[dept]), key=key, dept=dept, title=title, purpose=purpose,
                               plan=[s.strip() for s in plan.split(" | ")], deps=deps.split(), value=value, effort_h=int(round(h * VALIDATION_FACTOR)),
                               accept=accept, evidence=evidence, status=status, next=next, program=program))
    return f


EDGE, MICRO, AI, GFX, DATA, RISK, SIM, INV = (_mk(d) for d in ("EDGE", "MICRO", "AI", "GFX", "DATA", "RISK", "SIM", "INV"))

# ============================ EDGE: edge discovery (1,800 h planning budget) ============================
# --- research-program studies (one per program; hypotheses in docs/omega/research_src.py) ---
EDGE("r03", "Failed displacement study", "Test whether a fully retraced displacement candle is a tradeable fade (R03).",
     "Detect displacement candles on NQ 5m with research/kit/bars.py | Flag body retraced > 100% inside 6 candles | Simulate fade with research/kit/sim.py, stop 1 tick beyond the displacement extreme | Run research/kit/stats.py verdict on 4 periods",
     "@kit", "M: a new entry family on the structure LIT already trades", 16,
     "{SURV}", "{REG} (research/handoff/<date>/failed-displacement/REPORT.md)", program="R03")
EDGE("r04", "Compression release study", "Test directional release after ATR compression (R04) against the rejected squeeze/NR7.",
     "Build compression index (12-bar ATR over 100-bar ATR) | Overlap check against tools/popular_classic.py squeeze trades | Simulate release entries with research/kit/sim.py | Verdict with stats.verdict",
     "@kit", "M: only new if it is not NR7 in disguise", 14, "{SURV}; overlap with the rejected squeeze under 50% of trades", "{REG}", program="R04")
EDGE("r05", "Volatility transition study", "Measure forward drift after realized-vol regime crossings (R05).",
     "Label crossings of 20-day median realized vol on NQ 5m | Measure forward 30/60-minute signed return with 5-day block bootstrap (research/kit/stats.py) | Cross with LIT day types from tools/lit_losses.py | Report t-stats per half",
     "@kit", "M: could add a size or skip signal LIT lacks", 14, "Forward-return t-stat >= 2 after block bootstrap in both 2026 halves, or REJECTED row", "{REG}", program="R05")
EDGE("r06", "Cross-market rejection study (ES overlap era)", "Test ES non-confirmation as a LIT sweep reversal flag (R06).",
     "Load ES 5m (data/ES_5m.csv, 2025-04 on) via research/kit/bars.py | Mark each LIT sweep confirmed/unconfirmed by ES | Compare hit rate and net R | State the sample size honestly",
     "@kit", "M: SMT is a popular idea, honest sample is small", 12, "n >= 80 sweeps with ES data or the report says the study cannot be powered; no live change", "{REG}", program="R06")
EDGE("r08", "Auction acceptance study", "Test whether accepted breaks outside prior-day value should be skipped by LIT (R08).",
     "Build prior-day value area from 30m bars and label LIT setups accepted/not accepted | Replay LIT skipping accepted ones with tools/lit_losses.py (H1 pick, H2 check) | Test acceptance-back-inside entries only if distinct from the rejected 12-07 P1/W1 rules",
     "@kit", "M: LIT filters rarely help, this one is structural", 14, "Net $ up in both halves and trades/week >= 2, or REJECTED row", "{REG}", program="R08")
EDGE("r09", "Auction rejection study", "Rank LIT trades by rejection speed at PDH/PDL/value edges (R09).",
     "Label 1/2/3-bar rejections at prior-day levels | Join to live replay trades | Compare net R and hit rate by bucket | Test overlap with sweep size (R10)",
     "@kit", "M: complements R08 on the same levels", 12, "Monotone net-R ordering in both halves or REJECTED row", "{REG}", program="R09")
EDGE("r10", "Sweep quality score", "Test whether stacked-level sweeps beat single-level sweeps (R10).",
     "Count levels taken per sweep from engine/liquidity_map.py | Bucket 1/2/3+ | Compare net R per bucket on all pre-filter LIT setups | Add overshoot depth in ATR as second score",
     "@kit @tidal_levels", "H: sweep quality is the one input LIT treats as binary", 18, "Monotone ordering in both halves with >= 30 trades in the top bucket, or REJECTED row", "{REG}", program="R10")
EDGE("r11", "Momentum decay study", "Test slope-decay at the extreme as a reversal quality signal (R11).",
     "Compute leg slope and last-6-bar slope ratio at LIT triggers | Bucket the ratio | Test outcome vs bucket after regressing out ATR | Check shorts and longs separately",
     "@kit", "M: cheap feature, may be ATR in disguise", 12, "Ordering holds after controlling for ATR in both halves or REJECTED row", "{REG}", program="R11")
EDGE("r12", "Trend resilience study", "Measure pullback resumption on trend days and ATLAS member dependence on it (R12).",
     "Classify trend days by 11:00 progress using NQ 5m and measure pullback depth and resumption | Split ATLAS member PF by class using tools/atlas_members.py | Check no lookahead with tools/lookahead_audit.py | Add a 10:30 VWAP trend-day classifier as one of the class definitions",
     "@kit", "M: could say when ATLAS London pullback should stand down", 14, "Resumption >= 70% on shallow pullbacks and a PF split with non-overlapping bootstrap CI, or REJECTED row", "{REG}", program="R12")
EDGE("r14", "Reversal latency study", "Test whether sweep-to-trigger latency predicts outcome (R14).",
     "Measure 1m candles from extreme to 5m CISD per trade | Bin 0-3 / 4-12 / 13+ | Net R by bin | If real, draft a size rule under the LIT change protocol",
     "@kit", "M: free feature already inside the live replay", 10, "Different net R by bin in both halves, or REJECTED row", "{REG}", program="R14")
EDGE("r16", "Session transfer study", "Test whether London-vs-Asia outcome predicts NY (R16).",
     "Define 3 London-vs-Asia states from 5m bars | Measure NY first-2h direction and LIT hit rate per state | Binomial test vs 50% | Check Mondays/Fridays separately",
     "@kit", "M: simple state variable usable by ATLAS NY reclaim", 12, "Binomial p < 0.05 after Holm in both halves, or REJECTED row", "{REG}", program="R16")
EDGE("r17", "Opening auction context study", "Classify 09:30 opens by gap and 08:30 news and test LIT NY outcomes by class (R17).",
     "Gap in ATR, gap into/away from a level, Tier-1 at 08:30 from data/news/events.csv | LIT NY trades by class | Overlap with Drive-T | Report cells with n >= 20",
     "@kit", "M: opening is where LIT NY risk concentrates", 14, "A class differing in both halves with n >= 20, or REJECTED row", "{REG}", program="R17")
EDGE("r18", "Closing auction context study", "Test whether late-day LIT entries are worse and whether an earlier cut-off helps (R18).",
     "Bucket LIT entries by minutes-to-16:00 | Net R per bucket | Test 15:30 and 15:00 cut-offs in replay | Check half-day schedule via engine/cme_calendar.py",
     "@kit", "L: LIT already stops at 15:55, small slice of trades", 8, "Cut-off improves net in both halves with < 5% $ lost, or REJECTED row", "{REG}", program="R18")
EDGE("r19", "News stabilization study", "Measure time-to-stabilize after Tier-1 releases and test post-stabilization entries (R19).",
     "Event list from tools/econ_calendar.py | Stabilization = 3 bars with range < 1 ATR | Compare LIT in/after window | Check engine/news.py blackout lengths",
     "@kit", "M: blackout length is a standing assumption", 12, "Delay predictable per event type (CV < 1) and outcome difference in both halves, or REJECTED row", "{REG}", program="R19")
EDGE("r20", "Structural failure exit study", "Test exiting when price is back through the CISD level at the 15-minute check (R20).",
     "Add failure exit variants to a research copy of the lit replay (tools/lit_1m_manage.py as template) | Thresholds 0.25/0.5/1.0 ATR | Net $, win rate, MAE | H1 pick H2 check",
     "@kit", "H: exits are where LIT loses its 71% no-progress trades", 16, "Net up in both halves and < 15% of winners cut, or REJECTED row", "{REG}", program="R20")
EDGE("r21", "False confirmation study", "Test whether fast, low-volume 1m confirmations fail more (R21).",
     "Label confirmation delay and 1m volume rank | Loss rate by bucket | Check days using the 5m fallback separately | Skip-rule replay",
     "@kit", "M: lives entirely inside the existing entry", 10, "Loss-rate gap with CI excluding zero in both halves, or REJECTED row", "{REG}", program="R21")
EDGE("r22", "Opportunity expiration curve", "Draw net R against setup age and test shorter limit windows (R22).",
     "Replay with 10/15/20/30/45/60 minute limit windows | Net R and fill rate per window | Same for the 2 h sweep window | Report by session",
     "@kit", "M: window lengths were never tuned out of sample", 10, "A window that holds in both halves with fill rate drop < 10%, or REJECTED row", "{REG}", program="R22")
EDGE("r23", "Entry location study with real-fill drift", "Quantify entry-location variants including observed slippage (R23).",
     "Use tools/fill_cost.py and engine/fill_audit.py to get real drift | Replay limit-at-level / 25% retrace / market, net $ with real drift | Compare with ATLAS v2 pullback result | Re-run tools/lit_entry_precision.py on the kit and fold its result in",
     "@kit", "H: execution gap is real money ($30-60/month noted for ATLAS)", 16, "A variant that beats current entry net of real drift in both halves, or REJECTED row", "{REG}", program="R23")
EDGE("r24", "Stop geometry family", "Compare stop families with size following the stop (R24).",
     "Grid: 1 tick beyond extreme, ATR multiples, structure + buffer, time stop | Use tools/lit_t_stops.py as base | Net $, PF, max DD, eval pass speed with research/kit/mc.py | Test the 8-80 point band",
     "@kit", "H: the stop defines size, so it defines everything", 18, "{SURV} and pass rate not lower", "{REG}", program="R24")
EDGE("r25", "Target geometry family", "Test partials and VIX-scaled targets against the single banked 8R target (R25).",
     "Variants 1R/2R/3R/band/trailing and VIX-scaled | Net $ and pass rate with research/kit/mc.py | Consistency-rule check against docs/ACCOUNT_RULES.md | H1 pick H2 check",
     "@kit", "H: target rule is a whole-system lever", 18, "{SURV} and MC pass rate not lower", "{REG}", program="R25")
EDGE("r28", "Duration and hazard study", "Survival analysis of trade time to target / stop with no-progress cuts (R28).",
     "Kaplan-Meier curves from the live replay trades | Cut rules at 30/45/60 minutes without +0.5R | Net $ and winners removed | Eval pass speed",
     "@kit @r20", "H: median stop is 55 minutes and 71% never reach +0.5R", 14, "Cut raises net in both halves and removes < 15% of winners, or REJECTED row", "{REG}", program="R28")
EDGE("r31", "Correlation breakdown flag", "Test NQ/ES and NQ/VIX correlation breaks as a bad-day flag (R31).",
     "Rolling 60-minute and 5-day correlations | LIT/ATLAS net R in the low-correlation decile | Check against roll dates in data/NQ_rolls.json | State ES-era limit",
     "@kit", "L: ES history is short", 10, "Effect beyond VIX level or REJECTED row", "{REG}", program="R31")
EDGE("r32", "Breadth data feasibility", "Find a free futures-only breadth source before any breadth research (R32).",
     "List NinjaTrader index internals available (TICK, ADD, VOLD) | Test recording a day through ninjatrader/ | Write the feasibility note",
     "", "M: unblocks a missing context class", 8, "A written yes/no on a free breadth source with a recorded sample day, or 'not obtainable' with reasons", "research/omega/breadth-feasibility.md", status="blocked: no breadth data exists in the repo; feasibility not yet tested", program="R32")
EDGE("r33", "Vol-normalized structure rewrite (research copy)", "Compare fixed-point and vol-normalized thresholds for period stability (R33).",
     "Inventory fixed-point thresholds in engine/lit.py | Build a normalized research copy outside the live path | Compare PF std across 4 periods",
     "@kit", "M: attacks regime drift directly", 16, "Lower PF dispersion across periods without lowering net $, or REJECTED row", "{REG}", program="R33")

# --- TIDAL: liquidity topography (levels, draws, magnets) ---
EDGE("tidal_levels", "TIDAL level inventory and per-type hit table", "Measure how each LIT level type (session box, PDH/PDL, PWH/PWL, PMH/PML, NWOG, NDOG, equal highs/lows) actually behaves when swept.",
     "Export every level touch from engine/liquidity_map.py over 2021-26 | Outcome per type: reversal within 2h, continuation | Table with n and CI | Write the table to new:docs/omega/tidal_level_table.md",
     "@kit", "H: the level list is LIT's whole input and has never been scored per type", 20, "Table with n >= 30 per type and CI; types with no edge flagged; {REG}", "{REG}", program="TIDAL")
EDGE("tidal_strength", "TIDAL level strength score", "Score a level by age, touches, volume at creation and distance from price, then test if score ranks sweep outcomes.",
     "Features: age days, prior touches, 5m volume rank at creation, distance in ATR | Logistic baseline with purged walk-forward (research/kit) | Rank-correlation of score vs net R | Compare with R10 count",
     "@tidal_levels", "H: converts binary levels into a continuous input", 24, "Out-of-fold rank correlation > 0 with CI excluding 0 in both halves, or REJECTED row", "{REG}", program="TIDAL")
EDGE("tidal_decay", "TIDAL level age decay", "Find how fast a level stops mattering (hours, days, weeks).",
     "Net R of sweeps by level age bucket | Fit exponential decay half-life | Compare session boxes (hours) vs PDL (a day) vs PWL (a week) | Report suggested max ages for liquidity_map",
     "@tidal_levels", "M: stale levels may dilute LIT trades", 12, "Half-life with CI per level family; rule proposal only if both halves agree", "{REG}", program="TIDAL")
EDGE("tidal_draw", "TIDAL draw-on-liquidity target model", "Test whether the next likely liquidity pool (engine/dol_map.py) predicts day direction better than chance.",
     "Rebuild DOL ranking from engine/dol_map.py and tools/liquidity_draws.py | Score hit rate of 'price reaches top-ranked pool before opposite' | Compare with draw_learner (engine/draw_learner.py) | Walk-forward only",
     "@tidal_levels", "H: the owner explicitly cares about 'where the market wants to go'", 24, "Hit rate above base rate with block-bootstrap CI in both halves, or REJECTED row", "{REG}", program="TIDAL")
EDGE("tidal_equal", "TIDAL equal highs/lows build-up quality", "Measure how cluster tightness and count change sweep outcomes.",
     "Reconstruct build-ups (two swings within 0.15 ATR, 3+ candles apart) | Vary tolerance 0.05-0.3 ATR | Outcome per tolerance bucket | Compare with single-swing levels",
     "@tidal_levels", "M: the 0.15 ATR tolerance was never re-tuned out of sample", 10, "Tolerance with stable ordering in both halves or REJECTED row", "{REG}", program="TIDAL")
EDGE("tidal_gaps", "TIDAL opening-gap levels (NWOG / NDOG) value", "Test whether gap edges are worth keeping in LIT's level set.",
     "Ablate NWOG/NDOG from the level set in a research replay (tools/lit_ablation.py pattern) | Net $ and trade count | Check gap-fill day-of-week split",
     "@tidal_levels", "L: ablation of an existing rule", 8, "Removal or keeping justified in both halves", "{REG}", program="TIDAL")
EDGE("tidal_heat", "TIDAL liquidity heat map v1 (bars only)", "Build a daily map of resting-liquidity proxies (untouched levels, volume nodes) without L2.",
     "Volume-at-price from 1m bars | Untouched swing clusters | Output JSON for the future TIDAL screen (tools/web_public/omega/data/ via new:tools/omega/tidal_map.py) | Replay accuracy of nearest-node magnet",
     "@tidal_levels", "M: feeds both research and the cockpit", 20, "Daily file built for 2021-26 and nearest-node magnet tested, REJECTED if no better than random levels", "{REG}", program="TIDAL")
EDGE("tidal_book", "TIDAL true depth heat map (needs L2)", "Replace the proxy with real resting depth once books are recorded.",
     "Wait for forward books from engine/depthrec.py | Reconstruct depth by price over time | Compare to the bars-only map",
     "@tidal_heat @l2_roadmap", "H: the missing input", 30, "60+ recorded sessions with depth, comparison table written", "{REG}", status="blocked: no L2 in the repo; data/depth is empty until engine/depthrec.py has recorded forward days", program="TIDAL")

# --- VECTOR: cross-market ---
EDGE("vector_data", "VECTOR cross-market futures exports", "Add free futures series that can lead NQ: ZN, 6E/DX, GC, CL, RTY/YM.",
     "Export 5m from TradingView (futures only, never CFD) per CLAUDE.md | Import through tools/import_tv.py | Add to docs/data_catalog.json via tools/data_catalog.py",
     "", "H: no cross-market data beyond ES exists", 14, "Series in data/ with first/last dates in the catalog and a roll record each", "docs/data_catalog.json", program="VECTOR")
EDGE("vector_leadlag", "VECTOR lead-lag matrix", "Measure which markets lead NQ at 1m and 5m after costs.",
     "Cross-correlation of 1m returns NQ vs ES/ZN/DX/GC/CL | Granger-style test with block bootstrap | Tradeable version: signal at lag k, costs in | Compare with the 12-07 ES-NQ lane",
     "@vector_data @kit", "M: lead-lag edges are mostly arbitraged, honest test needed", 16, "{SURV} or REJECTED row", "{REG}", program="VECTOR")
EDGE("vector_rates", "VECTOR rates shock into NQ", "Test whether a ZN move around data releases predicts NQ's next 30 minutes.",
     "ZN 1m around events from data/news/events.csv | NQ forward return by ZN move bucket | Compare with NQ-only reaction",
     "@vector_data", "M: a classic macro channel", 12, "Forward-return t-stat >= 2 in both halves or REJECTED row", "{REG}", program="VECTOR")
EDGE("vector_dollar", "VECTOR dollar and gold risk-off filter", "Test whether DX/GC divergence flags failed NQ longs.",
     "Compute DX and GC 60-minute z-score at LIT triggers | LIT long outcome by quartile | Check Kalshi gold clock data already in repo for GC series quality",
     "@vector_data", "L: low prior", 8, "Ordering holds in both halves or REJECTED row", "{REG}", program="VECTOR")
EDGE("vector_smt", "VECTOR NQ-ES-YM-RTY divergence (SMT) full test", "Run the SMT idea properly across indices with enough sample.",
     "Extend ES history back (needs 2021-25 ES export or state limit) | Divergence at swept levels | Net R by divergence state | Compare with study_ict SMT 18-month result",
     "@vector_data", "M: only valid if an ES history back to 2021 can be exported", 14, "Export done and test run, or limit stated", "{REG}", program="VECTOR")
EDGE("vector_vix_intraday", "VECTOR intraday VIX relationship", "Test whether intraday VIX/VXN divergence from NQ at a sweep is informative.",
     "Need intraday VIX series (not in repo: daily only) | Export VIX 5m from TradingView | Divergence at sweeps",
     "@vector_data", "M: adds the only vol-implied view in minutes", 12, "Export done and divergence test run or REJECTED", "{REG}", program="VECTOR", status="blocked: only daily VIX exists in data/ (VIX_1d.csv)")
EDGE("vector_roll", "VECTOR calendar-spread and roll behaviour", "Measure how the NQ roll spread behaves in roll week and whether LIT/ATLAS are distorted.",
     "Use data/NQ_rolls.json and tools/roll_report.py | Net R in roll weeks vs other weeks | Back-adjusted vs unadjusted gap effects on levels (engine/liquidity_map.py)",
     "", "M: roll week is a known risk (Dec 10 roll)", 8, "Roll-week table with n and a yes/no on a skip rule", "{REG}", program="VECTOR")

# --- CHRONOS: time ---
EDGE("chronos_map", "CHRONOS time-of-day edge map", "Make the one honest map of where LIT/ATLAS earn by minute-of-day.",
     "Net R per 15-minute bucket for LIT/ATLAS trades | Shuffle-null bands (tools/lit_walkforward.py pattern) | Cross with session | Publish new:docs/omega/chronos_map.md",
     "@kit", "H: time-of-day is a first-order variable for both bots", 14, "Map with null bands; buckets outside the band listed", "{REG}", program="CHRONOS")
EDGE("chronos_dow", "CHRONOS day-of-week conditional", "Test conditional day-of-week (not unconditional, 12-07 session lane rejected unconditional).",
     "LIT/ATLAS net R by weekday x VIX band | Holm over cells | Check Monday rule (LIT rule 10)",
     "@chronos_map", "L: unconditional version already rejected", 8, "A cell passing Holm in both halves, or REJECTED row", "{REG}", program="CHRONOS")
EDGE("chronos_holiday", "CHRONOS holiday and half-day behaviour", "Measure LIT/ATLAS on CME holiday and half-days.",
     "Calendar from engine/cme_calendar.py | Net R and fill quality on holiday weeks | Check docs/RISK_REGISTER.md R09 (no auto-liquidation at half-time)",
     "", "M: holiday risk is on the register", 8, "Table of holiday-session results with n and a stand-down yes/no", "{REG}", program="CHRONOS")
EDGE("chronos_open", "CHRONOS the 18:00 reopen and first hour", "Study the Asia first-hour (18:00-19:00) as a context for the whole day.",
     "Post-close move study base (tools/third_strategy.py) | First-hour range and direction vs day outcome | ET timestamps only, DST-checked",
     "@kit", "L: 11-19 third-strategy study found paper lead only", 10, "Verdict row; no live change", "{REG}", program="CHRONOS")
EDGE("chronos_cycle", "CHRONOS multi-day cycle (3-5 day) persistence", "Test whether the position within a 5-day block predicts LIT outcome.",
     "Day-in-block label | LIT net R per day-in-block | Compare with week-of-month (TOM was rejected)",
     "@chronos_dow", "L: low prior", 6, "Holm-adjusted cell or REJECTED row", "{REG}", program="CHRONOS")
EDGE("chronos_clock", "CHRONOS volume-clock vs time-clock rerun", "Check whether the key LIT conditions behave better in volume time.",
     "Build volume bars from 1m (data/NQ_1m.csv) | Re-express ATR and windows in volume time | Compare period stability with R33",
     "@r33", "M: robustness lens", 14, "Stability comparison table and a verdict", "{REG}", program="CHRONOS")

# --- HELIOS: macro ---
EDGE("helios_events", "HELIOS event-type conditional LIT/ATLAS", "Split trade outcomes by the macro event type of the day.",
     "Map trades to events in data/news/events.csv | Net R by CPI/FOMC/NFP/claims/none | Holm over types | Re-run research/newsday-2026-12-02 with the kit for the news-day comparison",
     "@kit", "M: the news blackout is one rule for all event types", 12, "Holm-adjusted type effect in both halves or REJECTED", "{REG}", program="HELIOS")
EDGE("helios_fomc", "HELIOS FOMC day structure", "Study the 14:00-16:00 FOMC pattern (statement, press conference) for a stand-down or a specific trade.",
     "Collect FOMC dates | 5m paths from 13:30 to 16:00 | LIT/ATLAS outcomes that day | Pre-register first; older FOMC runs exist as research/lab/FINAL_14_fomc__dev.json",
     "@helios_events", "M: FOMC research exists in research/lab/FINAL_14_fomc__*.json, redo with the kit", 10, "Verdict row with the 8 FOMC meetings per year as the honest n", "{REG}", program="HELIOS")
EDGE("helios_gamma", "HELIOS gamma / OpEx context", "Test GEX and OpEx proximity as LIT context.",
     "Join data/GEX_1d.csv (SqueezeMetrics) with trades | Net R by GEX tercile | Use engine/gamma.py as the existing feature | OpEx week split",
     "@kit", "M: data already in repo", 10, "Tercile ordering in both halves or REJECTED", "{REG}", program="HELIOS")
EDGE("helios_cot", "HELIOS COT positioning as multi-week context", "Check whether NQ leveraged-fund positioning (data/cot/nq_tff.json) adds context.",
     "Weekly COT lag handling (released Friday for Tuesday) | Net R by extreme-positioning bucket | Lookahead audit (tools/lookahead_audit.py)",
     "@kit", "L: calendar H1-H3 COT ideas rejected 12-07", 6, "No look-ahead and a verdict row", "{REG}", program="HELIOS")
EDGE("helios_vol_surface", "HELIOS VIX term structure state", "Use VIX9D / VIX / VIX3M slope (data/CBOE_vol_1d.csv) as a regime label.",
     "Slope buckets (contango/flat/backwardation) | LIT net R by bucket | Relate to the VIX-band target hit rate",
     "@kit", "M: target logic is already VIX-based", 8, "Bucket ordering in both halves or REJECTED", "{REG}", program="HELIOS")
EDGE("helios_quarter", "HELIOS quarter-end and month-end flows", "Test rebalancing-window days as a state.",
     "Last 3 trading days of quarter/month flags | LIT/ATLAS net R | Compare to TOM rejection (12-07 calendar lane)",
     "@kit", "L: low prior", 6, "Verdict row", "{REG}", program="HELIOS")
EDGE("helios_earn", "HELIOS megacap earnings weeks", "Measure NQ behaviour in the weeks megacaps report (index-heavy names).",
     "Build a calendar of megacap earnings dates (free source) | Net R inside weeks | Gap behaviour next morning",
     "@kit", "M: NQ is concentrated in a few names", 10, "Calendar file built and a verdict row", "{REG}", program="HELIOS")

# --- SPECTRUM: multiscale ---
EDGE("spectrum_mtf", "SPECTRUM multi-timeframe alignment", "Test whether 15m/1h/4h alignment at the sweep improves LIT.",
     "Features from engine/mtf.py | Net R by alignment count | Revisit the 11-xx MTF studies (study_mtf*.py) with the kit",
     "@kit", "M: LIT is 5m/1m only, higher timeframe never gated it", 14, "Ordering in both halves or REJECTED", "{REG}", program="SPECTRUM")
EDGE("spectrum_fractal", "SPECTRUM fractal sweeps", "Find if LIT-like sweep/CISD works on 1m and 15m scales.",
     "Parametrize engine/lit.py scale in a research copy | Run on 1m, 5m, 15m | Compare trades/week and PF | Costs in",
     "@kit", "M: scale invariance would be evidence the structure is real", 20, "{SURV} on at least one new scale or REJECTED", "{REG}", program="SPECTRUM")
EDGE("spectrum_variance", "SPECTRUM variance-ratio profile", "Measure at which horizons NQ trends vs mean reverts.",
     "Variance ratio by horizon 1m..1 day, by session | Block bootstrap CIs | Link to LIT hold times",
     "@kit", "M: tells which horizons are even worth testing", 8, "Profile table by session", "{REG}", program="SPECTRUM")
EDGE("spectrum_wavelet", "SPECTRUM wavelet energy by scale", "Decompose returns by scale and see where energy and edge sit.",
     "Discrete wavelet transform on 1m returns (numpy, no paid libs) | Energy per scale per session | Correlate with LIT outcomes",
     "@spectrum_variance", "L: descriptive", 10, "Figure + table, no trading claim", "{REG}", program="SPECTRUM")
EDGE("spectrum_htfbias", "SPECTRUM higher-timeframe bias redo", "Re-run the earlier bias studies (research/lab/BIAS_*) with the kit and four periods.",
     "Read research/lab/BIAS_REPORT.md | Re-run alignment with research/kit | Compare with the 2026-11 numbers | Update the registry row",
     "@kit", "M: old study, pre-kit", 10, "Registry row with 4-period table", "{REG}", program="SPECTRUM")

# --- LIT / Zlarior structure parameters (each is an ablation or sensitivity on a live rule; change only through the LIT protocol) ---
EDGE("lit_induce", "LIT inducement taxonomy", "Split the inducement condition (swing low above the swept level, <= 1 ATR, <= 36 candles old) by distance and age to see which part carries the edge.",
     "Re-label every LIT trade by inducement distance (ATR) and age (candles) | Net R per cell | Test removing the rule entirely in a research copy of engine/lit.py | H1 pick H2 check",
     "@kit", "H: inducement is the rule that makes LIT different from a plain sweep", 14, "Cell table with n; keep/modify/remove verdict backed by both halves", "{REG}")
EDGE("lit_longshort", "LIT long versus short asymmetry", "Check whether shorts are the true mirror of longs or a weaker half.",
     "Split net R, PF, hit rate by side in each period | Test long-only and short-only portfolios in tools/lit_2wk.py eval terms | Check sizing impact",
     "@kit", "H: if shorts lose, it is 40-50% of trades", 8, "Per-side table for 4 periods with CI; verdict on a one-sided variant", "{REG}")
EDGE("lit_cisd", "LIT CISD definition variants", "Compare close-based vs body-based vs wick-based CISD level and trigger definitions.",
     "Implement variants in a research copy of engine/lit.py | Trades/week, PF, net $ | Stability across periods",
     "@kit", "M: the trigger definition is a free parameter never fully swept", 14, "{SURV} or REJECTED row", "{REG}")
EDGE("lit_ob", "LIT order-block / FVG add-on value", "Measure whether engine/lit_ob.py order-block context adds anything to LIT trades.",
     "Join trades to OB/FVG context from engine/lit_ob.py and engine/ict_features.py | Net R by overlap | Compare to the ICT study results (study_ict_results_*.txt)",
     "@kit", "M: shows if the ICT extras are decoration", 10, "Verdict row; both halves", "{REG}")
EDGE("lit_displace_thr", "LIT displacement and sweep size thresholds", "Sensitivity of the 0.8 ATR displacement and 0.5 ATR sweep rules.",
     "Grid thresholds +- 50% with tools/lit_sensitivity.py | Plateau vs spike diagnostics | Report 4 periods",
     "@kit", "M: a spike means a fitted rule, a plateau means robust", 10, "Plateau shown or the rule flagged as fragile", "{REG}")
EDGE("lit_be15", "LIT 15-minute check and breakeven re-test", "Re-test rule 11 (15-minute check + breakeven, live 2026-10-20) on the new data.",
     "Replay with/without the rule on 2026-10-20 to 12-04 live-code trades | Compare against research expectation | Check the bot's real behaviour via tools/live_trades.py",
     "@kit", "M: a live rule with only a short forward record", 8, "Net effect with CI over the forward window; keep or flag", "{REG}")
EDGE("lit_scalein", "LIT scale-in go / no-go analysis", "Decide on evidence whether the built-but-OFF scale-in is worth the owner's Sim101 roundtrip.",
     "Replay scale-in from tools/lit_big_ideas.py results | Net $ and risk with eval rules | Needs python -m engine.ninjatrader --sim-roundtrip-add by the owner (docs/DAILY_CHECKLIST.md)",
     "@kit", "H: it was the largest known upgrade candidate", 8, "Written go/no-go with numbers; roundtrip stays the owner's step", "{REG}", status="blocked: the owner's Sim101 roundtrip is hands-only and has not been run")
EDGE("lit_vixband", "LIT VIX-band target validity", "Test whether the VIX-move target formula (yesterday's VIX / 100 / sqrt(252) x 18:00 open) is better than VXN or realized-vol versions.",
     "Alternatives: VXN, VIX9D, 20-day realized, GARCH-lite | Target hit rate and net $ per alternative | Calibration of hit rate vs band width",
     "@kit", "H: the one target rule drives every win", 14, "{SURV} for an alternative, or the current rule confirmed with its calibration plot", "{REG}")
EDGE("lit_band", "LIT 8-80 point stop-band no-trade zone", "Measure what the 8 and 80 point limits exclude and whether they cost or save money.",
     "Count excluded setups | Net R of excluded setups in the replay | Test band edges at 6/10/60/100",
     "@kit", "L: small slice, cheap to settle", 6, "Excluded-setup table and verdict", "{REG}")
EDGE("lit_reentry", "LIT re-entry after a stop on the same sweep", "Test a second attempt on the same level after a stop-out.",
     "Find same-level re-triggers in the replay | Net R of second attempts | Compare with the 8-entries-a-day cap",
     "@kit", "M: adds trades per week", 8, "{SURV} or REJECTED row", "{REG}")
EDGE("lit_bigday", "LIT on trend and gap days (V-day pattern)", "Study big-move days such as 2026-11 (NQ 25,128 to 26,037) to see how LIT behaves.",
     "Select top 5% range days | LIT and ATLAS outcomes | Check stop-outs vs trend runs | MFE of missed continuation",
     "@kit", "M: big days dominate the P&L distribution", 8, "Table of big-day results and a size rule only if both halves agree", "{REG}")
EDGE("lit_firstweek", "LIT first-week-of-eval behaviour", "Check the night-4 first-week study (study_night_4_firstweek.py) with the kit and fresh data.",
     "Re-run study_night_4_firstweek.py inputs through research/kit | Pass rate by start day of week | Compare eval two_week sizing room_f 0.4",
     "@kit", "M: eval fee money depends on it", 8, "Start-day table; no change to approved sizing without owner", "{REG}")
EDGE("lit_es", "LIT on ES / MES research port", "Retest LIT on ES with the data that exists and state the limit.",
     "Run engine/lit.py on ES 5m (2025-04 on) in a research copy | Compare with the 2026-11-26 rejection | Export older ES from TradingView if possible (see VECTOR)",
     "@vector_data", "L: rejected twice, only valid with longer ES history", 8, "Verdict row", "{REG}", status="blocked: ES history starts 2025-04, so 2021-25 cannot be checked")
EDGE("lit_vol_regime", "LIT performance by VIX regime", "Table LIT net R by VIX level (floor 15, 15-20, 20-30, 30+).",
     "Join trades to VIX_1d.csv | Net R and hit rate per bucket | Compare with ATLAS MACD VIX-floor lead",
     "@kit", "H: the 12-07 H2-weaker explanation was 'lower VIX plus wider stops'", 8, "4-period table by VIX bucket", "{REG}")
EDGE("lit_streak", "LIT win-loss streak anatomy", "Look at streak structure and what loss clusters have in common.",
     "tools/win_loss_anatomy.py outputs | Cluster losses by day, level type, session | Compare with R34 path dependency",
     "@kit", "M: feeds the loss pack (rule 10)", 8, "Cluster table; any rule candidate goes to the protocol", "{REG}")
EDGE("lit_tick_entry", "LIT 1m-open versus tick entry", "Estimate how much the 1m open assumption overstates fills using recorded ticks.",
     "For tick days, compute the actual first tradable price after the 1m CISD confirm | Gap to 1m open | Update cost note in engine/costs.py proposal only",
     "@tick_days", "H: backtest cost realism", 10, "Gap distribution in ticks with CI", "{REG}", status="blocked: needs recorded tick days that include LIT fills")

# --- ATLAS (3 members) ---
EDGE("atlas_macd", "ATLAS MACD member VIX-floor lead forward test", "Forward-test the 12-07 lead (skip when yesterday's VIX < 15).",
     "Read research/handoff/2026-12-07/orbres/REPORT.md | Track the rule on paper alongside the live member (engine/second.py) | Stop condition via research/kit/decay.py",
     "@kit", "M: LEAD, not a result", 8, "Forward record of >= 30 member trades and a verdict", "{REG}")
EDGE("atlas_london", "ATLAS London EMA pullback robustness", "Check the London member across periods and parameters.",
     "tools/second_ema.py and tools/atlas_members.py base | Plateau test on EMA lengths and pullback depth | 4-period table",
     "@kit", "M: one of three members", 10, "Plateau or flagged fragile", "{REG}")
EDGE("atlas_nyreclaim", "ATLAS NY level reclaim robustness", "Check the NY member: level definition, reclaim time, stop.",
     "tools/atlas_deep.py base | Grid of level sets | 4-period table",
     "@kit", "M: same", 10, "Plateau or flagged fragile", "{REG}")
EDGE("atlas_overlap", "ATLAS member overlap and independence", "Measure how independent the three members and LIT are.",
     "Trade-overlap matrix | Mutual information of daily P&L | Link to R39 and R36",
     "@kit", "M: portfolio math depends on it", 6, "Matrix with CI", "{REG}")
EDGE("atlas_fills", "ATLAS fill quality attack", "Cut the ATLAS slippage: real fills were ~14 ticks worse than the 1m open (median, 4 fills in the ledger).",
     "tools/atlas_fills.py and tools/fill_check.py on all ATLAS fills | Regress slippage on order type, time, ATR | Candidate execution changes (limit at level) in research only",
     "@r23", "H: the ledger puts it at $30-60/month", 12, "Slippage model with out-of-sample R2 and a cost-saving estimate", "{REG}")
EDGE("atlas_new_member", "ATLAS new-member search under pre-registration", "Search for a fourth ATLAS-type member with tight limits on variants.",
     "Candidate families not in TESTED_AND_REJECTED | Pre-register 10 variants | Run kit verdict with Holm over 10",
     "@kit", "M: only way ATLAS grows", 16, "{SURV} or REJECTED row for each", "{REG}")
EDGE("atlas_funded_vs_eval", "ATLAS eval versus funded behaviour", "Check whether funded-account sizing changes the realized edge (risk cap 60% room, at most $1,500).",
     "Replay under eval rules and funded rules (engine/account_b.py) | Net $ and rule breaches | Compare with docs/LIT25_FUNDED.md",
     "@kit", "M: uprisk rules were set once", 8, "Both rulesets tabled with the breach count", "{REG}")
EDGE("atlas_decay_watch", "ATLAS decay watch calibration", "Calibrate the SPRT/CUSUM alarm thresholds for ATLAS using simulated decayed edges.",
     "research/kit/decay.py | Simulate edges decaying 25/50/75% | Detection delay and false alarms | Set thresholds",
     "@kit", "M: LIT already shows a thin slump", 8, "ROC of delay vs false alarm", "{REG}")

# --- Drive-T, ORB, Rapid EOD ---
EDGE("drivet_forward", "Drive-T paper shadow forward record", "Track the opening-drive strategy in paper only (12-07 PAPER-SHADOW).",
     "research/handoff/2026-12-07/orb/REPORT.md rule frozen | Paper trades logged daily | Monthly verdict with research/kit/stats.py",
     "@kit", "M: PF 1.22-1.67 after blind pick, still unproven", 10, "30+ forward trades and a gate decision", "{REG}", status="in_progress", next="Keep the paper log running; first verdict after 30 forward trades.")
EDGE("drivet_overlap", "Drive-T and 15-minute drive overlap with LIT", "Check portfolio value of Drive-T next to LIT and ATLAS.",
     "Trade overlap with LIT/ATLAS | Daily correlation | Marginal MC pass rate via research/kit/mc.py",
     "@drivet_forward", "M: if overlap is high it adds nothing", 8, "Marginal pass-rate gain with CI", "{REG}")
EDGE("orb_regime", "ORB conditional on regime (after the grid rejection)", "The classic ORB grid failed; test only VIX/trend-day conditional variants with a small pre-registered set.",
     "Read research/handoff/2026-12-07/orbres/REPORT.md | 8 variants max | Holm over 8",
     "@kit", "L: grid already 0 of 47", 8, "{SURV} or REJECTED", "{REG}")
EDGE("rapid_stack", "Rapid EOD LIT + ATLAS stack under Rapid rules", "Replay LIT and ATLAS on one Rapid EOD account with the funded news ban.",
     "docs/RAPID_EOD_SETUP.md rules | Replay with tools/lit_mffu_rapid_stack.py | Pass speed and breaches | News ban from engine/news.py",
     "@kit", "H: Rapid slots are owner purchases", 10, "Pass-rate and breach table by period", "{REG}")
EDGE("rapid_multi", "Multi-Rapid readiness study", "Quantify what the bot needs before a second Rapid account (single-Rapid limits in engine/account_cli.py).",
     "Read research/handoff/2026-11-20/rapid/LEAD_WIRES.md R2-1..R2-5 | Spec tests | Marginal value per extra account",
     "@kit", "M: waits for the planned Jan buy", 6, "Spec and value table; build is a weekend task for the lead", "{REG}")
EDGE("drive15", "15-minute drive standalone check", "Re-check the 12-07 15-minute drive on days that are not Drive-T days.",
     "Day split | PF on non-overlap days (earlier 0.89/0.18/0.49) | Verdict",
     "@kit", "L: already rejected on its own days", 4, "Verdict row", "{REG}")

# --- new families (all checked against docs/TESTED_AND_REJECTED.md before pre-registration) ---
EDGE("fam_overnight", "Overnight inventory family", "Pre-register a small family on overnight range, close location and the 09:30 reaction.",
     "Read the rejected wide_overnight_mid_revert result first | New variants only | Holm",
     "@kit", "M: untested angles around the same idea", 10, "{SURV} or REJECTED", "{REG}")
EDGE("fam_weeklyopen", "Weekly and monthly open levels", "Test the weekly and monthly open as magnets and rejection levels.",
     "Add levels to a research copy of the level set | Hit rate per level | Compare with TIDAL table",
     "@tidal_levels", "M: the set already has NWOG but not the opens themselves", 8, "Hit-rate table with n and CI", "{REG}")
EDGE("fam_postnews", "Post-news fade family", "Fade the first extreme after Tier-1 data once the market stabilizes.",
     "Events from data/news/events.csv | Entry rule after stabilization (R19) | Check news ban for funded",
     "@r19", "M: needs a stabilization rule first", 12, "{SURV} or REJECTED", "{REG}")
EDGE("fam_lunch", "Midday lull and afternoon reversal", "Test the 11:30-13:30 dead zone and the 14:00 reversals (the 'dead hours' study of 11-24 as base).",
     "research/ dead hours writeup | Conditional on morning trend | Verdict",
     "@chronos_map", "L: previously found 'no new money'", 8, "Verdict row", "{REG}")
EDGE("fam_ib", "Initial balance (first hour) structure family", "Pre-register IB range extension and failure variants.",
     "Check popular_classic IB result | 6 variants with new conditions | Holm 6",
     "@kit", "L: IB already rejected as textbook", 8, "{SURV} or REJECTED", "{REG}")
EDGE("fam_gapgo", "Gap-and-go versus gap fade by gap size", "Condition by gap size and level interaction (12-07 gap rules failed unconditional).",
     "Gap buckets in ATR | 5m follow/fade rules | Holm",
     "@kit", "L: low prior", 8, "{SURV} or REJECTED", "{REG}")
EDGE("fam_range_contraction", "Range contraction to next-day expansion", "Test whether a narrow prior day (NR) predicts range expansion size and VIX-band hit rate.",
     "Daily NR flags | Next-day range vs VIX move | LIT target hit rate by flag",
     "@kit", "M: could size the VIX-band target", 6, "Ordering in both halves or REJECTED", "{REG}")
EDGE("fam_doubletop", "Double top/bottom at swept levels", "Test retest of a swept level (second touch) as a LIT variant.",
     "Second-touch detector | Net R vs first touch | Same stop logic",
     "@kit", "M: reuses LIT's stop and target", 10, "{SURV} or REJECTED", "{REG}")
EDGE("fam_weekly_range", "Weekly range position", "Position in the prior weekly range at Monday open as a state.",
     "Monday open vs PWH/PWL | Net R | Check Monday rule effect",
     "@kit", "L: low prior", 5, "Verdict row", "{REG}")
EDGE("fam_halfback", "Half-back retrace structure", "Test the 50% retrace of displacement as an entry zone alternative to the CISD limit.",
     "Variant of R23 with the 50% zone | Net $ with real drift | Holm with R23 variants",
     "@r23", "M: ICT-style zone, testable", 8, "{SURV} or REJECTED", "{REG}")
EDGE("edge_pipeline_gate", "Edge candidate gate checklist", "Write one pass/fail gate sheet every candidate must clear before touching live_model files.",
     "Merge CLAUDE.md strategy rules with the survivor rule and eval pass speed | One markdown checklist new:docs/omega/EDGE_GATE.md | Link from the strategy-test skill and README | Show the gate as a checklist widget on the development-center page",
     "", "H: stops ad-hoc promotions", 4, "Checklist file exists and is linked from docs/omega/README.md", "docs/omega/README.md")

# ============================ MICRO: microstructure / order flow (1,000 h) ============================
# We have: OHLCV, partial trade-level ticks (NinjaTrader recorder), bid/ask at each trade. We do NOT have L2 depth history or MBO today.
MICRO("tick_days", "Tick recorder uptime and day count", "Get to the 60+ clean tick days PREREG_ticks needs, and keep going; every unrecorded day is lost forever.",
      "Read engine/tickrec.py status and data/pull_status.json | List recorded days and gaps (PC only, data/ticks is not tracked) | Add a nightly gap alarm to the PC report (engine/pc_report path via the lead) | Weekly day-count line in STATE",
      "", "H: all order-flow research is gated by days recorded", 10, "Day count and gap list published nightly; zero silent gaps for 14 days", "tests/test_book_recorder.py and engine/tickrec.py", status="in_progress", next="Count recorded days on the PC and publish the number.")
MICRO("tick_side_qa", "Aggressor-side classification QA", "Validate the quote-rule/tick-rule side labels in recorded ticks.",
      "Sample days: compare engine/tickrec.py side with a bid/ask-at-trade re-derivation | Share unknown/ambiguous | Report error rate by session",
      "@tick_days", "H: every delta number rests on it", 8, "Error rate and unknown share with CI per session; threshold to trust delta stated", "{REG}")
MICRO("tick_history", "NinjaTrader historical tick import backfill", "Backfill history using NinjaTrader's free historical ticks via the import path (python -m engine.tickrec import).",
      "Document the Tools > Historical Data export steps (TICKS_HOWTO.md) | Import 6 months | Validate vs recorder days | Disk plan per day (engine/tick_retention.py)",
      "@tick_side_qa", "H: 2021-25 test is impossible without it, a 6-12 month backfill changes sample size 5x", 14, "Imported months with day count and checksums in the data catalog", "docs/data_catalog.json", status="blocked: the PC export steps are hands-on (owner) and disk is tight on the PC")
MICRO("tick_retention", "Tick storage budget and compaction", "Keep ticks without filling the disk.",
      "Measure bytes per day (parquet) | Compaction policy in engine/tick_retention.py | Alarm in tools/disk_clean.py output | Cold archive plan",
      "@tick_days", "M: disk is the bottleneck", 8, "Bytes/day measured; policy written; disk alarm tested", "tests/test_book_recorder.py")
MICRO("tick_features", "Tick feature library v1", "One tested module of order-flow features so every study measures the same thing.",
      "Features: delta, cumulative delta, volume at price, imbalance stacks, big-print flags, trade intensity | Parquet in/out, vectorized | Golden tests | new:research/kit/flow.py",
      "@tick_side_qa @kit", "H: removes per-study rewrites", 20, "research/kit/flow.py with tests; features match hand-computed days", "new tests/test_research_flow.py")
MICRO("tick_vp", "Volume profile from ticks (POC, value area)", "Real volume-at-price per session replacing the bar-approximated value areas used in R08/R09.",
      "Compute POC/VAH/VAL on tick days | Compare to 30m bar proxy | Impact on R08 acceptance labels",
      "@tick_features", "M: calibrates the bar proxy", 10, "Agreement table proxy vs real", "{REG}")
MICRO("r01", "Absorption asymmetry study", "Test R01 on recorded tick days following PREREG_ticks OF1.",
      "Freeze definitions from research/orderflow/PREREG_ticks.md | Long vs short split | Compare with the 12-07 result (flow against the trade did better) | Verdict",
      "@tick_features", "H: names exactly the thing the 12-07 study contradicted", 16, "{SURV} (tick-day periods only) or REJECTED; honest n stated", "{REG}", program="R01")
MICRO("r02", "Liquidity replenishment proxy", "Run R02 phase 1 (same-price repeat prints as iceberg proxy).",
      "Define repeat prints within 2 s at one price | Event study around LIT sweeps | Placebo times | Plan phase 2 when L2 exists",
      "@tick_features", "M: proxy, not the real thing", 12, "Proxy verdict row; phase 2 documented as blocked", "{REG}", program="R02")
MICRO("r02b", "Liquidity replenishment on true depth", "Phase 2 of R02 with L2 data.",
      "Wait for recorded books | Replenishment time per price level | Link to sweep outcomes",
      "@r02 @l2_record", "H: the clean test", 24, "60+ sessions of depth, verdict row", "{REG}", status="blocked: no L2 history; recording just started (engine/depthrec.py)", program="R02")
MICRO("r07", "Inventory reset study", "Test cumulative-delta reset to zero as a mean-reversion trigger (R07).",
      "Session cumulative delta from tick_features | Crossings while > 1 ATR from VWAP | Price-only VWAP fade as the baseline on the same days",
      "@tick_features", "M: needs 40+ events", 12, "Better than baseline net R in both halves or REJECTED", "{REG}", program="R07")
MICRO("r13", "Liquidity vacuum proxy", "Run R13 with price-per-contract on tick days.",
      "Points per 100 contracts per minute | Reversal probability by decile | Split-half stability",
      "@tick_features", "M: cheap proxy", 10, "Decile ordering or REJECTED", "{REG}", program="R13")
MICRO("r15", "Price impact efficiency (Kyle lambda)", "Estimate lambda per minute and test it at sweeps (R15).",
      "Regress 1m return on signed volume | Rolling lambda | Tertiles at LIT triggers",
      "@tick_features", "M: a real microstructure variable", 14, "Tertile ordering in both halves or REJECTED", "{REG}", program="R15")
MICRO("r37", "Execution deterioration model", "Predict slippage from state (R37).",
      "Collect live fills (engine/fill_audit.py, engine/feed_fills.py) | Join signal-time bar/tick state | Regress slippage on ATR, time, order type | Out-of-sample R2",
      "", "H: real money, ATLAS entries ran 14 ticks worse in the sample", 14, "Out-of-sample R2 and a saved-ticks estimate", "{REG}", program="R37")
MICRO("r37b", "Latency decomposition: poll, send, queue", "Split time-to-fill into poll interval, order send and queue wait.",
      "Use tools/fill_speed.py and engine/poll_timing.py | NinjaTrader log timestamps (engine/nt_log.py) | Table in ms by hop",
      "@r37", "H: the update that cut polls 413 to 237 ms proves latency is tunable", 10, "Per-hop table, p50/p95 in ms", "{REG}", program="R37")
MICRO("exec_limit_queue", "Limit-at-CISD queue position model", "Estimate fill probability of the LIT limit versus how deep price trades through it.",
      "Fill rate vs trade-through ticks from the tick files | Compare to the backtest assumption | Check the 30-minute window",
      "@tick_features", "H: the entry's fill assumption is untested on ticks", 10, "Fill probability curve and assumption error", "{REG}")
MICRO("exec_stop_slip", "Stop-order slippage in fast markets", "Measure the gap between the stop price and real stop fills.",
      "Join stops from tools/live_trades.py to fills | Distribution in ticks by volatility | Cost term for engine/costs.py proposal",
      "@r37", "H: stop losses are the biggest dollar events", 8, "Distribution with n and tail", "{REG}")
MICRO("exec_marketable", "Marketable limit versus market entries", "Test entry order types by simulated slippage on ticks.",
      "Simulate on tick days | Compare to live fills | Implication for engine/ninjatrader.py order lines (research only)",
      "@exec_limit_queue", "M: small $ per trade, many trades", 8, "Table of expected slippage by type", "{REG}")
MICRO("exec_roll", "Roll-day execution and contract migration", "Measure liquidity migration between front and next contract at the roll.",
      "Volume share by contract from ticks around the Dec 10 roll | When the next contract becomes the better fill | Compare to engine/roll_auto.py trigger time",
      "@tick_days", "M: Dec 10 roll is imminent", 8, "Migration curve; the roll-auto time compared", "{REG}")
MICRO("exec_fast_entry", "fast_entry.py benefit measurement", "Prove the fast-entry code actually saves ticks.",
      "Read engine/fast_entry.py | Compare fills before/after the 12-xx speed work (tools/nq_speed_probe.py) | Estimate $",
      "@r37b", "M: shipped code with no measured gain", 6, "Before/after fill table", "{REG}")

# --- POSEIDON: order-flow strategies (engine/of_*.py, nq/orderflow.html) ---
MICRO("poseidon_state", "POSEIDON strategy ladder status page", "One honest table of every order-flow candidate, its pre-registration, days of data and state.",
      "Read engine/of_strat.py, of_cands.py, of_grad.py and research/orderflow/*.md | Table in docs/omega/STRATEGY_REGISTRY.md section | Link to the registry rows",
      "", "M: avoids re-testing", 4, "Table matches engine/of_grad.py states", "docs/omega/STRATEGY_REGISTRY.md", program="POSEIDON")
MICRO("poseidon_pc319", "POSEIDON 319-day test of DF, LF, HC vs HP", "Run the three pre-registered designs on the PC's tick history when enough days exist.",
      "research/handoff/2026-12-07/of2/REPORT.md designs | Frozen constants | Run on PC | Verdict rows",
      "@tick_days", "H: pre-registered, so a clean answer", 12, "Verdict row for each design; results never re-tuned", "{REG}", status="blocked: waits for the PC's accumulated tick days", program="POSEIDON")
MICRO("poseidon_trident", "TRIDENT order-flow strategy forward test", "Forward test the pre-registered sweep + delta-flip strategy (12-07 PRE-REGISTERED).",
      "Spec in research/handoff/2026-12-07/of2/REPORT.md | Paper candidates scored nightly (engine/of_cands.py) | Graduation gate engine/of_grad.py",
      "@tick_days", "H: the best-defined OF candidate", 16, "Gate result after the pre-registered number of days", "{REG}", status="in_progress", next="Let the nightly candidate scoring accumulate; read the gate at the pre-registered day count.", program="POSEIDON")
MICRO("poseidon_drivestack", "POSEIDON Drive-T stacked-imbalance gate", "Resolve the NOT-YET drive-stack result when more days arrive.",
      "Report research/handoff/2026-12-07/of/REPORT.md | Re-run with new days (never re-tune) | Verdict",
      "@tick_days", "M: NOT-YET row", 6, "Verdict row", "{REG}", status="blocked: needs more recorded tick days than the 12-07 sample", program="POSEIDON")
MICRO("poseidon_delta_div", "Delta divergence at session extremes", "Test price/delta divergence as an exhaustion marker.",
      "Divergence definition frozen | Event study at session extremes | Placebo",
      "@tick_features", "M: textbook OF idea, honest sample", 10, "{SURV} or REJECTED", "{REG}", program="POSEIDON")
MICRO("poseidon_stacked", "Stacked imbalance continuation/exhaustion", "Test stacked bid/ask imbalances (3+ levels) at displacement candles.",
      "Imbalance ratio 3:1 and 4:1 | After-displacement drift | Placebo times",
      "@tick_features", "M: part of the drive-stack idea", 10, "{SURV} or REJECTED", "{REG}", program="POSEIDON")
MICRO("poseidon_bigprints", "Big-print (block) events", "Study rare large prints (99.5th percentile) as support/resistance.",
      "OF_BLOCK_PCT 99.5 per the prereg | Forward returns after print | Level behaviour at later retests",
      "@tick_features", "L: prior low on NQ", 8, "Verdict row", "{REG}", program="POSEIDON")
MICRO("poseidon_initiative", "Initiative versus responsive activity", "Classify the 5m bars as initiative or responsive from aggressor flow and use as context.",
      "Delta share and range progress | Class stability | LIT outcome by class",
      "@tick_features", "M: relates to R01 and R08", 10, "Class table with n; verdict", "{REG}", program="POSEIDON")
MICRO("poseidon_vpin", "Flow toxicity (VPIN) and volatility", "Test VPIN-style order imbalance in volume buckets for volatility prediction.",
      "Volume buckets of N contracts | Bulk or true classification | Next-bucket realized vol",
      "@tick_features", "M: academic, test not assume", 12, "Predictive power vs realized-vol baseline", "{REG}", program="POSEIDON")
MICRO("poseidon_intensity", "Trade intensity (Hawkes-style) as a state", "Trade-arrival intensity clustering as a volatility/continuation state.",
      "Trades per second series | Self-exciting fit (numpy) | State vs LIT outcome",
      "@tick_features", "L: research curiosity with a clear test", 12, "Verdict row", "{REG}", program="POSEIDON")
MICRO("poseidon_jumps", "Jump detection (bipower variation)", "Separate jumps from diffusion to understand stop-outs and gaps.",
      "Bipower vs realized variance on 1m | Jump days | Share of LIT losses on jump days",
      "@kit", "M: bars-only", 8, "Jump table and LIT overlap", "{REG}", program="POSEIDON")
MICRO("poseidon_spread", "Bid-ask spread regimes", "Use recorded bid/ask to measure spread behaviour by time and event.",
      "Spread distribution by minute-of-day | Widening around releases | Cost implications for entries",
      "@tick_days", "M: a cost model input", 8, "Spread by minute table", "{REG}", program="POSEIDON")
MICRO("poseidon_micro", "Microprice and top-of-book imbalance", "Test microprice from last bid/ask sizes as short-horizon predictor.",
      "Needs bid/ask sizes: check if LE_TickRec.cs records them (it stores bid and ask prices only) | If not, patch spec only | Predictive test",
      "@tick_days", "M: depends on data we may not have", 8, "Written data check; test only if sizes are recorded", "{REG}", status="blocked: bid/ask SIZE is not recorded today (only prices at each trade)", program="POSEIDON")
MICRO("poseidon_footprint_ui", "POSEIDON footprint view (display)", "A per-bar footprint rendering for the cockpit from recorded ticks.",
      "JSON export per day from engine/oflive.py outputs | Canvas renderer | Perf budget check",
      "@tick_features @gfx_budget", "M: shows the data the owner can't see", 16, "Footprint page on a recorded day, render under the perf budget", "tools/web_public/nq/orderflow.html")
MICRO("poseidon_oflive", "Order-flow live health card", "Show tick recorder, side ratio and candidate states in one live card.",
      "engine/oflive.py outputs | Read-only API | Card in NQ page (lead wires)",
      "@tick_days", "M: visibility", 6, "Card renders with PC data; stale flagged", "tools/web_public/nq/orderflow.html")

# --- L2 / MBO roadmap: say plainly what we have ---
MICRO("l2_roadmap", "L2 / MBO recording roadmap (plain statement)", "Write down what we have: no L2 history and no MBO today; engine/depthrec.py is forward only.",
      "Inventory: OHLCV yes, trades partial, bid/ask partial, L2 no, MBO no | Free options available through NinjaTrader depth | State MBO as not available without a paid feed (blocked by 'no paid services')",
      "", "H: sets honest expectations for 10 research programs", 3, "Roadmap page published in docs/omega/ with the have/don't-have table", "docs/omega/RESEARCH_REGISTRY.md", status="done", next="Maintain the table when a feed changes.")
MICRO("l2_record", "L2 depth forward recording on the PC", "Record top-of-book depth snapshots forward so research has data in 6-12 months.",
      "python -m engine.depthrec enable / install (outside 01:50-16:00, flat) | Verify LE_DepthRec.cs compiled (build id) | Nightly summary file written by the depthrec nightly job",
      "", "H: no history can be bought back", 6, "data/depth has >= 20 sessions and the nightly summary exists", "engine/depthrec.py", status="blocked: PC install is the owner's one hands-on step after 16:00 when flat (STATE 12-07 15:00 item)")
MICRO("l2_qa", "L2 recording QA and gaps", "Validate book snapshots (crossed books, stale quotes, gap detection).",
      "Selftest python -m engine.depthrec selftest | Daily QA row | Gap alarm",
      "@l2_record", "M: bad books are worse than none", 8, "QA report per day and an alarm on gaps", "tests/test_book_recorder.py", status="blocked: waits for the first recorded book days")
MICRO("l2_features", "L2 feature set (depth imbalance, pull/stack, queue)", "Define the book features before data exists, so first-day data is already usable.",
      "Feature list: top-5 imbalance, pulled size, stacked size, spread-depth | Pull rate before sweeps (R02, R13) | Spec file new:research/orderflow/DESIGN_book.md",
      "@l2_roadmap", "M: pre-registration discipline", 6, "Spec committed before data is looked at", "research/orderflow/DESIGN_book.md")
MICRO("l2_pull", "Book pull-before-sweep study", "Test whether resting size is pulled before price reaches a level (spoof-like behaviour).",
      "Event study 20 s before sweeps | Placebo times | Note: no MBO to identify orders",
      "@l2_features @l2_qa", "M: needs depth days", 14, "Verdict row with n", "{REG}", status="blocked: needs depth days")
MICRO("mbo_feasibility", "MBO feasibility note", "State plainly that MBO is not available and what would be required.",
      "Check NinjaTrader's feed capabilities | Free MBO options (none known) | Costs listed but nothing bought: hard rule 'no paid services'",
      "@l2_roadmap", "L: avoid false hope", 3, "One page 'MBO not available: what it would take'", "docs/omega/RESEARCH_REGISTRY.md", status="done", next="Re-check only if the owner asks to buy data.")
MICRO("flow_open_print", "Cash-open and close auction prints from ticks", "Look at the 09:30:00 and 16:00 prints and the minute around them.",
      "Extract prints near boundaries | Imbalance proxy | Relation to R17/R18",
      "@tick_days", "M: gives R17/R18 real data", 8, "Table of prints per day", "{REG}")
MICRO("flow_news_ticks", "Tick reaction around Tier-1 releases", "Tick-level reaction function for news (spread, intensity, delta).",
      "Event windows from data/news/events.csv | Spread/intensity paths | Link to R19 stabilization",
      "@tick_days @r19", "M: refines news blackout", 10, "Reaction curves by event type with n", "{REG}")
MICRO("flow_roll_noise", "Roll-seam and contract-switch noise in tick data", "Check ticks around a roll for duplicate/foreign-contract prints.",
      "Run on the Dec roll recording | Detect contract mismatch | Filter rule",
      "@tick_days", "M: avoids silent corruption", 5, "Zero contract-mix rows or a fix", "{REG}")
MICRO("flow_es_ticks", "ES ticks for cross-market flow", "Record ES with the NQ ticks for lead-lag in flow.",
      "tickrec ES root (supported in engine/tickrec.py) | Cross-correlation of delta | Disk budget",
      "@tick_retention", "L: disk cost", 6, "ES days recorded and a lead-lag table", "{REG}")
MICRO("flow_micro_lit", "LIT sweep in tick time", "Re-detect LIT sweeps in tick time and compare to 5m bar detection.",
      "Tick-time extreme and level touch | Timing difference | Impact on R14 latency",
      "@tick_features", "M: finds what 5m aggregation hides", 10, "Difference table", "{REG}")
MICRO("flow_absorb_live", "Live absorption flag in paper", "Run R01's definition live on paper as a read-only flag next to LIT.",
      "Compute at the sweep extreme in engine/lit_live.py is OFF-limits: read ticks in a separate engine/of_paper.py path | Log flag | No effect on orders",
      "@r01", "M: forward evidence without risk", 10, "30+ sweeps logged with outcome", "{REG}", status="blocked: waits for R01 definitions to be frozen")
MICRO("flow_summary_nightly", "Nightly order-flow day summary", "A one-screen summary per recorded day (delta, volume nodes, big prints).",
      "engine/ofsum.py and engine/ofpack.py extension | JSON per day | Public-safe aggregates only",
      "@tick_days", "M: makes the data visible", 6, "Summary file per day for 14 days", "engine/ofsum.py")
MICRO("flow_fill_attrib", "Per-trade tick attribution of LIT stops", "For each LIT stop-out, what did the tape do in the final minute?",
      "Tick window before stop | Absorption/continuation labels | Link to AUTOPSY",
      "@tick_features @autopsy", "M: explains the 71% never reach +0.5R", 10, "Stop-out tape cards for all tick-day losses", "{REG}")
MICRO("flow_cost_model", "Tick-based cost model proposal", "Replace the flat 1 tick/side with a time- and vol-dependent cost curve.",
      "Fit slippage vs spread/ATR using recorded days | Compare to the flat model in engine/costs.py | Proposal only; no change to costs in live files",
      "@r37 @poseidon_spread", "H: every backtest result depends on cost", 10, "Cost curve with out-of-sample error", "{REG}")
MICRO("flow_sanity", "Order-flow sanity battery", "A fixed battery of checks that flags look-ahead and side-label leakage in any OF study.",
      "Time-shifted features test | Side shuffle test | Delta leakage from the same bar | Add to research/orderflow/battery_results.json workflow",
      "@kit", "H: OF studies leak easily", 8, "Battery runs in CI-like script on any OF study", "research/orderflow/battery_results.json")

# ============================ AI: AI / adaptive research (1,200 h) ============================
# Rule for every model here: research / paper only until it clears the LIT change protocol; a model never sits in the trade path on its own.
AI("ml_leakage", "Leakage guard for every model", "One function that refuses a feature built from information not known at signal time.",
   "Feature timestamps vs signal time (the kit convention: time = when the signal is KNOWN) | Time-shift test (shift features +1 bar must change results) | Wire into new:research/kit/guard.py and tools/lookahead_audit.py",
   "@kit", "H: the single most common way research lies", 12, "Guard fails a synthetic leaky feature and passes a clean one (test)", "new tests/test_research_guard.py")
AI("ml_purged_cv", "Purged k-fold CV with embargo", "Library function for purged, embargoed cross validation on overlapping trade labels.",
   "Implement purge + embargo (Lopez de Prado style; cite Bailey/Lopez de Prado only for DSR) in new:research/kit/cv.py | Tests with overlapping-label synthetic data | Use in all AI models below",
   "@kit", "H: required by the research integrity standard", 14, "CV leaks nothing on the synthetic overlap test; docs in research/kit/README.md", "new tests/test_research_cv.py")
AI("ml_walkforward", "Walk-forward harness", "Expanding-window walk-forward with a fixed protocol and logging of every refit.",
   "new:research/kit/walkforward.py | Refit schedule monthly | Log refit dates and params to experiments.jsonl | Compare to tools/lit_walkforward.py",
   "@ml_purged_cv", "H: only honest way to estimate a model's live behaviour", 14, "Harness reproduces lit_walkforward numbers within rounding on LIT", "tools/lit_walkforward.py")
AI("ml_labels", "Label library (triple barrier on our stop/target)", "Labels that match what the bot actually does: first of stop, target, time.",
   "Barrier labels from sim.simulate outputs | Meta label wrapper | Sample weights by uniqueness",
   "@kit", "M: labels decide what a model learns", 10, "Labels reproduce the live-replay trade R exactly on LIT", "research/kit/sim.py")
AI("ml_features", "Daily and trade feature store", "A versioned table of pre-trade features, so every study and model uses the same numbers.",
   "Define ~40 features (levels, vol, time, news, ES, VIX, gamma) | Build daily parquet with a feature hash | Doc new:docs/omega/FEATURE_STORE.md",
   "@ml_leakage", "H: ends feature re-implementation", 20, "Store builds for 2021-26 with a hash; leakage guard passes", "research/kit/bars.py")
AI("ml_interpret", "Model interpretation kit", "Permutation importance and partial dependence for every candidate model.",
   "Permutation importance on out-of-fold | PDP for the top 5 | Simple-language summary for the owner",
   "@ml_features", "M: the owner can only trust what he can follow", 8, "Report format with plain-words section", "{REG}")
AI("ml_shrink", "Small-data methods (shrinkage and priors)", "Use Bayesian shrinkage because we have ~100 trades per half.",
   "Hierarchical shrinkage for cell effects | Compare with raw cell means | Extend research/kit/bayes.py",
   "@kit", "H: n is tiny, shrinkage is the right default", 12, "Shrinkage estimator beats raw means in a held-out cell prediction", "research/kit/bayes.py")
AI("r26", "MAE prediction model", "Predict first-15-minute adverse excursion pre-trade (R26).",
   "Labels from live replay | Gradient model with purged CV | Baseline: stop distance | Calibrate via ORACLE",
   "@ml_features @ml_labels @ml_walkforward", "M: could size down predicted-bad trades", 16, "OOF AUC/R2 above baseline outside block-bootstrap noise or REJECTED", "{REG}", program="R26")
AI("r27", "MFE prediction and target selection", "Predict reach of 3R/8R pre-trade and pick target policy (R27).",
   "Labels P(3R), P(8R) | Policy simulator | Compare to single-target baseline net $",
   "@ml_features @ml_labels @ml_walkforward", "M: tied to R25", 16, "Policy net $ above baseline in both halves or REJECTED", "{REG}", program="R27")
AI("r29", "Abstention model (reject option)", "A model whose answer includes 'do not trade' (R29).",
   "Uncertainty from ensemble spread | Coverage vs net $ curve | Compare to prior LIT filters | Owner-readable one-line rule",
   "@janus_ens @oracle_cal", "H: trade less, lose less, the owner's constraint is 2-4 a week", 18, "Net $ per available day above baseline at >= 2 trades/week in H2 and 2021-25", "{REG}", program="R29")
AI("r30", "Regime transition warning", "Warn before trend/rotation/shock changes (R30).",
   "HMM + change-point on daily features | Lead time and false alarms | Placebo dates",
   "@morph_labels", "M: warnings are only useful if early", 16, "Lead time beats placebo; alarms <= 6/month or REJECTED", "{REG}", program="R30")
AI("r38", "Memory decay and optimal half-life", "Find the weighting half-life for expectancy forecasts (R38).",
   "Exp-weighted estimators 1/3/6/12 months | Expanding-window forecast error | Compare to equal weight",
   "@kit", "M: how fast to forget", 10, "Best half-life with CI or equal weight kept", "{REG}", program="R38")
AI("r40", "Unknown-state detector", "Flag days unlike anything in 2021-26 (R40), the base of SENTINEL.",
   "Features from the store | Isolation forest + Mahalanobis | LIT/ATLAS outcome on flagged vs unflagged days | Flag rate < 10%",
   "@ml_features", "H: the owner's worst case is a market the bots never saw", 14, "Flagged days worse than unflagged with CI or REJECTED", "{REG}", program="R40")

# --- HELIX: strategy genetics ---
AI("helix_genome", "HELIX genome for rule parameters", "Encode LIT-like rules as genomes (levels used, thresholds, windows, stop and target rule).",
   "Grammar of allowed rules from engine/lit.py parameters | Genome to config JSON (no code generation) | Valid-genome tests",
   "@kit", "M: automates search the right way (structured)", 14, "Genome round-trips to a lit-compatible config and runs in sim", "engine/lit.py")
AI("helix_fitness", "HELIX fitness with overfit penalty", "Fitness = net $ on H1 minus a deflated-Sharpe penalty for the number of genomes tried.",
   "Use research/kit/stats.py deflated_sharpe | Count every genome toward n_variants | Never touch H2 or 2021-25 in the search",
   "@helix_genome", "H: otherwise genetics is a p-hacking machine", 10, "Fitness uses the honest count; test shows penalty grows with population size", "research/kit/stats.py")
AI("helix_islands", "HELIX island populations and novelty", "Several isolated populations plus a novelty bonus to avoid converging on one fit.",
   "Island model | Novelty by trade-set distance | Cap compute per night",
   "@helix_fitness", "M: diversity", 12, "Run completes inside the compute cap and logs lineage", "{REG}")
AI("helix_lineage", "HELIX lineage and registry", "Every genome that mattered gets a registry row with parents.",
   "Schema in research/registry/SCHEMA.md | Lineage graph | Dead-end pruning",
   "@helix_islands", "M: auditability", 6, "Lineage table reproduces any survivor from seed", "research/registry/SCHEMA.md")
AI("helix_holdout", "HELIX untouched-holdout discipline", "A sealed holdout: dates the search never sees until a single final look.",
   "Seal 2026 Jul-Dec 4 and 2021-25 per CLAUDE.md protocol | One look per candidate | Log looks",
   "@helix_fitness", "H: protocol requirement", 4, "Looks logged; zero holdout reads during search (test)", "{REG}")
AI("helix_run1", "HELIX first run: LIT-neighbour search", "Run a bounded search around the live LIT config and report whether anything survives.",
   "Population 60, 20 generations | {PROTO} | Holm/DSR with all genomes counted",
   "@helix_holdout @helix_lineage", "M: expected result: nothing survives (50+ prior hunts)", 12, "{SURV} or REJECTED family row", "{REG}", program="HELIX")

# --- MORPHEUS: regimes ---
AI("morph_labels", "MORPHEUS regime ground-truth labels", "A labelled history of trend / rotation / shock days to evaluate any regime model.",
   "Labels from realized range, trend efficiency, VIX change | Fix thresholds before modelling | Store with the feature hash",
   "@ml_features", "H: no regime model is testable without labels", 10, "Label file for 2021-26 with class counts and a definition doc", "{REG}", program="MORPHEUS")
AI("morph_hmm", "MORPHEUS HMM regimes", "Fit a hidden Markov model and compare to labels.",
   "3-state Gaussian HMM (numpy/sklearn if present) | Agreement with labels | Persistence times",
   "@morph_labels", "M: baseline model", 12, "Agreement table and persistence stats", "{REG}", program="MORPHEUS")
AI("morph_perf", "MORPHEUS regime-conditional LIT/ATLAS performance", "Table of LIT/ATLAS net R by regime.",
   "Join trades to labels | Net R and DD by regime | Link to the VIX-regime table",
   "@morph_labels", "H: shows which regimes pay", 8, "4-period table", "{REG}", program="MORPHEUS")
AI("morph_intermarket", "MORPHEUS recheck of the 12-02 intermarket brain", "The 12-02 regime brain lost to always-rotation (52% vs 56%); retest with better labels.",
   "Read research/intermarket-2026-12-02/RESULT.md | Re-run features with the new labels | Verdict",
   "@morph_labels", "M: prior result negative, needs honest second look", 10, "Verdict row vs always-rotation baseline", "{REG}", program="MORPHEUS")
AI("morph_live", "MORPHEUS live regime card (display only)", "Show the current regime and its confidence in the cockpit.",
   "JSON from the nightly job | Read-only | Card spec for the lead",
   "@morph_hmm", "L: display", 6, "Nightly file + card spec", "{REG}", program="MORPHEUS")

# --- ECHO: analogs ---
AI("echo_knn", "ECHO analog retrieval (k nearest days)", "Find past days most similar to today in structure and context.",
   "Feature vectors from the store | Distance metric choice | kNN with time-decay | Outcome distribution of analogs",
   "@ml_features", "M: intuitive for the owner", 12, "Retrieval returns analogs with outcome distribution for any date", "{REG}", program="ECHO")
AI("echo_quality", "ECHO analog quality test", "Do analogs predict better than random days?",
   "Prediction of next-session range and direction | Compare to random-draw null | Block bootstrap",
   "@echo_knn", "H: otherwise it is storytelling", 8, "Skill score with CI or REJECTED", "{REG}", program="ECHO")
AI("echo_metric", "ECHO metric learning vs hand features", "Check if a learned metric beats Euclidean on the feature set.",
   "Large-margin or simple linear metric | Same test as echo_quality",
   "@echo_quality", "L: second-order", 8, "Comparison table", "{REG}", program="ECHO")
AI("echo_card", "ECHO 'days like today' card", "A card with the 5 closest days and what happened next.",
   "Static JSON for the site | Honest caveats text | No claim beyond skill score",
   "@echo_quality", "M: UI value only if skill is real", 6, "Card renders; hidden if skill score fails", "{REG}", program="ECHO")

# --- PROMETHEUS: the brain ---
AI("prom_audit", "PROMETHEUS brain audit", "Inventory what engine/brain.py, brain_feed.py, wsbrain.py and mind.py actually compute and who consumes it.",
   "Read engine/brain.py, engine/brain_feed.py, engine/wsbrain.py, engine/mind.py | Map outputs to site pages | Tag live-vs-display (tools/module_tags.json)",
   "", "H: the brain is a pile of modules, one map needed", 8, "One table of brain outputs and consumers", "docs/ENGINE_MAP.md", program="PROMETHEUS")
AI("prom_registry", "PROMETHEUS model registry service", "A tiny registry of every model, its data hash, metrics and status.",
   "Schema in docs/omega/MODEL_REGISTRY.md | new:research/registry/models.jsonl | Check tool new:tools/omega/model_check.py",
   "@prom_audit", "H: no model currently has a record", 10, "Registry file with the existing models filled in", "docs/omega/MODEL_REGISTRY.md", program="PROMETHEUS")
AI("prom_labels", "PROMETHEUS Market Brain labels pre-registered test", "Run the 12-07 pre-registered labels (rates, dollar, risk-off, small caps, thin book) when data exist.",
   "research/handoff/2026-12-07/wsbrain/PREREG.md | Run after tick/book days exist | Verdict",
   "@l2_record", "M: pre-registered", 8, "Verdict row", "{REG}", status="blocked: needs wsbrain data days (order book + Wall Street pack, owner setup 12-07)", program="PROMETHEUS")
AI("prom_xray", "PROMETHEUS xray explanations", "Make every brain output carry a one-sentence reason.",
   "engine/brain_xray.py outputs | Reason-code standard | Show in cockpit",
   "@prom_audit", "M: owner trust", 8, "Every brain card has a reason string", "engine/brain_xray.py", program="PROMETHEUS")
AI("prom_latency", "PROMETHEUS latency and cost budget", "Measure brain compute time and keep it off the trade path.",
   "Time every brain job on the PC and cloud | Budget per job | Alarm in tools/pc_doctor.py",
   "@prom_audit", "M: PC is slow shared machine", 6, "Per-job time table; none on the live path", "tools/pc_doctor.py", program="PROMETHEUS")
AI("prom_feed", "PROMETHEUS feed freshness", "Brain feed age appears in the freshness SLA.",
   "Check engine/brain_feed.py output files in tools/freshness.py SLA table | Add missing rows | Test",
   "@prom_audit", "M: stale brain looks current", 4, "SLA rows for every brain file", "tools/freshness.py", program="PROMETHEUS")
AI("prom_safety", "PROMETHEUS safety contract", "A written, tested rule: no brain output can change an order.",
   "Static check that live modules never import brain modules (tools/module_map.py closure) | Test | Add to production boundaries",
   "@prom_audit", "H: the brain must never become a hidden live input", 4, "Test fails if a live-tagged module imports brain code", "tools/module_map.py", program="PROMETHEUS")

# --- ORACLE: calibrated probability ---
AI("oracle_cal", "ORACLE calibration library", "Platt/isotonic calibration and reliability metrics for any P(win) model.",
   "new:research/kit/calib.py | Brier, log loss, ECE | Reliability plot data | Tests on synthetic miscalibration",
   "@ml_purged_cv", "H: probabilities are only useful if calibrated", 10, "Library detects and fixes synthetic overconfidence", "new tests/test_research_calib.py", program="ORACLE")
AI("oracle_edge", "ORACLE calibration of the edge tracker", "Check that research/kit/bayes.py P(edge > 0) is calibrated against forward results.",
   "Simulate known-edge/no-edge streams | Coverage of posterior intervals | Compare to decay.py alarms",
   "@oracle_cal", "H: existing tracker output is shown to the owner", 8, "Coverage near nominal; document limits", "research/kit/bayes.py", program="ORACLE")
AI("oracle_trade", "ORACLE per-trade probability card", "Show P(win) and P(reach target) before a trade, with a calibration badge.",
   "Model from AI r26/r27 | Calibration badge | Honest 'no model' state if untrusted",
   "@oracle_cal @r27", "M: owner likes numbers, only if true", 10, "Card renders for trade-day; hidden when calibration fails", "{REG}", program="ORACLE")
AI("oracle_conformal", "ORACLE conformal prediction intervals", "Distribution-free intervals for daily range and MAE.",
   "Split-conformal on daily range | Coverage on held-out half | Use for VIX-band target sanity",
   "@oracle_cal", "M: honest uncertainty", 8, "Coverage within 3 points of nominal", "{REG}", program="ORACLE")
AI("oracle_day", "ORACLE 'trade today?' daily probability", "A calibrated daily probability that the day contains a LIT-quality setup.",
   "Features known at 18:00 ET | Calibrated model | Brier vs base rate",
   "@ml_features @oracle_cal", "M: planning aid", 10, "Brier skill > 0 out of sample or REJECTED", "{REG}", program="ORACLE")
AI("oracle_overconf", "ORACLE overconfidence audit of existing numbers", "Check every probability the site shows (pass %, P(edge>0), win %) against its backtest.",
   "List probabilities shown in apps (tools/numbers_audit.py) | Compare claim to realized | Fix or label",
   "", "H: wrong numbers already cost trust", 8, "Audit table; mismatches fixed or labelled", "tools/numbers_audit.py", program="ORACLE")

# --- JANUS: multi-model ---
AI("janus_ens", "JANUS ensemble framework", "Combine several simple models and measure disagreement.",
   "Logistic, small tree, kNN | Stacking with purged CV | Disagreement as uncertainty",
   "@ml_purged_cv @ml_features", "M: base for abstention", 14, "Ensemble beats best single model OOF or is dropped", "{REG}", program="JANUS")
AI("janus_div", "JANUS diversity measurement", "Measure whether models make different errors.",
   "Error correlation | Effective number of models | Prune",
   "@janus_ens", "L: hygiene", 6, "Correlation matrix per run", "{REG}", program="JANUS")
AI("janus_cards", "JANUS model cards", "A one-page card per model: data, period, metrics, failure modes.",
   "Template in docs/omega/MODEL_REGISTRY.md | Fill for every model | Link to registry row",
   "@prom_registry", "M: governance", 6, "Cards exist for all registry models", "docs/omega/MODEL_REGISTRY.md", program="JANUS")
AI("janus_simple", "JANUS simple-baseline rule", "Every model must beat a one-line baseline, else it is dropped.",
   "Define baselines (always LIT, stop-distance only, prior-day) | Auto-compare in the harness | Fail loudly",
   "@ml_walkforward", "H: keeps complexity honest", 4, "Harness prints baseline comparison for every run", "{REG}", program="JANUS")
AI("janus_meta", "JANUS meta-label redo with the kit", "Re-test meta-labeling on LIT/ATLAS (12-07 ml B1/B2 rejected) only with new features.",
   "Read research/handoff/2026-12-07/quant/ml.md | New features only | Pre-register",
   "@ml_features", "L: rejected once", 8, "{SURV} or REJECTED", "{REG}", program="JANUS")
AI("janus_feature_select", "JANUS feature selection with false-discovery control", "Choose features with BH-FDR on stability across periods.",
   "Stability selection | BH-FDR on univariate tests | Report discarded features",
   "@ml_features", "M: stops accidental features", 8, "Selection report with FDR level", "{REG}", program="JANUS")

# --- SENTINEL: out-of-distribution / unknown state ---
AI("sent_features", "SENTINEL feature distribution monitor", "Daily check that today's features lie inside the training distribution.",
   "Per-feature z and population drift (PSI) | Joint Mahalanobis | Nightly job",
   "@r40", "H: first line of defence", 8, "Nightly file with flag and top contributing features", "{REG}", program="SENTINEL")
AI("sent_market", "SENTINEL market-state anomalies (bars only)", "Flags: gap size, range vs history, volume spikes.",
   "Robust z-scores | Thresholds from 2021-26 | Test on known stress days",
   "@sent_features", "M: cheap", 6, "Known stress days flagged, false rate < 5%", "{REG}", program="SENTINEL")
AI("sent_action", "SENTINEL action ladder (alert only)", "Define what a flag may do: alert only, never trade.",
   "Alert levels | Message through engine/alert_map.py ladder (lead wires) | No order effect",
   "@sent_features", "H: boundaries", 4, "Ladder doc and test that flags cannot reach order code", "docs/omega/PRODUCTION_BOUNDARIES.md", program="SENTINEL")
AI("sent_model_drift", "SENTINEL model drift", "Detect when a model's inputs or outputs drift.",
   "PSI of outputs | CUSUM on residuals (research/kit/decay.py) | Retrain trigger",
   "@prom_registry", "M: governance", 8, "Drift alarm in synthetic test", "research/kit/decay.py", program="SENTINEL")
AI("sent_nodata", "SENTINEL data-quality sentinel", "Detect broken data (frozen bars, duplicate rows, price jumps) before it reaches a model.",
   "Checks on bars | Link to tools/data_check.py and tools/data_health.py | Alarm",
   "", "H: bad data poisons everything", 8, "Seeded bad data caught", "tools/data_check.py", program="SENTINEL")

# --- EVOLUTION: the learning loop ---
AI("evo_audit", "EVOLUTION nightly loop audit", "Review engine/learn_loop.py and research/learn_queue.json after 10 silent failed nights.",
   "Read docs/LEARN_LOOP.md | List failure modes (KeyError usd_month, ntfy 429) | Add heartbeat and SHIPPED / NOT SHIPPED report",
   "", "H: the loop failed silently for 10 nights", 8, "14 consecutive nights with a shipped or not-shipped report", "engine/learn_loop.py", status="in_progress", next="Check the last 14 nightly reports and list any NOT SHIPPED.", program="EVOLUTION")
AI("evo_queue", "EVOLUTION hypothesis queue discipline", "Queue only falsifiable, pre-registered hypotheses with a data check.",
   "Schema for queue rows (hypothesis, data, test, failure) | Reject rows without failure criteria | Link to the registry",
   "@evo_audit", "H: keeps the loop honest", 8, "Queue rows validate; bad rows are rejected with a message", "research/learn_queue.json", program="EVOLUTION")
AI("evo_auto", "EVOLUTION automated kit run per queue row", "A queue row runs the kit and writes the registry row with no human.",
   "Row to signal spec | sim + stats.verdict | Registry row | Report file",
   "@evo_queue @kit", "H: scale", 20, "A seed row runs end to end overnight", "research/kit/stats.py", program="EVOLUTION")
AI("evo_budget", "EVOLUTION compute and variant budget", "Count variants globally so deflated Sharpe uses the honest number.",
   "Global variant counter in the registry | Per-family caps | Report",
   "@evo_auto", "H: multiple-testing control", 6, "Global n_variants reported with each verdict", "research/registry/experiments.jsonl", program="EVOLUTION")
AI("evo_gates", "EVOLUTION human gates", "List exactly which loop outputs need the owner (live money, strategy yes/no).",
   "Gate list in docs/omega/PRODUCTION_BOUNDARIES.md | Loop cannot cross a gate | Test",
   "@evo_audit", "H: keeps paper-only rule", 4, "Test proves the loop cannot edit live_model files", "docs/omega/PRODUCTION_BOUNDARIES.md", program="EVOLUTION")
AI("evo_kpi", "EVOLUTION loop KPIs", "Hypotheses/week, rejection rate, time to verdict.",
   "Compute from registry | Weekly line in STATE | Plot data for the cockpit",
   "@evo_auto", "L: visibility", 4, "KPI file written weekly", "research/registry/experiments.jsonl", program="EVOLUTION")
AI("evo_ideamill", "EVOLUTION retire or fold ideamill", "tools/ideamill.py rejected 56,160 ideas; decide whether it still earns compute.",
   "Read STATE 11-24 ideamill result | Cost per night | Fold the useful generators into HELIX",
   "@helix_genome", "M: compute", 6, "Decision and the cron change", "tools/ideamill.py", program="EVOLUTION")

# --- adaptive research (general) ---
AI("ab_sizing_bandit", "Contextual bandit for sizing (research only)", "Test if a bandit can set size multipliers within eval rules better than fixed room_f 0.4.",
   "Safe action set: sizes inside owner-approved bounds | Offline policy evaluation on replay | Compare with the approved sizing",
   "@kit", "M: the owner approved only specific sizing", 14, "Policy value with CI vs approved sizing; no live change", "{REG}")
AI("ab_online_bayes", "Online Bayesian edge update in production reports", "Feed the daily report with the research/kit/bayes.py posterior.",
   "Nightly update from trades.json | P(edge>0) with calibration note | Display only | Update tools/web_public/edge_chip.js wording to use the posterior and as-of",
   "@oracle_edge", "M: replaces ad-hoc 'edge GREEN'", 8, "Nightly file exists; matches tests/test_bayes_edge.py", "tests/test_bayes_edge.py")
AI("ab_changepoint", "Change-point detection on strategy P&L", "Bayesian online change-point detection as a complement to SPRT/CUSUM.",
   "BOCPD implementation | Compare detection delay with research/kit/decay.py | False alarm rate",
   "@atlas_decay_watch", "M: LIT slump is the live case", 10, "Delay/false alarm table", "research/kit/decay.py")
AI("ab_causal", "Causal check on filters (confounding)", "Check whether a filter works through a confound (VIX level, stop size).",
   "Partial dependence, matching on VIX and stop distance | Compare effect before/after matching",
   "@ml_features", "M: stops fake edges", 10, "Matched-effect table per studied filter", "{REG}")
AI("ab_llm_guard", "LLM-assisted research guardrails", "Rules for AI-written studies: pre-registration, no number from memory, kit only.",
   "Checklist in docs/omega/SESSION_HANDOFF.md | tools/chatgpt_guard.py pattern | Review hook idea (lead decides)",
   "", "H: most research here is done by AI sessions", 4, "Checklist linked from every research prompt", "docs/omega/SESSION_HANDOFF.md")
AI("ab_nightly_brief", "Nightly research brief", "One page each morning: what ran, what died, what is pre-registered next.",
   "Read the registry diff | 10 lines max | Place on the Omega page",
   "@evo_audit", "M: owner reads on a phone", 6, "Brief generated for 7 days in a row", "{REG}")
AI("ab_symbolic", "Symbolic rule extraction from winners", "Fit small decision trees to find human-readable rule candidates (pre-registered splits).",
   "Depth <= 3 trees on pre-trade features | Pre-register splits on 2026 H1 | Check H2",
   "@ml_features", "M: readable rules", 10, "Tree rules checked on H2 and 2021-25", "{REG}")
AI("ab_fewshot_regime_text", "Event text features (news headlines) feasibility", "Check if any free structured text source can feed a news-stabilization model.",
   "List free sources (no paid services) | Latency | Value over calendar-only",
   "@r19", "L: low prior, strict data limits", 4, "Feasibility note", "{REG}", status="blocked: only an economic calendar exists in data/news; no free headline source verified")

# ============================ GFX: graphics / HUD / interface (1,200 h) ============================
# State on 2026-12-08: the shared kit (omega/kit.css + kit.js) and 22 artworks (omega/art, 44 webp files) are in the repo; the Omega screens listed below are
# being built on other branches (landing about 05:00 ET) and are therefore in_progress. The lead flips them to done at landing where the evidence exists.
# --- design system and shared kit ---
GFX("ds_kit", "Shared Omega kit (kit.css + kit.js + display font)", "One stylesheet and one ES module that every Omega page loads: tokens, scene painter, top bar, bottom nav, number formatters, freshness chip, bottom sheet.",
    "Keep tools/web_public/omega/kit.css (15 KB) and kit.js (14 KB) as the only shared UI code; pages add their own CSS in their own file | Document every exported function (boot, scene, topbar, nav, fmt, fresh, sheet, getJSON) with one example in docs/omega/DESIGN_SYSTEM.md | Add the kit files to the offline cache list handed to the lead for sw.js",
    "", "H: every other screen depends on it", 24,
    "kit.css <= 20 KB and kit.js <= 20 KB (checked by tools/phone_budget.py); every export has an example in DESIGN_SYSTEM.md; 0 console errors loading the kit on an empty page at 393x852",
    "tools/web_public/omega/kit.css and tools/web_public/omega/kit.js (shipped 2026-12-08, merged from branch omega)", status="done",
    next="Open tools/web_public/omega/kit.js and write the missing export examples into docs/omega/DESIGN_SYSTEM.md")
GFX("ds_tokens", "Omega design tokens", "The eight palette tokens (bg #07060B, bg2 #100C17, violet #9D59EE, gold #F1C14B, mint #77DB89, red #F26A79, text #F4F1F8, text2 #A49BAF) exist once, in the kit.",
    "Check that the :root block of tools/web_public/omega/kit.css defines all eight owner tokens with the exact hex values in docs/omega/DESIGN_SYSTEM.md | Write a 20-line test that parses kit.css and fails if any token differs from DESIGN_SYSTEM.md | Map the tokens to the older --ag-* names in tools/web_public/olympus/agora.css only where an old page shares a sheet",
    "@ds_kit", "H: one palette, no drift between pages", 4,
    "Token test passes; 0 hex values on Omega pages outside the token list (grep over tools/web_public/omega/*.html finds none)",
    "tools/web_public/omega/kit.css", status="done", next="Run: grep -n 'F1C14B\\|9D59EE' tools/web_public/omega/kit.css")
GFX("ds_modes", "Immersive and Terminal modes", "Two modes on the same data: Immersive (art, motion) and Terminal (flat, dense, fast). Remembered per viewer; every page honours both.",
    "Verify kit.js mode()/setMode() persist the choice in localStorage inside try/catch and set the same attribute on every page | Terminal must load zero images and run zero animation: add a test that opens each Omega page with Terminal set and asserts 0 requests to /omega/art/ | Record the Terminal layout rules (single column, table rows, 44 px targets) in DESIGN_SYSTEM.md",
    "@ds_kit", "H: the owner wants both looks, and Terminal is the fallback on a weak phone", 10,
    "On each of the 12 Omega pages Terminal mode issues 0 art requests and 0 running CSS animations; switching modes keeps scroll position; works with localStorage blocked",
    "tools/web_public/omega/kit.js (mode, setMode)", status="in_progress", next="Open tools/web_public/omega/kit.js, read mode() and setMode(), then write the zero-art-request test with tests/browser_kit.py")
GFX("ds_contrast", "Contrast proof for text over art", "Prove every text and background pair on Omega pages meets 4.5:1, including text over the painted backgrounds with the kit scrim.",
    "Compute ratios for the 8 tokens against bg and bg2 and list them in DESIGN_SYSTEM.md | Sample the scrimmed art at the 5 text zones of each bg-* world (top, upper third, middle, lower third, bottom) at 430 px and compute the ratio of text color against the sampled luminance | Run python tools/a11y_sweep.py on the Omega pages and fix the scrim stops in kit.css, not the pages",
    "@ds_kit", "H: legibility on a phone in sunlight", 10,
    "Every text/background pair >= 4.5:1 (3:1 for 18 px+ headings); 10 worlds x 5 zones table in DESIGN_SYSTEM.md has 0 failing cells; a11y_sweep exits 0",
    "docs/OLYMPUS_A11Y.md (method), results to be recorded in docs/omega/DESIGN_SYSTEM.md", next="Run: python tools/a11y_sweep.py and note which Omega pages it already covers")
GFX("ds_type", "Type scale and tabular numerals", "Cinzel display font for headings, system UI font for text, and tabular numerals for every number so digits never jitter.",
    "Check the .o-num rule and font-feature-settings in kit.css cover every number class used by the pages (grep class names in tools/web_public/omega/*.html) | Define the 6-step scale for a 393 px width in DESIGN_SYSTEM.md | Test that a number changing from 9,999 to 10,000 does not move neighbouring elements by more than 0 px",
    "@ds_kit", "M: stable numbers look professional and prevent misreads", 6,
    "Digit-jitter test: 0 px layout shift on a ticking number over 200 updates; every money value on Omega pages carries the tabular class",
    "tools/web_public/omega/kit.css (.o-num), tools/web_public/omega/cinzel.woff2", status="in_progress", next="Run: grep -c 'o-num' tools/web_public/omega/kit.css")
GFX("ds_materials", "Material library: marble, brushed gold, smoked glass, crystal", "Four reusable materials, cheap enough for a phone, so panels look like one product.",
    "Build each material from CSS gradients plus at most one 64 px noise tile, reusing tools/web_public/olympus/materials.js ideas where they fit | Express the crystal edge as a 1 px border with a gradient mask, no SVG filter on the lite tier | Show all four on the shared kit page with the measured paint cost per material",
    "@ds_kit", "M: the owner asked for these four materials by name", 12,
    "Four materials render on one test page; paint time per panel <= 4 ms on the 4x-throttled CPU profile; each has a solid fallback when backdrop-filter is unsupported",
    "tools/web_public/olympus/materials.js (prior art)", next="Open tools/web_public/olympus/materials.js and list which of the four materials already exist")
GFX("ds_motion", "Motion rules and reduced motion", "Animation only where it carries meaning, with one timing set and a reduced-motion path.",
    "Write the duration and easing set (the kit uses cubic-bezier(.2,.7,.2,1)) and the 3 allowed uses of motion (state change, data arrival, scene ambience) in DESIGN_SYSTEM.md | Make kit.css stop all keyframes and the mote canvas under prefers-reduced-motion | Align the full/lite/off tiers with tools/web_public/olympus/perf.js and test each",
    "@ds_kit", "M: calm UI, battery, accessibility", 6,
    "With prefers-reduced-motion on, 0 running animations on each Omega page (getAnimations().length == 0); the 3 tiers each have a tested rule",
    "docs/OLYMPUS_FX.md (prior rules)", next="Open tools/web_public/omega/kit.css and search for @keyframes and prefers-reduced-motion")
GFX("ds_kitpage", "Living kit page", "A page that renders every token and component as drawn, doubling as the visual regression target.",
    "Create new:tools/web_public/omega/kit.html listing tokens, the four materials, and each HUD component in all states | Add a component to the page in the same commit that adds it to kit.css | Screenshot it at 393x852 and 360x740",
    "@ds_kit @ds_materials", "M: one place to check the look", 8,
    "kit.html shows 8 tokens, 4 materials and every HUD component in default, loading, empty and error states; screenshot diff vs baseline <= 0.5%",
    "tools/web_public/olympus/kit.html (the Olympus equivalent)", next="Open tools/web_public/olympus/kit.html and copy its structure into new:tools/web_public/omega/kit.html")
GFX("ds_icons", "Icon set and glyph policy", "A consistent stroke icon set that reads at 24 px on dark glass.",
    "List the 7 icons in kit.js ICON and the extra icons the pages need | Fix one spec: 24 px grid, 1.6 px stroke, round caps, currentColor | Generate a sprite with tools/make_olympus_icons.py conventions and add 'new:tools/web_public/omega/icons.svg'",
    "@ds_kit", "L: polish, but inconsistent icons are the first thing that looks cheap", 6,
    "Sprite holds the 7 kit icons plus every icon used on the 12 pages (at least 24); 0 icons drawn with a different stroke width (checked by a grep test)",
    "tools/web_public/omega/kit.js (ICON table)", next="Open tools/web_public/omega/kit.js and list the ICON keys")
GFX("ds_grid", "Mobile grid 393x852", "Layout rules: 16 px gutter, safe areas, 44 px targets, thumb zones.",
    "Document the grid, the 64 px bottom nav and safe-area use (env(safe-area-inset-*)) from kit.css | Run tools/phone_fit_audit.py over every Omega page at 393x852 and 360x740 | Fix overflow in the page CSS and re-run",
    "@ds_kit", "H: the owner uses a phone only", 6,
    "0 pages with horizontal scroll at 393x852 and 360x740; 0 tap targets under 44 px on primary actions (tools/phone_fit_audit.py exits 0)",
    "tools/phone_fit_audit.py", next="Run: python tools/phone_fit_audit.py and read the Omega rows")
# --- HUD components ---
GFX("hud_number", "Number tile with as-of and stale state", "A live number with its delta, source time and a stale state, used by every screen.",
    "Build the tile on fmt.* and fresh() from kit.js: value, delta, as-of chip from the published timestamp | Define the three states (live under the SLA, aging, stale or no data) with the SLA taken from tools/freshness.py | Add it to the kit page with all states",
    "@ds_kit", "H: stale numbers are the main trust failure", 6,
    "A tile whose source is 10 minutes old shows aging, 60 minutes old shows stale (test with fixed timestamps); never shows a number without an as-of",
    "tools/web_public/olympus/asof.js (prior art), tools/web_public/omega/kit.js (fresh)", status="in_progress", next="Open tools/web_public/omega/kit.js and read fresh()")
GFX("hud_gauge", "Gauge and room bar", "Loss room, profit to target and daily limits as arcs or bars.",
    "Implement an SVG arc and a linear bar from one function taking value, floor and cap | Color mint/gold/red only on thresholds from the account rules in docs/ACCOUNT_RULES.md, never decoratively | Add an aria-label with the plain sentence ('$1,240 of $2,000 loss room left')",
    "@ds_kit", "H: account safety is the main thing the cockpit shows", 6,
    "Gauge renders correctly at 0, 50 and 100 percent and at a negative value; label text matches the number to the dollar in a test",
    "docs/omega/DESIGN_SYSTEM.md", next="Open docs/ACCOUNT_RULES.md and copy the threshold list")
GFX("hud_spark", "Sparkline and mini-chart", "Tiny P&L and price charts that cost almost nothing.",
    "Draw on canvas 2D with at most 200 points (downsample first) | Skip drawing off-screen charts with IntersectionObserver | Reduce to a polyline on the lite tier",
    "@ds_kit", "M: trend at a glance", 5,
    "12 sparklines on one page hold 60 fps on the 4x-throttled profile; each has a text alternative",
    "tools/perf_sweep.py (perf harness)", next="Run: python tools/perf_sweep.py --static --check")
GFX("hud_chip", "Status chips and alert ribbon", "Chips for bot state (armed, in trade, stale, stopped) and a ribbon for critical alerts.",
    "Map chip states one to one onto the values written by engine/state_pulse.py | Ribbon shows only critical alerts, max one line, dismiss stored per viewer | No animation under reduced motion",
    "@ds_kit", "H: the owner must see bot state instantly", 5,
    "Every state value in state_pulse.py has a chip in the kit page (test enumerates both lists and compares)",
    "engine/state_pulse.py", next="Open engine/state_pulse.py and list the state values")
GFX("hud_panel", "Panel frame with crystal edge", "Smoked-glass panel with a thin crystal edge, solid on weak phones.",
    "CSS only: gradient border, inner highlight, backdrop-filter on the full tier only | Solid fallback on lite via the OlyPerf tier class from tools/web_public/olympus/perf.js | Measure paint cost with 8 panels on screen",
    "@ds_materials", "M: the signature look", 4,
    "8 panels on one screen cost <= 6 ms paint on the throttled profile; the lite tier shows no blur and keeps text contrast >= 4.5:1",
    "tools/web_public/olympus/perf.js", next="Open tools/web_public/olympus/perf.js and read the tier detection")
GFX("hud_tabs", "Bottom navigation", "Five slots: Home, Trading, Accounts, Intelligence, More.",
    "Keep the NAV table in tools/web_public/omega/kit.js as the single list of destinations | Mark the current page with aria-current | Give the lead the exact href list for tools/web_public/olympus/gate-nav.js",
    "@ds_kit", "H: navigation is how every page is reached", 3,
    "Nav renders 5 slots of >= 44 px at 393 px; each href resolves (link check over the NAV list returns 0 broken)",
    "tools/web_public/omega/kit.js (nav, NAV)", status="done", next="Open tools/web_public/omega/kit.js and read the NAV table")
GFX("hud_table", "Dense table for Terminal mode", "Sticky-header table for trades, accounts and backlog rows.",
    "Render only visible rows (windowing) with tabular numerals and column sort | Sticky first column on narrow widths | Export visible rows as copyable text",
    "@ds_modes", "M: Terminal mode lives on this", 8,
    "A 2,000-row table scrolls at 60 fps and sorts in under 100 ms on the throttled profile",
    "tools/web_public/omega/kit.js (extend)", next="Open tools/web_public/omega/kit.css and look for the .o-row and td.n rules")
GFX("hud_states", "Empty, loading and error states", "No screen is ever blank: skeleton while loading, plain words when waiting, retry on error.",
    "Add skeleton and 'Waiting for the PC' blocks to kit.css and a render helper in kit.js (getJSON already returns null on failure) | Standard copy for each state in DESIGN_SYSTEM.md | Test with the network blocked and with a 404",
    "@ds_kit", "H: the PC is off at weekends, so empty states are normal", 5,
    "With data files blocked, every Omega page shows a waiting message and 0 JavaScript errors in the console",
    "tools/web_public/omega/kit.js (getJSON)", next="Open tools/web_public/omega/kit.js and read getJSON()")
# --- Titan: the NQ cockpit ---
GFX("titan_layout", "Titan: NQ cockpit screen", "The one-screen NQ cockpit: live strip, chart, bot state, account towers, news.",
    "Build new:tools/web_public/omega/titan.html on kit.js with sections live strip, LIT state, chart, towers, news, alerts | Read only published files named in the data contract (titan_data) | Review at 393x852 against the existing tools/web_public/nq/index.html so nothing the owner uses today is lost",
    "@ds_kit @titan_data", "H: the owner's daily screen", 24,
    "titan.html renders from fixture data at 393x852 with 0 console errors and all 6 sections visible within 2 scrolls; every number has an as-of",
    "tools/web_public/omega/titan.html (in progress on another branch, landing about 05:00 ET)", status="in_progress",
    next="Open new:tools/web_public/omega/titan.html on the branch and list sections still missing against this plan")
GFX("titan_data", "Titan data contract", "A JSON contract for the cockpit built from files that already exist (home.json, trades.json, edge.json).",
    "List every field the cockpit shows with its source file and as-of field | Write a fixture and a validator, and run python tools/truth_check.py to confirm the sources agree | The producer of new:tools/web_public/omega/data/titan.json is the lead's (build_web_dashboard.py is not touched by helpers)",
    "", "H: one contract stops the page and the data drifting apart", 6,
    "Contract doc lists >= 25 fields each with a source and as-of; fixture validates; truth_check.py exits 0",
    "tools/truth_check.py", next="Run: python tools/truth_check.py")
GFX("titan_live", "Titan live strip", "Price, session, VIX, bot state and the next event on one line.",
    "Read the PC report fields that tools/web_public/live.js already uses | Mark stale after 5 minutes with the shared fresh() chip | Show one plain sentence for bot state",
    "@titan_layout", "H: first thing the owner reads", 6,
    "Strip shows live at 2 minutes, aging at 5, stale at 10 in a fixture test; the sentence matches state_pulse values",
    "tools/web_public/live.js", next="Open tools/web_public/live.js and list the fields it reads")
GFX("titan_chart", "Titan chart panel", "Price with LIT levels and the day's trades.",
    "Reuse chart_core (built on tools/web_public/tradechart.js) | Overlay the TIDAL levels and today's fills from trades.json | Touch crosshair showing price and time",
    "@chart_core @titan_layout", "H: the owner checks the picture before believing a number", 10,
    "Chart draws a recorded day (2026-12-07) with all levels and fills in the right place (pixel check within 1 px of computed positions)",
    "tools/web_public/tradechart.js", next="Open tools/web_public/tradechart.js and read its public functions")
GFX("titan_lit", "Titan LIT state panel", "Where LIT is: waiting, swept, shifted, limit working, in trade.",
    "Map each state of engine/lit_live.py to one plain-words line | Show the live level and stop distance in $ for a 1-contract and the real size | Link the line to the trade picture",
    "@titan_layout", "H: LIT is the live strategy", 6,
    "One fixture per LIT state (5) renders the right sentence; no state shows a number without an as-of",
    "engine/lit_live.py", next="Open engine/lit_live.py and list the state names")
GFX("titan_terminal", "Titan Terminal mode", "The same cockpit data as a dense table, no art.",
    "Render each section as hud_table rows from the same data object | No chart in Terminal; show the last 8 fills | Test parity: same numbers in both modes",
    "@hud_table @titan_layout", "M: fast on a bad connection", 5,
    "Terminal and Immersive show identical values for all fields in a parity test (0 differences); Terminal first paint under 1 s on the throttled profile",
    "tools/web_public/omega/titan.html (on the branch)", next="Open new:tools/web_public/omega/titan.html and find where mode() is read")
GFX("titan_replay", "Titan day replay", "Scrub through a past day using the export_replays data.",
    "Read the files tools/export_replays.py writes | Scrubber with 1x, 4x and 16x speed | Mark entry, stop, target on the chart as the replay passes them",
    "@titan_chart", "M: learn from the day without the bot", 8,
    "Replay plays the last 8 trading days; the final replayed P&L equals trades.json for the day to the cent",
    "tools/export_replays.py", next="Run: python tools/export_replays.py --help")
GFX("titan_offline", "Titan PC-off and stale states", "What the cockpit says when the PC is off, stale or has no data.",
    "Define 3 states: PC off on weekend (owner's choice), stale (> 10 min in session), no data | Copy for each in plain words | Fixtures for the three and a screenshot each",
    "@hud_states", "H: weekend and PC-down are common", 4,
    "Each of the 3 states renders in a fixture test with the right message and no old number presented as live",
    "tools/pc_silent_check.py", next="Open tools/pc_silent_check.py and note how it decides silent")
GFX("titan_news", "Titan news strip", "Next Tier-1 event with a countdown and the blackout window.",
    "Read the calendar rows via the existing news file used by engine/news.py | Countdown that survives tab sleep (compute from the clock each tick) | Show the LIT news-ban window",
    "@titan_layout", "M: avoids a surprise", 4,
    "Countdown is within 1 second of the calendar for 5 test events; shows 'none today' when no Tier-1 event",
    "engine/news.py", next="Open engine/news.py and read how the blackout is computed")
GFX("titan_alerts", "Titan alert inbox", "Last 10 alerts with read state.",
    "Read board events produced through engine/alert_bus.py | Read state per viewer in localStorage with try/catch | Link each alert to its detail",
    "@hud_chip", "M: see what the bot told the owner", 4,
    "Inbox shows the 10 newest events in order; read marks persist after reload; works with storage blocked",
    "engine/alert_bus.py", next="Open engine/alert_bus.py and list the event types")
# --- Account towers (capital.html) ---
GFX("tower_geom", "Account tower geometry", "One tower per account: height = progress to target, a red floor line for the loss limit.",
    "Spec the tower: base, shaft, target cap, MLL floor line, at most 6 accounts on one screen | Draw it in SVG first, canvas only if SVG is too slow | Build new:tools/web_public/omega/capital.html on it",
    "@ds_materials", "H: owner's account-tower idea, the clearest picture of the fleet", 14,
    "6 fixture accounts render at 393x852 with correct heights (height ratio equals equity progress within 1%) and no overlap",
    "tools/web_public/omega/capital.html (in progress on another branch)", status="in_progress", next="Open new:tools/web_public/omega/capital.html on the branch and check the tower function")
GFX("tower_data", "Tower data feed", "Per-account numbers from the truth files with no account ids on screen.",
    "Source: tools/web_public/trading/trades.json and home.json | Show account nicknames only, never ids (the check is tools/site_privacy.py) | Per-tower as-of",
    "@titan_data", "H: privacy and accuracy", 5,
    "Test: the rendered DOM contains 0 digit strings of 6 or more characters; tools/site_privacy.py exits 0; each tower has an as-of",
    "tools/site_privacy.py", next="Run: python tools/site_privacy.py")
GFX("tower_states", "Tower states", "Eval, funded, breached, payout-ready, each with a plain action.",
    "Read the state names from engine/lifecycle.py | Pick color and icon per state; mint/red only for real money state | Copy: one sentence saying what the owner should do",
    "@tower_geom", "H: the owner knows what to do per account", 5,
    "Each lifecycle state has a rendered fixture and copy; 0 states unmapped (test lists both)",
    "engine/lifecycle.py", next="Open engine/lifecycle.py and list the states")
GFX("tower_motion", "Tower motion", "Count-up and gentle sway on the full tier only.",
    "Use tools/web_public/olympus/motion3d.js for the sway | No motion under reduced motion or on lite | Cap GPU time per frame",
    "@tower_geom", "L: polish", 3,
    "Frame time <= 8 ms with 6 towers on the throttled profile; static under reduced motion",
    "tools/web_public/olympus/motion3d.js", next="Open tools/web_public/olympus/motion3d.js")
GFX("tower_a11y", "Tower text equivalent", "Every tower has a sentence for screen readers and Terminal mode.",
    "aria-label with name, state, equity, target and room | Same sentence in Terminal rows | Test with the accessibility tree",
    "@tower_geom", "M: also the Terminal output", 2,
    "Every tower exposes an aria-label of the form 'name: state, $X of $Y target, $Z room'; 0 towers without one",
    "docs/OLYMPUS_A11Y.md", next="Open docs/OLYMPUS_A11Y.md and read the label rules")
GFX("tower_payout", "Tower payout ladder", "The way to the next payout and the consistency rule.",
    "Read the ladder from engine/payout_plan.py | Draw steps and the consistency threshold as in docs/ACCOUNT_RULES.md | Warn before the 5th payout (account moves to live)",
    "@tower_states", "H: payouts are the point of the accounts", 6,
    "Ladder values equal docs/ACCOUNT_RULES.md and payout_plan.py output for all 6 fixtures; the 5th-payout warning shows",
    "engine/payout_plan.py", next="Open engine/payout_plan.py and list its outputs")
# --- the worlds (one page per department, painted by the owner's art, live data drawn over it) ---
GFX("world_home", "New Immersive home (gate/)", "The new front door: bg-hq scene, department doors, one line of today's state.",
    "Rebuild tools/web_public/gate/index.html on kit.js with bg-hq and hotspots to the departments | One-line state from the same files Titan uses | Keep the old home reachable from More until the owner approves removal",
    "@ds_kit @art_hotspots", "H: first screen every day", 14,
    "Home opens at 393x852 with LCP <= 2.5 s on the throttled profile, art <= 80 KB at 430 px, every door reaches its page (0 broken links)",
    "tools/web_public/gate/index.html (rebuild in progress on another branch)", status="in_progress", next="Open tools/web_public/gate/index.html and list the doors it links today")
GFX("world_gateway", "Gateway page", "Entrance and navigation world with links to every department.",
    "Build new:tools/web_public/omega/gateway.html on bg-gateway | Hotspots for the 8 departments from a hotspot JSON | Reduced version without art on lite and in Terminal",
    "@ds_kit @art_hotspots", "M: map of the whole system", 8,
    "All 8 department doors reach a page that returns 200; Terminal version lists the same 8 links",
    "tools/web_public/omega/gateway.html (in progress on another branch)", status="in_progress", next="Open new:tools/web_public/omega/gateway.html on the branch and check the door list")
GFX("devcenter", "Development center page (omega.html)", "A page showing the Omega program: departments, hours, backlog, status, from the public data file.",
    "Build new:tools/web_public/omega/omega.html reading tools/web_public/omega/data/backlog.json (public-safe) | Filters by department, status and text; deep link by objective id | Hours always labelled estimates | The lead wires navigation",
    "@ds_kit", "H: the owner can see the whole program", 14,
    "Page lists all public items (548 or more) with filters, loads in under 1 s from 140 KB of data, deep link #GFX-001 opens that item",
    "tools/web_public/omega/omega.html (in progress on another branch)", status="in_progress", next="Open tools/web_public/omega/data/backlog.json and check the per-department totals shape")
GFX("dev_progress", "Honest progress bars", "Counts of done, in progress, blocked and todo per department, never invented percentages.",
    "Compute counts from the status field only | Show hours as 'planned estimate', not as 'done' | No ETA anywhere",
    "@devcenter", "M: honesty is the point of the page", 3,
    "Counts on the page equal the builder's printed table (test compares both); the words 'complete' and 'ETA' do not appear",
    "tools/omega/backlog_build.py", next="Run: python tools/omega/backlog_build.py --check")
GFX("world_wall", "The wall of numbers", "One wall with the system's key numbers over sq-wall, each with as-of and source.",
    "Build new:tools/web_public/omega/wall.html on sq-wall | Pick 12 numbers from published truth files, each linking to its source page | Stale tiles dim instead of showing old values as live",
    "@hud_number", "M: glanceable truth", 8,
    "12 tiles, each with value, as-of, source link; 0 tiles hardcoded (grep of wall.html finds no literal dollar values)",
    "tools/web_public/omega/wall.html (in progress on another branch)", status="in_progress", next="Open new:tools/web_public/omega/wall.html on the branch")
GFX("world_prometheus", "Prometheus page (3D brain)", "The brain world: a 3D brain with model cards and the calibration badge, read-only.",
    "Build new:tools/web_public/omega/prometheus.html on bg-prometheus and sq-brain-dome with a lite 2D fallback | Cards from the model registry file (AI prom_registry) | Calibration badge from ORACLE once it exists, otherwise 'no model'",
    "@ds_kit", "M: shows what the learning loop knows", 14,
    "Renders at 393x852; 3D off on lite; each card links to its MODEL_REGISTRY row; draw calls <= 60 on the phone view",
    "tools/web_public/omega/prometheus.html (in progress on another branch)", status="in_progress", next="Open new:tools/web_public/omega/prometheus.html on the branch")
GFX("world_poseidon", "Poseidon page (order flow)", "Order-flow world over sq-poseidon: today's flow summary and the footprint when tick data exist.",
    "Build new:tools/web_public/omega/poseidon.html reading the summary written by engine/oflive.py | Honest 'no tick data today' state | Link to the footprint layer when it ships",
    "@ds_kit", "M: order flow is a research department", 8,
    "Shows the latest tick day summary with as-of; with no data shows the waiting state and 0 errors",
    "tools/web_public/omega/poseidon.html (in progress on another branch)", status="in_progress", next="Open engine/oflive.py and list the files it writes")
GFX("world_genesis", "Genesis page (inventions)", "Inventions and ideas world over bg-genesis.",
    "Build new:tools/web_public/omega/genesis.html listing INV objectives from the public backlog data | Status chips and a link per card | Idea submission goes through the board, not this page",
    "@ds_kit @devcenter", "M: where new ideas start", 6,
    "Lists all 40+ INV items from backlog.json with status; each card opens the dev center on that id",
    "tools/web_public/omega/genesis.html (in progress on another branch)", status="in_progress", next="Open tools/web_public/omega/data/backlog.json and count dept INV")
GFX("world_reactor", "Reactor page (learning loop)", "Nightly run status, queue and freshness over bg-reactor.",
    "Build new:tools/web_public/omega/reactor.html reading the loop status engine/learn_loop.py writes | Pipeline lights per stage with as-of | Stale flag after one missed night",
    "@ds_kit", "M: see that the machine ran", 8,
    "Shows last run time and per-stage state; a fixture with a missing night shows the stale flag",
    "tools/web_public/omega/reactor.html (in progress on another branch)", status="in_progress", next="Open engine/learn_loop.py and find the status file it writes")
GFX("world_midas", "Midas page (money truth)", "Paid, spent, net and open sim shown separately over bg-midas.",
    "Build new:tools/web_public/omega/midas.html from the same truth file as tools/web_public/business/truth.html | Never mix sim and real in one number | As-of on each figure",
    "@ds_kit", "H: money must be right", 8,
    "Every number equals tools/web_public/business/truth.html for the same file version (0 differences in a diff test); sim and real are separate tiles",
    "tools/web_public/omega/midas.html (in progress on another branch)", status="in_progress", next="Open tools/web_public/business/truth.html and find its data file")
GFX("world_athena", "Athena page (research)", "Program wall: the 40 programs with verdict chips, over bg-athena.",
    "Build new:tools/web_public/omega/athena.html from a program list derived from docs/omega/research_src.py | Verdict chip from the registry row (open, running, rejected, survivor) | Link to the registry row",
    "@ds_kit", "H: shows research honestly, including rejects", 10,
    "40 tiles; verdict chip counts equal the registry file counts (test compares)",
    "tools/web_public/omega/athena.html (in progress on another branch)", status="in_progress", next="Open docs/omega/research_src.py and read the PROGRAMS list shape")
GFX("world_equinox", "Equinox page", "Equinox screen (day/night and session context) built on the kit.",
    "Build new:tools/web_public/omega/equinox.html showing session phase, time to next session boundary, and the day's LIT/ATLAS windows | Times from the CME calendar helper used by the live bot | Terminal version",
    "@ds_kit", "M: orientation in the trading day", 6,
    "Boundary countdowns agree with the engine's session table to the minute for 10 sampled times across a DST change",
    "tools/web_public/omega/equinox.html (in progress on another branch)", status="in_progress", next="Open new:tools/web_public/omega/equinox.html on the branch")
GFX("world_briefing", "Briefing page", "The morning briefing as a page: yesterday, today's setup, what waits on the owner.",
    "Build new:tools/web_public/omega/briefing.html from STATE.md 'Waiting on the owner' and the published truth files | Max 10 lines, plain words, $ not R | Generated at publish, no manual text",
    "@ds_kit", "H: the owner's morning read", 6,
    "10 lines or fewer; every figure has an as-of; matches the Board 'to-do' list to the item",
    "tools/web_public/omega/briefing.html (in progress on another branch)", status="in_progress", next="Run: python tools/board.py read")
GFX("world_pantheon", "Pantheon page (strategies)", "Strategy gallery: LIT, ATLAS, Rapid EOD, paper candidates, over bg-pantheon.",
    "Build new:tools/web_public/omega/pantheon.html with one card per row of docs/omega/STRATEGY_REGISTRY.md | State chip (live, eval, paper, hidden) | Card opens the dossier sheet from kit.js",
    "@ds_kit", "M: one place for what runs", 6,
    "Cards equal STRATEGY_REGISTRY rows one to one; hidden strategies carry the hidden chip and no performance numbers",
    "docs/omega/STRATEGY_REGISTRY.md", next="Open docs/omega/STRATEGY_REGISTRY.md and count the strategy rows")
# --- art ---
GFX("art_pipeline", "Art delivery: 22 artworks, 2 sizes each, webp", "The owner's art converted to the fixed naming scheme and sizes.",
    "bg-* at 860x1859 and 430x929, tile-* and sq-* at 512 and 256, all webp, in tools/web_public/omega/art/ | Names are the contract used by kit.js scene() | Sizes recorded in docs/omega/VISUAL_ASSET_LIBRARY.md",
    "", "H: every world needs it", 4,
    "44 files present; every file's size matches the table in VISUAL_ASSET_LIBRARY.md; kit.js scene() loads each stem without a 404 (test over all 10 worlds)",
    "tools/web_public/omega/art/bg-hq-860.webp", status="done", next="Run: ls tools/web_public/omega/art | wc -l")
GFX("art_audit", "Art audit: no baked numbers, license record", "Check the art holds no numbers or text and every file has a source record.",
    "Open each of the 22 artworks at full size and tick 'no digits, no text' in a table in VISUAL_ASSET_LIBRARY.md | Add one row to docs/ASSETS_LICENSES.md naming the owner uploads of 2026-12-07 night | Write alt text (one line) for each",
    "@art_pipeline", "M: stale numbers in art would be a lie", 3,
    "22 of 22 rows ticked; ASSETS_LICENSES.md row present; alt text file has 22 entries",
    "docs/ASSETS_LICENSES.md", next="Open docs/ASSETS_LICENSES.md and add the Omega row")
GFX("art_panels", "Tiles and squares as panel art", "Eight tiles for the home grid and four squares as panel backdrops.",
    "Map the 8 tile-* to the 8 home apps in one table | Use sq-poseidon, sq-terrain, sq-brain-dome, sq-wall behind the matching panels with a contrast scrim | Lazy load with a glyph fallback",
    "@art_pipeline @ds_contrast", "M: gives the owner's art a home", 5,
    "8 tiles load at 256 and 512; 4 panels show their squares with text >= 4.5:1; 0 art requests in Terminal",
    "tools/web_public/omega/art/tile-trading-512.webp", next="Open docs/omega/VISUAL_ASSET_LIBRARY.md and write the tile to app table")
GFX("art_lazy", "Art loading strategy", "Only the first screen's art loads eagerly; the rest is lazy, async decoded and small on weak connections.",
    "Preload only the hero at 430 px; loading=lazy and decoding=async for the rest | Respect the Save-Data header and navigator.connection.saveData | Measure first-view bytes with tools/phone_budget.py",
    "@art_pipeline", "H: bytes are the phone's biggest cost", 4,
    "First view <= 250 KB including art; Save-Data on loads 0 art bytes beyond the hero",
    "tools/phone_budget.py", next="Run: python tools/phone_budget.py")
GFX("art_hotspots", "Hotspot editor and JSON", "A small page to tap hotspots on art and export JSON the worlds read.",
    "Create new:tools/web_public/omega/hotspots.html: load a bg-* image, tap to add a circle, drag to size, label it | Export JSON in percent coordinates | Hit-test function shared with the worlds",
    "@art_pipeline", "M: lets worlds be wired without code", 6,
    "Exports valid JSON for 2 worlds; the hit test hits the intended hotspot for 20 sampled taps at 393x852",
    "tools/web_public/omega/art (target art)", next="Open tools/web_public/omega/art/bg-gateway-430.webp and note 5 hotspots by hand")
GFX("art_variants", "Art for the lite tier and Terminal", "Cheaper versions: 430 px on lite, gradient fallback if the image fails, none in Terminal.",
    "Pick a gradient per world from its average edge colors | Use the 430 px file when the tier is lite | Decide whether to add jpg fallbacks (only if a device in the owner's list lacks webp)",
    "@art_pipeline @ds_modes", "L: webp is supported on every current phone", 3,
    "Every world has 3 variants (860, 430, gradient); with the image blocked the page still reads with 0 contrast failures",
    "tools/web_public/olympus/perf.js", next="Open tools/web_public/omega/kit.js and read scene()")
# --- 3D cities ---
GFX("city_budget", "City engine budget (known reds)", "Fix the three known reds in Data City: 706k triangles, 68 draw calls on the phone far view, LITE order dependence.",
    "Read STATE.md 'Known reds' and the exact numbers | Add instancing and LOD in tools/web_public/datacity | Re-measure with tools/perf_sweep.py and the city test",
    "", "M: the cities are heavy and crash weak phones", 14,
    "Triangle count < 700k and phone far view < 60 draw calls; the LITE order test passes; tests for the cities area green",
    "tools/web_public/datacity", status="in_progress", next="Run: python tests/run_area.py cities")
GFX("city_lod", "City LOD and culling", "Distance LOD and frustum culling shared by all city apps.",
    "Extract one LOD module into tools/web_public/olympus | Apply it to datacity, atlascity and kalshicity | Compare frame times before and after",
    "@city_budget", "M: one fix, three cities", 10,
    "Median frame time <= 16 ms on the phone profile in all 3 cities; no visible pop-in at normal speed (3 reviewers)",
    "tools/web_public/atlascity", next="Open tools/web_public/atlascity and find its draw loop")
GFX("city_picking", "City tap picking", "Reliable taps on buildings in 3D.",
    "Ray picking with a 44 px minimum target in tools/web_public/cities/app.js | Haptic on hit | Test with 30 scripted taps",
    "@city_lod", "M: usable on a phone", 5,
    "At least 29 of 30 scripted taps select the intended building",
    "tools/web_public/cities/app.js", next="Open tools/web_public/cities/app.js and find the tap handler")
GFX("city_data_bind", "City buildings bound to real data", "Each building is a real object (strategy, account, dataset) with its status.",
    "Write a binding table from landmarks.js ids to data files | Color by status; stale buildings dim | Test that every building has a source",
    "@city_budget", "M: a city that means something", 8,
    "100% of buildings have a data source; 0 unbound buildings (test); stale source dims within one refresh",
    "tools/web_public/cities/landmarks.js", next="Open tools/web_public/cities/landmarks.js and list the landmark ids")
# --- charts ---
GFX("chart_core", "Chart engine core", "One canvas chart for candles and lines with pan and zoom, built on the existing tradechart.js.",
    "Read tools/web_public/tradechart.js and tools/web_public/liveviewchart.js and list what is duplicated | Extract the shared core: scales, pan/zoom, draw loop | Perf harness with 5,000 candles",
    "", "H: Titan, replay, footprint all draw on it", 16,
    "5,000 candles hold 60 fps on the throttled profile; both existing pages still render identically (pixel diff <= 0.5%)",
    "tools/web_public/tradechart.js", next="Open tools/web_public/tradechart.js and liveviewchart.js side by side")
GFX("chart_overlays", "Chart overlays", "Levels, trades, zones and text markers as one overlay API.",
    "Define the overlay spec (type, price range, time range, style) | Fixed draw order: zones, levels, candles, trades, text | Hit test for taps",
    "@chart_core", "H: TIDAL levels need it", 8,
    "A fixture with each of the 4 overlay types draws correctly; tapping an overlay returns its id",
    "tools/web_public/tradechart.js", next="Open tools/web_public/tradechart.js and find how levels are drawn today")
GFX("chart_touch", "Chart touch interaction", "Pinch zoom, long-press crosshair, edge pan.",
    "Pointer events with two-finger pinch | Inertia on pan | Emulated touch tests in tests/browser_kit.py",
    "@chart_core", "M: phone only", 6,
    "Scripted pinch, pan and crosshair change the visible range by the expected amount (within 1 candle)",
    "tests/browser_kit.py", next="Open tests/browser_kit.py and find the touch helpers")
GFX("chart_heat", "Chart heat layer", "Volume-at-price heat from TIDAL maps behind the candles.",
    "Offscreen canvas rendered once per day | Palette from the kit | Redraw only on zoom change",
    "@chart_core @tidal_heat", "M: shows where the liquidity sits", 8,
    "Layer for one day draws in <= 50 ms and the max-volume row equals the POC computed by the tidal_heat script",
    "tools/web_public/tradechart.js", next="Open the output named in objective tidal_heat")
GFX("chart_footprint", "Chart footprint layer", "Bid x ask volume per price per bar, from recorded tick days.",
    "Read the tick-day summary produced by engine/ofsum.py | Cell text legible at 3 zoom levels | Fall back to a delta bar when zoomed out",
    "@chart_core @tick_features", "M: needs recorded ticks (tens of days only)", 10,
    "A recorded day draws; cell totals equal the day's tick volume to the contract",
    "engine/ofsum.py", next="Open engine/ofsum.py and read the output format")
GFX("chart_data", "Chart downsampling", "Min/max or LTTB downsampling for long ranges.",
    "Implement min/max per pixel column | Visual diff test against full data | Cap points per series at 2,000",
    "@chart_core", "M: long ranges stay fast", 4,
    "Visual diff <= 1% between 1/10 data and full data at 393 px; 2,000-point cap enforced",
    "tools/web_public/tradechart.js", next="Open tools/web_public/tradechart.js and find where points are iterated")
# --- mobile ---
GFX("mob_safari", "iOS Safari sweep", "Omega pages checked against the known issues in docs/OLYMPUS_SAFARI.md.",
    "Run the checklist in docs/OLYMPUS_SAFARI.md on each page | Fix 100vh, backdrop-filter and audio unlock cases | Record pass or fail per page",
    "@ds_kit", "H: the owner's phone is an iPhone", 6,
    "Checklist passes on all 12 Omega pages in WebKit emulation; table recorded in TEST_RESULTS.md",
    "docs/OLYMPUS_SAFARI.md", next="Open docs/OLYMPUS_SAFARI.md and copy the checklist")
GFX("mob_thumb", "Thumb zone and landscape audit", "Primary actions reachable by thumb, nothing breaks when rotated.",
    "Run tools/phone_fit_audit.py at 393x852 and 852x393 | List actions above the middle of the screen and move them to the bottom | Terminal layout in landscape",
    "@ds_grid", "M: one-handed use", 4,
    "0 primary actions in the top third; 0 overflow in landscape on all pages",
    "tools/phone_fit_audit.py", next="Run: python tools/phone_fit_audit.py")
GFX("mob_pwa", "Offline behaviour of Omega pages", "Pages open offline after one visit.",
    "List the kit, font, art and page files the lead must add to the sw.js cache and send the list | Offline fixtures for data files | Test offline open after one online visit",
    "@ds_kit", "M: weak signal on the move", 4,
    "With the network off, 12 of 12 pages open and show their last data with an 'offline, as of' label (after the lead wires sw.js)",
    "tools/perf_budgets.json", next="Open tools/perf_budgets.json and read the Omega rows")
GFX("mob_input", "Keyboard and form handling", "Notes and decide forms work with the iOS keyboard.",
    "Use visualViewport to keep the focused field visible | Visible focus rings | Test at 393x852 with the keyboard height simulated",
    "@ds_kit", "L: few forms exist", 3,
    "A focused field stays fully visible with a 336 px keyboard in the test",
    "tools/web_public/omega/kit.css", next="Open tools/web_public/omega/kit.css and search for focus-visible")
# --- performance ---
GFX("gfx_budget", "Omega performance budgets", "Add Omega pages to the perf budget with targets FCP 2.5 s, LCP 4 s, TBT 300 ms, 500 KB.",
    "Add the 12 pages as rows in tools/perf_budgets.json | Run python tools/perf_budget.py --baseline on a quiet machine | Re-measure the 5 pages that are still unmeasured",
    "", "H: a slow page is a dead page", 6,
    "All 12 pages have a measured baseline and are within budget, or the miss is listed with a fix owner",
    "research/ops/perf_budget.json", status="in_progress", next="Run: python tools/perf_budget.py --help")
GFX("gfx_gpu", "GPU tier policy and frame monitor", "Every effect obeys the OlyPerf tiers (full, lite, off); a hidden FPS readout helps debugging.",
    "Audit every effect in kit.css and the pages and give it a tier rule | Test with ?oly-tier=lite and ?oly-tier=off | Hidden dev toggle that shows FPS and long tasks",
    "@gfx_budget", "M: stable on old phones", 6,
    "Every effect has a tier rule in a table; with tier lite no backdrop-filter and no motes run; FPS toggle works",
    "tools/web_public/olympus/perf.js", next="Open tools/web_public/olympus/perf.js and read the tier names")
GFX("gfx_img_budget", "Image byte budget", "A byte cap per page for images, enforced.",
    "Set the cap per page in tools/perf_budgets.json | Check with python tools/phone_budget.py | Fail the check on regression",
    "@art_lazy", "M: regressions get caught", 3,
    "phone_budget.py exits 0 for all Omega pages and exits non-zero when a 600 KB image is added in a test",
    "tools/phone_budget.py", next="Run: python tools/phone_budget.py")
GFX("gfx_regress", "Visual regression screenshots", "A screenshot baseline per page at 393x852.",
    "Use tests/browser_kit.py to capture each page with fixed fixtures | Store baselines and a 0.5% tolerance | Run with python tests/run_area.py omega",
    "@ds_kitpage", "M: catches silent visual breaks", 8,
    "12 baselines stored; a deliberate 4 px shift in the kit makes the check fail",
    "tests/run_area.py", next="Open tests/run_area.py and see how an area is registered")
# --- interface extras ---
GFX("ui_decide", "Decide cards", "Owner yes/no cards with the consequence in $ and plain words.",
    "Reuse the existing cards (confirm-purchases, atlas-first-payout) under tools/web_public/inbox | One component with the dollar consequence on the first line | Writes only through the board API (python tools/board.py)",
    "@hud_chip", "H: the owner's decisions are the bottleneck", 6,
    "The 2 existing decide cards render in the new component and a yes writes one board event (test)",
    "tools/web_public/inbox/index.html", next="Open tools/web_public/inbox/index.html and find the decide card markup")
GFX("ui_search", "Search across Omega", "One search for pages, objectives, programs and docs.",
    "Build a JSON index at publish from backlog.json and the program list | Client-side search with prefix matching | Keyboard shortcut on desktop",
    "@devcenter", "M: finding things", 5,
    "Searching 'sweep' returns the sweep programs and objectives in under 100 ms; 20 of 20 test queries return the expected first hit",
    "tools/web_public/omega/data/backlog.json", next="Open tools/web_public/omega/data/backlog.json")
GFX("ui_help", "Plain-words help", "Tap a term to see what it means, in the words the owner uses.",
    "Extend the glossary in tools/web_public/olympus/glossary-core.js with Omega terms | Tap to open a sheet | Test that every term used in titan.html is defined",
    "@ds_kit", "M: the owner is not a coder", 4,
    "At least 20 terms defined; a lint finds 0 undefined terms on Omega pages",
    "tools/web_public/olympus/glossary-core.js", next="Open tools/web_public/olympus/glossary-core.js")
GFX("ui_boot", "Opening sequence", "A short once-a-day opening, skippable.",
    "Reuse tools/web_public/olympus/intro-app.js | At most 3 seconds, skip on tap | Off on the lite tier and in Terminal",
    "@ds_motion", "L: atmosphere", 4,
    "Plays at most once per day; skip works; never plays on lite or Terminal",
    "tools/web_public/olympus/intro-app.js", next="Open tools/web_public/olympus/intro-app.js")
GFX("ui_sound", "Sound bed and haptics (opt-in)", "Subtle sound and vibration, off by default.",
    "Reuse tools/web_public/olympus/sfx.js | Opt-in toggle remembered per viewer | navigator.vibrate guarded for iOS",
    "@ds_kit", "L: polish", 3,
    "Silent by default; the toggle persists; 0 errors on a device without vibrate",
    "tools/web_public/olympus/sfx.js", next="Open tools/web_public/olympus/sfx.js")
GFX("ui_privacy_mode", "Privacy mode", "A toggle that hides dollar amounts for screenshots.",
    "Add a body class that blurs every element with the money class | Remember the choice with try/catch storage | Test that the blur covers every money tile on the 12 pages",
    "@ds_kit", "M: safe screenshots", 3,
    "With the mode on, 0 dollar amounts are readable in a screenshot of each page (OCR check)",
    "tools/web_public/omega/kit.js", next="Open tools/web_public/omega/kit.js and find fmt.usd")

# ============================ DATA: data engineering, ops resilience (CITADEL), security (700 h) ============================
DATA("data_catalog2", "Data catalog v2: lineage and hashes", "Extend docs/data_catalog.json (tools/data_catalog.py) with source, license, transform and sha256 for every dataset, including PC-only data.",
     "Read tools/data_catalog.py | Add lineage and license fields | PC-only sets (ticks, depth) as 'external, not tracked' rows | Test in tests/test_data_catalog.py",
     "", "H: reproducibility starts with knowing the data", 10, "Every row has source and sha256; test passes", "tests/test_data_catalog.py", status="in_progress", next="Add lineage and license fields to the catalog schema.")
DATA("data_pit", "Point-in-time (as-known) data layer", "Store when each fact became known (VIX close at 16:15, COT Friday for Tuesday, calendar revisions) and read by 'as of'.",
     "Define known_at per dataset | new:research/kit/pit.py as_of(date, time) | Convert VIX, COT, GEX, econ calendar | Lookahead test with tools/lookahead_audit.py",
     "@data_catalog2", "H: the main lookahead source in daily features", 20, "as_of() never returns a value known later than the query time (test)", "tools/lookahead_audit.py")
DATA("data_es_history", "ES history back to 2021", "Get ES 5m back to 2021-10 so cross-market studies have 4 periods (today ES starts 2025-04).",
     "TradingView futures export limits | Use tools/grab_tv_export.py and tools/stitch_es_chunks.py | Roll record in data/ES_rolls.json | Catalog row",
     "@data_catalog2", "H: R06 and VECTOR need it", 14, "ES_5m.csv starts 2021-10 with roll records; {DATA}", "tools/stitch_es_chunks.py", status="blocked: owner's TradingView export is hands-only; free export length limits unverified")
DATA("data_nq1m", "NQ 1m history extension", "1m bars start 2025-12-28; extend toward 2021 for entry-level research.",
     "tools/stitch_tv_1m.py and tools/import_tv.py | Chunked exports | Validate vs 5m aggregation",
     "@data_catalog2", "H: LIT entry rules use 1m, 2021-25 cannot be checked on them", 14, "1m from 2021 or the limit written; {DATA}", "tools/stitch_tv_1m.py", status="blocked: TradingView 1m export depth limit not yet tested for older years")
DATA("data_roll_registry", "Roll registry with spreads (NQ and ES)", "One verified table of every roll date and the roll spread.",
     "data/NQ_rolls.json and ES_rolls.json | Verify with tools/roll_check.py | Spread column | Test",
     "", "H: wrong roll = false gap = false sweep", 8, "Registry tested for 2021-26", "tests/test_roll.py")
DATA("data_roll_dec", "Dec 10 2026 roll verification", "Check the hands-free roll (LE_Feed shadow then live) and its report.",
     "tools/roll_report.py (run Dec 11 evening) | engine/roll_auto.py | Compare tick recorder rollover",
     "@data_roll_registry", "H: live money week", 6, "Roll report shows both bots and recorder on the new contract", "tests/test_dec_roll.py", status="in_progress", next="Run tools/roll_report.py on Friday Dec 11 after the close.")
DATA("data_dst", "DST audit across all data and boxes", "Make sure every timestamp, session box and 18:00 start is DST-correct in 2021-26 data.",
     "Existing tests tests/test_dst.py and test_dst_sunday.py | Add data-level checks for imports | Document the rule | Replay DST weeks and compare session level sets across the shift",
     "", "H: silent one-hour shifts", 8, "Imports reject or fix any DST-shifted file", "tests/test_dst.py")
DATA("data_staleness_sla", "Freshness SLA rows for Omega files", "Every Omega JSON gets an SLA row.",
     "tools/freshness.py SLA table | Add rows for omega/data/*.json and registry files | tests/test_freshness.py",
     "", "H: stale numbers look current (risk R12)", 4, "freshness --check lists Omega files", "tools/freshness.py")
DATA("data_stale_alarm", "Staleness alarms to one place", "A stale feed turns into one alert line, not twenty.",
     "Use engine/alert_bus.py | Group by source | Throttle with engine/msg_throttle.py",
     "@data_staleness_sla", "M: noise control", 6, "Stale test produces one message", "engine/msg_throttle.py")
DATA("data_adjust", "Back-adjustment policy documented", "TradingView continuous contracts are back-adjusted; levels and gaps need unadjusted prices.",
     "Check how liquidity_map handles roll segments | Unadjusted series build | Test level equality across a roll",
     "@data_roll_registry", "H: level price integrity", 10, "Levels identical regardless of adjustment (test)", "engine/liquidity_map.py")
DATA("data_cme_calendar", "CME holiday calendar through 2027", "Verify engine/cme_calendar.py halts and half-days through 2027.",
     "Compare with CME published calendar | Tests | Update",
     "", "M: holiday risk R09", 4, "Calendar tested for 2027", "engine/cme_calendar.py")
DATA("data_econ", "Economic calendar source monitor", "data/news/events.csv covers to 2027-12; monitor for changes and gaps.",
     "tools/econ_calendar.py | Diff job | Alert on missing Tier-1 events for next 7 days",
     "", "H: news ban on funded", 6, "Seven-day lookahead check green", "tools/econ_calendar.py")
DATA("data_vol_quality", "VIX / VXN / VVIX data quality", "Check CBOE_vol_1d.csv for gaps, spikes, date alignment.",
     "Range and jump checks | Compare VIX_1d.csv with CBOE file | Test",
     "", "M: LIT target depends on yesterday's VIX", 4, "Check passes; discrepancies listed", "tools/data_check.py")
DATA("data_gex_risk", "GEX source continuity risk", "SqueezeMetrics data is a free third-party file; plan for it vanishing.",
     "Record update cadence | Archive copy | Fallback features",
     "", "M: single free source", 4, "Archive and fallback documented", "data/GEX_1d.csv")
DATA("data_cot", "COT pipeline hardening", "COT TFF file lag and revisions handled by the PIT layer.",
     "tools/data_pull.py source | Friday release schedule | PIT",
     "@data_pit", "L: low edge prior", 4, "COT through PIT with test", "tools/data_pull.py")
DATA("data_ticks_catalog", "Tick dataset registry (PC only)", "Registry of recorded tick days with counts and checksums.",
     "engine/tickrec.py days_available | Nightly JSON in the PC report | Catalog 'external' rows",
     "@data_catalog2 @tick_days", "H: reproducibility for OF studies", 6, "Registry lists every day with rows and sha", "engine/tickrec.py")
DATA("data_depth_catalog", "Depth dataset registry", "Same for books.",
     "engine/depthrec.py status | Counts | Catalog",
     "@l2_record", "M: later", 4, "Registry row per day", "engine/depthrec.py", status="blocked: no books recorded yet")
DATA("data_parquet", "Columnar feature and trade store", "Parquet for features, trades, experiments to make research fast and small.",
     "Check pyarrow availability (requirements.txt) | Store layout | Converters",
     "@ml_features", "M: speed and disk", 8, "Features load < 2 s", "requirements.txt")
DATA("data_repro_hash", "Dataset hash in every experiment row", "Every registry row carries the sha256 of its inputs.",
     "Extend research/registry/SCHEMA.md | Helper in research/kit | Check script research/registry/check.py",
     "@data_catalog2", "H: reproducibility", 6, "Check script fails rows without hashes", "research/registry/check.py")
DATA("data_golden", "Golden fixtures for data code", "Small committed fixtures so data tools are tested without data/.",
     "research/kit/golden pattern | Fixtures for import_tv, stitch, rolls | Tests",
     "", "M: sparse checkouts have no data/", 8, "Tests pass without data/", "research/kit/golden")
DATA("data_import_tv", "TradingView import robustness", "Dedupe, order, tz, partial-day handling in tools/import_tv.py.",
     "Property tests | Bad file rejection | Log",
     "@data_golden", "H: bad import = bad research", 8, "Import test suite covers 10 malformed cases", "tools/import_tv.py")
DATA("data_gaps", "Bar gap detection and fill policy", "Detect missing bars and decide fill or skip.",
     "Gap scan in tools/data_audit.py | Policy per timeframe | Report",
     "", "M: silent gaps change levels", 6, "Gap report for 2021-26", "tools/data_audit.py")
DATA("data_outliers", "Bad-print and outlier detection in bars", "Detect obviously bad bars before they create fake sweeps.",
     "Range vs ATR rule | Compare with ES | Quarantine list",
     "@data_gaps", "M: a single bad low is a fake sweep", 6, "Outlier list with manual review", "tools/data_check.py")
DATA("data_nt_vs_tv", "NinjaTrader bars versus TradingView bars", "Reconcile the two sources (CLAUDE.md allows both).",
     "Compare 5m OHLC on the same days | Differences by session | Rule for which one levels use",
     "", "H: the live bot uses NinjaTrader, research uses TradingView", 10, "Difference table with tolerance", "engine/pcbars.py")
DATA("data_dag", "Data flow DAG document", "A diagram-as-text of what produces and consumes every file.",
     "Start from docs/DATA_PIPE.md and docs/ENGINE_MAP.md | Producer/consumer table | Link from README",
     "", "M: nobody knows the whole flow", 8, "Table covers all files in tools/web_public/*.json", "docs/DATA_PIPE.md")
DATA("data_disk", "Disk and storage budget", "The cloud box is at 87% disk; set budgets.",
     "tools/disk_clean.py dry run | Budget per area | Weekly report",
     "", "H: tight disk blocks work", 4, "Budget table; weekly line in STATE", "tools/disk_clean.py")
DATA("data_backup", "Backup and restore drill", "Prove the weekly encrypted backup can be restored.",
     "engine/pc_backup.py and tools/bat/RESTORE_NEW_PC.bat | Dry-run restore on a scratch folder | Time it | Review key and recovery-code handling for the encrypted backup",
     "", "H: single PC", 6, "Restore test passes", "engine/pc_backup.py")
DATA("data_registry_checks", "Data checks in the smoke test", "Make python tests/smoke.py fail on a broken data file.",
     "Add 3 cheap checks | Time < 2 min total | Do not touch test_win_scripts",
     "", "M: early warning", 4, "Seeded corruption fails smoke", "tests/smoke.py")

# --- CITADEL: operations resilience ---
DATA("cit_failover", "CITADEL failover drill", "Walk through docs/FAILOVER.md with the PC off.",
     "Read docs/FAILOVER.md and docs/PC_OFF_PLAN.md | Simulate PC loss in a rehearsal (tools/rehearse_day.py) | Time to recover",
     "", "H: PC is a single point", 8, "Drill report with recovery time", "docs/FAILOVER.md")
DATA("cit_selfheal", "CITADEL self-heal coverage", "List every failure mode and whether engine/self_heal.py covers it.",
     "docs/FAILURE_MODES.md | Matrix | Gaps",
     "", "H: hands-free owner rule", 8, "Matrix with owner of each gap", "docs/FAILURE_MODES.md")
DATA("cit_hang", "CITADEL hang guard review", "Confirm engine/hang_guard.py covers the 2026-11-25 failure and others.",
     "Review | Fault injection (tests/test_hang_guard_rt.py) | Report",
     "", "H: nobody was told for 7 hours before", 4, "Injected hang restarts the server and one alert", "tests/test_hang_guard_rt.py", status="in_progress", next="Run the injection test, then write the coverage note.")
DATA("cit_pcoff", "CITADEL PC-off weekend policy", "The owner chose PC off on weekends; make everything consistent with that.",
     "Which jobs assume the PC is on | Alerts on stale during weekends silenced | Sunday bring-up checklist",
     "", "M: avoids false alarms", 4, "Weekend produces no false alarms (test of freshness weekday rules)", "tools/freshness.py")
DATA("cit_update_gate", "CITADEL update gate replay", "Keep the update gate (tools/update_gate.py) replaying real days before any bot landing.",
     "tools/update_gate.py | Replay set | SAME results",
     "", "H: protects live code", 4, "Gate SAME on a sample of landings", "tools/update_gate.py")
DATA("cit_alerts", "CITADEL alert pipeline capacity", "ntfy cap hit once; check alert capacity and fallbacks.",
     "Telegram fallback | Quota reserve | Test with engine/alert_bus.py",
     "", "H: silent PC is a loss", 6, "Capacity table and fallback tested", "engine/alert_bus.py")
DATA("cit_chaos", "CITADEL chaos tests", "Extend tests/test_chaos_live.py with data-feed loss, clock skew, disk full.",
     "New scenarios | Run in rehearsal harness | Must not touch live",
     "", "H: failures are rare and expensive", 10, "Three new scenarios pass", "tests/test_chaos_live.py")
DATA("cit_slo", "CITADEL uptime SLO", "Define uptime SLO for the PC bot in session hours and report it.",
     "engine/uptime.py | Session-hours calendar | Weekly line",
     "", "M: measure what matters", 4, "SLO in the weekly report", "engine/uptime.py")
DATA("cit_clock", "CITADEL clock discipline", "The PC clock was 8.4 s behind once; keep it within 1 s.",
     "engine/guards.py clock_tick | Alarm threshold | Report in PC post",
     "", "M: timing matters for entries", 3, "Clock offset in the nightly report", "engine/guards.py")

# --- security ---
DATA("sec_secrets", "Secrets and history scan cadence", "Run history_scan before every visibility change and monthly.",
     "tools/history_scan.py | Report stays out of git | Test tests/test_history_scan.py",
     "", "H: repo may become private/public", 4, "Latest scan shows 0 live credentials", "tools/history_scan.py", status="in_progress", next="Run tools/history_scan.py now and record the date.")
DATA("sec_repo_private", "Repo visibility (ASC-123)", "Owner-side steps to make the repo private; verify afterwards.",
     "STATE item 4 (owner) | Re-run history scan | Verify with API read",
     "@sec_secrets", "H: the repo has strategy and notes", 2, "Repo private confirmed", "STATE.md", status="blocked: owner's hands-only visibility step")
DATA("sec_public_site", "Public site data audit", "Everything published to the phone site is public-safe: no account ids, no owner details.",
     "tools/site_privacy.py and tools/hide_public.py | Test tests/test_public_build_privacy.py | Add Omega data files",
     "", "H: privacy rule", 6, "Privacy test covers tools/web_public/omega/data", "tests/test_public_build_privacy.py")
DATA("sec_tokens", "Token handling review", "Where tokens live (ntfy topic, Telegram, GitHub) and how they are rotated.",
     "tools/push_keys.py and engine/gh_auth.py | Rotation steps | No secrets in repo",
     "", "H: hard rule", 6, "Rotation doc; test_repo_secrets green", "tests/test_repo_secrets.py")
DATA("sec_telegram", "Telegram command gates", "Confirm remote commands only work from the owner's chat and never arm/flatten.",
     "engine/tg_cmd.py | Negative tests | Docs/HANDS_FREE.md",
     "", "H: remote control", 4, "Negative tests for non-owner chat", "engine/tg_cmd.py")
DATA("sec_deps", "Dependency pinning and audit", "Pin versions; scan for known issues.",
     "requirements.txt and requirements-cloud.txt | pip-audit if allowed (free) | Update policy",
     "", "M: supply chain", 4, "Pins present; audit result recorded", "requirements.txt")
DATA("sec_xss", "XSS and injection sweep on pages", "Check inputs rendered into pages (notes, inbox, decide).",
     "tools/site_audit.py | Static scan for innerHTML with user text | Fix",
     "", "M: owner-only inputs but real", 6, "Scan clean or fixed", "tools/site_audit.py")
DATA("sec_control", "Control branch inbox hardening", "The phone writes commands through the control branch; validate every command.",
     "tools/init_control_branch.py and control/ rules (read only here) | Command schema | Replay protection",
     "", "H: remote channel", 6, "Schema doc and test cases", "tools/init_control_branch.py")

# ============================ RISK: risk, capital, payouts, scaling (600 h) ============================
# Owner-approved sizing stays: eval two_week room_f 0.4 kept to session 80. Prices: Builder 50K $91.80, 25K $63 / $43, Rapid EOD 25K $97.20.
RISK("aegis_rules_watch", "AEGIS rule watch (exists)", "Daily watch of 46 MFFU rule fields already exists.",
     "Keep tools/rules_watch.py running | Review changes weekly | Link to risk R01",
     "", "H: rule changes cost evals", 2, "tools/rules_watch.py exists with a daily job", "tools/rules_watch.py", status="done", next="Read the weekly diff.", program="AEGIS")
RISK("aegis_intraday_mll", "AEGIS intraday MLL model (open losses)", "Compliance ledger only sees closed trades; MFFU counts open losses against the floor.",
     "Design with tick/bar path inside each trade | Extend tools/compliance_audit.py with an intraday floor estimate | Mark approximate",
     "", "H: a breach is an account death", 12, "Ledger shows intraday-min room per trade", "tools/compliance_audit.py", program="AEGIS")
RISK("aegis_news_ban", "AEGIS funded news ban (Rapid) enforcement check", "Confirm bots stand down -2/+2 min around Tier-1 on Rapid.",
     "engine/news.py and engine/rapid.py review | Replay Rapid-style days | Test",
     "@data_econ", "H: rule on funded", 6, "Replay shows zero entries in the window", "engine/news.py", program="AEGIS")
RISK("aegis_hedge", "AEGIS cross-account hedge guard (exists) re-test", "Hedge guard and hand-trade truth must catch opposite positions across accounts.",
     "engine/hand_hedge.py and engine/multi_account.py | Scenario tests incl. hand trades | Record",
     "", "H: hedging breaks MFFU rules for every account", 6, "Scenarios pass including hand trades", "engine/hand_hedge.py", status="in_progress", next="Add 3 hand-trade scenarios to the hedge tests.", program="AEGIS")
RISK("aegis_keepalive", "AEGIS 7-day inactivity keep-alive (exists)", "Keep-alive trades one micro on day 6/7 with owner-approved ON state.",
     "engine/keepalive.py | Clock check (engine/clock7.py) | Dec 10 15:30-16:00 plan",
     "", "H: inactivity forfeits profits (R05)", 3, "Keep-alive exists and is tested", "engine/keepalive.py", status="done", next="Watch Dec 9-10.", program="AEGIS")
RISK("aegis_circuit", "AEGIS circuit breaker audit", "Review engine/circuit_breaker.py thresholds against current rules.",
     "Read thresholds | Compare to ACCOUNT_RULES | Replay worst week",
     "", "H: last line before a breach", 6, "Thresholds table with rule citation", "engine/circuit_breaker.py", program="AEGIS")
RISK("aegis_sizing", "AEGIS sizing policy audit", "Verify sizing never exceeds rule micros and room in any account state.",
     "engine/sizing.py and engine/risk_policy.py | Property tests over states | tests/sizing_pins.py",
     "", "H: size is the lever that kills accounts", 8, "Property tests pass over 10,000 random states", "tests/sizing_pins.py", program="AEGIS")
RISK("aegis_consistency", "AEGIS consistency rule planner", "Avoid payout holds (best day > 50% of cycle).",
     "engine/payout_plan.py and engine/payout_ready.py | Simulate cycles | Early warning when one day exceeds 40%",
     "", "H: R11 payout hold", 8, "Warning fires in a simulated big-runner cycle", "engine/payout_ready.py", program="AEGIS")
RISK("aegis_gap", "AEGIS gap-through-stop stress", "Model a stop skipped by a gap or halt.",
     "Worst gaps in data | Loss beyond stop | Effect on room",
     "@r37", "H: tail risk", 6, "Stress table in $ per account", "tools/lit_risk.py", program="AEGIS")
RISK("aegis_risk_register", "AEGIS risk register update", "Add missing risks (data vendor loss, MFFU account closure, PC disk full, bad update).",
     "research/ops/risks.json | python tools/risk_register.py --write | Review",
     "", "M: keeps R01-R12 alive", 3, "New rows with $ impact and action", "tools/risk_register.py", program="AEGIS")
RISK("aegis_card", "AEGIS single risk card", "One card: worst case today in $ across accounts.",
     "Aggregate room across accounts | As-of stamp | Link to towers",
     "@tower_data", "H: one number the owner needs", 8, "Card matches compliance ledger", "tools/compliance_audit.py", program="AEGIS")
RISK("aegis_dll", "AEGIS daily loss soft limit behaviour", "Check bots honour DLL pause rules.",
     "Review engine/account_b.py DLL handling | Replay days at the limit | Report",
     "", "M: pause vs fail difference", 4, "Replay confirms pause not breach", "engine/account_b.py", program="AEGIS")
RISK("midas_truth", "MIDAS money truth page (exists)", "Paid / Spent / Net / Open sim page built 2026-12-07.",
     "Keep tools/web_public/business/truth.html and money/truth.json | Test | Link",
     "", "H: financial truth", 2, "Page and data exist", "tools/web_public/business/truth.html", status="done", next="Add the Decide card for drafts.", program="MIDAS")
RISK("midas_reconcile", "MIDAS three-way reconciliation", "Reconcile NinjaTrader balances, MFFU dashboard numbers (owner-entered) and trades.json.",
     "tools/truth_check.py | Define tolerance | Report mismatch in $ | Add the fill-to-ledger check with engine/nt_recon.py (daily, diff in dollars)",
     "@midas_truth", "H: wrong numbers already happened (board read paper twin)", 8, "Reconciliation table with tolerance", "tools/truth_check.py", program="MIDAS")
RISK("midas_fees", "MIDAS fee and expense ledger", "All eval/reset/data fees as ledger rows with receipts reference.",
     "Draft expenses card (confirm-purchases $300.40) | tools/money_import.py | Owner confirms",
     "@midas_truth", "H: honest net", 6, "Ledger rows confirmed by the owner", "tools/money_import.py", program="MIDAS")
RISK("midas_tax", "MIDAS tax set-aside", "Quarterly estimate and set-aside rule on payouts.",
     "tools/tax_ledger.py | Estimate in $ | Not tax advice note",
     "@midas_fees", "M: payouts are taxable income", 6, "Estimate and set-aside line on the page", "tools/tax_ledger.py", program="MIDAS")
RISK("midas_roi", "MIDAS strategy ROI by dollar", "Net after eval fees per strategy and account.",
     "tools/roi_build.py | By account | Include failed evals",
     "@midas_fees", "H: decides what to buy", 6, "ROI table matches ledger", "tools/roi_build.py", program="MIDAS")
RISK("midas_budget", "MIDAS buy budget guard", "Max $150 per buy round and buy gate checks.",
     "engine/buy_gate.py | Tests | Decide card text",
     "", "H: owner rule", 3, "Budget check test", "engine/buy_gate.py", program="MIDAS")
RISK("midas_cashflow", "MIDAS 12-month cash-flow scenarios", "Cash flow under good/typical/bad cases from the portfolio Monte Carlo.",
     "research/kit/mc.py | 3 scenarios | Monthly table",
     "@kit", "H: plans in $ not R", 10, "Table with percentiles", "research/kit/mc.py", program="MIDAS")
RISK("midas_sim_real", "MIDAS keep sim and real separate", "Never mix simulated (sim-funded) and real money on any page.",
     "Audit pages | Label rule | Test in numbers_audit",
     "", "H: documented principle", 4, "Audit passes", "tools/numbers_audit.py", program="MIDAS")
RISK("midas_payout_ledger", "MIDAS payout ledger", "Every payout request, status, amount and date.",
     "engine/payout_detect.py | Ledger | Consistency with MFFU emails entered by owner",
     "@midas_truth", "H: money", 6, "Ledger complete for all payouts", "engine/payout_detect.py", program="MIDAS")
RISK("odyssey_fleet", "ODYSSEY fleet plan (exists) review", "Review the fleet plan and slots against MFFU limits (5 sim funded, evals 10).",
     "engine/fleet_mgr.py and docs/MORE_ACCOUNTS.md | MFFU_RULES_RECHECK_2026-12-02.md | Update",
     "", "H: scaling plan", 6, "Plan lists each slot with its purpose and cost", "engine/fleet_mgr.py", program="ODYSSEY")
RISK("odyssey_rapid50", "ODYSSEY Rapid 50K buy plan", "The Rapid EOD 50K buy (~Dec 18 or Jan 5 per plans) with max 2 re-buys.",
     "Buy plan in money_book.next_buy | Multi-Rapid bot readiness (R2-1..R2-5) | Owner yes/no",
     "@rapid_multi", "H: next scaling step", 6, "Written plan with $ and conditions", "docs/RAPID_EOD_SETUP.md", status="blocked: owner decision and multi-Rapid support", program="ODYSSEY")
RISK("odyssey_5th", "ODYSSEY fifth sim payout moves to live (R06)", "Plan for the payout that converts an account to live and sleeps the others.",
     "docs/RISK_REGISTER.md R06 | Timeline simulation | Warning text before the PAYOUT READY push",
     "@aegis_risk_register", "H: ~$1,969/month at stake per Rapid 50K estimate in the register", 6, "Warning text in payout_ready and a timeline", "engine/payout_ready.py", program="ODYSSEY")
RISK("odyssey_copy", "ODYSSEY copy-trading latency across accounts", "Measure the lag when one signal runs on several accounts.",
     "engine/copy_accounts.py and multi_account.py | Latency by account | Fill spread",
     "@r37b", "M: scale increases slippage", 8, "Latency table by account count", "engine/copy_accounts.py", program="ODYSSEY")
RISK("odyssey_size_ladder", "ODYSSEY size ladder (MNQ to NQ)", "Rules for when to move up contract size on funded accounts.",
     "engine/scale_plan.py | Risk of ruin by size | Gates",
     "@r35", "M: higher size, higher variance", 8, "Ladder with gates and ruin numbers", "engine/scale_plan.py", program="ODYSSEY")
RISK("odyssey_firm_rules", "ODYSSEY rule recheck cadence", "Re-read MFFU help pages on a schedule and diff.",
     "tools/rules_watch.py + MFFU_RULES_RECHECK docs | Monthly | Diff to owner when relevant",
     "@aegis_rules_watch", "H: MFFU only", 3, "Monthly recheck doc", "docs/MFFU_RULES_RECHECK_2026-12-02.md", program="ODYSSEY")
RISK("odyssey_month_plan", "ODYSSEY monthly plan in dollars", "Plan table: expected $/month by account with the downside case.",
     "tools/money_roadmap.py | Bad case (2025-like: 50K pass ~32%) | One table",
     "@midas_cashflow", "H: owner thinks in $", 6, "Plan table with 3 cases", "tools/money_roadmap.py", program="ODYSSEY")
RISK("r35", "Conditional recovery curves", "Empirical drawdown-recovery times conditional on depth and state (R35).",
     "Replay and MC | KS test vs unconditional | Output curves",
     "@kit", "M: shapes sizing", 10, "Curves with CI and a verdict", "research/kit/mc.py", program="R35")
RISK("r36", "Complementarity and marginal pass-rate", "Marginal value of each strategy to portfolio pass rate (R36).",
     "Pairwise tail correlation | MC with and without each | Report",
     "@kit", "H: what to add next", 10, "Marginal table with CI", "research/kit/mc.py", program="R36")
RISK("risk_mc_state", "Eval Monte Carlo with state dependence", "Add regime/streak-aware resampling to mc.py (R34).",
     "Compare iid, 5-day block, regime-block bootstrap | Pass-rate differences | Pick the default",
     "@r34", "H: pass odds drive purchases", 12, "Pass rate by method tabled", "research/kit/mc.py")
RISK("risk_kelly", "Fractional-Kelly bound study (research only)", "Compare room_f 0.4 (owner-approved) with Kelly-style bounds; no live change.",
     "Optimal fraction from replay | Ruin probability | Report",
     "@kit", "M: context for the approved setting", 6, "Table; no change to approved sizing", "research/kit/mc.py")
RISK("risk_rule_sim", "What-if rule change simulator", "Simulate a changed MLL/DLL/consistency rule on the portfolio.",
     "Parametrize research/kit/mc.py rules | Scenarios from rules_watch | Output $ impact",
     "@aegis_rules_watch", "H: R01 impact in numbers", 8, "Simulator with 5 scenarios", "research/kit/mc.py")
RISK("risk_bad_regime", "Bad-regime plan (2025-like)", "Plan money for the bad case.",
     "Study of 2025 pass rates from the replay | Skip-buy rules | Stop-buying trigger",
     "@midas_cashflow", "H: owner's focus rule", 6, "Rules written and tested in MC", "docs/RISK_REGISTER.md")
RISK("risk_stop_buying", "Stop-buying-evals trigger", "A written trigger when edge decay or rule change means stop buying evals.",
     "Link research/kit/decay.py alarms | Rule thresholds | Owner card | Write the response playbook in order: size down, pause eval buys, notify the owner",
     "@atlas_decay_watch", "H: protects eval fees", 4, "Trigger doc and card", "research/kit/decay.py")
RISK("risk_ruin_dash", "Ruin probability dashboard", "A live number: probability of breaching a floor this week.",
     "MC with current state | As-of | Link tower",
     "@aegis_card", "M: owner-facing", 8, "Number appears with caveat", "research/kit/mc.py")

# ============================ SIM: simulation, validation, criticism, testing (800 h) ============================
SIM("kit", "Research kit (exists)", "The shared research kit: bars, sim fills, stats, Monte Carlo, Bayes, decay.",
    "Keep tests tests/test_research_kit.py and tests/test_mc_engine.py green | Extend through the objectives below",
    "", "H: every study uses it", 2, "research/kit exists with golden test", "research/kit/README.md", status="done", next="Add flow.py, cv.py, guard.py, pit.py as the objectives land.")
SIM("registry_done", "Experiment registry (exists)", "research/registry/experiments.jsonl with schema and checker; 89 rows backfilled from 12-07.",
    "Keep research/registry/check.py running | Every study adds a row",
    "", "H: memory of what died", 1, "Registry file and checker exist", "research/registry/experiments.jsonl", status="done", next="Add rows for every new study.")
SIM("lookahead_exists", "Lookahead audit tool (exists)", "tools/lookahead_audit.py exists.",
    "Review coverage | Extend to PIT data | Run on new studies",
    "", "H: protects every study", 2, "Tool exists", "tools/lookahead_audit.py", status="done", next="Extend with PIT checks (DATA data_pit).")
SIM("sim_placebo_lib", "Placebo suite library", "Direction-random and time-random placebos with fixed seeds and reporting.",
    "research/kit/stats.py placebo (exists) | Add block-time placebos | Report p with N=2000",
    "@kit", "H: required by standard", 6, "Library reports both placebo p-values for any signal", "research/kit/stats.py")
SIM("sim_bhfdr", "BH-FDR across a program's tests", "Benjamini-Hochberg across all sub-questions of a program (kit has Holm).",
    "research/kit/stats.py holm exists | Add bh() | Tests with known answers",
    "@kit", "H: required by standard", 4, "bh() tested on synthetic p-values", "research/kit/stats.py")
SIM("sim_pbo", "Probability of backtest overfitting (PBO)", "Implement PBO via combinatorially symmetric cross validation, cite Bailey et al. (escholarship.org/uc/item/4w1110bb).",
    "new:research/kit/pbo.py | Synthetic test with known overfit | Report PBO per family",
    "@kit", "H: guards HELIX and ideamill style searches", 12, "PBO flags a synthetic overfit and passes a synthetic real edge", "tests/test_research_kit.py")
SIM("sim_dsr", "Deflated Sharpe with honest counts", "Deflated Sharpe exists; wire the global variant counter.",
    "research/kit/stats.py deflated_sharpe | Global n_variants from the registry | Report",
    "@kit @evo_budget", "H: standard", 4, "Verdict output states n_variants source", "research/kit/stats.py")
SIM("sim_blockboot", "Block bootstrap defaults and sensitivity", "Choose block length by data, not by habit.",
    "Politis-White style block length | Compare 3/5/10 days | Report effects on CIs",
    "@kit", "M: CIs depend on it", 6, "Block-length table for LIT and ATLAS", "research/kit/stats.py")
SIM("sim_embargo", "Purge and embargo policy", "Specify purge/embargo for trades that overlap sessions.",
    "Trade durations | Embargo = 1 session default | Test",
    "@ml_purged_cv", "H: label leakage", 4, "Policy doc and test", "research/kit/README.md")
SIM("sim_power", "Power analysis", "How many trades or days are needed to detect an effect.",
    "Simulate injected edges | Minimum detectable effect by n | Table for LIT",
    "@kit", "H: tells which studies are even possible (n ~100 per half)", 8, "MDE table published", "research/kit/mc.py")
SIM("sim_fill_realism", "Fill realism audit", "Check kit fills (market/limit, stop before target, gap fills) against real fills.",
    "tools/fill_check.py | Compare 50 real trades | Report error",
    "@r37", "H: all results depend on fills", 8, "Error table in ticks", "tools/fill_check.py")
SIM("sim_costs_sens", "Cost sensitivity multiverse", "Show every survivor under 1/2/3 ticks and different commissions.",
    "Parametrize costs in sim | Rerun survivors | Plot net vs cost",
    "@kit", "H: cost realism was a prior error ($1.40 vs $1.90)", 6, "Net-vs-cost curves for LIT/ATLAS", "engine/costs.py")
SIM("mv_paths", "MULTIVERSE synthetic path generator", "Generate synthetic NQ days preserving vol clustering and session shape.",
    "Block bootstrap of real days | GARCH-like option | Session shape preserved | new:research/kit/paths.py",
    "@kit", "H: lets us test on unseen worlds", 14, "Synthetic years pass a stylized-facts test", "tests/test_research_kit.py", program="MULTIVERSE")
SIM("mv_null", "MULTIVERSE null worlds (strategies must lose)", "Run every strategy on random-walk worlds; a profit means a bug.",
    "Paths with no structure | LIT, ATLAS, candidates | Net must be <= costs",
    "@mv_paths", "H: catches fake edges and sim bugs", 8, "All strategies lose on null worlds", "research/kit/sim.py", program="MULTIVERSE")
SIM("mv_inject", "MULTIVERSE injected-edge recovery", "Inject known edges and see if the kit's verdict finds them.",
    "Edge sizes 0.05-0.3R | Detection rate | Link to power analysis",
    "@mv_paths @sim_power", "H: validates the validator", 10, "Detection curve published", "research/kit/stats.py", program="MULTIVERSE")
SIM("mv_stress", "MULTIVERSE stress worlds", "Crash, squeeze, low-vol drift, halt-heavy worlds.",
    "Scenario generators | Account survival | Link to AEGIS",
    "@mv_paths", "H: tails", 10, "Survival table per scenario", "tools/lit_risk.py", program="MULTIVERSE")
SIM("mv_param", "MULTIVERSE parameter uncertainty", "Propagate parameter uncertainty into pass-rate intervals.",
    "Sample parameters from posteriors (bayes.py) | MC | Intervals",
    "@kit", "M: honest ranges", 8, "Intervals on pass rates", "research/kit/bayes.py", program="MULTIVERSE")
SIM("mv_altstart", "MULTIVERSE alternate start dates", "Eval start-date sensitivity (path luck).",
    "Start on every trading day | Pass rate by start | Cluster",
    "@kit", "M: eval fees", 6, "Start-date distribution table", "tools/a4_eval_windows.py", program="MULTIVERSE")
SIM("mv_view", "MULTIVERSE fan chart view", "Fan charts of account paths in worlds.",
    "Data JSON | Cockpit chart | As-of",
    "@mv_paths @chart_core", "L: visual", 8, "Fan chart renders", "{SHOT}", program="MULTIVERSE")
SIM("nem_protocol", "NEMESIS red-team protocol", "A fixed attack list every candidate must survive.",
    "List: parameter shift, cost +1 tick, delay 1 bar, data dropout, period flip | Automated | Report",
    "@kit", "H: criticism is a department", 10, "Protocol runs on LIT and ATLAS and writes a report", "research/kit/sim.py", program="NEMESIS")
SIM("nem_perturb", "NEMESIS data perturbation", "Add noise/shift to bars and see if the edge persists.",
    "Price noise 0.5 tick | Time shift 1 minute | Drop 2% bars",
    "@nem_protocol", "H: fragile edges break", 8, "Edge persistence table", "research/kit/bars.py", program="NEMESIS")
SIM("nem_claims", "NEMESIS claim audit of docs", "Check numbers in STATE/LEDGER against their sources.",
    "Sample 30 claims | Trace to file | Report errors",
    "", "H: stale claims already cost trust", 8, "Audit table with error rate", "tools/numbers_audit.py", program="NEMESIS")
SIM("nem_live_rules", "NEMESIS attack on each live rule", "For each LIT rule, test removing and doubling it.",
    "Rule list from STRATEGY.md | Ablation grid | Which rules carry the P&L",
    "@lit_induce", "H: understand what matters", 12, "Rule-contribution table", "tools/lit_ablation.py", program="NEMESIS")
SIM("nem_fill_chaos", "NEMESIS fill chaos", "Delay, partial and rejected fills in the replay.",
    "Fault injection | Account effects | Compare to engine/ninjatrader.py handling",
    "", "M: execution risk", 8, "Chaos table", "tests/test_chaos_live.py", program="NEMESIS")
SIM("nem_review", "NEMESIS second-opinion review gate", "A red-team review before any bot landing (exists as practice).",
    "Checklist new:docs/omega/REDTEAM_CHECKLIST.md | Lead uses | Record",
    "", "H: protects live", 3, "Checklist exists and is linked from SESSION_HANDOFF", "docs/omega/SESSION_HANDOFF.md", program="NEMESIS")
SIM("truth_numbers", "TRUTH numbers audit (exists) extension", "tools/numbers_audit.py covers prices and headlines; extend to Omega docs.",
    "Run it | Add Omega rules | Fix mismatches",
    "", "H: honesty", 4, "Audit green incl. docs/omega", "tools/numbers_audit.py", program="TRUTH")
SIM("truth_check_ext", "TRUTH truth_check extension", "tools/truth_check.py compares published numbers to live truth; add Omega data.",
    "Add titan.json fields | Tolerance | Alarm",
    "@titan_data", "H: stale numbers", 4, "Mismatch test", "tools/truth_check.py", program="TRUTH")
SIM("truth_repro", "TRUTH reproducibility run", "Re-run 5 registry rows from scratch and compare.",
    "Pick rows | Re-run with the kit | Compare numbers",
    "@data_repro_hash", "H: trust in the registry", 8, "5 of 5 reproduce within rounding", "research/registry/experiments.jsonl", program="TRUTH")
SIM("truth_claims", "TRUTH claim ledger for the site", "Every number on a page cites its file and as-of.",
    "Sample pages | Citation JSON | Test",
    "", "M: traceability", 10, "Claim ledger for 10 key numbers", "tools/numbers_audit.py", program="TRUTH")
SIM("truth_doc_test", "TRUTH docs/omega consistency test", "A test that the Omega docs link only existing files and counts match the builder.",
    "new:tests/test_omega_docs.py | Link checker | Builder check",
    "", "M: docs rot", 4, "Test green", "tools/omega/backlog_build.py", program="TRUTH")
SIM("truth_ledger_merge", "TRUTH findings ledger to registry sync", "LEDGER.md and experiments.jsonl should not drift.",
    "Compare LEDGER research entries to registry | Missing rows | Add",
    "@registry_done", "M: one memory", 4, "Sync report", "research/findings/LEDGER.md", program="TRUTH")
SIM("arena_champ", "ARENA champion/challenger framework", "Champion = live LIT/ATLAS; challengers run in paper with identical costs.",
    "Use tools/forward_paper.py and engine/shadow_eval.py | Common ledger | Weekly compare",
    "@kit", "H: how ideas graduate honestly", 14, "Ledger with 3 challengers incl. Drive-T and OF candidates", "tools/forward_paper.py", program="ARENA")
SIM("arena_promo", "ARENA promotion and retirement rules", "Pre-registered promotion (days, trades, PF) and retirement rules.",
    "Write numbers | Align with engine/of_grad.py | Owner approval step",
    "@arena_champ", "H: prevents ad-hoc promotion", 4, "Rules doc and tests", "engine/of_grad.py", program="ARENA")
SIM("arena_board", "ARENA scoreboard page data", "Scoreboard JSON for the cockpit.",
    "Compute weekly | Public-safe | As-of",
    "@arena_champ", "M: visibility", 6, "JSON validates", "tools/web_public/arena/index.html", program="ARENA")
SIM("arena_blitz", "ARENA hidden-paper lane handling", "Hidden paper strategies are tracked but never shown publicly (BLITZ retired by owner 2026-12-07 01:00 ET; paper log keeps running).",
    "tools/blitz_grad_nightly.py status | Registry row | Keep out of public data",
    "", "L: housekeeping", 2, "Hidden items absent from the public backlog json (builder rule)", "engine/blitz_grad.py", program="ARENA", status="in_progress", next="Keep the paper log running.")
SIM("arena_sizeup", "ARENA size-matched comparison", "Compare strategies at the same risk, not the same contract count.",
    "Risk-normalize | Compare PF/DD | Report",
    "@arena_champ", "M: fair comparison", 4, "Normalized table", "research/kit/stats.py", program="ARENA")
SIM("arena_decay", "ARENA live-vs-backtest gap tracking", "Track live minus backtest per strategy (tools/livegap.py).",
    "tools/livegap.py and tools/live_gap_proposal.py | Weekly | Alarm on gap > threshold",
    "", "H: is the backtest still true?", 6, "Weekly gap line", "tools/livegap.py", program="ARENA")
SIM("autopsy", "AUTOPSY trade forensics card", "Per-trade card: setup, entry, tape, exit, and what happened next.",
    "tools/trade_gallery.py and engine/trade_card.py | Add MFE/MAE and levels | Public-safe",
    "", "H: learning from each loss", 10, "Cards for all trades of the last month", "engine/trade_card.py", program="AUTOPSY")
SIM("autopsy_taxonomy", "AUTOPSY loss taxonomy", "Classify losses (stop-hunt, trend continuation, news, execution, rule breach).",
    "tools/win_loss_anatomy.py | Taxonomy codes | Counts by month",
    "@autopsy", "H: what to fix first", 8, "Taxonomy table 2026", "tools/win_loss_anatomy.py", program="AUTOPSY")
SIM("autopsy_hindsight", "AUTOPSY hindsight guard", "Rule: any 'would have saved it' claim must be tested out of sample.",
    "Checklist | Link to registry | Reject post-hoc stories",
    "@autopsy_taxonomy", "H: avoids fitting noise", 3, "Checklist in docs/omega/SESSION_HANDOFF.md", "docs/omega/SESSION_HANDOFF.md", program="AUTOPSY")
SIM("autopsy_weekly", "AUTOPSY weekly digest", "One page each Friday: trades, why, what to test.",
    "tools/weekly_review.py | Plain words | Owner short format",
    "@autopsy", "M: owner reads", 6, "Digest for 4 weeks", "tools/weekly_review.py", program="AUTOPSY")
SIM("autopsy_tape", "AUTOPSY tape replay for tick days", "Replay the tick tape around each trade.",
    "Needs tick days | Chart | Link",
    "@autopsy @tick_features", "M: needs data", 8, "Tape card on a recorded day", "{SHOT}", program="AUTOPSY", status="blocked: needs tick days that include a bot trade")
SIM("ghost_ledger", "GHOST missed-trade ledger", "The missed-trade ledger (tools/missed_audit.py) is empty until day bundles carry thoughts.jsonl.gz.",
    "Fix the bundle path | Run missed_audit | Report $ missed",
    "", "H: missed money is the cheapest to find", 8, "Ledger non-empty with reasons", "tools/missed_audit.py", program="GHOST", status="blocked: waits for day bundles with thoughts.jsonl.gz on the PC")
SIM("ghost_blocked", "GHOST blocked-by-guard setups", "Setups the guards blocked (news, cap, room) and their outcome.",
    "engine/guards.py logs | Join to replay | $ table",
    "@ghost_ledger", "M: guard cost", 6, "Guard cost table", "engine/guards.py", program="GHOST")
SIM("ghost_paper", "GHOST ghost trades (paper of skipped setups)", "Paper-trade every skipped setup to measure the cost of every filter.",
    "Log skipped setups with reason | Simulate | Weekly net",
    "@ghost_ledger", "M: each filter's real price", 8, "Weekly ghost net by reason", "tools/missed_audit.py", program="GHOST")
SIM("ghost_reasons", "GHOST reason codes", "Standardize skip reasons across modules.",
    "Code list | Update engine logs | Tests",
    "", "L: hygiene", 6, "Code list adopted", "engine/thoughtlog.py", program="GHOST")
SIM("ghost_late", "GHOST late-entry cost", "What late or delayed entries cost.",
    "Delay distribution | Cost per minute | Fix candidates",
    "@r37b", "M: execution", 4, "Cost per minute table", "tools/fill_speed.py", program="GHOST")
SIM("r34", "Path dependency study", "Serial dependence in trade R and its effect on MC pass rates (R34).",
    "Runs test, Ljung-Box | iid vs block bootstrap pass rate | Report",
    "@kit", "M: validates the MC", 8, "Dependence verdict and effect on pass rate", "research/kit/mc.py", program="R34")
SIM("r39", "Signal redundancy matrix", "Trade-overlap and information overlap across every strategy and survivor (R39).",
    "Collect trade lists | Overlap and MI | Effective N strategies",
    "@kit", "H: independence of bets", 8, "Matrix and effective N", "study_overlap.py", program="R39")
SIM("test_plan", "Test plan per area", "One table: area, suite, run time, last green date, owner file.",
    "tests/suite_map.py and suite_times.json | Add missing areas | Link from README",
    "", "M: the owner pays for test time", 6, "Table covers all areas", "tests/suite_map.py")
SIM("test_coverage", "Engine module test coverage map", "Which engine modules have no test.",
    "Import map from tools/module_map.py | Test mapping | Gap list ranked by live risk",
    "", "H: live-tagged modules first", 8, "Ranked gap list", "tools/module_map.py")
SIM("test_golden_replay", "Golden live-replay test upkeep", "Keep tests.test_lit_live (live loop = backtest) and the update gate in sync.",
    "python -X utf8 -m tests.test_lit_live | Pin results | Alert on drift",
    "", "H: key check from CLAUDE.md", 3, "Test green and pinned", "tests/test_lit_live.py", status="in_progress", next="Re-run tests.test_lit_live and pin the numbers.")
SIM("test_sizing_prop", "Property tests for sizing and room rules", "Randomized state tests.",
    "tests/sizing_pins.py base | Hypothesis-like random | 10,000 states",
    "", "H: live safety", 8, "Property tests pass", "tests/sizing_pins.py")
SIM("test_flaky", "Flaky and known-red tracking", "Record known reds (Data City, olympus_render i., etc.) and fail only on new ones.",
    "STATE known reds | JSON list | Runner compares",
    "@test_plan", "M: saves time", 6, "Runner reports new reds only", "tests/run_area.py")
SIM("test_browser", "Browser suite stability", "Make browser suites stable under the shared lock.",
    "tests/browser_lock.py | Timeouts | Retry only on lock",
    "", "M: browser tests are 2-minute waits", 8, "10 consecutive green runs", "tests/browser_lock.py")
SIM("test_omega_fixtures", "Omega page fixtures", "Fixtures for every Omega page so tests need no live data.",
    "tests/fixtures pattern | titan.json fixture | Offline tests",
    "@titan_data", "M: sparse checkouts", 6, "Pages render from fixtures", "tests/fixtures")
SIM("test_mutation", "Mutation spot-checks on safety code", "Flip conditions in sizing/guards and confirm tests fail.",
    "Hand-picked 30 mutations | Run | Fix gaps",
    "@test_sizing_prop", "M: tests that cannot fail are useless", 8, "30 of 30 mutations caught or tests added", "engine/sizing.py")
SIM("test_ship", "Ship gate review", "Review tools/ship.py steps for coverage vs time.",
    "Read tools/ship.py | Cost per run | Gaps",
    "", "L: housekeeping", 3, "Review note", "tools/ship.py")

# ============================ INV: inventions (700 h) ============================
# Each invention has a kill criterion. A tool that is not used in four weeks is retired.
# --- GENESIS: idea generation, defined here as the pipeline from a raw idea to a registered, falsifiable experiment ---
INV("gen_intake", "GENESIS idea intake and dedupe", "A way for the owner or a session to drop a raw idea and have it checked against docs/TESTED_AND_REJECTED.md and the registry before any work.",
    "Text similarity against 571 rejected lines and 89 registry rows | Phone-friendly one-line intake (Board note) | Output: new, duplicate of X, or variant of X",
    "@registry_done", "H: stops re-testing dead ideas (60+ rejected per night already)", 14, "Duplicate and variant detection on 20 known ideas with >= 85% agreement with a manual check", "{REG}", program="GENESIS")
INV("gen_template", "GENESIS pre-registration template generator", "Turn an idea into a DESIGN.md with variants declared, splits, costs, pass/fail.",
    "Template from research/orderflow/PREREG_ticks.md and the 12-07 DESIGN.md files | Fill from intake | Commit-before-run reminder",
    "@gen_intake", "H: pre-registration discipline at low cost", 10, "Template generates a valid spec for 3 sample ideas", "research/orderflow/PREREG_ticks.md", program="GENESIS")
INV("gen_anoms", "GENESIS anomaly scanner feed", "Use tools/quant_anoms.py output as an idea source, always under multiple-test control.",
    "Read tools/quant_anoms.py | Count tests globally | Push only BH-FDR survivors to intake",
    "@sim_bhfdr", "M: anomalies without control are noise", 8, "Scanner output lists FDR level and test count", "tools/quant_anoms.py", program="GENESIS")
INV("gen_failures", "GENESIS failure-mining", "Mine the rejected list for what almost worked (nearest misses) and for classes never tried.",
    "Parse docs/TESTED_AND_REJECTED.md | Cluster by family | Gap map of untested classes",
    "@gen_intake", "M: finds blind spots", 8, "Gap map with 10 untested families", "docs/TESTED_AND_REJECTED.md", program="GENESIS")
INV("gen_literature", "GENESIS literature register", "A register of real papers/books behind each idea family, with exact citations and what they claim; no invented references.",
    "research/orderflow/LITERATURE.md as the model | One row per family | Mark 'not verified' where only secondary sources were read",
    "", "M: keeps claims honest", 8, "Register covers 20 families with real citations", "research/orderflow/LITERATURE.md", program="GENESIS")
INV("gen_queue_rank", "GENESIS priority score for ideas", "Rank queue by expected information (power, novelty, data available, cost).",
    "Score formula | Compare ranking with owner choices | Update weekly",
    "@sim_power", "M: spend time on testable things", 6, "Ranked queue for the next 20 ideas", "research/learn_queue.json", program="GENESIS")
# --- QUANTUM: mathematical tools (each is a hypothesis about a tool, not a claimed edge) ---
INV("q_evt", "QUANTUM extreme-value tails of R", "Fit generalized Pareto tails to trade R to size worst-day risk better than normal assumptions.",
    "Peaks-over-threshold on LIT/ATLAS R | Tail index CI | 1-in-100-day loss in $ | Compare to MC",
    "@kit", "H: eval floors are tail events", 12, "Tail estimate with CI and backtest of exceedances", "research/kit/mc.py", program="QUANTUM")
INV("q_snell", "QUANTUM optimal-stopping exits", "Approximate the optimal exit (Snell-envelope style) with a state-space on MFE/time and compare to the live rules.",
    "Discretize state (R, time) | Dynamic programming on replay | Out-of-sample value vs rule-based exit",
    "@r20 @r28", "M: could replace hand exits", 20, "Out-of-sample net above live exit in both halves or REJECTED", "{REG}", program="QUANTUM")
INV("q_transfer", "QUANTUM transfer entropy lead-lag", "Measure directed information flow between NQ, ES and others.",
    "Binned returns | Transfer entropy with shuffled null | Compare to linear lead-lag",
    "@vector_leadlag", "L: curiosity with a hard null", 10, "Significant flow beyond null or REJECTED", "{REG}", program="QUANTUM")
INV("q_copula", "QUANTUM copula tail dependence between strategies", "Do LIT and ATLAS lose together in the tails?",
    "Empirical copula | Lower-tail dependence | Effect on portfolio MC",
    "@r36", "M: complements R36", 8, "Tail dependence number with CI", "{REG}", program="QUANTUM")
INV("q_dfa", "QUANTUM Hurst/DFA multi-scale state", "Detrended fluctuation analysis as a state variable.",
    "DFA exponent on 5m returns by day | Stability | LIT outcome by exponent bucket",
    "@spectrum_variance", "L: low prior", 8, "Ordering or REJECTED", "{REG}", program="QUANTUM")
INV("q_entropy", "QUANTUM path entropy", "Entropy of price path ordinal patterns as a complexity state.",
    "Permutation entropy | Compare with realized vol | Outcome by bucket",
    "@kit", "L: low prior", 6, "Beyond-vol information or REJECTED", "{REG}", program="QUANTUM")
INV("q_wasserstein", "QUANTUM Wasserstein distance for regime shift", "Distance between return distributions as a drift alarm.",
    "Rolling windows | Distance series | Compare with PSI",
    "@sent_features", "M: complements SENTINEL", 8, "Alarm lead time vs placebo", "{REG}", program="QUANTUM")
INV("q_kalman", "QUANTUM Kalman-filtered adaptive level", "A filtered 'fair value' as a dynamic level for sweeps.",
    "State-space model (numpy) | Compare with VWAP and session boxes | Net R by distance",
    "@kit", "L: replaces a heuristic with a model", 10, "{SURV} or REJECTED", "{REG}", program="QUANTUM")
INV("q_signatures", "QUANTUM path signatures as features", "Truncated path signatures of the last N minutes as model inputs.",
    "Compute depth-3 signatures | Purged CV | Compare with simple features",
    "@ml_features", "L: heavy, test first with kill criterion", 14, "Beats simple features OOF by a CI-excluding margin or dropped", "{REG}", program="QUANTUM")
INV("q_bayes_opt", "QUANTUM Bayesian optimization with honest counting", "Optimize LIT-like params with a global trial counter and sealed holdout.",
    "Gaussian-process optimizer (numpy) | Trial counter | Holdout",
    "@helix_holdout", "L: search tool", 10, "Run logged with trial count; verdict", "{REG}", program="QUANTUM")
# --- product and workflow inventions ---
INV("inv_radar", "Liquidity radar display", "A radar of nearby levels by distance and strength around current price.",
    "Use TIDAL scores | Polar chart | Touch to inspect",
    "@tidal_strength @chart_core", "M: owner wants to see structure", 10, "Radar renders with fixture levels", "{SHOT}")
INV("inv_sweepmeter", "Sweep probability meter", "A single meter: how likely price is to sweep a nearby level in the next hour (calibrated).",
    "Model on TIDAL features | ORACLE calibration | Hide if uncalibrated",
    "@oracle_cal @tidal_strength", "M: depends on calibration", 14, "Calibrated Brier skill > 0 or hidden", "{REG}")
INV("inv_daycompass", "Day-type compass", "Trend / rotation / shock estimate by 10:30 with confidence.",
    "MORPHEUS labels | Intraday classifier | Display",
    "@morph_labels", "M: context", 10, "Accuracy above persistence baseline", "{REG}")
INV("inv_whatif", "Eval what-if slider", "Drag room_f, start date and costs and see pass odds (read only).",
    "research/kit/mc.py as backend | Precomputed grid JSON | UI",
    "@kit", "M: owner understands trade-offs", 12, "Slider matches mc.py on 10 points", "research/kit/mc.py")
INV("inv_counterfactual", "Counterfactual explorer", "Drag stop or target on a past trade and see the replayed result.",
    "Replay engine on 1m bars | Cost-in | UI | Offer a public-safe read-only mode for the owner",
    "@titan_replay", "M: learning tool", 14, "Result equals sim.simulate for the same inputs", "research/kit/sim.py")
INV("inv_rulediff", "Rule diff viewer", "Show differences between live_model versions with effect on replay.",
    "tools/model_versions.py hashes | Diff JSON | Replay both",
    "", "H: strategy changes are rare and critical", 8, "Diff between two versions with $ effect", "tools/model_versions.py")
INV("inv_badges", "Evidence badges on every number", "A small badge that says: live, replay, estimate, paper, and as-of.",
    "Badge spec | Apply to key tiles | Tests",
    "@hud_number", "H: trust", 8, "Badges on all hero numbers", "tools/web_public/olympus/asof.js")
INV("inv_reportcard", "Self-documenting backtest report card", "Every study auto-produces a one-page card in plain words.",
    "Template | From registry row | Link | Add a shareable image version with no account data",
    "@evo_auto", "M: owner short-format", 10, "Cards generated for 10 rows", "research/registry/experiments.jsonl")
INV("inv_query", "Natural-language query of the registry", "Ask 'what did we try on news?' and get rows.",
    "Keyword/BM25 first (no paid API) | Return rows | Phone UI",
    "@registry_done", "M: memory access", 8, "Top-3 correct for 20 test questions", "research/registry/experiments.jsonl")
INV("inv_dna", "Strategy DNA fingerprint", "A compact descriptor of a strategy's trade set (times, sides, hold, R distribution) to detect redundancy.",
    "Feature vector | Distance | Link to R39",
    "@r39", "M: finds clones", 8, "Clones in the registry flagged", "{REG}")
INV("inv_tradecluster", "Trade clustering", "Cluster all trades by context and outcome to find hidden types.",
    "Features | k-means / HDBSCAN | Stability",
    "@ml_features", "M: discovery tool", 10, "Stable clusters with different outcomes or dropped", "{REG}")
INV("inv_halflife", "Edge half-life estimator", "From decay.py outputs estimate how long an edge lasts after discovery.",
    "Across registry survivors | Survival curve | Prior for new ones",
    "@r38", "M: prior for decay", 6, "Estimate with wide CI stated", "research/kit/decay.py")
INV("inv_weather", "Market weather map", "Vol, trend, news as a weather metaphor panel (Immersive mode).",
    "Map signals to icons | Honest legend | Terminal fallback",
    "@ds_modes @inv_daycompass", "L: delight", 8, "Panel with legend", "{SHOT}")
INV("inv_video", "Replay to shareable clip", "Export a day's replay as a short video.",
    "Canvas capture | 10 s max | Private by default",
    "@titan_replay", "L: sharing", 8, "Clip generated on a phone", "{SHOT}")
INV("inv_voice", "Voice morning brief", "Spoken morning brief on the phone (Jarvis voice exists).",
    "tools/morning_brief.py text | Web speech API | Off by default",
    "", "L: delight", 6, "Brief spoken from text", "tools/morning_brief.py")
INV("inv_scheduler", "Eval purchase scheduler", "Suggest the best week to start an eval given edge health, calendar and rule recheck.",
    "Inputs: decay alarm, news calendar, fees | Rule | Owner card",
    "@risk_stop_buying", "H: eval fees", 8, "Suggestion with reasons on a card", "engine/buy_gate.py")
INV("inv_letter", "Weekly research letter", "A one-page letter every Sunday: progress, rejects, next week.",
    "From registry diff | Plain words | Phone",
    "@ab_nightly_brief", "M: owner updates", 6, "Letter for 4 weeks", "tools/weekly_review.py")
INV("inv_idea_votes", "Owner priority vote on ideas", "A two-button card so the owner can nudge priority.",
    "Decide card | Writes to the queue | No live effect",
    "@gen_queue_rank", "L: owner voice", 4, "Votes change queue order", "tools/web_public/inbox/index.html")
INV("inv_costacct", "Experiment cost accountant", "Track compute and tokens per study to rank value for usage.",
    "Log per study | Cost per verdict | Weekly report",
    "", "M: owner usage rule", 6, "Cost report for 10 studies", "tools/cost_alarm.py")
INV("inv_kalshi", "Kalshi K8 conditions follow-up", "Keep paper K8 under forward review; no live (no key on the PC).",
    "tools/kalshi_forward.py | Weekly | Compare to conditions study",
    "", "L: separate program", 6, "Weekly forward line", "tools/kalshi_forward.py", status="in_progress", next="Read the weekly forward line.")
INV("inv_healthcity", "Operations city view", "Citadel health as a small city: each building is a service with a status.",
    "Services list | Bind to freshness SLA | Reuse city engine",
    "@city_data_bind", "L: delight", 10, "Health states visible", "tools/web_public/olympus/sla.json")
INV("inv_ncells", "Garden of forking paths counter", "Show the global number of tests run next to every 'significant' claim.",
    "Registry n_variants | Badge | Honest text",
    "@evo_budget", "H: multiple testing made visible", 4, "Counter on every verdict card", "research/registry/experiments.jsonl")
INV("inv_oracle_letters", "Verdict language standard", "A fixed vocabulary: SURVIVOR, LEAD, REJECTED, NOT-YET, PAPER-SHADOW (as the registry already uses).",
    "Define meanings | Apply to docs | Tests",
    "@registry_done", "M: consistency", 3, "Glossary file and linter", "research/registry/SCHEMA.md")

# ============================ second wave of specific items (named so the first wave stays readable) ============================
# --- EDGE: re-tests of existing studies with the kit, and live-rule sensitivities ---
EDGE("lit_sessions", "LIT session box choice", "Which of the Asia (3 windows), London (3), NY (4) and premarket boxes carry the edge, and which only add noise.",
     "tools/lit_sessions.py as base | Drop-one-box ablation on the live replay | 4-period table | Plateau check",
     "@kit", "M: the box list is a design choice, never ablated on 2021-25 with costs", 10, "Drop-one table; boxes with no effect flagged", "{REG}")
EDGE("lit_lessons", "LIT lessons synthesis", "One table of every filter ever tested on LIT and its $ effect, so the next idea is judged against the pattern.",
     "Parse docs/TESTED_AND_REJECTED.md for LIT rows | Table: idea, $ effect, why it failed | Link in STRATEGY_REGISTRY",
     "", "H: 60+ rejected filters point at one structural reason", 8, "Table of >= 40 filters with the shared pattern written", "docs/TESTED_AND_REJECTED.md")
EDGE("lit_stophunt", "LIT stop-hunt behaviour after entry", "Measure how often price takes the stop 1 tick beyond the extreme and then reverses (stop sized to the tick).",
     "tools/stophunt.py and tools/stophunt_audit.py | Reversal after stop within 30 min | Alternative stops cost vs benefit",
     "@r24", "H: LIT's stop is as tight as it gets, it must be hunted often", 10, "Stop-then-reverse rate with CI and $ cost", "tools/stophunt_audit.py")
EDGE("lit_rule10", "LIT rule 10 (Monday rule, weekly stop) audit", "Check the loss-pack rule on the new months.",
     "tools/lit_losses.py | With/without rule | Net and DD",
     "@kit", "M: live rule with limited forward record", 6, "Effect table; keep or flag", "tools/lit_losses.py")
EDGE("lit_uprisk", "LIT uprisk rules re-validation", "Eval room cap 80%, funded 60% (max $1,500, winner max $2,000): validate on Jul-Dec.",
     "tools/uprisk.py | Replay incl. new months | Effect on pass speed",
     "@kit", "H: sizing owner-approved, evidence refresh only", 8, "Refresh table; no change without owner", "tools/uprisk.py")
EDGE("lit_passspeed", "LIT eval pass-speed refresh (two_week room_f 0.4)", "Refresh pass rate and speed numbers for 50K and 25K using Dec data.",
     "tools/lit_2wk.py and lit_2wk_sizing.py | research/kit/mc.py | Table",
     "@kit", "H: fees depend on it", 8, "Pass rate and days with CI for 50K and 25K", "tools/lit_2wk.py")
EDGE("lit_25k", "LIT on 25K funded lane check", "Check docs/LIT25_FUNDED.md assumptions vs the live record.",
     "tools/lit_25k.py | Compare plan to fills | Update",
     "@kit", "M: lane planning", 6, "Plan vs actual table", "tools/lit_25k.py")
EDGE("combo_forward", "One-account combo forward tracking", "ATLAS on Zlarior's 50K (engine/combo50k.py) is built OFF; track its paper behaviour.",
     "engine/combo50k.py status | Paper log | Compare to a50_eval research",
     "@kit", "M: advice 'add after the 50K passes'", 6, "Forward paper line", "engine/combo50k.py")
EDGE("atlas_v2_shadow", "ATLAS v2 shadow record", "ATLAS v2 pullback-limit was rejected 2026-11-26 but a shadow exists; record whether the rejection holds forward.",
     "engine/atlas_v2.py shadow output | Monthly compare | Decision",
     "", "L: closure on a rejected idea", 4, "Forward shadow numbers", "engine/atlas_v2.py")
EDGE("edge_dol_target", "Draw-on-liquidity as a target alternative", "Use the next liquidity pool as the target instead of the VIX band.",
     "research/dol-targets-2026-12-01 results | Re-run with kit | Compare with R25 variants",
     "@tidal_draw @r25", "M: owner interest in DOL", 12, "{SURV} or REJECTED", "{REG}")
EDGE("edge_regime_guard", "Regime guard retest", "Retest the research/regime_guard idea with MORPHEUS labels.",
     "research/regime_guard files | New labels | Skip bad regime",
     "@morph_labels", "M: old result, new labels", 8, "Effect on net in both halves or REJECTED", "{REG}")
EDGE("edge_handclose", "Cost of hand-closing", "Quantify what owner hand-closes cost versus the model exit.",
     "tools/handclose_cost.py | research/holdclose | Summary in $",
     "", "H: hand-close was the 11-30 bug and a habit risk", 6, "Net $ lost or gained by hand closes", "tools/handclose_cost.py")
EDGE("edge_mnq_nq", "MNQ versus NQ price and fill differences", "Check MNQ trades against NQ-based signals.",
     "tools/mnq_vs_nq.py | Basis and spread | Fill difference",
     "", "M: bots trade MNQ on NQ signals", 4, "Difference table", "tools/mnq_vs_nq.py")
EDGE("edge_smallroom", "Small-room behaviour", "What happens to the edge when room is small and size is cut (12-03 study).",
     "research/smallroom-2026-12-03 | Re-run | Effect on expectancy",
     "@kit", "M: sizing realism", 6, "Registry row", "{REG}")
EDGE("edge_equity_filter", "Equity-curve filter retest", "Trade only when the strategy's equity is above its moving average (engine/equity_filter.py).",
     "tools/equity_filter_study.py | Kit costs | Both halves",
     "@kit", "L: such filters rarely help", 6, "{SURV} or REJECTED", "{REG}")
EDGE("edge_divergence", "Divergence family retest", "Re-run tools/div_search.py ideas under pre-registration.",
     "tools/div_search.py and div_stack.py | Holm over variants | Both halves",
     "@kit", "L: prior low", 8, "{SURV} or REJECTED", "{REG}")
EDGE("lit_gapdays", "LIT on big-gap days", "Behaviour when the overnight gap exceeds 1 ATR.",
     "Gap flags | LIT and ATLAS net R | Size rule candidate",
     "@r17", "M: gap days are fat tails", 6, "Table with n", "{REG}")

# --- MICRO ---
MICRO("tick_schema", "Tick file schema, dedupe and timezone validation", "Make every parquet day validate (UTC ns, side values, bid <= ask, monotonic time).",
      "engine/tickrec.py ingest checks | Validator function | Fail loudly",
      "@tick_days", "H: bad ticks make fake order flow", 6, "Validator passes all recorded days", "engine/tickrec.py")
MICRO("tick_nt_health", "LE_TickRec.cs build health", "Confirm the NinjaScript compiled and records after each update.",
      "build id proof in engine/tickrec.py | Alert only when not compiled | F5 line to owner",
      "@tick_days", "M: silent non-recording loses days", 4, "Alert when no rows for 2 sessions", "ninjatrader")
MICRO("tick_gaps", "Feed outage detection in the tick stream", "Find gaps (> N seconds without trades in RTH) as outage markers.",
      "Gap statistic by minute | Threshold | Flag in daily summary",
      "@tick_schema", "M: data quality", 5, "Outage list per day", "engine/ofsum.py")
MICRO("tick_bars", "Information-driven bars (volume, tick, dollar)", "Build alternative bars from ticks and test whether LIT structure is cleaner in them.",
      "In new:research/kit/flow.py | Bars by volume and ticks | LIT replay on them",
      "@tick_features", "M: only possible on tick days", 10, "Comparison table", "{REG}")
MICRO("tick_replay", "Tick-level replay of LIT limit fills", "Replay LIT entries on ticks to compare to the 1m-open fill assumption.",
      "tools/of_replay_ticks.py as base | LIT limits and 1m confirms | Fill price difference",
      "@tick_days", "H: central execution assumption", 10, "Distribution of fill difference in ticks", "tools/of_replay_ticks.py")
MICRO("tick_sizes", "Trade-size distribution and retail/institutional proxy", "Study print size distribution and the engine/lit_retail.py retail idea on ticks.",
      "Size histogram by session | Small-lot share | Outcome by share",
      "@tick_features", "L: speculative", 8, "Verdict row", "{REG}")
MICRO("flow_level_delta", "Delta at LIT levels by type", "Cumulative delta behaviour at each level type when swept.",
      "Join TIDAL types to tick days | Delta before/after the extreme | Placebo levels",
      "@tidal_levels @tick_features", "M: links TIDAL and POSEIDON", 10, "Table by level type", "{REG}")
MICRO("of_cost", "Order-flow scoring compute budget on the PC", "Nightly OF candidate scoring must stay out of session hours and below a CPU budget.",
      "engine/of_cands.py timing | Quiet window 9:25-16:10 ET rule exists | Report",
      "", "M: the PC is shared with trading", 4, "Timing table; zero in-session load", "engine/of_cands.py")
MICRO("exec_atlas_replay", "ATLAS fill replay on ticks", "Compare ATLAS real fills to the tick tape.",
      "tools/atlas_fills.py | Ticks around fills | Slippage components",
      "@tick_days", "H: the ledger put ATLAS slippage at ~14 ticks median", 8, "Slippage components table", "tools/atlas_fills.py")
MICRO("flow_stoprun", "Stop-run detection in tick time", "Identify stop-run bursts at levels (fast, one-sided, reversing).",
      "Burst definition frozen | Event study | Link to R10",
      "@tick_features", "M: sweep quality in tick time", 10, "Verdict row", "{REG}")
MICRO("flow_mnq_nq", "MNQ versus NQ tick volume share", "How much of NQ flow shows in MNQ ticks and which is better to record.",
      "Record both | Volume ratio | Decide root",
      "@tick_days", "L: recording choice", 4, "Ratio by session", "engine/tickrec.py")
MICRO("flow_half_hour", "Delta and volume by half-hour", "Profile of flow by time of day.",
      "Average delta, volume, spread | Variation | Link to CHRONOS map",
      "@tick_features @chronos_map", "M: time structure of flow", 6, "Profile table", "{REG}")
MICRO("flow_overnight", "Asia and London flow summary", "What flow looks like in the sessions LIT uses for levels.",
      "Session summaries | Compare with NY | Level behaviour",
      "@tick_features", "M: levels are built overnight", 6, "Session table", "{REG}")
MICRO("of_backfill", "Order-flow history backfill via engine/ofbackfill.py", "Use the existing backfill path to increase tick days from NinjaTrader history.",
     "engine/ofbackfill.py | Months to import | Disk check",
     "@tick_history", "H: sample size", 8, "Imported months and day count", "engine/ofbackfill.py")
MICRO("l2_storage", "Depth storage and compression budget", "How many GB per day for top-5 depth and how long we keep it.",
      "engine/depthrec.py RAW_KEEP_DAYS | Sample bytes | Policy",
      "@l2_record", "M: disk", 3, "GB per day number and a keep policy", "engine/depthrec.py", status="blocked: needs a recorded day to measure")
MICRO("l2_replay", "Book replay tool", "Replay depth snapshots with price to see pulls and stacks.",
      "Reader for data/depth parquet | Chart layer | Speed",
      "@l2_qa", "M: needed to look at books at all", 12, "Replay of a recorded day", "{SHOT}", status="blocked: needs recorded books")

# --- AI ---
AI("ai_quantile", "Quantile models for MAE / MFE", "Predict distribution quantiles, not means, for excursions.",
   "Quantile regression and gradient boosting quantile | Pinball loss | Coverage",
   "@r26 @r27", "M: tails matter", 8, "Coverage near nominal OOF", "{REG}")
AI("ai_survival", "Survival models for trade duration", "Cox/discrete-time hazard for time to target/stop.",
   "Features at entry | Concordance OOF | Compare to Kaplan-Meier",
   "@r28 @ml_features", "M: ties R28", 8, "Concordance above baseline", "{REG}")
AI("ai_gam", "Interpretable additive models", "Generalized additive baseline for P(win) with monotone constraints.",
   "Spline terms | Monotone | Plain-words plots",
   "@ml_features @ml_interpret", "M: owner readable", 8, "Plots and OOF metric", "{REG}")
AI("ai_compute", "Compute budget plan", "What fits in the cloud container and the PC without hurting trading.",
   "Measure jobs | Budgets | Scheduling windows",
   "", "M: shared machine", 4, "Budget table", "tools/disk_clean.py")
AI("ai_model_tests", "Model unit and seed tests", "Every model has a determinism test and a leakage test.",
   "Fixed seeds | Golden predictions | Leakage guard",
   "@ml_leakage", "H: reproducibility", 6, "Tests per model in the registry", "research/kit/golden")
AI("ai_adaptive_stop", "Adaptive stop sizing in research", "Stop = f(state) inside the 'one tick beyond the extreme' principle, only to test size rules.",
   "Size multiplier by state | Net $ | Compare to R24",
   "@r24", "L: stops are defined by structure", 8, "Verdict row", "{REG}")
AI("ai_lit_learn", "Audit of engine/lit_learn.py and live_learning.py", "What the live learners learn and whether it changes behavior.",
   "Read engine/lit_learn.py, engine/live_learning.py | Output files | Effect on orders (should be none)",
   "@prom_safety", "H: hidden adaptation risk", 6, "Audit note with effect-on-orders answer", "engine/lit_learn.py")
AI("ai_zeus_audit", "Audit of zeus_learn / zeus_review", "Same for the ZEUS review modules.",
   "engine/zeus_learn.py and zeus_review.py | Outputs | Consumers",
   "@prom_audit", "M: governance", 4, "Audit note", "engine/zeus_review.py")
AI("ai_market_learn", "Weekly market learner evaluation", "Does tools/market_learn_weekly.py produce anything that predicts?",
   "engine/market_learn.py | Score vs naive | Retire or keep",
   "", "M: avoids zombie jobs", 6, "Skill score or retirement", "tools/market_learn_weekly.py")
AI("ai_draw_eval", "Evaluation of the draw learner", "Out-of-sample skill of engine/draw_learner.py (trained by tools/train_draw_learner.py).",
   "Walk-forward | Skill vs naive nearest pool | Report",
   "@tidal_draw", "M: existing model, unknown skill", 8, "Skill score with CI", "engine/draw_learner.py")
AI("ai_watch_audit", "AI watch audit (engine/ai_watch.py)", "Alerts-only AI watch: check false alarms and cost.",
   "Alert counts | Precision | Cost",
   "", "M: notification noise", 4, "Precision table", "engine/ai_watch.py")
AI("ai_forward_vault", "Forward-only holdout vault", "Data after 2026-12-04 is the vault: no candidate sees it until frozen.",
   "Registry rule | Tag rows that touched vault | Test",
   "@helix_holdout", "H: the only truly unseen data", 3, "Rule in docs and the registry schema", "research/registry/SCHEMA.md")
AI("ai_label_noise", "Label noise from fills", "How much do real fill differences change labels (win/loss near target).",
   "Replay vs real outcomes | Disagreement rate | Effect on models",
   "@r37", "M: honest labels", 6, "Disagreement rate", "tools/livegap.py")

# --- RISK / INV ---
RISK("risk_payout_timing", "Payout timing optimum", "When to request payouts to maximize expected cash given consistency and drawdown buffer.",
     "engine/payout_engine.py | MC over cycles | Compare $1,350 vs $1,600 owner question",
     "@aegis_consistency", "H: owner decision (+$87-147 per 6 months estimated)", 8, "Expected-cash table by request level", "engine/payout_engine.py")
RISK("risk_mll_lock", "Trailing floor lock dynamics", "Model the end-of-day trailing floor and its lock at +$100 for each account type.",
     "docs/ACCOUNT_RULES.md rules | Simulation | Test against compliance ledger",
     "@aegis_intraday_mll", "H: core rule", 6, "Model matches ledger on 6 accounts", "docs/ACCOUNT_RULES.md")
INV("inv_timemachine", "Time machine view", "Reconstruct what the system and the numbers looked like at any past date from git, registry and the board.",
    "git history + registry rows | A single date page | Read only",
    "@registry_done", "L: audit trail", 10, "Date page for 5 dates", "research/registry/experiments.jsonl")
INV("inv_waterfall", "Rule contribution waterfall", "A waterfall of how each LIT rule changes net $ (from ablation).",
    "Ablation output | Chart | Plain words",
    "@nem_live_rules", "M: explains the strategy", 6, "Chart for LIT", "{SHOT}")
INV("inv_handoff_gen", "Session handoff generator", "Generate SESSION_HANDOFF content from STATE, registry and board.",
    "Parse STATE sections | Template | Check in tests",
    "", "H: every new session starts cold", 6, "Generated file matches a manual one for a sample date", "docs/omega/SESSION_HANDOFF.md")

# ============================ third wave: balance toward data, risk and validation ============================
DATA("data_bar_timestamps", "Bar timestamp convention audit", "Confirm every source uses the same bar-time convention (open time vs close time) so no 5m bar leaks one bar ahead.",
     "Compare TradingView, NinjaTrader and kit conventions on 20 known bars | Document in research/kit/README.md | Test in tests/test_research_kit.py",
     "", "H: a one-bar shift is a silent look-ahead", 6, "Convention table and a test that fails on a one-bar shift", "tests/test_research_kit.py")
DATA("data_session_defs", "One canonical session-definition table", "Session boxes and the 18:00 trading day defined once for research and live code.",
     "Collect definitions from engine/lit.py, engine/liquidity_map.py, research/kit/bars.py | One JSON table | Equality test across the three",
     "", "H: three copies drift", 8, "Test proves the three agree", "research/kit/bars.py")
DATA("data_events_tier", "Economic event tiering consistency", "Tier-1 labels must match between engine/news.py, engine/news_official.py and data/news/events.csv.",
     "Diff the event lists | One tier table | Test",
     "@data_econ", "H: news ban is a funded rule", 5, "Zero mismatches for the next 90 days of events", "engine/news_official.py")
DATA("data_pc_post", "PC report schema contract", "A versioned schema and fixture for the PC post the site reads.",
     "tools/pc_report.py and engine/lite.py fields | JSON schema | Fixture tests",
     "", "H: many pages depend on one post", 8, "Schema validation in tests", "tools/pc_report.py")
DATA("data_indexes", "Writeup and registry indexes include Omega", "tools/refresh_indexes.py must index the Omega docs.",
     "tools/refresh_indexes.py | Add docs/omega | Test",
     "", "L: findability", 3, "Index lists docs/omega", "tools/refresh_indexes.py")
DATA("data_cleanroom", "Clean-room rebuild", "Rebuild processed data from raw exports in an empty folder and compare hashes.",
     "Scripts in tools/import_tv.py and tools/stitch_tv_chunks.py | Empty dir run | Hash compare",
     "@data_repro_hash", "H: determinism", 10, "Hashes match or differences explained", "tools/stitch_tv_chunks.py")
DATA("data_publish_diff", "Public data diff alarm", "Alert when a public JSON gains a field it never had (privacy drift).",
     "Field-set snapshot | Diff at publish | Block on new private-looking keys",
     "@sec_public_site", "H: privacy", 6, "Seeded new field is caught", "tools/site_privacy.py")
DATA("data_changelog", "Dataset changelog", "A changelog of every dataset change (new file, repair, backfill).",
     "Append-only table in docs/data_catalog.json | Written by the pull tools | Link",
     "@data_catalog2", "M: provenance", 4, "Changes for the last 30 days listed", "docs/data_catalog.json")
DATA("data_resample", "Resampling correctness tests", "5m/15m/1h built from 1m must equal the exported ones.",
     "Compare data/NQ_1m.csv resample with data/NQ_5m.csv | Differences by session | Fix or document",
     "", "M: two sources of truth", 6, "Difference report under 0.1% of bars", "tools/data_audit.py")
RISK("risk_death_causes", "What kills evals", "A table of eval failure causes from replays (one big loss, drift, rule breach).",
     "Replays with research/kit/mc.py | Cause classification | Per-account type",
     "@kit", "H: aim risk work at the real cause", 8, "Cause table with percentages", "research/kit/mc.py")
RISK("risk_buffer", "MFFU buffer rule modelling", "Model the funded buffer (b25_buffer, b50_buffer) in sizing.",
     "docs/ACCOUNT_RULES.md buffer rows | Simulation | Test",
     "@risk_mll_lock", "H: payout eligibility", 6, "Model matches rule rows", "docs/ACCOUNT_RULES.md")
RISK("risk_hand_trades", "Hand-trade risk policy", "Rules for owner hand trades relative to bots (hedge, inactivity, size).",
     "engine/hand_truth.py and hand_hedge.py | Policy page | Card text",
     "", "H: hand trades broke bots before (11-30 bug)", 4, "Policy page and card", "engine/hand_truth.py")
RISK("risk_concentration", "Cross-account concentration cap", "Total open risk across all accounts at one time.",
     "Aggregate risk per account | Cap proposal | Replay of overlapping trades",
     "@aegis_card", "H: same signal on several accounts multiplies risk", 8, "Peak aggregate risk table", "engine/multi_account.py")
RISK("risk_halts", "Halt and limit handling", "Behaviour at price limits and trading halts.",
     "engine/price_limit.py | CME rules | Test",
     "", "M: rare, expensive", 4, "Scenario tests", "engine/price_limit.py")
RISK("risk_failsafe_open", "Open-position failsafe when the PC dies", "Confirm stops sit at the broker/NinjaTrader side, not only in the bot.",
     "engine/ninjatrader.py order lines | Rehearse PC kill in Sim (owner hands) | Document",
     "", "H: R10 PC down in session", 6, "Written proof of server-side stops", "engine/ninjatrader.py", status="blocked: confirming on NinjaTrader Sim101 needs the owner's PC")
RISK("risk_payout_tax_split", "Payout net-of-tax planning", "Plan month-by-month spendable cash after fees and tax reserve.",
     "tools/tax_ledger.py | Midas ledger | One table",
     "@midas_tax", "M: owner cash view", 4, "Table with set-aside", "tools/tax_ledger.py")
SIM("sim_registry_check", "Registry checker v2", "Check schema, hash, splits, n_variants and report paths for every row.",
    "research/registry/check.py | New rules | Run in smoke",
    "@registry_done @data_repro_hash", "H: memory integrity", 6, "Check fails seeded bad rows", "research/registry/check.py")
SIM("sim_report_lint", "Report linter", "Reports must state periods, costs, n, and placebo for every claim.",
    "Template checks | Run on 12-07 reports | Fix",
    "@registry_done", "M: honesty", 6, "Lint on 10 old reports", "research/handoff/2026-12-07/quant/FINAL_REPORT.md")
SIM("sim_review_pass", "Independent reviewer pass", "A second pass (fresh session, different prompt) tries to break each survivor before it reaches the owner.",
    "Checklist in docs/omega/SESSION_HANDOFF.md | Reviewer prompt | Record result in registry",
     "@nem_protocol", "H: criticism department", 4, "Reviewer notes on every survivor row", "docs/omega/SESSION_HANDOFF.md")
SIM("sim_seed", "Seed stability", "Verdicts must not change with the random seed.",
    "Re-run verdict with 10 seeds | Spread | Flag unstable",
    "@kit", "M: bootstrap noise", 4, "Seed table for LIT and ATLAS", "research/kit/stats.py")
SIM("sim_versions", "Library version pinning for research", "Pin numpy/pandas/pyarrow used by the kit.",
    "requirements.txt | Version print in the verdict header | Golden check",
    "", "M: reproducibility", 3, "Verdict header prints versions", "requirements.txt")
SIM("sim_golden_update", "Golden file update protocol", "How to change a golden file safely (who, why, diff).",
    "research/kit/golden README | Two-step approval | Test",
    "@kit", "M: avoids silent changes", 3, "Protocol doc", "research/kit/golden")


# ============================ polish layer: sharper plan / accept / next text, merges and drops (docs/omega/polish/*.py) ============================
# P(key, plan=, accept=, next=, title=, status=, evidence=, purpose=, value=, h=, deps=)  overrides fields of an existing objective (plan as "a | b | c").
# DROP(key, ...)  removes weak or duplicate objectives (other objectives' deps on them are removed). NEW wave items live in the dept files above.
import glob as _glob
import os as _os


def _by_key():
    return {o["key"]: o for o in OBJECTIVES if o.get("key")}


def P(key, plan=None, accept=None, next=None, h=None, deps=None, **kw):
    o = _by_key()[key]
    if plan is not None:
        o["plan"] = [s.strip() for s in plan.split(" | ")]
    if accept is not None:
        o["accept"] = accept
    if next is not None:
        o["next"] = next
    if h is not None:
        o["effort_h"] = int(round(h * VALIDATION_FACTOR))
    if deps is not None:
        o["deps"] = deps.split()
    for k, v in kw.items():
        o[k] = v


def DROP(*keys):
    global OBJECTIVES
    ks = set(keys)
    missing = ks - set(_by_key())
    if missing:
        raise KeyError("DROP unknown keys: %s" % sorted(missing))
    OBJECTIVES = [o for o in OBJECTIVES if o.get("key") not in ks]
    for o in OBJECTIVES:
        o["deps"] = [d for d in o["deps"] if not (d.startswith("@") and d[1:] in ks)]


for _f in sorted(_glob.glob(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "polish", "*.py"))):
    exec(compile(open(_f, encoding="utf-8").read(), _f, "exec"))

# Renumber ids per department after drops so ids run 001..N without gaps (deps are by key, so nothing else changes).
_c = {}
for _o in OBJECTIVES:
    _c[_o["dept"]] = _c.get(_o["dept"], 0) + 1
    _o["id"] = "%s-%03d" % (_o["dept"], _c[_o["dept"]])
