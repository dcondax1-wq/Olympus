# POSEIDON lane A: which levels carry the first-of-day E5 book (2026-11-28)

Research only, **in-sample, small sample (39 trades, 43 days, 8.6 weeks). No rule change.** Book = monfix "after" fix, first absorbed signal of each day, E5 entry, 1 micro, costs in: **+$2,931, PF 2.40, 51% win** (reproduced exactly). Re-run: `research/orderflow/levels-2026-11-28/run.py` (needs the of-days tick days copied to `data/pc_days/<day>/of/`). Per-trade rows in `results.json`.

| cut | n | win % | mean R | $ (1 micro) | PF | read |
|---|---|---|---|---|---|---|
| **ORB H/L** | 15 | 60 | +0.74 | +$1,752 | 5.6 | best $ |
| - ORB high (short) | 10 | 70 | +1.09 | +$1,816 | 16.6 | all the edge |
| - ORB low (long) | 5 | 40 | +0.04 | -$64 | 0.8 | flat |
| **Globex H/L** | 18 | 56 | +0.66 | +$1,589 | 2.3 | steady, both sides |
| - Globex high (short) | 9 | 44 | +0.32 | +$841 | 3.8 | |
| - Globex low (long) | 9 | 67 | +1.00 | +$748 | 1.8 | |
| **PDH/PDL** | 6 | 17 | -0.51 | **-$410** | 0.12 | loses (3 PDH -$175, 3 PDL -$236) |
| Others | 0 | | | | | no other level types in the book |
| Long / Short | 17 / 22 | 47 / 55 | +0.36 / +0.62 | +$449 / +$2,482 | 1.3 / 4.9 | shorts carry it |
| 09:30-10:30 ET | 34 | 50 | +0.47 | +$2,538 | 2.3 | 87% of trades |
| 10:30-12:00 ET | 5 | 60 | +0.79 | +$393 | 6.1 | too few to read |
| Stop <18 pt | 13 | 54 | +0.59 | +$244 | 3.4 | |
| Stop 18-74 pt | 13 | 46 | +0.32 | +$362 | 1.7 | |
| Stop >=74 pt | 13 | 54 | +0.61 | +$2,325 | 2.5 | wide stops = most $ (a 1-micro $ is bigger per R) |
| Volume z high (>=54) | 20 | 45 | +0.34 | +$188 | 1.2 | |
| Volume z low (<54) | 19 | 58 | +0.69 | +$2,743 | 3.3 | weaker "absorption" did better |
| \|Delta z\| high (>=29) | 20 | 45 | +0.34 | +$408 | 1.3 | |
| \|Delta z\| low (<29) | 19 | 58 | +0.69 | +$2,523 | 4.0 | same story |

## Plain read (all in-sample, small sample)

- **Edge sits at the ORB high (short) and the Globex high/low.** PDH/PDL (6 trades, 1 win) is the one loser group. Dropping it would have added about $410, but 6 trades is not proof.
- **Concentrated:** top 3 trades = +$2,025; without them the book is +$906; without the top 5 it is -$153. One ORB-high cluster is most of the number.
- **Stability by half (21 / 18 trades):** older +$1,415, newer +$1,516. Globex fell off ($1,181 -> $408), ORB rose ($606 -> $1,146), PDH/PDL lost in both.
- **Absorption strength runs the wrong way:** the stronger absorption bars (higher volume z / delta z) earned less ($188 vs $2,743). That suggests the absorption score is not what drives the result. Do not read more into it with n=20 vs 19.
- **Entry type:** 12 trades needed the market +18 ticks fallback and made +$3,187; the 27 filled at the level lost -$256. The E5 gain comes from the trades where price ran away from the level before a fill, so this is a chase result, not a level-fill result. Worth checking on live ticks before trusting E5.
- Time of day and stop-size buckets show no clean pattern; the wide-stop $ is mostly size per R.

## What this does not say

No rule is proposed. Any filter (drop PDH/PDL, shorts only, ORB high only) would be picked on the same 43 days, so it needs the forward paper gate or new days first. Strategy-test protocol applies.
