# ATLAS improve 2026-12-03: RESULT (paper research only, live config untouched)

Owner ask: "Really focusing on our strategies too ... Atlas. See what we can do to keep improving, learning the market."
Design fixed before the run: `DESIGN.md` (commit 7bab36ef7). Code: `run.py` (28 s). Numbers: `results.json`.
Engine = the identity-checked live member replays (EMA, MACD, S/R; 0 mismatches, 1,427 trades, data to 2026-12-02),
$500 risk a trade, real ATLAS costs in (entry + stop slippage + commission; "stress" = +2 ticks also in results.json).
25K = the combined LIT + ATLAS 25K path (tools/atlas.score): 2-week pass, funded paid share and lost share in 3 months,
median sessions to the first payout.

## Verdict: 0 of 5 pass (+1 post-hoc, also fails). ATLAS stays exactly as it is.

| # | Idea (plain words) | $/month Jan-Jun / Jul-Nov / 2021-25 | PF (same order) | trades/wk (2026) | max DD 2021-25 | 25K 2-wk pass H1 / H2 | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|
| live | today's ATLAS (3 lanes) | $7,705 / $3,234 / -$1,514 | 2.58 / 1.81 / 0.83 | 4.61 / 3.67 | -$94,660 | 57.1% / 41.0% | - | baseline |
| D1 | skip a trade when today already broke the prior day's high (long) / low (short): "the draw is already taken" | $5,558 / $1,289 / -$728 | 2.85 / 1.55 / 0.87 | 2.93 / 2.02 | -$54,138 | 52.1% / 27.0% | 0.48 | **FAIL** (costs $2,147 and $1,945 a month in 2026) |
| D2 | x1.25 size when today already swept the OTHER side (prior-day low swept, then a long) | $8,624 / $3,404 / -$1,610 | 2.69 / 1.77 / 0.83 | 4.61 / 3.67 | -$102,120 | 57.1% / 39.0% | 1.0 | **FAIL** (2021-25 worse, DD worse, H2 pass lower) |
| W1 | weekly brake: after -$1,000 closed in the week, rest of the week x0.5 | $7,607 / $3,373 / -$1,554 | 2.64 / 1.89 / 0.80 | 4.61 / 3.67 | -$91,485 | 57.1% / 43.0% | 1.0 | **FAIL** (-$98 a month Jan-Jun, -$40 2021-25) |
| R1 | lane weighting by regime: trending 10 days -> EMA x1.25 / S/R x0.75; choppy -> EMA x0.75 / S/R x1.25 | $8,399 / $2,622 / -$1,470 | 2.78 / 1.63 / 0.84 | 4.61 / 3.67 | -$93,857 | 58.8% / 38.0% | 1.0 | **FAIL** (-$612 a month Jul-Nov) |
| X1 | skip a stretched entry (> 1.0 day-range from the session open) | same as live | same | same | same | same | 1.0 | **FAIL** (never fires: biggest stretch at an ATLAS entry is 0.97) |
| X1b | POST-HOC: same at 0.5 day-range | $7,689 / $3,081 / -$1,442 | 2.61 / 1.77 / 0.84 | 4.53 / 3.58 | -$93,453 | 55.5% / 37.0% | 1.0 | **FAIL** (and post-hoc) |

Funded 25K (paid in 3 months / lost in 3 months / median sessions to 1st payout), Jan-Jun | Jul-Nov | 2021-25:
live 96.9% / 3.1% / 21 | 42.9% / 0% / 22 | 7.7% / 93.1% / 16. D1 100% / 0% / 26 | 24.5% / 0% / 17.5 | 5.7% / 87.3% / 38.
W1 96.9% / 3.1% / 21 | 42.9% / 0% / 22 | 7.7% / 93.1% / 16 (same payouts, fewer dead evals: 2021-25 2-wk dead 27.8 -> 20.7%).
None changes the funded payout odds in 2026 for the better.

## What we learned about the market (the useful part)
1. **In 2026 ATLAS earns its money AFTER the prior day's high / low breaks.** The 80 trades of 2026 taken after the draw in
   the trade's direction was already taken made +$13,085 (Jan-Jun, +$304 a trade) and +$10,092 (Jul-Nov, +$273 a trade);
   the same kind of trade LOST -$40,130 in 2021-25 (471 trades, -$85 a trade). 2026 is a "breaks keep going" market;
   2021-25 was a "breaks fade" market. That one switch explains a big part of why ATLAS works in 2026 and not in 2021-25.
   Worth watching (not a rule): if breaks of the prior-day extremes start fading again, ATLAS's edge is fading too.
2. **Sweep-then-reverse trades are ATLAS's best in Jan-Jun** (28 trades about +$800 each at $500 risk) but only +$142 in
   Jul-Nov and -$83 in 2021-25: not stable enough to size up.
3. **Losses do not cluster inside a week.** After a -$1,000 week, the rest of the week's trades were slightly positive in
   2021-25, so a weekly brake only trims winners.
4. **Trend vs chop regime does not pick the lane.** Re-weighting EMA / S/R by the 10-day trend helped Jan-Jun (+$694 a month)
   but cost Jul-Nov (-$612 a month): the lanes do not have a stable favourite regime.
5. ATLAS never enters far from the session open (max 0.97 day-range), so a "too stretched" filter has nothing to remove.

## Not repeated (already rejected, see docs/TESTED_AND_REJECTED.md)
News-day handling (V1-V3, 2026-12-02), time stops (60-min stop, exits round), payout-protective funded sizing / day caps /
skip-after-a-losing-day (atlas_health 2026-11-18), bias filter, P(win) / room-to-target (edge-context 2026-12-02),
member weights from recent trades, member agreement, dead hours, SB hours, London skip, VIX < 15, chop-day flag.

## Rules kept
Paper only. Nothing in live_model*.json, second_model.json, engine/ or the PC bot changed. PASS rule, spans and costs were
fixed in DESIGN.md before the run; X1b is labelled post-hoc and can never pass on its own.
