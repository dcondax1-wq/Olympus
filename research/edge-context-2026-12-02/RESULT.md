# Context edge for LIT + ATLAS: RESULT (2026-12-02, hub `edge`)

**Verdict: NO. 0 of 12 pass. Keep LIT and ATLAS as they are. No yes/no card.**
Pre-registered in `DESIGN.md` (commit b90f6db2, pushed before any number). Code: `ctx.py` (facts, walk-forward logistic),
`rules.py`, `run_lit.py`, `run_atlas.py`, `verdict.py`. Numbers: `lit_results.json`, `atlas_results.json`, `verdict.json`.
Paper only; nothing live changed. Replays: LIT 638 trades 0 mismatches, ATLAS EMA/S-R 0 mismatches (MACD = the same live list as
dol-targets). Data NQ1! to 2026-11-27, costs in, stress +1-2 ticks.

## Plain answer: does "understanding the market" make money?
- **The context model does see something.** Walk-forward, out of sample, ATLAS trades the model puts in its top third won 29% vs 13%
  for the bottom third (2022-25, 1,128 trades) and 47% vs 26% in 2026 (198). AUC 0.62-0.63 both periods, Brier a bit better than the
  naive base rate. LIT: nothing in 2022-25 (AUC 0.52, Brier worse than naive), AUC 0.65 in 2026 (127 trades: too few to trust).
- **It does not turn into $.** Win CHANCE is not win SIZE. The bots make their money on a few 5-8R runners; the "low quality" trades
  it would skip or halve still hold some of those runners, and the losers it removes are cheap (BE, -1R). Every skip / size rule
  loses Jan-Jun 2026 money (the pick half) and most lose Jul-Nov too.
- **Higher-timeframe lean** (prior close location + overnight inventory) called the 09:30-16:00 direction 52% vs 47% for "always up"
  over the last 162 called sessions: coin flip. **Expected-range room** skips hurt: the target is usually inside the room anyway, and
  the "no room" trades still win.
- Closest misses: LIT B1 (skip when both bias parts are against) +$127/mo Jul-Nov and +$53/mo 2021-25 but -$1,394/mo Jan-Jun and
  2-week pass 42.9 -> 36.1%. ATLAS Q1 (skip bottom quarter) cuts 2021-25 loss by $339/mo and its 25K fail+stuck 27.8 -> 16.6%, but
  -$2,554/mo Jan-Jun, -$69/mo Jul-Nov, 25K 2-week pass 57 -> 43%. Best raw p 0.17; Holm 1.0 for all 12.

## The table ($ a month; LIT at LIT size, ATLAS all 3 members at $500; eval = LIT 50K / ATLAS 25K 2-week pass %)
| rule | trades/wk H1 / H2 | PF H1 / H2 / 2021-25 | $/mo Jan-Jun / Jul-Nov / 2021-25 | max DD H1 / H2 | 2-wk pass H1 / H2 | p / Holm | verdict |
|---|---|---|---|---|---|---|---|
| **LIT live** | 3.12 / 2.16 | 4.74 / 2.41 / 0.96 | **$5,456 / $1,698 / -$85** | -$2,247 / -$1,466 | 42.9 / 33.0% | - | live |
| L-Q1 skip P bottom 25% | 2.42 / 1.65 | 6.08 / 2.92 / 0.92 | $5,297 / $1,614 / -$127 | -$2,247 / -$1,465 | 36.1 / 34.0% | 0.61 / 1.0 | NO |
| L-Q2 x0.5 / x1.25 by P | 3.12 / 2.16 | 5.05 / 2.56 / 0.95 | $5,269 / $1,768 / -$90 | -$2,333 / -$1,630 | 40.3 / 39.0% | 0.49 / 1.0 | NO |
| L-B1 skip bias -2 | 2.81 / 1.97 | 3.83 / 2.69 / 0.98 | $4,062 / $1,825 / -$32 | -$2,556 / -$1,466 | 36.1 / 34.0% | 0.17 / 1.0 | NO |
| L-B2 x0.5 against / x1.25 with | 3.12 / 2.16 | 4.96 / 2.78 / 0.95 | $4,806 / $1,605 / -$83 | -$1,747 / -$1,267 | 33.6 / 38.0% | 0.53 / 1.0 | NO |
| L-R1 skip room < target | 2.38 / 1.88 | 5.65 / 2.40 / 0.94 | $5,710 / $1,635 / -$113 | -$1,854 / -$1,465 | 37.0 / 33.0% | 0.64 / 1.0 | NO |
| L-R2 x0.5 room < target | 3.12 / 2.16 | 5.11 / 2.39 / 0.95 | $5,561 / $1,669 / -$102 | -$2,060 / -$1,466 | 38.7 / 33.0% | 0.66 / 1.0 | NO |
| **ATLAS live** | 4.61 / 3.67 | 2.58 / 1.81 / 0.83 | **$7,705 / $3,234 / -$1,514** | -$3,064 / -$5,367 | 57.1 / 41.0% | - | live |
| A-Q1 skip P bottom 25% | 3.09 / 2.98 | 2.57 / 1.97 / 0.83 | $5,151 / $3,165 / -$1,175 | -$1,841 / -$5,650 | 42.9 / 34.0% | 0.19 / 1.0 | NO |
| A-Q2 x0.5 / x1.25 by P | 4.61 / 3.67 | 2.60 / 1.85 / 0.82 | $6,695 / $3,329 / -$1,506 | -$2,310 / -$6,260 | 43.7 / 35.0% | 0.46 / 1.0 | NO |
| A-B1 skip bias -2 | 4.45 / 3.35 | 2.48 / 1.69 / 0.83 | $7,072 / $2,585 / -$1,431 | -$4,488 / -$4,580 | 58.0 / 35.0% | 0.46 / 1.0 | NO |
| A-B2 x0.5 against / x1.25 with | 4.61 / 3.67 | 2.46 / 1.92 / 0.83 | $6,437 / $3,113 / -$1,413 | -$4,458 / -$4,345 | 42.0 / 44.0% | 0.32 / 1.0 | NO |
| A-R1 skip room < target | 4.06 / 3.30 | 2.72 / 1.65 / 0.82 | $7,238 / $2,549 / -$1,499 | -$3,142 / -$6,767 | 55.5 / 40.0% | 0.59 / 1.0 | NO |
| A-R2 x0.5 room < target | 4.61 / 3.67 | 2.64 / 1.70 / 0.82 | $7,349 / $2,766 / -$1,507 | -$2,951 / -$6,357 | 54.6 / 41.0% | 0.62 / 1.0 | NO |

Eval speed (median sessions to pass, H1 / H2): LIT live 11 / 12, rules 10.5-14 / 9.5-12. ATLAS 25K live 6 / 6.5, rules 6-9 / 6-7.
ATLAS 25K first-3-month funded pay live $1,754 / $480; Q1 $1,197 / $357. Stress (+1 tick each side) keeps every ranking.

## What the hub shows (`tools/hubs/build_edge.py` -> `tools/web_public/nq/hubs/edge.json`)
Today's P(win) for a typical LIT / ATLAS long and short (low / normal / high vs the bot's own quartile cuts), the lean, the expected
range and room levels, the walk-forward calibration above, and status **"watch only"** (it says so on every quality row: do not size
on it). `tools/hubs/grade_edge.py` grades a past session (lean direction hit vs "always up", range inside 0.6-1.4x expected).

## What would be worth testing next (not run here)
A model of R MAGNITUDE (P(reaching 3R+) rather than P(win)) is the only version of this idea not yet tried; it needs its own pre-registration.
