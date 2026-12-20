# Were the old backtests aiming at the wrong target? (2026-12-20, lane day-1220-quant-levels)

**Short answer: yes, a little, and fixing it changes nothing important.** LIT still loses in 2021-25, ATLAS is still thin
there, 2026 is still the good year. The live bots were never affected.

## What was wrong
Our NQ price history is glued together from many contracts. To make the joins smooth, every old price is lifted by the jumps
of the later contract switches: in 2022 prices sit about 3,900 points too high (about 31%). Distances in points are still
right, so stops, R and $ were fine. But LIT's target (and ATLAS's EMA and MACD targets) is "today's open plus one VIX day
move", and that move is a % of the price. On a price that is 31% too high, the target was 31% too far away in 2022, 25% in
2021 and 2023, 14% in 2024, 7% in 2025, about 2% in 2026. The live bot uses today's real price, so live targets were right.

This is also why the nightly "fresh LIT replay" stopped on Dec 14: the Dec 11 contract switch lifted every old price by
276.75 points again, the targets moved with it, and the replay no longer matched the stored file.

## What I did
1. Listed every %-of-price number on the LIT / ATLAS paths (research/quant/levels/INVENTORY.md). Only the VIX band matters.
2. Built tools/quant/true_levels.py: it puts the band back on the real price. With the correction switched off it gives the
   same trades byte for byte; set to the stored files' own date it rebuilds all 631 stored LIT trades and all 1,395 stored
   ATLAS member trades exactly. So the tool is exact.
3. Ran 5 pre-registered versions (research/quant/levels/PREREG.md, written before any run).
4. Fixed the nightly replay (tools/refresh_backtests.py): it matches the stored file again (631 of 631) and writes the 13
   fresh LIT trades since Oct 14 (-$1,645). A one-command rebuild with the correct targets is ready for the lead.

## Results ($1.90 a micro + 1 tick slippage)
| | 2021-25 (4 years) | 2026 Jan-Jun | 2026 Jul-Oct 16 | Oct 17-Dec 17 |
|---|---|---|---|---|
| LIT today | -$126, PF 1.00 | +$32,050, PF 4.73 | +$9,885, PF 2.89 | -$1,502 |
| LIT correct targets | -$3,373, PF 0.97 | +$33,466, PF 4.90 | +$9,812, PF 2.87 | -$1,502 |
| ATLAS today ($250 a trade) | +$21,361, PF 1.11, worst dip -$17,572 | +$28,920 | +$7,618 | +$5,231 |
| ATLAS correct targets | +$22,876, PF 1.12, worst dip -$12,522 | +$29,662 | +$7,458 | +$5,160 |

Per year LIT (correct targets): 2022 +$12.1k, 2023 -$13.9k, 2024 -$0.4k, 2025 +$2.4k. ATLAS: 2022 +$0.3k, 2023 +$5.8k,
2024 +$0.9k, 2025 +$10.0k (2024 turns from -$2.2k to +$0.9k).

## What it means for money
- Nothing to change on the live bots: they already aim at the real target.
- "LIT only works in 2026" is not a data bug in the target. The edge lane's finding stands: LIT's 2026 edge comes with the
  1-minute entry, which 2021-25 cannot test.
- ATLAS's old years look a bit steadier with the right targets (the worst dip $5k smaller), still far below 2026.
- Pass odds barely move: LIT 2-week pass on a 50K in 2026 Jan-Jun 40.8% -> 42.8% ($110 -> $107 of fees per pass).
