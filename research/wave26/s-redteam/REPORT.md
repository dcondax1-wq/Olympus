# s-redteam: which of our trading claims since Dec 12 survive an attack (2026-12-26)

**In plain words.** I rebuilt the claims with my own code. **I found no look-ahead, no clock error and no fake trades.** But most claims are worth less than they sound.
Of 14 claims, **2 stand, 12 are weaker than written, 0 are broken**. Nothing here is ready for real money, and nothing live changes.

- **The one trade rule that survived every attack is the first-hour break in the direction of the gap ("IBX"). It is the best of about 300 tries, not proven**: about **$319 a month** at $250 a trade over five years, worst drop $1,940. One catch: in 2026 half of its trades
  needed **more than $250 of risk on a single micro**. With a true $250 limit, 2026 falls from +$6,518 to **+$1,001**, and to -$290 without its best 3 trades.
- **It would not speed up a payout.** Alone it passed a 50K eval 46 to 48% of the time in about 6 months, against 81 to 86% for ATLAS in 2026. Added to ATLAS it changes nothing useful.
- **ATLAS is good in 2026 and thin before.** The $248 a month for 2021-25 becomes **$225** once 132 trades the bot could not have taken are removed, and about **$28** with 4 ticks more slippage per round trip.
- **LIT earned about $47 a month in 2021-25, and has lost since Oct 16** (12 trades, -$1,226 at $250 a trade). Its strong 2026 months include the half-year it was picked on.

## The 14 claims
$ are at $250 a trade, costs in. A = 2021-25. 2026 = Jan 1 to Dec 17.

| # | Claim | My rebuild, A / 2026 | Grade | Why |
|---|---|---|---|---|
| C1 | Opening-range break with the gap, no news days | +$13,242 / +$6,518 | **STANDS** | 240 of 240 nearby settings also made money in both periods. Luck-of-the-search p 0.063 (it was given as 0.008; on 2021-25 alone it is 0.45). Jul 1 to Oct 16 made only $336. On ES 2021-25 only +$480 |
| C2 | Same break, 12:00 to 14:00 | +$4,803 / +$2,413 | **WEAKER** | 93 of its 258 trades are C1's trades. Without them: +$609 / -$795. Not a separate winner |
| C3 | Opening drive when VIX is flat | +$7,525 / +$795 | **WEAKER** | All 227 trades sit inside C4. 2026 without its best trade: $60 |
| C4 | Opening drive, all days | +$11,337 / -$547 | **WEAKER** | 2026 was claimed at +$754; the sign flips on how half-days are treated |
| C5 | Power of Three | +$11,497 / +$5,302 | **WEAKER** | Needs its 125-point stop limit, the best of the 5 limits I tried. Without it, whole micros: +$6,639 / +$4,081. One bar late, 2026 falls to $1,164 |
| C6 | Book of four | +$52,550 / +$10,070 | **WEAKER** | The claimed +$57,311 / +$5,058 trades slices of a micro. Its members were chosen for winning in every 2021-25 year, so 2021-25 is no proof. Redrawing its 2026 weeks at random, it ends at or below zero 14% of the time |
| C7 | Drive or fade after a big overnight move | +$16,178 / +$2,392 | **WEAKER** | 2026 without its best 3 trades: -$1,447 |
| C8 | Fisher ACD A | +$22,335 / +$2,365 | **WEAKER** | 2026 without its best 3: -$2,385. Half of C1's trades are the same trades |
| C9 | ATLAS is the strongest thing we have | $225 / $2,469 a month | **WEAKER** | Still the best 2026 record here. The 2021-25 edge is as big as the slippage. The 28 trades since Oct 25 made +$4,182, but -$743 without the best 3 |
| C10 | LIT $2,216 / $1,855 a month in 2026 | same | **WEAKER** | The numbers are right for those months. 2021-25 $47 a month; after Oct 16 negative |
| C11 | ATLAS at 0.75 size on the Rapid 25K | see below | **WEAKER** | Better than full size with ATLAS alone in 2026. With LIT also on, Jan-Jun is a tie or slightly worse |
| C12 | ATLAS funded: skip when 1 micro risks over 30% of the room | see below | **STANDS** | It protects the account. It does not add money |
| C13 | Luck passes our gate 0.7% of the time | 0.55 to 0.83% | **WEAKER** | True for one rule. Across the 179 we scored, about 1.2 lucky passes are expected. One no-edge setup cut into 30 cells passes somewhere 12% of the time |
| C14 | Payout odds on "2026-like days" | not re-run | **WEAKER** | They reuse the half-year the rules were picked on. A description, not a forecast |

**The leaderboard's "5 passes" are really about 3 ideas**: C1 (with C2 inside it), Power of Three, and the opening drive (C3, and part of the book).

**Correction, added 17:50.** I missed that a 12-23 lane (`research/foundry/s-ibext-fwd/RESULT.md`) had already red-teamed C1 and called it **fragile**: it was picked as the best of 300 cells, and random picks of the best
of 300 looked as good 42 to 62% of the time. C1 keeps "stands" by the marks I fixed beforehand (my luck check gave p 0.063, theirs 0.10), but read it as **the best candidate, not a proven edge**. That lane also
runs its paper log. Follow-up: branch `night-1226-s-orbdeep`.

## The finding that matters most for prop accounts
One micro is the smallest order. NQ's stops got so wide in 2026 that many trades cannot be held to $250.

| Rule | 2026, every trade | 2026, only trades that fit $250 | Biggest 1-micro risk |
|---|---|---|---|
| C1 opening-range break with the gap | +$6,518 (89 trades) | +$1,001 (43) | $1,291 |
| C7 after a big overnight move | +$2,392 (82) | -$2,081 (33) | $1,753 |
| C8 Fisher ACD A | +$2,365 (221) | -$31 (15) | $1,160 |
| C3 opening drive, VIX flat | +$795 (29) | -$323 (20) | $748 |
| C4 opening drive | -$547 (59) | +$1,826 (32) | $748 |
| C5 Power of Three (already has the limit) | +$4,450 (41) | the same | $250 |

**What would fix it for C1?** More risk or a fixed single micro, not a better entry:

| C1 sized as | 2021-25 | 2026 | Worst drop, 2021-25 / 2026 | 2026 without its best 3 |
|---|---|---|---|---|
| up to $250, skip what does not fit | +$10,782 | +$1,001 | $1,964 / $1,532 | -$290 |
| up to $500, skip what does not fit | +$25,512 | +$6,084 | $2,730 / $3,455 | +$3,277 |
| **always 1 micro, whatever the stop** | +$9,786 | +$6,637 | $1,213 / $1,821 | +$3,751 |

- The $500 version drops further than the $2,000 a 50K account allows. One micro stays inside it, but only by $179.
- One micro is about $194 a month in 2021-25 and $577 in 2026. The $250 and $500 versions both lost money from Jul 1 to Oct 16; one micro made $455 there.

I added both checks after seeing the results, so they were not in the plan and do not change a grade.

## Evals and the first payout (my own account model, about 6 months, 40% of the room a trade)
| | Pass a 50K eval, 2021-25 / 2026 | First payout, 2021-25 / 2026 | Lost the account, 2021-25 / 2026 |
|---|---|---|---|
| C1 alone | 48% / 46% | 18% / 18% | 1% / 0% |
| Power of Three alone | 42% / 65% | 15% / 28% | 10% / 0% |
| ATLAS alone | 26% / 86% | 2% / 61% | 98% / 26% |
| ATLAS + C1 | 30% / 85% | 3% / 59% | 97% / 28% |

- The rest of the time an account neither passes nor dies: it runs out of days or of room. ATLAS is charged 4 extra ticks a round trip; the others are not.
- ATLAS's 2026 odds include the half-year it was picked on. Jul-Dec only: 81% pass, 50% first payout.
- ATLAS at 20% of the room instead of 40% did better in this model in 2026: 97% pass, 86% first payout, 0% lost. In 2021-25 neither size passes more than about 1 time in 4. The bot has its own size rules, so this is a question to test, not a change.
- **C11**, Rapid 25K pass rate in 60 days, 0.75 against full size, ATLAS alone: Jan-Jun 78% v 72%, Jul-Dec 50% v 41%, 2021-25 6% v 5%. With LIT on: 81% v 82%, 51% v 49%, 6% v 5%.
- **C12**, account lost within 18 sessions, now against with the skip: Jan-Jun 7% to 0%, Jul-Dec 12% to 0%, 2021-25 39% to 7%. It costs 1 to 5 points of first-payout odds.

## What I attacked and did not break
- **Look-ahead:** I scrambled every price after the decision on 1,600 signals (200 for each of 8 rules). None changed.
- **Clock and data:** 367,467 NQ and 119,336 ES bars. No duplicates, none in the 17:00 break, volume jumps at 09:30 New York in every month and in every clock-change week.
- **Contract switches:** C1 without the switch weeks still makes +$12,992 / +$5,100.
- **Stored ATLAS and LIT trades:** all 1,972 entry prices were on the chart. No trade earned more than price gave, and no stop was hit well before the stated exit. One LIT break-even exit is 3.8 points off the chart.
- **Random direction and random day** (C1): p 0.0002 for both.
- **Order flow study**, rebuilt with a different control: a swept high or low comes back inside within 30 minutes 77% / 80% of the time against 80% / 80% at a random price. A stop 1 tick beyond the sweep is hit within the hour 62% of the time. Their claims hold.
- **Williams breakout** (a quarter of C6): 932 of its 933 trades matched. But 2021-25 is +$23,909 or +$13,889 depending on whether the stop could be hit inside the entry bar. 5-minute bars cannot tell.

## Yes / no card for the owner
> **Keep the opening-range break with the gap on paper only?** It is the only trade rule that survived, though not proven (about $319 a month over five years), but in 2026 half its trades were too big for $250 of risk. **Yes** = Claude tracks it on paper at 1 micro a trade, and also counts the trades that fit $250. **No** = drop it. No account is touched either way.

## Limits, said straight
- **Tests:** 8 trade rules through 10 attacks, 240 nearby settings of C1, 1,590 cells in the luck check, 8 extra checks. The $250 limit, the sizing table, the account test, the order flow rebuild and the Williams check came after the plan.
- **Changed from the plan:** the look-ahead test scrambled the future instead of cutting the bars off. C5 got no luck-of-the-search test on its own 60 variants. C6 differs from its claim by 8% because of the micro slices.
- **No untouched data is left** before Dec 17, 2026. Only new days can prove anything here.
- **Not re-run:** C14's odds and most order flow claims (a second session had already rebuilt those).
- ATLAS's slippage of 3 to 4 ticks a side comes from another lane, not from me.
- To confirm ATLAS's edge since Oct 25 takes about 94 trades. We have 28.

Rerun: `python3 step1.py` to `step13.py` in this folder, in order (minutes, no network).
