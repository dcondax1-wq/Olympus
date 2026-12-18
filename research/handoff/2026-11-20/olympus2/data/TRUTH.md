# Truth check (2026-12-18 23:31 UTC)

Read only (tools/truth_check.py). TRUTH = the PC's own 15-minute report; every other number is checked against it.

## The truth now (PC report)

| account | balance | room | to pass | to payout (coach) | today | last trade | age |
|---|---|---|---|---|---|---|---|

## Problems (6)

| level | where | what | shown | should be |
|---|---|---|---|---|
| bad | PC status post (ntfy) | no truth to compare with: no status post in the last 70 minutes |  |  |
| warn | PC status post | Zlarior 50K is not in the PC's report (plan says 'live') |  |  |
| warn | PC status post | Zlarior 25K #2 is not in the PC's report (plan says 'live') |  |  |
| warn | PC status post | ATLAS 25K is not in the PC's report (plan says 'live') |  |  |
| warn | PC status post | Rapid EOD 25K is not in the PC's report (plan says 'live') |  |  |
| warn | PC status post | Rapid EOD 25K #2 is not in the PC's report (plan says 'live') |  |  |

## Notes (2)

- PC status post: Rapid EOD 50K #3: not bought (owner 12-07); not in the PC's report, nothing to check
- nq/brief.json data.stale: NQ bars end 2026-12-16 16:55 ET: today's session is not in the cloud data yet (the PC pushes its bars after 17:05 ET)
