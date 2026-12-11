# WAVE 1211 lane lit-autopsy: DESIGN (pre-registered, committed before any feature or result was computed)

Date 2026-12-11. Paper research only. Nothing live changes; `live_model*.json`, engine/, server.py untouched.

## Base (what is being dissected)
- Live LIT exactly as the bot runs it: `tools/aegis_litbase.run(P_L1)` = `tools/lit_final.run(live_model_lit.json "lit")`
  -> `engine/lit.py run_x`, 1m entries on every day with full NQ 1m bars (2025-12-29 on), 5m elsewhere (Dec 2025 and 2021-25).
  Already identity-checked by AEGIS litbase (631 trades == stored run `lit_live` through 2026-10-16).
- Costs: $1.90 a micro round trip + 1 tick on market entries and on stop / BE / EOD / 15-min exits (AEGIS litbase cost model).
- Size: the LIT size rule as in the run ($800 risk to a 20-pt stop, scaled down for wider stops, weekly stop halves). Eval columns:
  Builder 50K (+$3,000, $2,000 EOD trailing, lock at +$100) at that size; Builder 25K (+$1,500, $1,000 trailing) at HALF that size
  (the 25K drawdown is half). Fresh eval started on every session, `engine/analytics.simulate_eval`, intraday lows count.
- Windows: autopsy ledger 2025-12-01 .. 2026-12-03 (12 months) + all of 2026; reference 2021-11 .. 2025-12 (5m entries).

## Feature set (no look-ahead: only bars CLOSED at or before the entry time; TradingView stamps = bar open)
Exactly the brief's column names. Definitions fixed here:
- `emaN_TF_side` = sign(last closed close - EMA N on TF), TF in 1m (2026 only), 5m, 15m, 1h. `ema21_5m_slope` = (EMA21_5m now -
  EMA21_5m 5 bars ago) / ATR14_5m. `ema50_1h_slope` = same with 5 1h bars. `ema_stack_TF` = +1 if EMA9>21>50, -1 if 9<21<50, else 0.
- `macd_hist_TF` = MACD(12,26,9) histogram / ATR14 of TF (5m/15m/1h). `macd_div_5m` = last 2 5m swing extremes (3-bar fractals,
  last 60 bars) make a new extreme in the sweep direction while the histogram at the second one is weaker (bullish divergence for a
  long, bearish for a short).
- `rsi14_5m, rsi14_1h` (Wilder). `atr14_5m_pts, atr14_1d_pts` (Wilder ATR). `adx14_5m`. `vix, vxn` = prior daily close.
- Levels at entry: `pdh/pdl` = prior session (18:00-17:00 ET) high/low; `onh/onl` = current session's high/low from 18:00 to
  min(entry, 09:30); `wkh/wkl` = prior calendar week high/low; `vwap` = session VWAP from 18:00 (5m bars); `round100` = nearest
  100-pt multiple. `dist_X_R` = (level - entry) x side / risk_pts. `room_to_next_level_R` = the smallest positive dist among
  pdh/pdl/onh/onl/wkh/wkl/vwap/next round100 in the trade direction (99 if none).
- `htf_trend_1h` = +1 if last closed 1h close > EMA50_1h and ema50_1h_slope > 0; -1 if close < EMA50_1h and slope < 0; else 0.
  `htf_trend_1d` = same with the daily close, EMA20_1d and its 3-bar slope (prior day's close, never today's).
  `with_trend` = side == htf_trend_1h.
- `prior_day_range_pts`, `gap_pts` (09:30 open - prior 16:00 close, 0 if entry before 09:30), `overnight_range_pts` (18:00..min(entry,09:30)).
- `es_nq_smt` = in the 30 min before entry NQ made a new 2-hour low (long) / high (short) and ES did NOT (ES 5m; False where ES missing).
- `news_tier1_within_30m` = a high-impact event in data/news/events.csv (CPI / NFP / PPI / FOMC) within +-30 min of entry.
- `dow, hour, session` (asia 18-02, london 02-08, ny_am 08-12, ny_pm 12-17). `sweep_depth_pts` = how far the sweep bar went past the
  swept level. `stop_vs_atr` = risk_pts / atr14_5m_pts. `mins_sweep_to_entry`.
- Outcome columns: `R, usd, mfe_R, mae_R, hit_1R_first` (+1R reached before -1R on 1m/5m bars), `bars_held`,
  `exit_kind` (stop | target | time | be; t15 cut and EOD = time).

## Cause taxonomy for every loser (pnl < 0), fixed before looking
Every loser gets ALL tags that apply plus ONE primary cause = the first match in this order:
1. `news` - news_tier1_within_30m.
2. `gave_back` - mfe_R >= 1.0 before the loss (was +1R, management).
3. `late_entry` - mins_sweep_to_entry > 60.
4. `into_level` - room_to_next_level_R < 1.0 (an untaken level sat inside 1R).
5. `against_htf` - htf_trend_1h == -side AND htf_trend_1d == -side.
6. `stop_in_noise` - stop_vs_atr < 1.0.
7. `chop_low_atr` - adx14_5m < 18 AND atr14_5m below the 33rd percentile of the prior 60 sessions' LIT-entry ATRs (all 5m bars at
   the same hour, prior 60 sessions).
8. `no_follow` - mfe_R < 0.25 (wrong from the first bar: the read was wrong, nothing above explains it).
9. `plain` - none of the above (went 0.25-1R our way, then stopped).
HONESTY CHECK (part of the design): a tag is only called a cause if it is MORE common among losers than among winners. For each
tag: share of losers, share of winners, lift, and Fisher exact p, on 2026 Jan-Jun, Jul-Dec 3 and 2021-25 separately.

## The 20 biggest losers bar by bar
The 20 largest $ losers in 2025-12-01 .. 2026-12-03: an automatic bar-by-bar narrative (1m in 2026, 5m before) from the sweep to the
exit (sweep, CISD, entry, first 5 bars, MFE point, the bar that stopped it, nearby levels and news), then a one-line human reading.

## Pre-registered skip rules (14 variants, Bonferroni alpha 0.05 / 14 = 0.0036)
Each comes from one cause. Mode A = the setup goes into the engine's `skip_keys` (the day stays free so a later setup may trade),
iterated to a fixed point (max 6 passes). Features of the replacement trades are computed the same way.
| id | skip the setup when |
|---|---|
| S1 | news_tier1_within_30m |
| S2a | htf_trend_1h == -side |
| S2b | htf_trend_1d == -side |
| S2c | both of the above |
| S3a | room_to_next_level_R < 0.75 |
| S3b | room_to_next_level_R < 1.5 |
| S4a | stop_vs_atr < 0.75 |
| S4b | stop_vs_atr < 1.25 |
| S5a | mins_sweep_to_entry > 45 |
| S5b | mins_sweep_to_entry > 90 |
| S6 | chop_low_atr (the cause-7 definition) |
| S7 | ema_stack_5m == -side |
| S8 | sign(macd_hist_15m) == -side |
| S9 | ema50_1h_side == -side AND ema200_1h_side == -side |

Pick on 2026 Jan 1 - Jun 30 only. A variant is a CANDIDATE if it raises Jan-Jun net $ and PF. It PASSES only if it also raises net
$ on Jul 1 - Oct 16 AND does not lower it on Oct 17 - Dec 3 AND does not lower 2021-25 $/month (5m reference), AND its out-of-sample
(Jul 1 - Dec 3) improvement beats random skipping of the same number of trades (5,000 draws, Mode B) at p < 0.0036.
Anything else = REJECT, including an in-sample-only win (said plainly). Prior tests touching the same idea (TESTED_AND_REJECTED:
news days 2026-12-02 V4-V6 / AEGIS news; small-stop ATLAS 2026-12-10; context edge 2026-12-02; dead hours; order-flow filters)
are named in RESULT.md; what is different here: LIT-only, cause-derived from its own losers, live-parity 1m, data to Dec 3.

## Report per variant
trades/week, win %, PF ($), net $, $/month, max DD $, eval: median trading days to pass, pass % and fail % within 10 and 30
trading days, Builder 25K (half size) and 50K (run size); per period Jan-Jun / Jul-Oct 16 / Oct 17-Dec 3 / 2021-25.
