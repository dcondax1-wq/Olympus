# Truth check (2026-12-14 20:31 UTC)

Read only (tools/truth_check.py). TRUTH = the PC's own 15-minute report; every other number is checked against it.

## The truth now (PC report)

| account | balance | room | to pass | to payout (coach) | today | last trade | age |
|---|---|---|---|---|---|---|---|
| Zlarior 50K | $51,564.94 | $1,485.84 | $1,435.06 | - | $0 | 2026-12-03 -$212.80 | 1 min |
| Zlarior 25K #2 | $25,454 | - | - | - | - | 2026-12-09 -$155.40 | 1 min |
| ATLAS 25K | $25,635.32 | $752.36 | - | $714.68 | $0 | 2026-12-09 -$155.40 | 1 min |
| Rapid EOD 25K | $25,256 | - | - | - | - | 2026-12-09 -$120.39 | 1 min |
| Rapid EOD 25K #2 | $24,892 | - | - | - | - | 2026-12-09 -$120.39 | 1 min |
| Rapid EOD 50K #3 | $50,000 | - | - | - | - | - | 1 min |

## Problems (4)

| level | where | what | shown | should be |
|---|---|---|---|---|
| warn | edge.json | 6.8 days old (allowed 30.0 h) |  |  |
| warn | trading/trades.json | 9.9 days old (allowed 3.0 days) |  |  |
| warn | business/payday.json | 6.9 days old (allowed 3.0 days) |  |  |
| warn | edge.json eh.a | ATLAS's edge light uses data to 2026-12-03 (10.9 days old): LEAD_WIRES nqdash3 F |  |  |

## Notes (10)

- PC status post: Rapid EOD 50K #3: not bought (owner 12-07); its PC slot is still set up, nothing can trade there
- home.json board.lit: Zlarior 50K: no numbers in the cloud copy (status 'open'): pages need the PC post
- home.json board.atlas: ATLAS 25K: no numbers in the cloud copy (status 'not set up'): pages need the PC post
- home.json live.eval: the 50K eval block (read by older apps) is the cloud's paper twin; pages show the PC's real 50K
- trading/trades.json: Zlarior 25K #2: the 2026-12-09 trade (-$155.40) is not in the file yet (newest 2026-12-03); pages must add the PC post's trades (Trading does: feedRows)
- trading/trades.json: ATLAS 25K: the 2026-12-09 trade (-$155.40) is not in the file yet (newest 2026-12-02); pages must add the PC post's trades (Trading does: feedRows)
- trading/trades.json: Rapid EOD 25K: the 2026-12-09 trade (-$120.39) is not in the file yet (newest 2026-12-02); pages must add the PC post's trades (Trading does: feedRows)
- trading/trades.json: Rapid EOD 25K #2: the 2026-12-09 trade (-$120.39) is not in the file yet (newest none); pages must add the PC post's trades (Trading does: feedRows)
- kalshi/k8.json: no build time in the file
- nq/brief.json data.stale: NQ bars end 2026-12-03 16:55 ET: today's session is not in the cloud data yet (the PC pushes its bars after 17:05 ET)
