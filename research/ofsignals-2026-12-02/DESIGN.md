# Order-flow features on LIT + ATLAS signals (research-ofsignals, pre-registered 2026-12-02 BEFORE any value was computed)

Paper research only. Nothing live changes. Thresholds frozen here.

## Data (checked before writing)
- Real tick order flow: `python tools/of_backfill.py --restore-only` -> data/pc_days/<day>/of/ (NQ_bars5m: o h l c vol buy sell ...;
  NQ_fp5m: footprint k/b/a). Branch of-store: 0 days; of-days: 53 day files 2026-09-27 .. 2026-11-26. No more days exist in the cloud
  today (the PC's year has not arrived).
- Trades (stored books, costs in, nothing re-run): LIT research/lab/backtest_live.json + research/strats_refresh/lit.json;
  ATLAS research/anatomy/trades_atlas.json + research/strats_refresh/atlas.json (same books + same dedupe as the 2026-11-30 of-filter
  lane, so the two lanes count the same trades). $: LIT $500 per R, ATLAS $250 per R.
- Not repeated (already tested on these 53 days, research/night-2026-11-30/of-filter): absorption in the 8-tick sweep zone (F1),
  block trades against (F2), absorption size-up (F3), reversal-leg delta (F4, WATCH), 12-bar CVD divergence at the sweep (F5),
  stacked imbalance at the extreme (F6). This lane adds 3 NEW entry filters and 4 in-trade EXITS (exits were never tested on real OF).

## Features (frozen; 7 x {LIT, ATLAS} = 14 tests)
Filters (only 5m bars completed strictly before the entry):
- G1 CVD slope against: delta summed over the 12 completed bars before entry; skip when sum*dir < 0 and |sum| >= 0.10 x their volume.
- G2 Last-bar flow against: the last completed bar's delta*dir < 0 and |delta| >= 0.20 x its volume -> skip.
- G3 Unfinished auction at the stop: the sweep-extreme bar (located as in the of-filter lane: last completed bar within 6 h whose
  low/high is within 2 ticks of the sweep extreme, else the 36-bar extreme) has BOTH bid and ask volume >= 5 at its extreme price
  level -> skip (an unfinished auction tends to be revisited = the stop 1 tick beyond gets hit).
Exits (checked at each 5m bar close after entry; only bars that closed before the trade's real exit time; exit at that close with
1 extra tick of slippage; costs as the baseline: 1.45 pts a trade round trip = $1.90/micro + 2 x 1 tick, in R = pts / risk_pts):
- X1 CVD against while losing: >= 3 completed bars since entry, cumulative delta since entry *dir <= -0.15 x cumulative volume,
  and the close is below entry in the trade's direction -> exit.
- X2 Stacked imbalance against: a completed bar with 3+ consecutive diagonal imbalance levels against the trade (long: b[k] >= 3 x a[k+1]
  and b[k] >= 5; short: a[k] >= 3 x b[k-1] and a[k] >= 5) and the bar closes against (c - o)*dir < 0 -> exit.
- X3 Profit lock on hostile flow: open R at the close >= +2R and the bar's delta*dir <= -0.25 x its volume -> exit.
- X4 Divergence at a new favourable extreme: the bar makes the trade's new best price (new high for a long), its delta*dir < 0,
  open R at the close >= +1R -> exit.

## Splits, metrics, pass bar
- A = 2026-09-27 .. 2026-10-26, B = 2026-10-27 .. 2026-11-26 (both inside 2026 H2; nothing tuned on A).
- Per test: trades changed, net $ and delta vs baseline (A, B, all), PF, $/month (21 sessions), +1 tick cost sensitivity.
- Placebo p (one-sided, 20,000 draws): filters = skip the same number of random trades; exits = exit the same number of random
  trades at a random completed bar close inside the trade. Holm over the 14.
- PASS = better than baseline in BOTH A and B, Holm p < 0.10, filters keep >= 50% of trades. Even a PASS is WATCH only: no order
  flow exists for 2026 Jan-Jun or 2021-25, so the owner's proof rule cannot be met until the full year arrives.

## Addendum (2026-12-02, written after the first run, BEFORE any re-run; based on the feature DISTRIBUTION only, not on outcomes)
First run: G1, G2, G3, X1, X3 never fired on these 48 trades (0 changed). Reason (distribution over all 53 days' 5m bars, no trade
outcome looked at): a bar's |delta| / volume has median 0.057, 75th pct 0.106, 95th 0.206; over 12 bars median 0.019, 75th 0.035,
95th 0.066. So the frozen 0.10 / 0.20 / 0.15 / 0.25 cut-offs sit at or beyond the 95th percentile. Four scaled twins are added, each
at the 75th percentile, same logic otherwise: G1b (12-bar against >= 0.035), G2b (last bar against >= 0.106), X1b (cum since entry
<= -0.035 x cum volume, losing, >= 3 bars), X3b (>= +2R, bar against >= 0.106). The original 14 stay reported. Holm over all 22.
Also fixed: split B starts the day AFTER 2026-10-26 (the first run counted that day in both halves).
