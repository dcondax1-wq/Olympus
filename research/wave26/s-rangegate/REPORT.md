# Sit out when NQ is too quiet to pay for the fills? Not proven. No gate.

**The rule tested:** trade only when NQ's average day over the last 20 days is at least 320 points, so that a round trip at his real fills costs at most 1% of a normal day.
**Today it would do nothing:** NQ averages about 668 points a day. It kept every trade since July 2026.

| At real fills, $250 a trade, $ a month | 2021-25, every day | 2021-25, only 320+ days | Skipped days made | Jan-Jun 2026, every day / 320+ | Chance by luck (2021-25) |
|---|---|---|---|---|---|
| **LIT** | -$89 | **$187** | -$277 | $2,082 / $2,005 | 0.001 |
| **ATLAS** (where the idea came from, so no proof) | -$116 | **$92** | -$208 | $3,025 / $3,010 | 0.067 |
| **Opening-range break with the gap** (the clean test) | $230 | $151 | **$79** | $361 / $416 | 0.135 |

LIT's worst drop in 2021-25 shrinks from $12,045 to $3,442. ATLAS's shrinks from $17,665 to $7,331.

## Verdict: UNPROVEN, by the rule written before the run
It needed the opening-range rule to pass, and that one makes money on quiet days too. No strategy passed every line: LIT and ATLAS each gave up a little in Jan-Jun 2026 ($77 and $15 a month).

## What was learned
- **My explanation was mostly wrong.** Bigger costs on quiet days explain a third of ATLAS's gap (0.05R of 0.15R) and almost none of LIT's (0.03R of 0.42R). On quiet days the setups themselves are worse.
- **LIT's result is the strong one.** It stays at p 0.001 when whole quarters are shuffled instead (checked afterwards), and it is there inside the same half-year in 3 of the 5 that can be compared.
- **But it does not carry over.** On the S&P, LIT did worse on the busy days (-$94 a month against $12, same share of days, Apr 2025 on). On NQ itself the wildest days were poor: with a 533-point line, LIT loses in Jul-Dec 2026 on what it keeps.
- **Nearby settings:** in 2021-25 the skipped days lose for LIT at all 8 neighbours and for ATLAS at all 8, but never for the opening-range rule.
- **Range in % of price is weaker:** LIT keeps $1,954 instead of $9,454 over 2021-25. So points seem to matter, or the 320 is partly luck.

## Honest limits
1. ATLAS 2021-25 gave me the idea. LIT was half known (a study on Dec 20 saw its months rise with range).
2. LIT's 2021-25 runs on 5-minute bars; the live bot enters on 1-minute bars, which exist here for 2026 only.
3. 2026 had 7 quiet-day trades for LIT and 7 for ATLAS, all in Jan-Jun. It cannot confirm anything.
4. ES has data from April 2025 only. At its own 1% line only 14 LIT, 46 ATLAS and 22 opening-range trades are left, too few to use for LIT and the opening range.
5. Tries: 1 rule on 3 strategies, 8 neighbours, 1 % control, 2 ES rows each, 3 later checks.

**Use it as a warning light:** if NQ's 20-day average falls under about 320 points, expect LIT and ATLAS to struggle, as they did in 2023. Nothing to change now.

Files: `PREREG.md` (before the run), `trades.py`, `run.py`, `results.json`, `after.py`, `after.json`. Test: `tests/test_w26_s_rangegate.py`. Nothing live was changed.
