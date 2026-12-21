# PREREG: textbook LIT vs our LIT (2026-12-21, written BEFORE any run; paper research only)

Source rules: LIT_FIELD_GUIDE.md (c) M1. Teachers' defaults where they give one; where they give none, one plain default,
the reason written here before testing. **4 variants** (count for multiple testing = 4). No parameter is changed after the run.

## Already tried (checked docs/TESTED_AND_REJECTED.md + `tools/mnemosyne.py search`)
- ICT 2022 / Silver Bullet / Judas / PO3 / Unicorn / Turtle Soup "as taught" (2026-11-20, 11-23): rejected. NOT re-run.
- Opposing-liquidity (DOL) target on our LIT (2026-12-01, 50 variants): rejected. NOT re-run as a lone change.
- Premium/discount on our LIT (10-18 leg P/D; 12-02 discount side): rejected. NOT re-run.
- HTF "with the draw" filter on our LIT (2026-10-18, **2026 only**): flipped between halves. RE-RUN as O1 because 2021-25 and the
  fresh window were never checked and it is the textbook's rule #1.
- Order-block / FVG entries on our LIT setups (10-18, 11-26): rejected. The full textbook chain (T1-T3) was never run.

## Common definitions (T1-T3), 5m NQ1! (data/NQ_5m.csv), ET, trading day 18:00-17:00
- **Swing** = 5m fractal, 2 bars each side (the smallest common fractal; confirmed 2 bars later, no look-ahead).
- **Pools (liquidity)**: Asia high/low = 18:00-02:00 (LIT-Timing: 8-hour Asia box, finished before the London window);
  PDH/PDL = the prior trading day's high/low; 30-minute swing highs/lows (UrsusNQ default 30m liquidity; 30m fractal 2/2)
  formed in the current or prior trading day. A pool is live until price trades through it.
- **Windows** (ICT killzones): London 02:00-05:00, NY 07:00-10:00. The sweep bar must start inside a window.
- **Sweep (long)**: a 5m low trades below a live low-pool (>= 1 tick; teachers: "takes liquidity", no size).
- **Inducement**: at least one 5m swing low, above the pool and formed today after 18:00, was traded through in the 24 bars
  (2 h) before the sweep and before the pool was taken. (No teacher gives an age; 2 h = one killzone-plus-lead, plain default.)
- **Extreme** = the lowest low from the sweep bar on; it moves if price makes a new low.
- **RBOS** (confirmation): a 5m CLOSE above the last confirmed 5m swing high that formed before the extreme bar.
  Must happen within 24 bars (2 h) of the sweep bar (plain default: one window's length).
- **FVG** in the break leg (extreme bar .. RBOS bar): bar k low > bar k-2 high (bullish). The newest one is the POI.
- **Stop**: 1 tick beyond the extreme. Size follows the stop: $250 risk, fractional micros for $ figures; a setup needing
  < 1 micro at $250 (stop > 125 pts) is skipped.
- **Target**: the nearest live opposing pool (Asia high, PDH, 30m swing high) at least **2R** from the entry (SMC/ICT
  common minimum R:R 1:2); none = no trade. No breakeven, no time stop; flat 15:55 ET (the repo's flat time).
- **HTF bias (4H)**: 4H candles from 18:00 (18, 22, 02, 06, 10, 14); 4H fractal 2/2. Bias = direction of the most recent
  4H close beyond the last confirmed 4H swing high (bull) or swing low (bear); only closed 4H candles count. Longs only in bull,
  shorts only in bear. Mirror everything for shorts.
- One trade a day (the first valid signal), costs in: $1.90 RT per micro + 1 tick slippage each side (tools/quant/harness.simulate).

## Variants
| id | what |
|---|---|
| **T1** textbook LIT (M1) | bias + inducement + sweep in a window + RBOS + FVG POI entry (limit at the FVG's near edge, first touch, valid 12 bars = 1 h; no FVG = no trade) + opposing pool >= 2R target |
| **T2** textbook LIT, RBOS entry | T1 but market entry at the next 5m open after the RBOS close (UrsusNQ framework style: the RBOS is the trigger) |
| **T3** textbook LIT, no bias | T1 without the 4H bias (does the bias add anything?) |
| **O1** our LIT + 4H bias | live LIT trades (live_model.json rules, research/quant/edge/lit_rows_all.json: 1m entries 2026, 5m 2021-25), kept only when the side matches the 4H bias at entry |

Baseline **L0** = live LIT, same trades as O1's source, all kept.

## Periods / numbers
2026 Jan-Jun (pick), 2026 Jul 1-Oct 16 (check), fresh Oct 17-Dec 18 2026, 2021-10..2025-12 (reference + gate).
Per variant and L0: trades/week, win %, PF, net $, $/month, max DD $, longest losing streak, placebo p (harness.placebo,
direction, 200 draws; T1-T3 only: O1/L0 are engine trades with 1m management the 5m re-sim can't rebuild), Builder 50K eval
(fresh eval every session, two-week style sizing: size so one target hit passes, capped at 40% of the room and 40 micros,
$3,000 target, $2,000 EOD trailing, $1,000 soft daily loss; 2-week pass %, median sessions to pass, $ per pass at $91.80).
Plus: of L0's 12 fresh-window trades (no winners; includes live 11-16, 12-03, 12-15), how many each variant skips and what it did
instead that day.

## Verdict rule (fixed now)
Candidate only if it beats L0 (net $ at $250 risk) in BOTH 2026 halves AND is not worse than L0 in 2021-25 and fresh, with
2-4 trades/week. Otherwise REJECTED, dated line in docs/TESTED_AND_REJECTED.md.
