# WAVE 1211 lane atlas-ema: DESIGN (pre-registered, committed before any per-trade result was looked at)

Owner: "go through every single trade ... see why it lost. There's reasons to it." Subject: ATLAS member 1, the London EMA
trend pullback (`second_model.json` `ema_lon_vix`: win lon 03:00-09:30 entry, trend t15_60, pull e50, sweep 1, disp 0,
nomon; exit VIX-band target banked at 8R, BE +1.25 pts at +1R). Paper research only; no bot / live-config change.

What I knew before writing this (aggregate only, from earlier lanes): 2026 strongly positive, 2021-25 negative at the
backtest cost (SCORECARD: -$56,887, PF 0.73); VIX < 15 / small stops / news days / Fridays / 1h EMA50 trend / ADX / VIX
bands / BE / targets were already tested and rejected (`docs/TESTED_AND_REJECTED.md` 12-07, 12-08, 12-10). I have NOT seen
any trade-level feature table of this member.

## 1. Ledger (every trade)
- Code: `tools/second_ema.trades_of(E, X)` with the live E / X above on `data/NQ_5m.csv` (TradingView NQ1!, back-adjusted;
  2021-11-01 .. 2026-12-03). The same code the PC bot runs (`engine/second._ema_run`, tests/test_second identity).
- Extra forward: the PC's own MNQ 5m pack bars Dec 3-9 (`research/aegis/autopsy/pc_pack_mnq_5m_2026-12-03_09.csv`)
  appended with a constant offset measured on the overlapping Dec 3 bars, only to place the Dec 9 03:05 short in the
  ledger; if the offset is not constant (sd > 1 pt) Dec 4-9 is left out and the Dec 9 trade is described from the
  autopsy only.
- Spans: "12 months" = 2025-12-01 .. 2026-12-03 (+ Dec 4-9 extra); 2026 H1 = Jan 1-Jun 30; 2026 H2 = Jul 1-Dec 3(9);
  history = 2021-11-01 .. 2025-12-31.
- Size: $500 risk, q = clamp(floor(500 / (risk_pts x $2)), 1, 40) micros (the live member's usd500).
- Costs, both reported: COST_BT = engine/costs.py ATLAS (12 ticks entry / 10 ticks on stop, BE and flat exits; the
  stored trade already pays 1 / 1, so +11 / +9 extra) + $1.90 per micro; COST_MEAS = measured +4.9 ticks entry extra /
  +1 exit extra (AEGIS item 4) + $1.90. A "loser" = net $ < 0 under COST_BT (the cause table is also given under COST_MEAS).

## 2. Features (the brief's shared column names; only bars closed before the entry bar opens)
id, strat=ATLAS, member=EMA, entry_t (ET), side, entry, stop, target, risk_pts, R, usd, mfe_R, mae_R, hit_1R_first,
bars_held, exit_kind; ema{9,21,50,200}_{1m,5m,15m,1h}_side (1m only where 1m bars exist = 2026), ema21_5m_slope,
ema50_1h_slope, ema_stack_5m/1h, macd_hist_{5m,15m,1h} (12/26/9, value / ATR14 of that timeframe), macd_div_5m, rsi14_5m,
rsi14_1h, atr14_5m_pts, atr14_1d_pts, vix, vxn, adx14_5m, dist_{pdh,pdl,onh,onl,wkh,wkl,vwap,round100}_R,
room_to_next_level_R, htf_trend_1h (1h close vs 1h EMA50 and its slope agree), htf_trend_1d (daily close vs 20-day SMA),
prior_day_range_pts, gap_pts, overnight_range_pts, es_nq_smt (ES did not take its own swing at the NQ sweep; ES 5m
exists from 2025-04 only, else null), news_tier1_within_30m (data/econ_calendar.json), dow, hour, session, sweep_depth_pts,
stop_vs_atr (risk_pts / atr14_5m_pts), with_trend (side == htf_trend_1h). Levels: PDH/PDL = prior RTH day, ONH/ONL =
18:00 -> entry, WKH/WKL = prior week, VWAP = session VWAP from 18:00. All computed in one script on the same 5m file.

## 3. Cause of every loser (fixed priority; the FIRST that matches is the primary cause, every match is listed)
1. news        news_tier1_within_30m
2. into_level  room_to_next_level_R < 1.0 (an untouched PDH/PDL/ONH/ONL/WKH/WKL within 1R in the trade's direction)
3. vs_daily    htf_trend_1d against the side
4. vs_1h       htf_trend_1h against the side (the entry rule only checks EMA21 vs EMA50 crosses)
5. chase       entry more than 1.0 x atr14_5m beyond the 5m EMA50 in the trade's direction (late entry after a big CISD bar)
6. noise_stop  stop_vs_atr < 1.5 (stop inside normal 5m noise)
7. chop        adx14_5m < 20
8. low_vol     vix < 15
9. gave_back   hit_1R_first (reached +1R, then lost: BE exit that still costs money, or a gap through BE)
10. clean      none of the above: a valid setup that simply failed (the expected ~55-65% loss rate)
After-the-fact descriptors (not usable as filters, reported only): fast (bars_held <= 3), never_worked (mfe_R < 0.3).
Base rates: each flag's share among WINNERS is reported next to its share among losers; a cause only "explains" losses
if it is clearly more common among losers than winners (ratio and Fisher p reported, no claim from a flag that is as
common among winners).
The 20 biggest $ losers (COST_BT, all spans) are printed bar by bar (5m, signal-12 .. exit) in LOSERS20.md and read.

## 4. Skip rules (fixed list, fixed thresholds, NOTHING tuned; one filter = skip the trade, the day's next EMA signal is
NOT taken instead, i.e. the trade simply disappears)
- K1 skip into_level (room_to_next_level_R < 1.0)
- K2 skip vs_daily (htf_trend_1d against)
- K3 skip vs_1h (htf_trend_1h against)  [differs from 12-07 '1h EMA50 trend': that one used price vs EMA50 only]
- K4 skip chase (> 1.0 ATR beyond EMA50)
- K5 skip noise_stop (stop_vs_atr < 1.5)  [12-10 small-stop rule used fixed points; this is ATR-relative]
- K6 skip macd_hist_15m against the side
- K7 skip rsi14_1h exhausted with the side (long > 70, short < 30)
- K8 skip ema_stack_1h not with the side (needs full 9>21>50>200 stack for longs, reverse for shorts)
- K9 skip vwap against (long below the 18:00 session VWAP, short above)
- K10 skip quiet London (overnight_range_pts < 0.35 x atr14_1d_pts)
Variants counted: 10. Rejected-before and NOT redone: VIX bands, small stops in points, news days, weekdays, ADX alone,
BE / targets, dead hours.

Pick: on 2026 H1 only, COST_BT. Eligible = raises net $ AND PF and keeps >= 60% of trades. Pick = the eligible rule
with the largest H1 net $ gain (none eligible = REJECT, stop).
Pass (all required): H2 2026 (Jul 1-Dec 3) net $ >= live under BOTH costs; 2021-25 net $ >= live under BOTH costs;
random-skip placebo (5,000 draws, same number of trades removed per span) one-sided p on H2 + 2021-25 combined, Holm
over the 10 rules, adjusted p <= 0.05; 25K/50K eval pass% within 30 days not lower in H2 2026.
Report for live and every rule: trades/week, win %, PF ($), net $, $/month, max DD $, per span and both costs; eval
speed (median trading days to pass, pass % and fail % within 10 and 30 trading days) on a Builder 25K eval (+$1,500,
$1,000 EOD trailing, $250 risk a trade) and a Builder 50K eval (+$3,000, $2,000, $500 risk), a fresh eval started on
every session (engine.analytics.simulate_eval with the open-trade low).
An in-sample-only win is a REJECTION. Nothing here is a live change; a pass becomes a proposal for the owner.
