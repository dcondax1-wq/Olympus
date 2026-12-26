# s-fillcost: the fill cost is real, about 8 ticks an entry, and no order trick wins it back

Research only, trading is off, nothing live changes. Plan first (`PREREG.md`), then the run. $ are at $250 a trade, 1 tick = $0.50 a micro.

## The answer
| | |
|---|---|
| What an ATLAS entry really costs | **about 8 ticks more** than the backtest charges (90% range 3 to 13), $3.85 a micro |
| Without the one order that went out late on Dec 22 | about 4 ticks |
| In money | **$184 a month** in 2026 ($96 without the late order), $415 in 2021-25. "About $300" is a fair middle |
| What we can win back with another kind of order | **nothing proven: 0 of 6 new ways pass**, after about 20 older ones that also failed |
| Where the money is | the first seconds after the 5-minute close, and orders that go out late |

## A. Taking the fills apart (31 fills, 11 signals, Nov 6 - Dec 22)
Fills of one signal are one event, so there are 11 facts here, not 31.
- **Correction to the older fill study:** two Dec 22 fills were filed under LIT. They are ATLAS's, and one is the worst London fill so far (54 ticks).
- **Raw average: 4 ticks BETTER than the backtest, and it means nothing.** Two wild New York minutes moved 100+ ticks our way after the signal; the range is -20 to +10.
- **Luck removed:** the live fills happened to land in minutes that moved 47 ticks the good way on average. Over all 211 ATLAS signals of 2026 that average is 0.
  Read at that normal minute, the fills are **7.7 ticks worse** (2.7 to 12.8). Leaving any one signal out gives 6.0 to 9.4. The planning number of 8 holds up.

| Part | What the fills say |
|---|---|
| London and before 09:30 (9 signals) | 9.4 ticks worse on average, middle one 9.0 |
| New York (2 signals) | far better than the backtest, both by luck of the minute. Too few to say anything |
| Between accounts on the same signal | a middle spread of 15 ticks, and the later account is not reliably the worse one |
| Since the faster send (Dec 15) | 4 signals, average 8.5 (one late order), middle 4.0; before 7 signals, middle 9.0. Too few to say it helped |
| Goal | rests as a limit already; an older study found 0 of 298 goals only touched. No leak seen |
| Stop | **not measurable here.** The list's exit prices are worked back from the booked $, not real fills. The one day with a broker check (Dec 9) was clean; a real order book gave 1 to 4 ticks |

About 23 more signals (34 in all, six weeks at 2026's 16 trades a month) would pin the entry cost to within 3 ticks.

## B. Six new ways to win it back
$ a month. Today = market order at 8 ticks.
| | 2021-25 | Jan-Jun 2026 | Jul-Dec 22 2026 | Verdict |
|---|---|---|---|---|
| **Today** | $0 | $3,384 | $1,669 | |
| Goal 2 ticks nearer | -$1 | $3,367 | $1,659 | No |
| Goal 4 ticks nearer | -$16 | $3,349 | $1,648 | No |
| Goal 8 ticks nearer | -$15 | $3,314 | $1,628 | No |
| Buy stop 4 ticks past the open | $162 | $3,339 | $1,560 | No |
| Buy stop 8 ticks past | $167 | $3,494 | $1,272 | No |
| Buy stop 12 ticks past | $330 | $3,389 | $838 | No |

- Holm p 0.67 or worse for all six. **The old "buy stop 12 ticks past" lead is closed:** it halves Jul-Dec 2026. It looks good in 2021-25 because it skips
  322 signals that lost $31,343 there; since July the 10 it skipped were worth +$1,382.
- Goals nearer: the goal is almost never missed by a few ticks, so moving it only gives money away.
- After the fact: waiting 1 minute for the rush to pass, then paying only 2 ticks, makes $2,849 and $1,212 a month: worse. The winners leave at once.

## What is left
Only **speed and sameness**: every account's order out in the same second, none late. The late Dec 22 order alone moves the average from about 4 to 8 ticks.
Nobody can test that on bars. The PC writes send, ack and fill times (`logs/exec_audit`, the day packs); none has reached the cloud, so it waits for those files.
Most it could ever be worth: about $184 a month at $250 a trade in a 2026-like market.

## Limits
11 signals. The correction leans on two New York minutes for its slope (0.25); London alone gives 9.3 without them. Fills are from MFFU's simulator, not a real queue.
2021-25 has 5-minute bars only: a stop and a trigger inside one bar count as stopped first, which is harsh on buy stops. Buy stops are assumed to fill 3 ticks past the trigger.

Files: `measure.py`, `variants.py`, `after.py` and their .json. Test: `tests/test_w26_s_fillcost.py`.
