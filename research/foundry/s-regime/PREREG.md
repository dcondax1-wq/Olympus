# s-regime: regime switching over the foundry's trend and reversion members (wave 3, lane s-regime, branch night-1223-s-regime)

Written 2026-12-23 BEFORE any regime run. Committed alone; its commit hash is the proof. Paper research only.
Briefs: research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md (wave 2 wins where they differ). Never touches engine/, server.py,
live_model*.json, sizing, arming, sw.js, tools/build_web_dashboard.py, jarvis/apps.js, tools/quant/harness.py.

## Idea and sources
Trend setups earn on trend days and bleed on range days; reversion setups the opposite. Classify each session BEFORE it opens and
run only the family that fits, or stand aside.
- Ang & Bekaert (2002) "International asset allocation with regime shifts" / Hamilton (1989): markets alternate between a calm and
  a high-volatility state; in the high-volatility state relations break -> a stand-aside class.
- Lo (2004) "The Adaptive Markets Hypothesis": which strategy works depends on the environment -> route by environment.
- Baltussen, Da, Lammers, Martens (2021, JFE) "Hedging demand and market intraday momentum": negative dealer gamma -> dealers hedge
  with the move (trend); positive gamma -> they hedge against it (reversion).
- Crabel (1990) "Day Trading with Short Term Price Patterns": range contraction is followed by expansion (trend), wide days by
  contraction.
- Connors & Alvarez (2008/2009) VIX stretch rules: VIX stretched >= 5% above its 10-day average marks a panic that reverts.

## Already tested (checked first; this is a different test)
- 2026-11-22 edge hunt B "dealer-gamma day-type switch" (GEX < median: ORB trend break, else failed-break fade; one setup pair).
- 2026-11-26 "Day-type classifier + playbook routing" (walk-forward multinomial model, playbooks = LIT/ATLAS/BLITZ setups).
- 2026-12-02 "intermarket / regime brain" (walk-forward next-session regime prediction, accuracy only).
- 2026-12-15 day-1215-regime-revert (fades gated by walk-forward gates refit monthly, 2024-26 only).
- 2026-12-17 own-signal regime switch (each rule's own last 40 signals).
New here: a FIXED rule-based classifier (no model, no refit, thresholds = 2021-25 percentiles of the inputs, never of P&L) routing
the wave-1/2 foundry members (named public sources) by family, judged on 2026 H1, 2026 Jul 1-Oct 16 and FRESH Oct 17-Dec 17.

## Day classification (known before day D's session; D = the CME trading day of the harness, 18:00 ET starts the next day)
Inputs, all from days strictly before D:
- NQ RTH daily bars from H.day_table("NQ") (ES run: H.day_table("ES")): R(D-1) = prior RTH high - low; ATR20 = mean RTH range of
  the 20 sessions D-20..D-1; SLOPE = least-squares slope of the 20 RTH closes D-20..D-1 in points per session, / ATR20 (|SLOPE|).
- VXN daily close (ES run: VIX): V = last close dated < D; STRETCH = V / mean(last 10 closes dated < D) - 1.
- GEX: data/GEX_1d.csv column gex, last row dated < D.
Thresholds = percentiles over days 2021-10-01..2025-12-31 of each input (computed by code, frozen, written into results.json):
  NR = R(D-1)/ATR20: q33, q67.  |SLOPE|: q33, q67.  V: q90.
Four votes (+1 = trend, -1 = range, 0 = none):
1. Gamma (Baltussen): GEX < 0 -> +1, GEX >= 0 -> -1.
2. Compression (Crabel): NR < q33 -> +1; NR > q67 -> -1; else 0.
3. Trend slope (Lo / trend persistence): |SLOPE| > q67 -> +1; |SLOPE| < q33 -> -1; else 0.
4. Vol stretch (Connors): STRETCH >= +0.05 -> -1 (panic, reverts); STRETCH <= -0.05 -> +1 (vol crush, steady trend); else 0.
Score S = sum of votes. Class: S >= +2 -> TREND; S <= -2 -> RANGE; else STAND ASIDE.
Override (Ang & Bekaert high-vol state): V > q90 -> STAND ASIDE whatever S is.
Days with any input missing (first ~20 sessions of 2021-10, gaps) -> STAND ASIDE.

## Members (rule F, 2021-25 numbers ONLY, from research/foundry/leaderboard.json "misses" as on pc b06033c5)
A miss is a member iff: (1) its family below is TREND or REVERSION (calendar, ML, book, cross-market, gap/session-only ideas are
neither and are out); (2) its "2021-10..2025-12" row has trades >= 50 and net > 0 (no PF floor: the gate is meant to lift weak edges);
(3) every neighbour the lane reported has 2021-25 net > 0; (4) where the leaderboard lists both a [session form] and a [multi-day
reference] of one strategy, only the session form; (5) its trades come from its lane's code (re-run here via the s-book runners for
orb / auction / ict) or from the trade file that lane's code committed (s-trend, s-volbreak, trend, s-volume, s-dailyrev). A member
that cannot be produced is dropped and named, not replaced.
Family table (by mechanism, written before any run):
- TREND (breakout / continuation): ACDA Fisher ACD A; DUAL Dual Thrust; ZBA5 5-min ORB; auction-OD Open-Drive; auction-OTD
  Open-Test-Drive; auction-IBN narrow IB range extension; WVB Williams volatility breakout swing; NR4S / NR7S Crabel NR breakout;
  C6s Supertrend 1h; C7s Turtle 4h; C8s Turtle 1h; N4 trend day after the first hour; N5 Elder triple screen; s-volume-W5 volume
  breakout.
- REVERSION (fade / failed move / magnet): S4-5m Power of Three (fade the manipulation); S10-5m NY AM reversal; S8-5m Turtle Soup;
  ACDC Fisher failed A; auction-POC magnet; auction-IBW fade the wide-IB break; auction-SPF single-print fill; auction-ONI overnight
  inventory correction; auction-ORR open-rejection-reverse; s-volume-W1 no demand / no supply; D4 IBS.
Each listed id still has to pass F(2)-(5); the code prints who is in and why others are out.

## Routing and sizing
On a TREND day only TREND members' trades whose entry day = D are taken; on a RANGE day only REVERSION members'; STAND ASIDE = none.
A member trade entered on day D keeps its own exits (multi-day holds as the lane ran them). Equal risk: every trade = its R
(net $ incl. costs / $ at risk, from the lane's simulator: $1.90 a micro round trip + 1 tick every fill) x $250.

## Variants (all reported; the verdict uses MAIN only) = 9
1. MAIN: the 4-vote score, |S| >= 2, V-override.
2-3. Neighbours (sensitivity only): vote cut |S| >= 1 and |S| >= 3.
4-7. Single-factor routers (each source alone; +1 -> TREND, -1 -> RANGE, 0 -> stand aside; V-override kept): gamma only,
     compression only, slope only, vol stretch only.
8. SWAPPED (diagnostic): trend members on RANGE days, reversion members on TREND days.
9. UNGATED reference: every member trade, every day (the plain equal-risk book of the same members).

## How it is judged (WAVE2_BRIEF tiers; periods = H.PERIODS)
Per period: trades, trades/week, PF, net $, $/month, max DD $, win %.
- Regime nulls (the thing tested is the gate, the members are fixed), 2000 draws each, on 2021-10..2026-12-17 net:
  placebo_p_time = random regime days: the day-class labels permuted across all days (same counts of TREND / RANGE / STAND ASIDE).
  placebo_p_side = random family: members reassigned at random to TREND / REVERSION (same set sizes), real day labels.
  p = (1 + #null >= actual) / (N + 1). The members' own lane placebos are quoted from the leaderboard.
- Gate value: MAIN minus a size-matched random subset is what p_time measures; MAIN vs UNGATED is shown in $.
- Deflated Sharpe on MAIN's daily $ (H.deflated_sharpe), n_variants = 9 (the lead re-checks with the wave total).
- ES: same classifier on ES (VIX instead of VXN, ES day table, ES 2021-25 percentiles not available -> the NQ-frozen thresholds for
  the vote cuts on NR / |SLOPE| (both unit-free) and VIX q90 from 2021-25 VIX), members' ES trade files / ES re-runs; net > 0 over
  the ES span inside 2021-25 (ES 5m starts 2025-04-14).
- Neighbours net > 0 over 2021-25; no month > 40% of total profit; eval odds as s-book (50K: +$3,000 target / $2,000 trailing; 25K:
  +$1,500 / $1,000; start every 5th trading day, 40 sessions), prices Builder 50K $91.80, 25K $63 / $43, Rapid 25K $97.20;
  correlation with live LIT / ATLAS days (H.corr_with_current); prop_note from docs/ACCOUNT_RULES.md (multi-day members named).
- STRONG = every WAVE_BRIEF gauntlet line minus trade count; WATCH = net > 0 every period, PF >= 1.10 over 2021-25 and over 2026
  combined, raw placebo p < 0.10 (side or time), both neighbours net > 0; else FAIL (dated line in docs/TESTED_AND_REJECTED.md).
Honesty: members were chosen from a leaderboard whose 2021-25 numbers are in-sample for them; the classifier thresholds use 2021-25
inputs only. 2026 H1, Jul-Oct and FRESH are the out-of-sample test and RESULT.md leads with them.

## Files
regime.py (classifier + members + routing + nulls + stats -> results.json), RESULT.md, RERUN.txt, days.csv (class per day).
