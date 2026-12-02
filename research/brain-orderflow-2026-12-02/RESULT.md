# Order-flow brain (lane `orderflow`, 2026-12-02): 0 of 9 tape patterns predict the next hour; the data is ~2 months short

Descriptive study only (no LIT / ATLAS filter: those were rejected 0/22 today). Design frozen first: DESIGN.md (commit 9880e589).
Code: `tools/hubs/of_brain.py` (detectors), `tools/hubs/build_orderflow.py --research` (writes results.json + the hub),
`tools/hubs/grade_orderflow.py` (scores one day). Re-run: `python tools/of_backfill.py --restore-only` then the build (8 s).

## The order-flow data that exists (all of it)
| source | what | amount |
|---|---|---|
| branch `of-days` -> data/pc_days (via of_backfill --restore-only) | 5m bars with aggressor buy/sell + per-tick footprint, quote-rule sides 100 % | **53 day files 2026-09-27 .. 11-26** |
| of which | full weekday RTH sessions | **43** (Sep 28 - Nov 25) |
| | Sunday-evening files (overnight only) | 9 |
| | Thanksgiving 11-26 (42 RTH bars, thin) | 1 |
| branch `of-store` (the year backfill) | months of the same summaries | **0 days yet** |
| depth (NQ_depth5m) | order-book pulls/stacks | **0 days** |
| tools/web_public/nq/of_days.json, of_strip.json, of_room.json | built FROM the same 53 days | no extra data |
Signal days after a 5-day warm-up: **38** (Discovery 18 to 10-28, Confirm 20 from 10-29). 2,362 walk-forward calls 02:00-14:55 ET.

## Results (60 min after the call, NQ points signed in the call direction; 1 pt = $20 NQ / $2 MNQ; before costs)
| pattern (call) | calls | per day | move | same-hour no-pattern | edge, 90 % CI | hit vs base | Disc / Conf edge | Holm | verdict | days needed* |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 absorption at 1h extreme (reversal) | 129 | 3.4 | -1.3 | -1.6 | +0.3 [-10.1, +9.9] | 48 / 49 % | +4.5 / -7.3 | 1.0 | NO | never |
| P2 exhaustion (reversal) | 74 | 1.9 | +7.4 | -2.6 | +10.0 [-8.6, +29.1] | 53 / 49 % | +15.2 / +5.1 | 1.0 | hint | ~136 |
| P3i initiative beyond value (continuation) | 327 | 8.6 | +9.9 | +2.1 | +7.9 [-3.4, +18.5] | 55 / 51 % | +2.4 / +11.8 | 1.0 | hint | ~74 |
| P3r responsive beyond value (back to value) | 320 | 8.4 | -9.0 | -2.4 | **-6.6** [-16.1, +3.5] | 46 / 49 % | -6.3 / -7.1 | 1.0 | hint, OPPOSITE | ~85 |
| P4 delta divergence at a sweep (reversal) | 307 | 8.1 | -1.9 | -0.7 | -1.2 [-13.1, +10.4] | 50 / 49 % | +8.8 / -9.2 | 1.0 | NO | never |
| P4n sweep, flow WITH the sweep (reversal) | 293 | 7.7 | +6.3 | -1.9 | +8.3 [-0.5, +17.3] | 52 / 49 % | +2.4 / +14.7 | 0.98 | hint | ~45 |
| P5 stacked imbalance (continuation) | 736 | 19.4 | -1.5 | +0.2 | -1.8 [-5.0, +1.3] | 49 / 50 % | -2.5 / -1.4 | 1.0 | hint, OPPOSITE | ~118 |
| P6d CVD diverges from price (reversal) | 37 | 1.0 | -39.2 | -2.5 | -36.7 [-77.8, -0.8] | 51 / 49 % | +3.8 / -67.7 | 0.82 | NO (one half) | - |
| P6c CVD confirms price (continuation) | 139 | 3.7 | -10.0 | +0.6 | **-10.6** [-23.9, +2.4] | 42 / 51 % | -12.7 / -5.0 | 1.0 | hint, OPPOSITE | ~59 |
*Total days of order flow for the 90 % CI to exclude 0 IF the edge stayed this size (it usually shrinks); now 38. "never" = edge ~0.

Next-session reads (all 42 consecutive RTH pairs): poor high/low traded through 45 % (n=20) vs 45 % for any extreme;
prior POC touched 38 % vs 36 % (prior midpoint); next RTH closes the way of the prior RTH delta **33 %** (n=42) vs 50 %
(z -2.2, one look of many: a lead, not proof).

Hub score (every call graded by grade_orderflow): **1,208 / 2,455 = 49.2 % vs 47.5 % naive**; Confirm half 48.7 % vs 47.7 %.

## Plain words
- **Nothing in the tape predicts the next hour on 38 days.** No pattern passes (best Holm 0.82). The hub says so on its front.
- The leans that agree in both halves point one way: **NQ trend-follows the flow of price, not the textbook fade.** Closing
  outside yesterday's value keeps going (P3i +7.9, P3r the opposite of "back to value" -6.6); a 1h sweep with heavy flow WITH
  it reverses (P4n +8.3) while the famous "delta divergence at the sweep" does nothing (P4 -1.2). Strong CVD agreement and
  stacked imbalances mean-revert a little (P6c -10.6, P5 -1.8). None is proven; worth ~$16 per MNQ call before costs if real.
- Absorption (P1), the idea lane A / POSEIDON is built on, has **no stand-alone 60-min edge** here (+0.3 pts, CI +-10).
- The delta does not carry to the next day; if anything it fades (33 %).

## What more data would make each pattern testable
At today's edges the closest candidates need ~45-85 full sessions in total (P4n, P6c, P3i, P3r: 7-47 more, about 0.5-2.5 months of recording), P2 / P5
~120-140 in total (~4-5 more months), P1 / P4 / P6d need a real change (no edge to detect). Detecting a 5-pt edge needs 121-264 sessions
for most patterns (P5 only 15: it fires 19x a day). The PC's order-flow year backfill (`of-store`, 0 days in the cloud today)
is what unlocks this; re-run `tools/hubs/build_orderflow.py --research` once it lands; rules stay frozen.
