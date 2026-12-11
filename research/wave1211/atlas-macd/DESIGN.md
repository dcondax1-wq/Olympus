# WAVE 1211 lane atlas-macd: autopsy of every ATLAS MACD-at-a-sweep trade. PRE-REGISTERED

Paper research only. Nothing live changes. Written and committed BEFORE any number of this lane is computed.
(Base numbers already public from the 12-10 AEGIS round: H1 29 trades PF 3.21, H2 23 PF 1.85, 2021-25 338 PF 0.94.)

## Priors read first (not redone)
TESTED_AND_REJECTED for this member: 09:30-bar skip (F1), sweep depth > 2.5 ATR skip (F2), LIT inducement (F3), BE / profit
locks (11-30), fixed / DOL targets (12-01), VIX >= 15 (12-07, nearest miss), time windows / dead hours / London skip,
1h/15m MACD-hist regime filters (the md grid's `reg` h1h/h1l/m15h, 11-0x), looser gates (11-25). None of those rules is retested.
What is new here: (a) a full per-trade ledger with the WAVE 1211 shared feature set and a cause for every loser, (b) a
tercile screen on features never used as a MACD gate (divergence strength, stop vs ATR, sweep-to-signal delay, EMA slope /
1h EMA50 position, RSI, VWAP room, ATR regime, prior-day range, ADX, room to the next opposing level, target distance,
overshoot past the divergence swing), (c) the "is MACD the edge?" ablation: the same member with the divergence test removed.

## Base (unchanged live member)
`second_model.json` macd_sweep via the identity-checked copy `research/dol-targets-2026-12-01/atlas_run.py` (asserted 0
mismatches vs `tools/second_md.sim_x`, base == `atlas_run.md_trades`, as in research/aegis/autopsy/run_macd_filters.py).
$500 a trade, q = floor(500 / (stop pts x $2)) micros, 0-40. Costs: live ATLAS slip (engine/costs.py) + $1.90 RT
(= backtest cost). Second cost line: the measured +4.9 ticks per entry (AEGIS_SUMMARY item 4) instead of the model's entry
slip. Data NQ1! 5m + 1m to 2026-12-03 (futures only).
Splits: H1 2026-01-01..06-30 (PICK), H2 2026-07-01..12-03 (CHECK), 2021-25 = 2021-11-01..2025-12-31 (CHECK).
Ledger window: all trades 2021-11-01..2026-12-03; "12 months" = 2025-12-01..2026-12-03.

## A. Ledger (every trade)
Shared WAVE 1211 columns, computed from bars CLOSED before the entry bar only. Columns that cannot be built from cloud data
are written as null and listed in RESULT.md. Plus MACD-specific: div_str, sweep_to_signal_bars, overshoot_atr, target_R.

## B. Cause of every loser (fixed priority, first match wins; thresholds fixed now)
C1 news: a high-impact data/news/events.csv event within +-30 min of entry.
C2 against_htf: htf_trend_1h == -side AND htf_trend_1d == -side (trend = sign of close vs EMA50 when the EMA50 slope over
   the last 5 bars agrees, else 0).
C3 stop_in_noise: risk < 1.0 x ATR14 5m.
C4 late_entry: signal bar >= 12 5m bars (60 min) after the sweep bar.
C5 into_level: an untaken opposing LIT level (any class, known before entry) within 1.0R ahead of entry.
C6 chop: ADX14 5m < 18.
C7 weak_divergence: div_str in the bottom third of all base trades (2021-26).
C8 no_context_cause (the setup just failed).
Path tag (separate): never_worked (MFE < 0.5R), hit_1R_then_lost, cut_15m (the 15-minute check), flat (16:00 / 15:55).
Winners get the same flags so each cause is reported as loser rate vs winner rate (a cause only "explains" losses if it is
rarer among winners), per split.

## C. Fix screen (pre-registered, 36 variants, Holm over all 36)
Each rule is a skip inside the member's own selection (greedy; a skipped candidate leaves the day open), as the 12-10 round.
C.1 Tercile rules (14 features x 2 tails = 28): feature value at the candidate; cut points = the 1/3 and 2/3 quantiles of
the feature over the H1 2026 base trades (pick half only). Variant `<feat>_lo` skips values below the 1/3 cut, `<feat>_hi`
skips values above the 2/3 cut. Features (signed so + favours the trade where it has a direction):
 div_str, stop_vs_atr, sweep_to_signal_bars, ema21_5m_slope (x side, per ATR), ema50_1h_dist (x side, per 1h ATR),
 rsi14_5m (minus 50, x side), vwap_room_R (VWAP ahead of entry, in R), atr_ratio (ATR14 5m / ATR14 1d prior),
 vix (prior close), prior_day_range_atr (prior day range / ATR14 1d), adx14_5m, room_R (nearest untaken opposing level
 ahead, in R, capped 10), target_R, overshoot_atr ((prior swing - extreme) x side / ATR, how far past the divergence swing).
C.2 Cause rules (8): skip C1, C2, C3, C4, C5, C6, C7 individually, and skip C2-or-C5 (trend / level, owner's words).
Pass bar (all of): 1 net $ higher than base in H1 AND H2, also on stress (+2 ticks) and on the +4.9-tick cost line;
2 PF not lower in H1 and H2; 3 2021-25 net >= base and max DD not deeper by >10%; 4 Builder 25K and 50K pass % within 10
sessions not lower by >2 pts and fail % not higher by >2 pts in both 2026 halves; 5 Holm-adjusted p < 0.05 (one-sided
sign-flip permutation, 10,000, seed 7, on the daily $ difference over H2 + 2021-25).
CANDIDATE = 1-5 (owner yes/no card). KEEP TESTING = 1-4. REJECT otherwise. A rule that changes no trade in a 2026 half = REJECT.

## D. Is MACD the edge? (descriptive + one pre-registered comparison)
D0 base. D1 the same candidates with the MACD divergence test removed (sweep + CISD + a prior swing that the extreme
exceeds, same stop / target / windows / 1 a day). D2 divergence inverted (MACD confirms the new extreme). Reported per split.
Pre-registered reading: if D1 PF >= D0 PF in H1, H2 and 2021-25, "the MACD divergence adds nothing"; if D0 > D1 in all
three, "the divergence is the edge". Anything else = mixed. No live change follows from D by itself.

## Reported for base and every variant / split
trades, trades/week, win %, PF ($), net $, $/month, max DD $, stress net $, +4.9-tick net $, and eval speed on a fresh
eval started every session (horizon 60): Builder 25K (+$1,500, $1,000 EOD trailing) and Builder 50K (+$3,000, $2,000):
median sessions to pass, pass % / fail % within 10 and 30 sessions. Size: $500 a trade in micros (MNQ $2/pt).
Also per-year PF/net for base (2021..2026), and the year 2026 vs 2021-25 feature drift (median of each feature).

## Files
run_autopsy.py (runner), ledger.csv (backtest-derived per-trade table, no raw bars), results.json, RESULT.md, summary.json.
