# ATLAS exits for ema_lon_vix and sr_nyreclaim - pre-registered 2026-12-01 BEFORE any variant number was computed
Research only, paper. Lane exits-atlas of the night research team. Nothing live is changed.

## Checked first (docs/TESTED_AND_REJECTED.md)
- Already rejected, NOT repeated: ATLAS funded half off at 0.75 / 1 / 1.5R + BE runner (2026-10-31); ATLAS structure exits
  (15m / 5m protected-swing stop, 15m trail, CHoCH exit / BE) (2026-10-29); macd_sweep BE / lock (2026-11-30, 0/6);
  LIT clock exits / time stops (2026-11-18, 2026-11-24); LIT 15m/1h liquidity / session-high targets (2026-11-24);
  ATLAS limit entries / fills (2026-11-20). macd_sweep is not touched here (stays live in the combined book).
- Not found for EMA / S/R: a partial at +2R with a runner, a time stop, a prior-day high/low target, an opposite
  session-pool target, a daily-ATR-multiple target, a giveback guard (+4R -> +1.5R).

## Trades (baseline = the live member configs in second_model.json, the code engine/second.py runs)
- ema_lon_vix: entry {win lon, trend t15_60, pull e50, sweep 1, disp 0, reg nomon}, exit {tgt vix (bank 8R), be 1.0,
  beo 1.25, tchk null, ride null}; candidates tools/second_ema.candidates, first qualifying CISD a day (trades_of),
  simulator tools/second_ema.simulate (the function engine/second._ema_run calls).
- sr_nyreclaim: key {reclaim, lv all_or, depth 0, W 4, close, disp 0.3, idm, mkt, win ny12, maxpd 1, max_stop 80, min_rr 1.5,
  tg 2.0, bk null, be null, tc true}; candidates tools/second_sr.oc_of, walk tools/second_sr._walk, pick select (run_key).
- Each variant = a research copy of that simulator with ONE exit rule added. Identity check: the copy with no rule must equal
  the live simulator on every candidate (reported). Entries never change (same days, same trades): the target gates
  (EMA VIX band >= 1.5R) are kept as live, so a variant only changes how a trade is managed.
- Bars: NQ1! 5m (data/NQ_5m.csv via tools/retail_standalone), 2021-10 .. 2026-11-27. Same-bar ambiguity: stop first
  (conservative), as the live simulators. A stop move decided in a bar applies from the next bar.

## Variants (12, no more)
EMA (base E0 = live):
- E1 partial: half off at +2R (limit), runner on the live rules (BE stop already at +1.25, VIX target).
- E2 time stop: at the close of the 12th 5m bar after entry (60 min), if the trade has never reached +1R, exit at the next open.
- E3 prior-day target: target = prior RTH (09:30-16:00) high (long) / low (short) when it is >= 1.5R beyond entry
  (cap 8R); otherwise the live VIX target.
- E4 opposite session-pool target: target = the far side of the last finished session block (entries before 09:30:
  Asia 18:00-02:00 high / low; from 09:30: overnight 18:00-09:30 high / low) when >= 1.5R beyond entry (cap 8R);
  otherwise the live target.
- E5 ATR target: target = entry +/- 0.3 x daily ATR (mean of the 14 prior RTH ranges), floor 1.5R (else live target), cap 8R.
- E6 giveback guard: once open profit has reached +4R, the stop goes to +1.5R (exit if profit falls back to <= +1.5R).
S/R (base S0 = live, 2R target, 15-minute check):
- S1 partial: half off at +2R (limit); runner to the VIX band (open18 +/- VIX move, floor 3R, cap 8R) with the stop to
  entry + 1.25 after the partial.
- S2 time stop: as E2 (60 min, never +1R -> out at the next open); the live 15-minute check stays.
- S3 prior-day target: as E3, fallback the live 2R.
- S4 opposite session-pool target: as E4 (S/R enters 09:30-12:00: overnight high / low), fallback 2R.
- S5 ATR target: as E5, fallback 2R.
- S6 = S1 + giveback guard on the runner (+4R reached -> stop to +1.5R).

## Costs (engine/costs.py, ATLAS): $1.90 a micro round trip, entry 12 ticks worse than the model (the simulators book 1),
stop / BE / time / cut / flat exits 10 ticks worse (they book 1); targets and the +2R partial are limits (no extra).
Stress: +1 more tick on the entry and on every exit.

## Spans: pick = 2026 Jan-Jun; checks = 2026 Jul 1 - Nov 27 and 2021-11 - 2025-12 (5m bars everywhere).

## Reports (per variant, per span)
1. Member alone at $500 risk a trade (live usd): trades/week, win %, PF, net $, $/month, max DD $ (integer micros; the
   partial takes floor(q/2) micros off, 1 micro = no partial).
2. Combined ATLAS book (EMA + MACD live + S/R, the variant replacing its member) on the Builder 25K via tools/atlas.score
   (engine/account_b need sizing, max 2 a day, soft daily loss, funded safe rule; LIT opposite-trade no-hedge if the LIT
   units build, armed-setup block off): 2-week pass / fail / stuck %, median sessions to pass, p60, funded $ paid in
   3 months, % funded paid within 63 sessions and median sessions to the first payout, eval-path $/month.
   (Partial = 50% of the per-micro points in the 25K units: fractional, an approximation stated as such.)
3. Stress (+1 tick a side) for the member at $500.

## Statistics: per variant, daily $ difference vs its base (sessions of the two check spans pooled), one-sided paired
sign-flip permutation (10,000, seed 7); Holm across the 12 variants at 0.05.

## PASS rule (all needed)
- member net $ (sizing 1) better than base in Jan-Jun AND Jul-Nov 2026, and 2021-25 not lower;
- same under the stress costs;
- Holm-adjusted p < 0.05;
- combined ATLAS 25K: 2-week fail+stuck not up > 2 points in any span and 2-week pass not down > 2 points in either 2026 half.
PASS -> a yes/no card for the owner. Otherwise NO (or WATCH if it wins all three spans at $500 but misses only Holm).
