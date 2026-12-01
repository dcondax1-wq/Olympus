# Draw-on-liquidity (DOL) targets for LIT + the 3 ATLAS members
PRE-REGISTERED 2026-12-01, committed BEFORE any variant number was computed. Research only, paper. Nothing live changes.

## Why
Owner (ICT / liquidity trader): "you're using RR instead of draw on liquidity; using fixed isn't good."
Today's targets are a VIX band (open18 +/- VIX move, at least 1.5R, banked at 8R) for LIT / EMA / MACD and a fixed 2R for S/R.
This test replaces that number with the next resting liquidity pool in the trade's direction, from a full liquidity map.

## Checked first (docs/TESTED_AND_REJECTED.md) - NOT repeated as-is
- LIT target at the next opposing pool (cap / instead of the band) + half off at the first pool (2026-10-29, engine/structure.py
  pools = swing pools only, one tier). LIT "draw mode / last real pool / no cap" (2026 PF 1.6-2.2 vs 3.48).
- ATLAS EMA / SR: prior-day / opposite session pool / far side of the last session block (night-2026-11-30/exits-atlas).
- POSEIDON 1h swing / prior-week level targets. Fixed 2 / 2.5 / 3 / 4R, +1.5R lock, EMA20 exit (targets-owner-2026-12-01).
New here: ONE ranked map of 9 pool kinds (equal highs / lows, PDH/PDL, PWH/PWL, Asia / London / NY session H/L, today's
opening range, the latest untapped 1h FVG edge, 00/50 round numbers), only pools UNSWEPT since they formed, a minimum
distance (MIN_R), tier filters, "draw through the near pool", a nearer-of cap, and a pool-to-pool partial. Applied to all
four members with the live simulators.

## Liquidity map (look-ahead free, computed at the entry from CLOSED 5m bars only)
Bars: data/NQ_5m.csv (TradingView NQ1! + NinjaTrader after 2026-10-16; back-adjusted, rolls additive, as every simulator uses).
At a trade's entry time T (the fill bar's open time), the map sees the 5m bars whose close (open + 300 s) <= T. Clock = ET.
Sweep test: a high pool at level P is SWEPT if any seen bar after its formation has high > P (low pool: low < P).
Pools on the target side only: long -> high pools strictly above the fill price e; short -> low pools strictly below.
- Tier 1 (strongest):
  - EQH / EQL: 5m swing high at bar i = h[i] > h[i-1], h[i] > h[i-2], h[i] >= h[i+1], h[i] >= h[i+2] (known once bar i+2 is
    closed); swings of the last 5 calendar days. Two swings i < j with |h_i - h_j| <= 0.1 x ATR14 (5m, mean true range of the
    last 14 seen bars) form a pool at max(h_i, h_j); unswept = no seen bar after i has a high above it. Lows mirrored.
  - PDH / PDL: the prior CME trading day (18:00 -> 17:00 ET) high / low; unswept since its 17:00 close.
  - PWH / PWL: the prior CME week (Sunday 18:00 -> Friday 17:00 ET) high / low; unswept since its close.
- Tier 2:
  - Session H / L: Asia 20:00-24:00 ET, London 02:00-05:00 ET, NY 09:30-16:00 ET: the latest instance of each that had ENDED
    by T; unswept since its end.
  - Opening range: today's (ET date of T) 09:30-10:00 ET high / low, only when T >= 10:00; unswept since 10:00.
  - 1h FVG: 1h bars = ET clock hours built from the seen 5m bars (complete hours only). Bullish FVG at hour k: low[k] > high[k-2],
    zone [high[k-2], low[k]]; bearish: high[k] < low[k-2], zone [high[k], low[k-2]]; formed at hour k's close; untapped = no seen
    5m bar after it entered the zone. The MOST RECENT untapped FVG (last 5 days, either kind) lying fully beyond e in the trade's
    direction; level = its near edge (long: zone bottom; short: zone top).
- Tier 3 (weak): round numbers every 50 points (00 and 50) on the real contract price (adjusted level = 50k + the roll offset
  at T from data/NQ_rolls.json). A round number is always "unswept" (it has no formation).
Pools are ordered by distance from e. Duplicates within 1 tick merge (keep the strongest tier).

## Target rule (replaces only the target; entries, stops, sizes, BE, 15-min checks, flat times unchanged)
d(P) = distance from e to pool P in R (R = |e - stop|). "Qualifying" = d >= MIN_R. Cap: a target never beyond 8R (live bank).
Fallback: no qualifying pool -> today's live target, unchanged.
- A(MIN_R): first qualifying TIER-1 pool, capped at 8R.
- B(MIN_R): first qualifying pool of ANY tier, capped at 8R.
- C(MIN_R): as B, but if that pool is < 2R away, the NEXT pool of any tier beyond it (draw through the near pool); capped at 8R;
  no next pool -> today's target if it is beyond the first pool, else the first pool.
- D(MIN_R): nearer of B's target and today's target (keep today's target when it is nearer than the pool).
- E(MIN_R): partial: 1/2 at B's pool, 1/2 at the next pool of any tier beyond it (capped 8R; none -> today's target if beyond
  the first pool, else 8R); once the first half is filled the stop of the rest moves to entry (exactly e). B falls back -> E = live.
  Same bar: stop first, then target 1, then target 2 (as live: stop first).
MIN_R in {1.0, 1.5}. Targets are limits at the pool level (touch = fill, as live; exit-realism study: 0 touch-only fills).
S/R's live target is a fixed 2R; for S/R "today's target" = 2R everywhere above.

## Trades and identity (as targets-owner-2026-12-01; research copies of the live simulators)
- ema_lon_vix: second_ema candidates + a copy of simulate; macd_sweep: md_cands + a copy of sim_x + greedy; sr_nyreclaim:
  run_key + a copy of _walk; LIT: lit_final live run re-walked by a copy of lit_edge.manage.
- Identity before any variant: each copy with no rule must equal the live simulator on every trade (0 mismatches, reported).

## Variants and count
5 rules x 2 MIN_R = 10 per bot; bots = LIT, EMA, MACD, S/R, ATLAS-all (the same rule on all three members) -> 50. Holm over 50.

## Costs (engine/costs.py, as targets-owner): ATLAS $1.90 a micro, entry 12 ticks worse, market / stop exits 10 ticks worse,
targets limits; E's two legs cost per leg. LIT $1.90, +1 tick entry, +1 tick on every non-target exit. Stress +1 tick each side.

## Spans
PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-27 (last bar) and 2021-11..2025-12.

## Numbers per variant and span (same as targets-owner)
Fixed size (ATLAS $500 risk / trade, LIT live size): trades/week, win %, PF, net $, $/month, max DD $, stress net.
ATLAS combined Builder 25K (tools/atlas.score): 2-week pass / fail+stuck %, $/month; FUNDED 25K: % paid in 63 sessions,
median sessions to first payout, $ paid in 3 months. LIT Zlarior Builder 50K at owner sizing (two_week room_f 0.4 to session
80): eval-path net, 2-week pass / fail %. Also: DOL target HIT RATE vs live target hit rate (share of trades whose target
was reached; E = first leg), the pool kinds used, the fallback share, the average target R.

## Statistics: daily $ difference vs live (fixed size), CHECK sessions pooled, one-sided paired sign-flip permutation
(10,000, seed 7); Holm over the 50.

## Pick and PASS rule (fixed now; same as targets-owner)
Per bot the PICK = highest Jan-Jun net $ among variants that beat live in Jan-Jun. Only a pick can PASS. PASS needs ALL:
fixed-size net above live in Jan-Jun AND Jul-Nov 2026, 2021-25 not below live, same under stress; Holm p < 0.05; ATLAS:
25K 2-week pass not down > 2 points and fail+stuck not up > 2 points in either 2026 half; LIT: 50K eval-path net above live in
both 2026 halves and 2-week fail % not up; trades/week unchanged. Gates met but Holm >= 0.05 -> WATCH. Otherwise NO.

## Owner's 11-30 / 12-01 ATLAS trades
data/ NQ 5m ends 2026-11-27 13:10 ET: the map at 11-30 02:10 / 12-01 03:00 needs bars that are not in the repo -> reported as
NOT COMPUTABLE (only what the 11-27 map shows, labelled as such).
