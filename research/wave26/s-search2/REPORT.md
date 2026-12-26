# Event-rule search with an ES gate: 422,280 rules

**Answer: nothing to trade.** No rule clears the gates, and as a group these rules do no better than luck. This is a cleaner "no" than the first search. **No yes / no card. Nothing live changes.**

Rules were pushed before the first run (`PREREG.md`, commit ff1afa34). $250 a trade, stops sized by the day's range, $1.90 a micro + 1 tick each way, flat by 15:55 ET, simulated on 5-minute bars.
226,008 rules had the 100 trades needed to be ranked. Picked on Nov 2021 to Mar 2025, checked on Apr 2025 to Dec 23 2026 (NQ and ES).

| Gate | Result | |
|---|---|---|
| 1. Best rule against luck, joint test (SPA) | p 0.98 (longer day blocks: 0.89, 0.44; needed under 0.05) | fail |
| 2. Same search on 200 shuffled markets | luck's best averages 3.79, the real best is 3.77; 103 of 200 did as well (p 0.52) | fail |
| 3. Top 20 on NQ check months | 4 hold up in all three periods, none clears the luck bar for 20 tries | fail |
| 4. **ES gate** | 8 of 20 earn on ES; 3 clear both NQ and ES (1.3% of random ranked rules do) | - |
| 5. Walk-forward, top 20 re-picked on the past | $43 a month, 6 of 9 half years positive (needed 7), profit factor 1.09 (needed 1.15) | fail |

The book of the 20 finalists: $384 a month where it was picked, **$43 on later NQ, -$24 on ES**. The single best past rule, re-picked every half year: -$22 a month.
The three that cleared both NQ and ES (break of the first hour, retested, with the trend; two "far above the prior close, stay long" rules) made $111, $122 and $410 a month, with luck odds of 0.068, 0.23 and 0.021 each,
where 0.0025 was needed because 20 were tried.

## The useful part: what each event is worth on its own
Average of every plain rule (all eight ranges, all stops and exits, no filter), $ a month, 90% range in brackets. Looked at after the gates, so it describes, it does not prove a rule.

| Traded the textbook way | NQ 2021-25 | NQ 2025-26 | ES 2025-26 |
|---|---|---|---|
| Follow a break of a range | $75 (-29 to 178) | -$43 (-186 to 99) | $3 (-168 to 165) |
| Break, retest, hold | -$4 (-83 to 74) | $23 (-87 to 130) | -$65 (-195 to 65) |
| Trade a failed break | -$71 (-150 to 8) | -$67 (-167 to 32) | -$121 (-226 to -11) |
| **Buy a reclaimed low, sell a reclaimed high** | **-$191** (-255 to -125) | **-$127** (-224 to -24) | **-$226** (-315 to -136) |
| Bounce off a fair price | -$120 (-187 to -53) | -$30 (-126 to 65) | -$143 (-244 to -41) |

- **A sweep and reclaim alone is not an edge.** It loses in all three samples. LIT starts from that idea, so whatever LIT earns has to come from its extra conditions. This does not test LIT itself (lane s-lit does).
- **Fading a break is the worst habit here:** -$411, -$399 and -$686 a month. Following it makes about nothing.
- There is no money in flipping the losers: taking the other side of a sweep and reclaim made $41, then -$104 and -$171.

## What it means for evals and payouts
Nothing to add to an account. $43 a month spread over 20 rules is smaller than one MNQ contract allows, so there is no eval or payout effect to work out.

## What this cannot say
- The check months were already seen once by the first search, and other lanes used them too. ES covers the same months and moves with NQ: a second check, not an independent one.
- The typical rule would need about $731 a month at $250 a trade to be caught 80% of the time. Small edges can hide.
- 5-minute bars, one trade a day, no order flow, no news. Together the two searches tried 710,208 rules.

Re-run: `python -X utf8 tools/wave26/search2_run.py joint|shuffle|check`, `search2_events.py`. Test: `tests/test_w26_s-search2.py`. Picture: `research/design/wave-1226/s-search2/events.webp`.
