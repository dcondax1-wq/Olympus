# Many small edges in one book: does it work? NO (s-book, 2026-12-26)

**For the owner.** I took 133 published trading rules, and each month from Jan 2023 let a machine trade the 8 with the best record *so far*, $250 a trade, like one 25K MFFU account. It lost
**$7,217 in 2023-25** and made $5,408 in 2026: **-$1,809 over four years, worst drop $14,974**. Next to ATLAS it most likely lowers ATLAS's 2026 payout odds. **Do not add a book. Nothing live changes, no card.**

| $250 a trade, 25K account, costs in | 2023-25 | 2026 H1 | Jul 1-Oct 16 | Oct 17-Dec 23 | all | worst drop |
|---|---|---|---|---|---|---|
| **The book (registered)** | **-$7,217** PF 0.96 | +$4,669 PF 1.72 | -$131 PF 0.97 | +$870 PF 1.60 | -$1,809 (-$38 a month) | $14,974 |
| The book, two unfair rules out* | -$9,195 PF 0.95 | +$3,099 | +$1,782 | +$900 | -$3,413 | $15,415 |
| Near misses only (pool chosen with hindsight) | +$13,559 PF 1.13 | +$3,944 | +$965 | +$813 | +$19,280 ($404 a month) | $6,508 |
| ATLAS alone, same rules | +$6,531 PF 1.06 | +$20,096 | +$5,454 | +$3,312 | +$35,394 | $10,698 |

*Found after the run: `s-vix/V5` is the mined `s-ibext` rule trade for trade (457 of 457), so it is not independent; `s-momentum/M5` opens up to 13 positions at once.

## What it does to evals and the first payout (5,000 paths; % that reach a first payout / % that blow up before it)
| account | days like | ATLAS | ATLAS + book | ATLAS + near misses | book alone |
|---|---|---|---|---|---|
| fresh Builder 25K eval | 2023-25 | 4.0 / 96 | 3.1 / 97 | 5.7 / 94 | 3.4 / 97 |
| fresh Builder 25K eval | 2026 | **59.9 / 40** | 52.5 / 48 | 48.3 / 52 | 27.5 / 57 |
| funded 25K from $0 | 2023-25 | 14.7 / 85 | 13.6 / 86 | 19.1 / 81 | 15.6 / 84 |
| funded 25K from $0 | 2026 | **77.7 / 22** | 71.3 / 29 | 68.1 / 32 | 56.3 / 42 |

The mark was +5 points on both kinds of days. None gets it. **How sure:** with the history itself reshuffled 200 times (`range.py`), ATLAS + book on 2026-like days changes the
25K eval odds by -9 points (95% range -29 to +11) and the funded odds by -7 (-24 to +8). So "it hurts" is likely, not proven; a gain of 5+ points shows up in 11% and 5% of the histories. On 2023-25-like
days the change is about -1 to -2 points (0% and 4%). The near-miss book's best case is the funded 25K on 2023-25-like days: +3 (-4 to +10). These odds use a fixed $250, not the live room-based size, and count the worst open loss of the whole book: pessimistic, fair between columns.
More rules mean more trades at risk at once: the $1,000 loss limit is hit before the small edge can show.

## Why the near-miss book looks good and is not proof
- The near misses were named after seeing every year. I copied that in 500 made-up worlds where direction is a coin flip: pick the 18 rules that *look* best over the whole period, then trade the honest monthly machine.
  **Pure luck made +$22,532 on average.** The real near-miss book made +$40,322 (at exact $250 risk): luck does that well **16%** of the time (36% with random days). Not proof.
- Without copying the hindsight, the same book scores p 0.02 on both tests. That is the trap: a normal luck test passes a pool that was picked by looking.

## What picking by record is worth
| rules with... | $ a trade before | $ a trade next month |
|---|---|---|
| a winning record | +$14.78 | **+$0.65** |
| the 8 best records | +$28.80 | +$11.32 |
| a losing record | -$22.86 | -$15.51 |

The record is good at saying what to **avoid**: losers stay losers, partly because they trade often and pay costs. It hardly says which winner stays one: among past winners the rank link to the next 3 months is 0.04 (t 0.8).
Picking by record did beat 8 random rules (random -$37,867 on average, only 1.4% beat the book), mostly by skipping bad ones.

## Would waiting for stronger proof fix it? No (second registration, `PREREG2.md`, 5 more versions)
| bar to enter | 2023-25 | 2026 | all | luck p (side / day) |
|---|---|---|---|---|
| strong record, t 2+ | -$1,239 | +$2,144 | +$906 | 0.22 / 0.25 |
| every past year positive | -$12,378 | +$4,773 | -$7,605 | 0.21 / 0.25 |
A bar of 2.5 left the book empty 36 of 48 months and still lost ($1,349).

## Where the money goes on a small account
Clean book, exact $250 on every trade: +$9,676. In whole micros it is -$1,699, because **1,412 of 3,251 trades need a stop wider than 125 points, more than $250 on one micro**, and those made $11,051 of the profit.
The no-hedging rule and the 2-open cap leave -$3,413.
Tight stops are the other leak: across all 131 rules, stops of 30 points or less lost in both 2021-25 and 2026 ($11 to $81 a trade). Costs alone are $16 to $43 a trade at that size. (Seen after the run: a warning for new ideas, not a filter.)

## How good would a book have to be?
Same day-to-day swings, edge turned up or down. Yearly Sharpe = profit against swings; the registered book is -0.1, near misses 0.85, ATLAS 1.2 over four years (0.3 in 2023-25, 4.0 in 2026).
| yearly Sharpe | first payout from a fresh 25K eval | from a funded 25K |
|---|---|---|
| 0 (no edge) | 4% | 16% |
| 1 | 11% | 30% |
| 2 | 25% | 48% |
| **3** | **47%** | 69% |
| 4 | 70% | 84% |
A coin-flip chance at a payout from an eval needs a Sharpe of about 3. No pile of near misses here comes close.

## The book on a second account instead
Never against ATLAS (the hedging ban covers all his accounts). Two funded 25Ks, average $ to him in about 9 months: 2026-like days, ATLAS on both $4,149, ATLAS + clean book $2,579. 2023-25-like days $344 against $325.
It raises the chance of *any* payout (78% to 88%, and 15% to 26%) but does not earn more.

## A fault found in the shared luck test
`H.placebo(mode="time")` moves a trade to a random day within 20 days **either side**. Days before a signal are not neutral: they hold the move that made the signal. Here, over all rules, trades moved to earlier days lost $0.94 each, to later days $7.27.
Breakout and trend rules face too hard a test, some fades too easy a one. With later days only, 3 rules change sides of 5%: `auction/IBW` 0.033 to 0.060, `trend/N4` 0.041 to 0.067, `s-vix/V3` 0.063 to 0.050.
The earlier CG-1 passes hold: `s-ibext` 0.001, Power of Three 0.005, ACD C 0.032. Fix for the next wave: use days after the signal only.

## Pass marks
| mark | result |
|---|---|
| profit and PF 1.15+ in all four periods | NO: 2023-25 and Jul-Oct lose |
| luck tests under 5% (whole machine re-run, 500 draws) | NO: side 0.14; day 0.60 as registered (clean book 0.25 / 0.36 with the fair days) |
| 4 and 12 rules both positive | NO: +$15,276 / -$13,865 |
| still positive without its 5 best days | NO: -$13,926 |
| ES with the same picks | yes, thin: +$5,966 since Apr 2025, PF 1.05 (2025 lost $4,405) |

## Limits
- Counted twice: `verify.py` rebuilds the registered book with separate plain code and gets the same picks, the same 1,543 trades and the same -$1,809.
- "Published" is mild hindsight: the rules were chosen from books in Dec 2026. That flatters the book, and it still fails.
- ATLAS's own row is not a clean test either: its rules were chosen with some of these days in view (lane s-truth looks at that).
- 5-minute bars: when stop and target sit in one bar the stop counts. Slippage 1 tick a fill; at 2 ticks the clean book is flat (-$8) and near misses make $16,234.
- `s-trend` is judged in a one-day form (MFFU does not allow holding overnight). The luck runs use rebuilt trades: they match the real ones 0.998, and the book made $12,263 rebuilt against $10,683 real.
- Books tried: 10 registered + 5 sizes + 6 clean + 2 slippage + 5 stricter = 28. None passes every mark.
- The one thing left to watch is already running: `research/foundry/s-combo-fwd` (frozen rules, new days only). The machine held Power of Three in all 48 months and it made $9,816, about $205 a month.

## Re-run (about 3 minutes)
`cd research/wave26/s-book && python build.py && python run.py && python attack.py && python donor.py && python follow.py && python strict.py && python leak.py && python range.py && python verify.py` (needs `pip install numba`). Check: `python -X utf8 -m tests.test_w26_s_book`.
