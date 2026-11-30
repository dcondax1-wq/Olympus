# ATLAS MACD member: move the stop to breakeven / lock profit? - RESULT 2026-11-30

**Verdict: NO. Keep MACD as it is (no breakeven).** 0 of 6 pass. Design: `DESIGN.md` (committed before the run).
Code: `run.py`, numbers: `results.json`. Paper research only; nothing live was changed.

## Why the owner asked
Nov 30: MACD SHORT 02:10 ET @27,127, stop 27,166.75 (39.75 pts = 1R), target 26,809 (8R). It ran to ~26,879 (+6.2R) by
08:45, then reversed and hit the full stop at 12:54. On the 50K (3 MNQ) that is about -$240 (-$274 with costs) instead of
roughly break-even with a breakeven stop, or +$203 with a "+1R lock".

## What was tested
macd_sweep exactly as live (`second_model.json`), its own simulator (`tools/second_md.sim_one`; the research copy with no
rule matched it on all 2,631 signals), NQ1! 5m + 1m data 2021-10 .. 2026-11-27, $500 risk a trade, ATLAS costs
(`engine/costs.py`: $1.90 / micro, entry 12 ticks, stop / breakeven exits 10 ticks). Same trades in every variant (the
stop rule never changes which trades are taken).

| variant | Jan-Jun 2026 $/mo | Jul-Nov 2026 $/mo | 2021-25 $/mo | PF (H1 / H2 / 21-25) | max DD (H1 / H2 / 21-25) | trades/wk | Nov 30 trade (3 MNQ) |
|---|---|---|---|---|---|---|---|
| V0 live (no BE) | **$3,343** | $591 | -$183 | 3.21 / 1.46 / 0.94 | -$3.1k / -$2.2k / -$41.8k | 1.13 / 0.97 / 1.58 | -1R, -$239 |
| V1 BE+1.25 at +1R | $1,967 | -$28 | -$29 | 2.81 / 0.98 / 0.99 | -$2.6k / -$2.8k / -$30.7k | same | ~$0 (BE) |
| V2 BE+1.25 at +1.5R | $1,738 | $93 | $20 | 2.32 / 1.08 / 1.01 | -$2.8k / -$2.6k / -$28.4k | same | ~$0 (BE) |
| V3 BE+1.25 at +2R | $1,659 | **$675** | $58 | 2.19 / 1.56 / 1.02 | -$2.8k / -$2.2k / -$29.0k | same | ~$0 (BE) |
| V4 BE+1.25 at +3R | $2,222 | $591 | $25 | 2.52 / 1.46 / 1.01 | -$3.1k / -$2.2k / -$33.6k | same | ~$0 (BE) |
| V5 lock +1R once +3R | $1,819 | $512 | -$33 | 2.27 / 1.40 / 0.99 | -$3.1k / -$2.3k / -$31.5k | same | +1R, +$239 |
| V6 BE after +2R on a 5m close back through EMA 20 | $1,659 | $652 | $44 | 2.19 / 1.53 / 1.02 | -$2.8k / -$2.2k / -$29.7k | same | ~$0 (BE)* |

\* exact bar needs Nov 30 bars (data/ ends Nov 27); at the latest the 08:45-12:54 reversal closed above the EMA, so BE.

**Eval / sizing checks (MACD alone):**
- ATLAS 25K (account_b need size, `tools/atlas.score`): 2-week pass Jan-Jun 44.5% live vs 25-34% for every variant;
  Jul-Nov 14.1% live = V3/V4/V5/V6, V1 10.1%, V2 4.0%. 2-week fails 0% everywhere. Funded paid in 3 months Jan-Jun
  $400 live vs $244-262.
- Builder 50K at $500 a trade, 40 sessions: Jan-Jun pass 84.0% live vs 48-81%; V5 fails 42.7% vs 11.8%.

**Statistics:** Holm-adjusted p (daily $ vs live, check spans pooled): V4 0.0006 (from 2021-25 only; Jul-Nov identical),
V3 0.16, V6 0.18, V1 / V2 / V5 0.53.

## Plain words
- A breakeven stop would have saved Nov 30. But MACD makes its money on a few big winners that dip back near the entry
  before running to the 8R target: in Jan-Jun 2026 a breakeven stop kicks those out at $0. That costs **$1,100-1,700 a
  month** at $500 a trade, much more than the give-backs it saves.
- Trades like Nov 30 (+2R or more, then the full stop) are rare in 2026: 2 in Jan-Jun, 1 in Jul-Nov (before Nov 30).
  In 2021-25 they were common (48 of 338), so BE at +2R / +3R helps there (+$200-240 a month) and BE at +2R helps Jul-Nov a
  little (+$84 a month), but none of that makes up for Jan-Jun.
- Nearest misses: V3 (BE at +2R) and V6 (the "reversal" rule) win Jul-Nov and 2021-25 but lose Jan-Jun by $1,684 a month
  and are not significant after Holm. V4 (BE at +3R) is significant only because of 2021-25; it changes nothing Jul-Nov.

Same result as 2026-10-31 ("every ATLAS exit / trail loses in 2026"), now on the MACD member alone.
