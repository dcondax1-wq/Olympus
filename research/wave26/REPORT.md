# The strategy night of 12-26: what was tested, what it means in $, what needs a yes or no

**Nothing earned a change to the bots. Trading stays off.** 27 teams tested 710,208 machine-made rules and hundreds of hand-written ones on real futures bars. No new rule is ready for money.
All $ below are simulated at $250 a trade unless it says 1 micro. They are not account results. Whatever looked good was rebuilt a second time with separate code.

## The honest summary
1. **ATLAS: plan on about $147 a month, and it could be anywhere from -$353 to +$647.** Its results since July are hard to explain by luck (1 in 100), but 2021-25 gives it no real support: at the fills the bot really gets it lost $95 a month then. A single month is a coin flip.
2. **LIT: plan on $0.** It made about $47 a month in 2021-25 and lost $1,200 to $2,200 since Oct 17 (three separate replays, 12 to 14 trades). Its good 2026 months include the ones it was picked on.
3. **Evals only pay if the market stays partly like 2026.** In a market like 2021-25 each $1 of fees gives back about $0.72 to $1.06 on the 50K and $0.38 to $0.60 on the 25K. If a quarter of the weeks are like 2026: $3.63 to $4.83 and $2.29 to $3.23.
4. **The best new idea is the first-hour break with the gap: about $249 a month at 1 micro, worst drop $1,469.** It is the best of about 300 tries, and luck alone looks this good 5 to 18% of the time. Paper only.
5. **Nobody knows which market comes next, and 2026 is one year.** The big 2026 numbers ($1,500 to $3,000 a month) are what the rules did, not what to expect.

## Yes or no
| # | Question | My advice | Why |
|---|---|---|---|
| 1 | The "stop buying evals" light: let it start again when **ATLAS's** paper trades recover, not LIT's? | **Yes** | LIT is paused, so the light waits for the wrong bot. It only shows a light. It never buys, trades or blocks |
| 2 | Keep the first-hour gap rule **on paper** for up to two years? | **Yes** | Costs nothing, touches no account. 60 days can only stop it; a real yes needs 250 to 500 sessions |

**Correction to the open card "skip a trade when 1 micro risks over 30% of the room" (funded ATLAS).** It sounded like it saves the account. In my model it mostly **freezes** it: over 18 sessions in a market like Jul-Dec 2026, lost or stuck goes from 15 to 11 in 100, but a first payout falls from 34 to 24 in 100.
In a 2021-25 market it is 42 against 45 lost or stuck. A second model: $247 paid out on average with it, $277 without. **My advice: no.** It protects the account but does not make him money.

## What was tested
| Question | Answer |
|---|---|
| Is ATLAS's edge real? | **Unproven.** 100 fake markets searched the same way: since July 2026 real (1 in 100 by luck), 2021-25 not (11 in 100). About 88 more trades (6 to 7 months) would tell |
| Does it depend on when the 5-minute candle starts? | **Yes, about half of it.** Averaged over all five starts it makes $71 a month in 2021-25 and $1,388 in 2026 (headline: $2,623). The EMA part holds, the S/R part does not |
| What do bad fills cost? | About 4 to 8 ticks an entry, $96 to $184 a month in 2026. None of 6 new order types wins it back |
| Better exits, entries, days to skip, goals from the day's high and low or a range forecast? | **No.** 0 of 134 ideas passed |
| Sit out quiet markets? | Unproven. Today it would change nothing |
| Re-learn the settings every quarter? | No |
| Other candle types, or the same rules on ES? | No. 0 of 62, and ATLAS has no edge on ES |
| One condition that fixes LIT? | No. 0 of 37 |
| 710,208 rules by machine search? | **No.** None survived months it had not seen |
| Add the first-hour gap rule to ATLAS on the five accounts? | **No.** 0 of 7 ways. The best one adds about $200 and $2,300 over 6 months in two markets, loses about $100 in Jul-Dec 2026, and loses more accounts in 2026 |
| A changing book of small edges? | No. It lost $1,809 over 4 years |
| Different eval sizes, giving up early, waiting for the bigger payout? | No. The bot's way is as good as anything tested. Ask for the payout as soon as MFFU allows it |
| Split the five accounts differently, or add brakes? | No. Five accounts are about 1.5 separate bets, so they lose together. 0 of 7 brakes help |
| How would we know ATLAS has died? | An alarm that notices in about 26 trading days. **When it rings: stop buying evals, but let the accounts you have run.** Green tonight |
| Own money, holding for days: Nasdaq, bitcoin, ether | 0 of 29 rules beat simply holding. The 200-day rule does cut the worst crash (-78% to about -50%) but earns less |
| Bots or evals against a plain Nasdaq fund for $1,000 to $10,000? | Nothing we have beats the fund |

## New tools
- `python tools/nightly_strategy.py`: one command, five lights, 9 seconds. **Tonight one is red:** LIT finds 11 trades in 40 sessions where 23 is normal. It changes nothing by itself.
- `python tools/strategy_pulse.py`: the ATLAS alarm.
- **A fault in our own luck test has a fix** (`placebo_later` in `tools/quant/harness.py`). The old test compared a trade with random days before it too, and those days hold the very move that made the signal. New tests use later days only. The old test stays for the paper logs already running, and older results were not all re-run.

## Claims I made weaker after checking
| The lane said | After my check |
|---|---|
| The 50K gives back $1.61 per $1 in a 2021-25 market | $0.72 to $1.06 at real fills: **it does not clearly pay** |
| The first-hour rule gives back $6.68 per $1 on a 25K eval | $3.03 in my model, $0.54 if the edge is luck. Its worst drop is bigger than a 25K can lose: **no eval** |
| The 30% skip loses 0 accounts | They sit frozen instead |

## What this cannot tell
- The rules were chosen with 2026 in view, so 2026 always flatters them. Only new days settle it.
- True fills are known from 11 signals only. 1-minute bars start Dec 28, 2025.
- The full machine search behind ATLAS was too big to repeat on fake markets; a smaller one was used. That is kinder to ATLAS.

Each team's page: `research/wave26/s-<name>/REPORT.md`. My own checks: `research/wave26/s-cap/`. Every rejected idea has a line in `docs/TESTED_AND_REJECTED.md`.
