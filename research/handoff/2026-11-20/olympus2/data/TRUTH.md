# Truth check (2026-12-17 14:34 UTC)

Read only (tools/truth_check.py). TRUTH = the PC's own 15-minute report; every other number is checked against it.

## The truth now (PC report)

| account | balance | room | to pass | to payout (coach) | today | last trade | age |
|---|---|---|---|---|---|---|---|
| Zlarior 50K | $51,456.04 | $1,376.94 | $1,543.96 | - | -$96.88 | - | 8 min |
| Zlarior 25K #2 | $25,338 | $457 | $1,162 | - | - | - | 8 min |
| ATLAS 25K | $25,532.06 | $649.10 | - | $817.94 | -$98.88 | - | 8 min |
| Rapid EOD 25K | $25,231 | $845 | $1,269 | - | - | - | 8 min |
| Rapid EOD 25K #2 | $24,889 | $869 | $1,611 | - | - | - | 8 min |
| Rapid EOD 50K #3 | $50,000 | - | - | - | - | - | 8 min |

## Problems (2)

| level | where | what | shown | should be |
|---|---|---|---|---|
| warn | trading/trades.json | Zlarior 50K: the PC balance says $1,456.04 since the start, the file's 9 real trades add to -$99.57: $1,555.61 of real P&L is not in trades.json (missing trades or hand closes) | -$99.57 | $1,456.04 |
| warn | trading/trades.json | Zlarior 25K #2: the PC balance says $338 since the start, the file's 6 real trades add to -$121.83: $459.83 of real P&L is not in trades.json (missing trades or hand closes) | -$121.83 | $338 |

## Notes (5)

- PC status post: Rapid EOD 50K #3: not bought (owner 12-07); its PC slot is still set up, nothing can trade there
- home.json board.lit: Zlarior 50K: no numbers in the cloud copy (status 'open'): pages need the PC post
- home.json board.atlas: ATLAS 25K: no numbers in the cloud copy (status 'not set up'): pages need the PC post
- home.json live.eval: the 50K eval block (read by older apps) is the cloud's paper twin; pages show the PC's real 50K
- nq/brief.json data.stale: NQ bars end 2026-12-16 16:55 ET: today's session is not in the cloud data yet (the PC pushes its bars after 17:05 ET)
