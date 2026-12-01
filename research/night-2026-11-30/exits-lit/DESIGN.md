# LIT (Zlarior) exits: night lane exits-lit (2026-12-01). PRE-REGISTERED before any variant was run.

Research only. Nothing live changes. Code: run.py in this folder (imports the read-only repo checkout).

## What was checked first (TESTED_AND_REJECTED + write-ups) and is NOT re-run
Already rejected for LIT, so not repeated here (one line each, where):
- Partials of any kind (1/3 at first obstacle / first pool / structure, half off): lit-adv-management.md, "partials and trails".
  The reason is structural: the two_week eval sizing needs ONE full winner to pass; any partial shrinks it. The
  computed-task suggestion "1/3 at 2R, rest to target, stop entry-0.5R" is the same family -> not run.
- Time stops (30/45/60 min, N=26 min, tighten to -0.5R, time-BE): management.md, stops-targets-time, zeus-lab. Not run.
- Close before CPI/FOMC/news (out / BE before 08:30 or any Tier-1 release): zeus-lab, lit-untested-targets. Not run.
- Volatility-scaled target (target from 5/10/20-day ADR, VIX/range blend, re-anchored at entry/time left; VIX k 0.8/1.2):
  lit-edge-2026-10-30 `tgt adr/bmax/bmin/time`, lit-untested-targets. An ATR-multiple target is the same family. Not run.
- Profit locks, giveback exits, trails (1m/5m/15m swing, structure, CHoCH BE), front-running the target, bank 3-12R,
  BE variants (0.75/1.5/2R, ATR, close-based, structure), reversal-candle exits, stall exits, 09:29 exits: all rejected.
- Friday-close flatten: LIT is flat by 15:55 every day (flat_mod 955) and never holds over a weekend -> a no-op by
  construction. Reported as a count only (how many Friday trades are still open after 14:00), not a variant.

## What is new (5 variants, Holm over 5)
All decide at a bar CLOSE (1m bars in 2026, 5m bars in 2021-25: no 1m before 2025-12-29) and act at the NEXT bar's open
minus slippage, exactly like the live 15-minute check. Everything else = live (stop 1 tick beyond the sweep extreme, VIX-band
target banked at 8R, BE at +1R to entry+1.25, 15-minute check, flat 15:55, 1 trade/day, weekly stop).

- V1a ADR exhaustion take-profit 1.0: at a bar close the trade is >= +1R (close) AND the CME day's range so far (18:00 ET
  open to the last CLOSED 5m bar) >= 1.00 x ADR14 (mean full-day range of the 14 previous CME days) -> out next open.
  Idea: when the day has already used its normal range, the remaining VIX-band distance is less likely to be paid.
- V1b ADR exhaustion take-profit 1.25 (same, 1.25 x ADR14). Neighbour of V1a; both count in Holm.
- V2 VWAP stretch take-profit: trade >= +2R (close) AND the executor close is beyond the CME-day VWAP +/- 2 sigma (volume-
  weighted, from CLOSED 5m bars of the day) in the trade's direction -> out next open. Mean-reversion exhaustion.
- V3 Noon take-profit (re-check of the 2026-10 thin adopt-candidate `tx_1200_0p5R`, never adopted): at the bar that closes
  at 12:00 ET, a trade >= +0.5R (close) -> out next open. Re-checked here on Jul-Nov (incl. the unseen Oct 15 - Nov 27) and
  2021-25 with today's costs.
- V4 Afternoon 3R cap (re-check of the 2026-10-30 thin lead `late 14:00 3R`, never adopted): from 14:00 ET the target is at
  most entry + 3R; already beyond -> out next open (tools/lit_edge.manage option `late`).

## Data and splits
- NQ1! futures only: data/NQ_5m.csv + data/NQ_1m.csv (TradingView NQ1! / NinjaTrader), VIX from CBOE daily, the cached
  LIT candidates (research/runs/_cache, same data key as the repo).
- Trades: tools/lit_final.run(live LIT params) = the live backtest (tests/test_lit_live: live loop == backtest), re-walked
  after the fill by a copy of tools/lit_edge.manage (hooks off must equal every stored live exit; checked in run.py).
  Sessions extended from the baseline list (ends 2026-10-16) to the last bar (2026-11-27), same start (2021-11-08).
- PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-27. HISTORY = 2021-11-08..2025-12-31 (5m-managed).

## Costs (engine/costs.py, adopted 2026-11-26)
$1.90 per micro round trip (backtest books $1.40 -> +$0.50 = 0.25 pt/micro), +1 tick entry slippage on every trade, stop /
market exits 2 ticks (backtest stores 1 -> +1 tick on every non-target exit). Targets are limits (0 extra).
Stress: +1 more tick on entry and +1 on every exit (targets included).
The same overlay is applied to the baseline and every variant.

## Metrics (per span)
LIT size rule (live lit.qty_for, weekly stop): trades/week, PF, net $, $/month, max DD $. Eval path (MFFU Builder 50K,
engine/sizing.lit_qty two_week room_f 0.4 until session 80, then safe_eval, back-to-back 2-week evals): net $, 2-week pass /
fail % (fresh eval every session), median sessions to pass. 2026 only (the eval tool works on 2026 sessions).
Trades changed per span. One-sided paired sign-flip permutation p (10,000 draws) on per-trade $ differences (LIT size) over
the OUT-OF-SAMPLE trades (Jul-Nov + 2021-25); Holm over the 5 variants.

## Verdict rule (fixed now)
PASS only if ALL: LIT-size net $ and eval-path net $ above baseline in PICK and in CHECK; 2-week fail % not up in either
half; 2021-25 net not below baseline; 2-4 trades/week (exits do not change the count); still above baseline in both halves
under the stress costs; Holm p < 0.05. Gates met but Holm >= 0.05 -> WATCH (thin). Anything else -> NO.
