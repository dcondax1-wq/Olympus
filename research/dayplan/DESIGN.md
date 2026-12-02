# Day plan forecaster: pre-registered design (written 2026-12-02 BEFORE any result; not changed after)

Hub `dayplan` (team Market Brain). Forecast-only, paper, read-only: nothing here changes what a bot trades.
Prior work checked first: research/dayclass (5-class day type: C0/C1 do not beat the majority class), engine/daily_bias
(no method predicts NY direction; "takes PDH 80%" is distance). So this design forecasts SIZE and DISTANCE-type quantities
(range, which levels get reached, gap fill, timing) and keeps direction-type pieces only if they score.

## Data (futures only)
`data/NQ_5m.csv` (NQ1! back-adjusted, 2021-10 .. 2026-11), `data/VIX_1d.csv` (prior close only), `data/news/events.csv`
(scheduled high-impact US events, known in advance). Trading day D = 18:00 ET (D-1) .. 17:00 ET D. RTH = 09:30-16:00.

## Two cut-offs (features use only 5m bars that CLOSED by the cut)
- **L = 01:55 ET** (before London / LIT's 02-08 window).
- **N = 09:25 ET** (before NY open).

## Features (all numeric, standardized on the training window)
Both cuts: log prior RTH range / RATR14 (mean prior 14 RTH ranges); prior RTH close location; log RATR14 / RATR60 (ATR regime);
log prior VIX close; prior-week range / RATR; 5-day efficiency; event day (high-impact today); Monday; Friday; month-end
(last 2 trading days); OPEX (3rd Friday); roll week (Mon-Fri of a roll switch); price at the cut vs prior RTH close / RATR
(inventory); price position vs prior RTH range; distance to PDH and PDL / RATR (>= 0); log range since 18:00 / its 14-day mean.
N adds: London-so-far (02:00-09:25) range / RATR, pre-market 08:00-09:25 move / RATR, price position in the overnight range,
PDH / PDL already taken overnight (flags), distance to overnight high / low / RATR.

## Forecasts (targets, hindsight labels)
L: London 02:00-08:00 range (p25/p50/p75), P(London takes the Asia high), P(London takes the Asia low) (Asia = 18:00-01:55),
   P(PDH taken 02:00-16:00 | not taken by the cut), P(PDL taken ... ), RTH range quantiles, P(trend day).
N: RTH range quantiles, P(trend day) (R >= 0.8 RATR, |C-O| >= 0.5 R, close in the outer 25%), P(PDH taken in RTH | not yet),
   P(PDL taken in RTH | not yet), P(overnight high taken in RTH), P(overnight low taken in RTH), P(high of day before low of
   day), P(gap fill: RTH touches the prior RTH close | |09:25 price - prior close| >= 0.05 RATR), RTH high time and low time
   (5 buckets: 09:30-10:00, 10-11, 11-12, 12-14, 14-16).

## Models (fixed, no tuning)
Binary: logistic regression (numpy IRLS, L2 = 1.0). Range: OLS on log range, quantiles = model + empirical train residual
quantiles. Buckets: multinomial logistic (L2 = 1.0). Walk-forward: expanding window, refit at each month start on days before
it; first forecast month = first month with >= 250 training days.

## Scoring (out-of-sample only), spans 2022-25 / 2026 Jan-Jun / 2026 Jul-Nov
Binary: Brier vs climatology (the training window's base rate), skill = 1 - B/Bclim, hit rate at 0.5 vs majority-class hit
rate, 5 reliability buckets. Range: pinball loss (p25/p50/p75 mean) vs climatology quantiles of the last 60 days in points;
p25-p75 coverage (target 50%). Buckets: log loss vs training frequencies. Significance: paired one-sided t-test on the
per-day loss difference (pooled OOS), Holm across all forecasts at 5%.
**Edge rule:** a piece is "edge" only if skill > 0 in ALL three spans AND it survives Holm. Otherwise it is shown as
"no edge (baseline shown)" with the climatology number, never as a call.
