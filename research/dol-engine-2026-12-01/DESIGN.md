# DOL engine: learned draw-on-liquidity map + hybrid exits for LIT and ATLAS
PRE-REGISTERED 2026-12-01, committed BEFORE any variant number was computed. Research only, paper. Nothing live changes
(no engine/live*.py, sizing, live_model*.json edits; the new engine/dol_map.py is not imported by the live loop).

## Why
Owner 2026-12-01: "I want a massive engine/hub for draw on liquidity, whether it's taking partials, high draws, clear draws.
We shouldn't have fixed RR ... it should be a combination of both. Where the market wants to go."

## Checked first (docs/TESTED_AND_REJECTED.md) - NOT repeated
- dol-targets-2026-12-01 (50 FIXED DOL target rules: first pool >= 1 / 1.5R, strongest tier, draw-through, nearer-of,
  half at pool 1 + rest at pool 2). New here: (1) a LEARNED probability per pool (walk-forward, monthly refit) instead of
  "first pool"; (2) HYBRID exits that keep the live RR target for the runner and use draws only for a partial, a blend,
  a stop trail or a reversal exit.
- Earlier partial / trail tests (BE / half at 0.75-2R, swing trails, learned hold/leave exit) used no liquidity map.

## The map: engine/dol_map.py (pure, stdlib + numpy / pandas)
`DolMap(t, o, h, l, c, roll_offsets=None)` over 5m bars; `.at(n, price=None)` = the map built from bars [0, n) only
(every bar closed). Look-ahead free by construction (a test changes every bar >= n and checks the map at n is identical).
Pools (unswept = no seen bar after formation traded through the level):
- Tier 1: EQH / EQL (two 5m fractal-2 swings of the last 5 days within 0.1 x ATR14), PDH / PDL (CME day 18:00-17:00 ET),
  PWH / PWL (CME week).
- Tier 2: ASIA (20:00-24:00 ET), LON (02:00-05:00), NY (09:30-16:00) session H / L (latest ended instance), today's
  09:30-10:00 OR H / L (after 10:00), untapped 1h FVGs (5 days) and 4h FVGs (10 days) at the near edge, old 1h swing
  highs / lows (1h fractal-2, last 10 days).
- Tier 3: 00 / 50 round numbers on the real contract price (roll offsets from data/NQ_rolls.json).
Merging: pools within 1 tick merge (strongest tier kept). Pools swept in the last 12 bars are listed with swept = true.
Features per pool: side (+1 above / -1 below), dist_pts, dist_atr (ATR14 of 5m), dist_R (given a risk), age_h, touches
(seen bars since formation whose extreme came within 0.1 ATR of the level without trading through), tier, kind,
obstacles (unswept tier-1/2 pools on the same side strictly nearer), clear (obstacles == 0), htf (sign of daily structure
[last CME-day close above / below the prior day's high / low] + 4h structure [last two 4h fractal-1 swing highs and lows:
HH+HL = +1, LH+LL = -1]), htf_align = side x htf, disp = side x (close[n-1] - close[n-7]) / ATR (30-min displacement
toward the pool, clipped +-3).

## The learned draw probability: draw_probs(map, risk, model)
- Label of a pool at sample time: 1 if price touches the level after the sample bar BEFORE (a) an adverse move of `risk`
  from the sample price (same bar: adverse first) and (b) 16:00 ET session end; else 0.
- Samples: 5m closes at :00 and :30 ET, 02:00-15:30, Mon-Fri, all of data/NQ_5m.csv (2021-10-17 .. 2026-11-30);
  risk = k x ATR14 with k cycling 1, 2, 3, 4 over the samples; rows = unswept pools with dist_R <= 10.
- Model: L2 logistic regression (numpy Newton, lambda 1 on standardised features): log dist_R and its square, log dist_atr,
  tier, kind group, log1p age_h, log1p touches, clear, log1p obstacles, htf_align, disp, time-of-day bucket, log minutes to
  16:00. Walk-forward: refit on the 1st of every month on samples whose session ENDED before that month; a month uses
  only its model. No model before 3 months of samples (until 2022-01): variants fall back to the live exit there.
- "Where the market wants to go" = the pool with the highest q x R (q = learned probability, R = dist_R).

## Hybrid exit variants (sizing, entries, stops, BE, 15-min checks, flat times unchanged)
At entry (fill time T, fill price e, risk R0 = |e - stop|, map at T from closed 5m bars): target-side unswept pools with
R_p = dist / R0 and q_p = draw_probs(...). TL = the live target in R (S/R: 2R). C = {p: 1.0 <= R_p <= 8}.
ML = the most likely draw = argmax q_p over p in C with R_p >= 2 and R_p < TL. EV = argmax q_p x R_p over p in C with R_p >= 1.5.
1. P13: 1/3 off at ML (limit), 2/3 live. No ML -> live.
2. P12: 1/2 off at ML, 1/2 live.
3. P12BE: 1/2 off at ML, 1/2 live with the stop moved to entry once ML is reached.
4. EVT: one target = EV (capped 8R). No EV -> live.
5. BLEND: one target = 0.5 x TL + 0.5 x R_EV ("combination of both"). No EV -> live.
6. EVMAX: one target = max(TL, R_EV), capped 8R (a strong draw extends the RR target).
7. TRAIL: live target; stop trails behind the target-side NON-round pools 1R..TL, d1 < d2 < ...: once the trade trades
   1 tick through d1 the stop goes to entry, through d2 to d1, through d_k to d_k-1 (stops only move toward profit).
8. TRAILP: TRAIL + 1/3 off at ML.
9. CLEAR30: hold the live target only when a CLEAR draw points there: some p in C with R_p >= 0.75 x min(TL, 4),
   clear, htf_align >= 0, q_p >= 0.30. Otherwise target = argmax q_p over p in C with R_p >= 1.5 (the near draw),
   never beyond TL. No pool -> live.
10. CLEAR45: as 9 with q_p >= 0.45.
11. REV15: live + early exit: at every 5m close from 15 min after the fill while the trade is open and the 5m close is
   >= +1R, map at that close, r = 2 x ATR14: s_t = max q over target-side pools 0.5-10 ATR away, s_o = the same on the
   stop side; s_o - s_t >= 0.15 -> exit at the next bar's open (market). (The owner's 12-01 hand-close case.)
12. REV30: as 11 with margin 0.30 and no +1R condition.
Partials are weighted legs of the same trade (fixed-size $: weights 1/3, 1/2; each leg costed).
Bots: LIT, EMA, MACD, S/R, ATLAS-all (same rule on all three) -> 12 x 5 = 60 variants. Holm over 60.

## Trades, identity, costs (as dol-targets-2026-12-01)
Research copies of the live simulators (EMA second_ema.simulate, MACD second_md.sim_x + greedy, S/R second_sr._walk,
LIT lit_edge.manage on the live lit_final run) with hooks for target / locks / cut time / legs; with no hook each must equal
the live simulator (0 mismatches, reported). Costs: ATLAS $1.90 a micro, entry 12 ticks worse, market / stop exits
10 ticks, targets limits; LIT $1.90, +1 tick entry, +1 tick on non-target exits. Stress +1 tick each side.

## Spans
PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-30 (last bar) and 2021-11..2025-12.

## Numbers per variant and span
Fixed size (ATLAS $500 risk, LIT live size): trades/week, win %, PF, net $, $/month, max DD $, stress net; ATLAS combined
Builder 25K (tools/atlas.score) 2-week pass / fail %, funded paid share in 3 months; LIT Builder 50K at owner sizing
(two_week room_f 0.4 to session 80) eval-path net, 2-week pass / fail. Plus: share of trades a rule changed, partial hit %.
Model quality (walk-forward, out of sample): AUC, Brier vs base rate, calibration by decile; hit rate by pool kind / tier /
clear.

## Statistics: daily $ difference vs live (fixed size), CHECK sessions pooled, one-sided paired sign-flip permutation
(10,000, seed 7); Holm over the 60.

## Pick and PASS rule (fixed now)
Per bot the PICK = highest Jan-Jun net $ among variants that beat live in Jan-Jun. Only a pick can PASS. PASS needs ALL:
fixed-size net above live in Jan-Jun AND Jul-Nov 2026 (ATLAS: and 2021-25 not below live; LIT: 2021-25 reported), same under
stress; Holm p < 0.05; ATLAS: 25K 2-week pass not down > 2 points and fail not up > 2 points in either 2026 half; LIT: 50K
eval-path net above live in both 2026 halves and 2-week fail % not up. Gates met but Holm >= 0.05 -> WATCH. Else NO.

## Outputs
RESULT.md (plain table per bot + verdict), hub.json (< 60 KB, no account ids: variants, live vs best, draw stats, the latest
map from the newest bar of data/NQ_5m.csv), tests/test_dol_map.py (no look-ahead, probs in [0, 1], walk-forward never
trains on the future).
