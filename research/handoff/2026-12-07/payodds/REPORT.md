# Payout odds, fleet stagger, payout schedule, eval sizing (helper research, 2026-12-07)

Paper research only; nothing live changed. Stored backtests at today's live sizing, costs in ($1.90/micro + 1 tick slip), NQ1! data to 2026-10-16. Scripts + raw json: research/payodds/ (week.py, fleet6.py, paysched.py, evalsize.py). Reused research/fleetplan-2026-12-02 and research/payoutmax-2026-12-02.
Start = 2026-12-06 numbers: ATLAS funded +$867 (room $984); Zlarior 50K +$1,927 ($1,073 to go); Zlarior 25K #2 +$697 ($803); Rapid #1 +$386 ($1,114); Rapid #2 +$19 ($1,481).
Caveat: Dec 7-11 is a CME roll week; data ends Oct 16 (the Oct-Nov LIT drought is not in it). 2026 column = good case, 2021-25 = bad case.

## A. This week (Dec 7-11)
Method: every real 5-session window = one possible week (202 in 2026 ~40 independent, +-7 pts; 1,073 in 2021-25). MFFU's real cycle rule (profit >= $1,350, best day <= 50% of cycle; earlier best day $634 kept).

| This week | 2026-like | 2021-25-like | Roll weeks (20) |
|---|---|---|---|
| ATLAS first payout requestable by Fri | 32% | 13% | 10% |
| ATLAS week avg | +$311 | -$58 | -$50 |
| ATLAS week p10 / p50 / p90 | -$257 / +$191 / +$1,038 | -$505 / -$197 / +$566 | |
| ATLAS blown | 0% (worst -$616) | 0% (worst -$972 vs $984 room) | 0% |
| Zlarior 50K passes | 45% | 20% | 15% |
| Zlarior 25K #2 passes | 38% | 12% | 15% |
| Rapid #1 / #2 passes | 0.5% / 0% | 0.1% / 0% | 0% |
| At least one good thing | 64% | 30% | 25% |

Literal "this week alone makes $483" reading: 3% / 1.4% (the cycle rule is the one that counts). Rapids can't pass this week (30% best-day rule needs 4+ good days).

## B. Fleet stagger (6 months, 1,000 paired paths)
| Fleet | $ paid: Jan-Jun / Jul-Oct / 2021-25 | vs today | 2+ dead same week |
|---|---|---|---|
| V0 today (same signals) | $31,276 / $18,098 / $491 | - | 25% / 33% / 82% |
| V1 split strategy | $15,376 / $10,775 / $402 | -$15,900 / -$7,323 / -$89 | 2% / 4% / 44% |
| V2 Builders LIT, Rapids ATLAS | $18,777 / $11,122 / $460 | -$12,499 / -$6,976 / -$31 | 6% / 11% / 78% |
| V3 half size 25K#2 + Rapid#2 | $21,766 / $12,395 / $406 | -$9,510 / -$5,703 / -$85 | 1% / 3% / 26% |
| V3b (min 1 micro) | $25,755 / $15,850 / $418 | -$5,521 / -$2,249 / -$73 | 5% / 12% / 50% |
| V4 evals 0.75x | $21,012 / $12,748 / $404 | -$10,264 / -$5,350 / -$87 | 0% / 0.4% / 71% |
| V4b (min 1 micro) | $25,938 / $17,366 / $441 | -$5,338 / -$732 / -$50 | 12% / 18% / 78% |
Answer: copies do die together, but every split/stagger pays less in every period (survival only comes from trading less). No proposal; matches TESTED_AND_REJECTED (stagger 11-18, fleet sizing 11-30).

## C. Payout schedule (6 months)
- Rapid: today's policy (daily, keep $500) is best; minimum-ASAP costs $2,076-2,585.
- Builder 50K: policy doesn't matter (+-$20).
- ATLAS funded: wait-for-$1,000 adds +$271 / +$161 but -$12 in 2021-25 and raises die-before-any-payout 61.5% -> 73.6% there.
- Only policy above today in all 3 periods: first payout once $500 sits above the buffer (profit $1,600 not $1,350): +$147 / +$87 / +$13 (+-11 / 8 / 5), +5 pts die-before-first-payout in bad markets. OWNER yes/no; it would mean $733 (not $483) needed this week.

## D. Eval sizing, $ out per $1 fees (evalsizer 2026-11-26, owner prices)
Builder 50K $91.80 at 0.4 (today): 38x / 39x / 0.3x. Builder 25K 0.4: 28x / 25x at $63, 42x / 37x at $43. Rapid $97.20: 90x / 34x / 0.2x. Smaller cap = slightly more $/fee, fewer $; bigger = a few hundred $ more, 5-10 pts more fails. Nothing beats 0.4-to-session-80 in all markets: stays. Cheapest win is price ($43 vs $63 25K).

## Honest limits
~40 independent 2026 weeks; bootstraps reuse days (real uncertainty wider); no data after Oct 16; eval starting best days estimated; B has no seasonal overlay or hedge guard; C assumes payoutmax cycle state (48 h passed, earlier best day $634).
