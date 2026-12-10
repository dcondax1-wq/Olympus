# Truth check (2026-12-10 20:31 UTC)

Read only (tools/truth_check.py). TRUTH = the PC's own 15-minute report; every other number is checked against it.

## The truth now (PC report)

| account | balance | room | to pass | to payout (coach) | today | last trade | age |
|---|---|---|---|---|---|---|---|
| Zlarior 50K | $51,564.94 | $1,485.84 | $1,435.06 | - | $0 | - | 1 min |
| Zlarior 25K #2 | $25,454 | - | - | - | - | - | 1 min |
| ATLAS 25K | $25,635.32 | $752.36 | - | $714.68 | $0 | - | 1 min |
| Rapid EOD 25K | $25,256 | - | - | - | - | - | 1 min |
| Rapid EOD 25K #2 | $24,892 | - | - | - | - | - | 1 min |
| Rapid EOD 50K #3 | $50,000 | - | - | - | - | - | 1 min |

## Problems (3)

| level | where | what | shown | should be |
|---|---|---|---|---|
| warn | home.json | 6.8 h old (allowed 6.0 h) |  |  |
| warn | edge.json | 2.8 days old (allowed 30.0 h) |  |  |
| warn | trading/trades.json | 5.9 days old (allowed 3.0 days) |  |  |

## Notes (6)

- PC status post: Rapid EOD 50K #3: not bought (owner 12-07); its PC slot is still set up, nothing can trade there
- home.json board.lit: Zlarior 50K: no numbers in the cloud copy (status 'open'): pages need the PC post
- home.json board.atlas: ATLAS 25K: no numbers in the cloud copy (status 'not set up'): pages need the PC post
- home.json live.eval: the 50K eval block (read by older apps) is the cloud's paper twin; pages show the PC's real 50K
- kalshi/k8.json: no build time in the file
- nq/brief.json data.stale: NQ bars end 2026-12-03 16:55 ET: today's session is not in the cloud data yet (the PC pushes its bars after 17:05 ET)
