# Lane day-1220-quant-edge: pre-registration (written 2026-12-20, before any analysis run)

Paper research only. Nothing here changes a bot, live_model*.json or any engine file.

## Checked first (protocol step 1)
- `mnemosyne search cusum / sprt`: research/kit/decay.py (2026-12-07) already runs SPRT + CUSUM on LIT's forward R, against
  H0 = the reference mean, H1 = half of it / 0. It does NOT test "2026 distribution vs 2021-25 distribution" and is not in
  tools/edge_health.py. This lane adds that two-distribution test and wires it into edge_health's JSON (no duplicate of decay.py).
- Regime guard, regime sizing, drift switch: rejected as FILTERS (research/writeups/regime-guard-2026-11-20.md,
  lit-regime-sizing-2026-11-17.md, drift-switch-2026-11-17.md). Part 2 below is explanation + early warning only; no filter is run.
- Atomic Edge (research/atomic/RESULTS.md): LIT components flip sign between the 2026 halves. Intermarket brain: VIX predicts
  range, not direction. Noted; the hypotheses below are about WHY the whole 2026 year differs, not trade filters.

## Part 1: forward check (not a variant; no parameters)
Replay LIT (tools/refresh_backtests.lit -> tools/lit_final.run, live_model.json "lit") and ATLAS (tools/refresh_backtests.atlas ->
engine/second.run, the 3 members, the stored book's LIT-opposite rule, fixed $250 a trade) on today's bars (to 2026-12-17).
Windows: 2021-11..2025-12 (reference), 2026 Jan-Jun (LIT pick), Jul 1-Oct 16 (LIT check), Oct 17-Dec 17 (FRESH, never fit).
Size: LIT at its base rule ($800 risk up to a 20-pt stop), ATLAS at $250 a trade; R per trade costs in. Per window: trades/week,
win %, PF, net $, $/month, max DD $, avg R. Live comparison: tools/web_public/trading/trades.json src=live rows only, matched to the
replay by bot + day + side (entry within 30 min); report same-trade %, same direction, R live - R replay.

## Part 2: why 2026 (at most 6 hypotheses, all descriptive; correlation is not cause)
Unit: calendar month, 2021-11..2026-12 (about 62 months). Bot outcome = mean net R per trade that month (LIT, ATLAS separately;
months with < 3 trades dropped). Factor = monthly mean of a daily NQ value from data/NQ_5m.csv / NQ_1d.csv / VIX / VXN (D-1 values).
- H1 price level / cost share: costs in R = ($1.90 + 2 ticks x $0.50) / (risk_pts x $2); stop in points and in % of price.
  Prediction if true: gross R (before costs) is about the same in 2021-25 and 2026, and only the cost share differs.
- H2 volatility level: RTH range % of price, daily ATR points, VIX, VXN (D-1).
- H3 sweep follow-through: share of days where price takes the prior-day high (low) or the overnight high (low) during RTH and
  then closes the RTH session back inside, i.e. the sweep reverses (LIT's mechanism).
- H4 trend persistence: RTH trend efficiency (|close-open| / sum |5m moves|) and lag-1 autocorrelation of 30-minute returns.
- H5 overnight gap / overnight share: |RTH open - prior RTH close| in % and overnight range / full-day range. Side split: 0DTE era
  (2023+) vs 2021-22 is reported as a year table only (not a separate test).
- H6 data artefact (the one causal test): 2026 has 1m bars, 2021-25 does not, so 2026 LIT enters and is managed on 1m and 2021-25
  on 5m. Re-run LIT on 2026 with 1m execution switched off (5m only, tf "5m"). If 2026 stays strong on 5m, the edge is not a
  1m artefact; if it collapses, the 2021-25 comparison is apples vs oranges.
Pre-set reading: a factor "lines up" only if (a) Spearman rho of monthly R vs the factor over all months has the predicted sign with
permutation p < 0.05 (2,000 shuffles), (b) the sign is the same inside 2021-25 alone, and (c) 2026's monthly factor mean is outside
2021-25's middle 80%. 6 hypotheses x 2 bots: Holm correction over the 12 all-months p values. Lining up is still not cause.

## Part 3: edge alarm (one design, no tuning after seeing the fresh window or live results)
Per bot, per trade net R. Bins: (<= -0.75], (-0.75, -0.15], (-0.15, 0.15], (0.15, 1.5], (1.5, 4], (> 4).
"Edge" distribution = 2026 Jan 1 - Oct 16 backtest trades, "no-edge" = 2021-11 .. 2025-12 backtest trades; bin shares with +1
smoothing. Per-trade log-likelihood ratio LLR = log p_edge(bin) - log p_noedge(bin).
- Wald SPRT on the summed LLR, alpha = beta = 0.10 nominal (thresholds log(9) / -log(9)); "still the 2026 edge" above, "looks like
  2021-25" below, "too early to tell" between, with trades still needed = distance to the nearer boundary / |mean LLR| under the
  distribution it is drifting toward.
- One-sided CUSUM on -LLR (toward 2021-25), h picked from a fixed grid as the smallest with <= 10% false alarms per 100 trades
  when trades are drawn from the 2026 set.
Calibration by simulation: 2,000 paths, trades drawn from each set (iid and 5-trade blocks), CROSS-FIT (bins fitted on one half of
the trades, paths drawn from the other half, both ways) -> wrong-decision rate, median trades to a decision, CUSUM false-alarm
rate per 100 trades and median detection delay when trades come from 2021-25.
Start of the sequence: the first fresh-window trade (Oct 17) for the replay; the first live trade per bot for the live file.
It is a WARNING: it switches nothing. Output: key "own_alarm" in research/lab/edge_health.json (no account ids).

Variant count for this lane: 0 trading variants (nothing here is a trading rule); 6 descriptive hypotheses + 1 causal re-run (H6).

## Addendum (2026-12-20, before the H6 runs): H6 for ATLAS too
research/writeups/lit-final.md already found LIT 2026 on 5m only = +$6.6k vs +$38.9k with 1m. H6 is re-run on today's bars per
window, and the same switch is applied to ATLAS: engine/second.run per 2026 session with one_min=None (5m only) vs with the 1m bars,
the 3 members' raw trades (no LIT-opposite book rule), R per trade. Same reading: 2026 on 5m vs 2021-25 (5m) vs 2026 with 1m.

## Addendum 2 (2026-12-20, before the H1-H5 run): predicted signs (monthly mean R vs factor)
H1 cost share in R: negative. H2 range % / ATR pts / VIX / VXN: positive. H3 sweep-reverses-by-close share: positive. H4 RTH trend
efficiency: positive; 30-min lag-1 autocorrelation: positive. H5 overnight share of the day's range: positive; |gap| %: two-sided.
Engine cost used for gross R: (commission $1.40 + 2 x 1 tick) per micro = 1.2 pts / risk pts.

## Addendum 3 (2026-12-20, after the v1 alarm run, before v2): v1 FAILED, v2 defined
v1 (6-bin shape SPRT) failed its own calibration: LIT said "2021-25" on 22-26% of paths drawn from 2026 trades (target 10%), and on
the fresh window it moved TOWARD "edge" on a -6.7R run (the "partial loss" bin = the 15-minute cut, which only exists on 1m days,
so the bins detect 1m execution, not money) while ATLAS +20.9R (PF 2.0) read "2021-25" (more stop-outs, bigger winners).
v1 is kept in the report as a rejected design and not used.
v2 (the one used): Gaussian SPRT on net R per trade, r capped to [-1.5, 8]. H1 mean = the bot's 2026 Jan 1-Oct 16 mean R,
H0 mean = its 2021-11..2025-12 mean R, sigma = pooled sd. Per-trade LLR = (m1 - m0) / s^2 x (r - (m0 + m1) / 2): linear in R, so
it is about money. Boundaries +-A with A the smallest value on the grid 1.0..6.0 (step 0.25) where, in the cross-fit block-5
simulation, both wrong-decision rates are <= 10% within 100 trades; CUSUM h the same way as v1. Tuned on the backtest
simulation only, never on the fresh window or live trades.
