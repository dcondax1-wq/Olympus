# AEGIS litbase: pre-registered measurement plan (written and committed before any run, 2026-12-10 ~04:15 UTC)

This is a measurement, not a rule test: nothing is tuned, nothing is adopted, no live file changes.
Code: `tools/aegis_litbase.py` wraps `engine/lit.py` (`tools/lit_final.run`), the same path that builds run `lit_live`.

## Strategy (fixed, the live config)
`live_model_lit.json` "lit" exactly as it is today (ref cisd, disp 0.8, depth 0.5, idm_a [1,36,1], wait 6, cisd1m 22,
stop_buf 0.25, 8-80 pt stop, VIX band x1.0, min 1.5R, bank 8R, BE at 1R + 1.25 pts, t_check 15 min, Monday rule,
weekly stop [2, 0.5], 1 trade/day, flat 15:55). LIT size rule ($800 up to a 20-pt stop, then 800x20/stop, max 40 micros).

## Variants (all pre-registered here; no others will be added after seeing results)
- `L1`  live as is: `tf 1m` (1m fills/management on days with full 1m coverage, 5m elsewhere = all of 2021-25).
- `L5`  same params, `tf 5m`: 5m-only executor everywhere (cisd1m 22 -> 4 five-minute bars, the engine's own n//5 rule;
        the 15-minute check never acts on 5m bars, as in 2021-25 today).
- `L1n` `L1` with `t_check` off (splits the 1m effect into "1m entry" vs "1m-only 15-minute check").
- Delay (engine research option `entry_delay`, the existing model: the CISD entry fills n executor bars later at that bar's
  open + 1 tick; a stop or target touch in between = no trade):
  - `L5` with 0, 1, 2, 3 five-minute bars late, every period.
  - `L1` with 0, 1, 2, 3, 5, 10 one-minute bars late (1m days only = 2026). 5 x 1m = one 5-minute feed gap.

## Periods (trading days of the NQ1! 5m file; data ends 2026-12-03)
2021 (Nov 8 - Dec 31 only: the file starts Oct 18 2021), 2022, 2023, 2024, 2025, 2026 H1 (Jan 1 - Jun 30, the tuning
half), 2026 Jul 1 - Oct 16 (the published check half), 2026 Oct 17 - Dec 3 (after the tuning was frozen), plus roll-ups
2021-25 and 2026 all. 1m bars exist only from 2025-12-28, so the 1m-vs-5m overlap is 2026 only.

## Costs
$1.90 per micro round trip (engine trades are at $1.40; the extra $0.50 x micros is subtracted, exact because commission
is linear in micros) + the engine's 1 tick on market entries and stop / breakeven / time / end-of-day exits. Targets fill
at the limit (no slippage). The cost per trade is reported.

## Numbers per variant x period
signals (setups passing the filters that reached the executor), trades, fill rate, trades/week, median entry delay from
the 5m signal bar (minutes), median stop pts, median target distance pts and R, avg R, avg MFE / MAE (R), win %, PF,
net $, $/month (21 sessions), max drawdown $ (daily equity), cost $ per trade, MFFU Builder 50K eval (fresh eval every
session: % passed / failed within 10 sessions, median sessions to pass; tools/runlib.eval_speed).

## Attribution (fixed formulas, decided now)
- Resolution effect (same regime) = `L1` 2026 minus `L5` 2026 (PF, $/month, avg R).
- Regime / sample effect (same resolution) = `L5` 2026 minus `L5` 2021-25.
- Tuning (in-sample) check: `L5` on 2026 H1 vs `L5` on Jul-Oct 16 and Oct 17-Dec 3 (out of sample halves).
- Total gap = `L1` 2026 minus `L5` 2021-25 = resolution + regime; shares reported in $/month.

## Delay translation
$ lost per bar of delay = (net at 0 bars - net at n bars) / n, per period and per month. A 5-minute feed gap costs
(trades/month) x P(the gap hits the entry window) x ($ lost per trade at 5 one-minute bars late). P is an ASSUMPTION
from the night brief (~5 five-minute FEED STALE gaps a day), labelled unverified; the per-trade cost is measured.

## Verdict rule (decided now)
Stay "PROMISING BUT UNVALIDATED" unless: `L5` 2021-25 PF >= 1.3 (then "VALIDATED AT 5m") or `L5` on BOTH 2026 out-of-
sample spans PF < 1.0 (then "AT RISK: edge not visible out of sample at 5m"). Research only; any change is the owner's call.

## Addendum 2026-12-10 ~04:25 UTC (lead's second task), written and committed before these runs

### (1) LIT slump check (Oct 17 - Dec 3 2026, live config L1, $1.90 costs)
- Observed stretch: the L1 trades of Oct 17 - Dec 3 (10 trades). Live LIT-only fills are not separable in the repo (trades.json
  stale, the PC cannot push); the backtest twin of the live config is used and that limit is stated.
- Reference distributions: (a) 2026 H1 (the tuned half, 80 trades); (b) 2026 Jul 1 - Oct 16 (out of sample, before the stretch,
  40 trades). Jul 1 - Dec 3 incl. the stretch is shown as a sensitivity only.
- Chance of a stretch this bad: 100,000 iid draws of 10 trades from each reference: P(sum $ <= observed), P(sum R <= observed R),
  P(wins <= observed wins). Plus the worst 10-trade run actually seen inside each reference period.
- Worst 1-month drawdown: 20,000 months of 21 sessions resampled from each reference period's sessions (no-trade days included,
  each day's intraday low kept): median and 95th percentile of the max drawdown inside the month; P(month < 0).
- "LIT is probably broken" line (set now): for the last N = 10, 20, 30 trades, the 5th percentile of the N-trade sum under
  reference (b) = RED (probably broken), under reference (a) = AMBER (worse than the backtest). In R (size-free) and in $ at the
  LIT size rule, plus the matching win-count line. Warnings only; nothing switches the bot.

### (2) ATLAS entry delay and the fleet feed-gap cost
- Members EMA (ema_lon_vix), MACD (macd_sweep), S/R (sr_nyreclaim), each by its own research code (tools/atlas_members.py
  trades(name, {"delay": k}), market entry), k = 0, 1, 2 five-minute bars late. Periods 2021-25, 2026 H1, 2026 Jul 1 - Dec 3.
- Per member x delay x period: trades, trades/month, avg R net of $1.90 a micro (at $500 risk), PF, $/month at $500 a trade,
  change vs on time.
- Fleet gap cost: today's bot skips late entries (LIT 1m entry seen > 90 s late; ATLAS 5m open seen > 45 s late), so a gap over
  an entry = a missed trade worth the strategy's expectancy. Low case: 5 five-minute gaps a day spread over the 23-hour day,
  Jul-Dec expectancy. High case: the same gaps all inside the strategies' entry windows plus one 2-hour outage a week inside
  them, full-2026 expectancy. Fleet $ per R: LIT ~$330 (live 50K + 25K #2 micros, Nov 30 / Dec 2 fills) to $800 (LIT size
  rule); ATLAS ~$760 per signal across the accounts (night brief). One $ range = low case x low $/R to high case x high $/R.
