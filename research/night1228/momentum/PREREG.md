# Lane momentum, night of 12-28: trend following and momentum on NQ, fixed before the first run

Written 2026-12-28 ~22:20 ET, committed before any run (the first commit said ~22:50 by mistake; the git time is the proof). Research on paper. Nothing here changes a bot, a size or an account.

## What was already known (read first, not claimed as new)
| Idea in this lane's question | Already run here | Result then |
|---|---|---|
| Gao first half hour -> last half hour | 11-17, 12-07 V4-V6, 12-15, 12-22 s-momentum M1-M5 | loses 2021-25 |
| Turtle 20/55 on daily bars | 12-07 V1/V2, 12-22 s-trend C1/C2 | loses or scratches, 0.1 a week |
| Turtle 20/10 on 1h bars, day-flat | 12-07 V3 | PF 1.01-1.11, +$115 a month |
| Turtle 20/10 on 1h bars, held 18:00 -> 16:00 (C8s) | 12-22 s-trend | WATCH: PF 1.15 / 1.29 / 1.31 / 1.39, ES loses, 1 tick a fill, $250 risk |
| 12-month / 20/60-day time-series momentum as an RTH day trade | 11-17, 12-07 V7 | loses 2025 |
| Overnight drift, turn of the month, weekdays, pre-holiday | 11-22, 12-07, calendar, s-calendar2, edgescan E1 | up-drift only, no edge over random days |
| VIX gates | s-vix, s-regime | VIX says how big, not which way |

## What is new tonight
1. Real fills. Earlier trend tests charged 1 tick. Here: $1.90 a micro round trip, entries 4 ticks worse, stops and signal exits 2 ticks worse, the 15:55 exit 1 tick. Worst case 8 / 4 / 2.
2. Fills walked on 5-minute bars (s-trend used 1-hour bars and did not check the stop on the entry bar).
3. Fixed size: 1 MNQ always.
4. Rules not run before in this form: Turtle 55/20 on 1h, Donchian with a 50/200 average filter and ATR stop on 1h, the 50/200 cross with an ATR stop on 1h, a three-speed blend, a vote of three speeds, daily time-series momentum held 18:00 -> 15:55.
5. A clock test: the same 1-hour rule with the hour starting at :00, :05 ... :55. Twelve versions that should all make about the same money if the edge is real.

## Holding
Every rule is cut to what MFFU allows: in at 18:00 ET at the earliest, flat at 15:55, never over the 16:00-18:00 gap or a weekend. If a system is still on, the account goes back in at the next 18:00 open and pays the full cost again.
Each such piece is one trade in the tables. "Signals a week" counts the system's own entries.

## Rules (1 MNQ, both sides unless said)
N = 20-bar Wilder average true range of the rule's own bars. Breakout levels come from closed bars; the order must trade one tick through the level.

| id | rule | source | status |
|---|---|---|---|
| T20 | 1h: buy a break of the 20-bar high / sell the 20-bar low, stop 2N, out on the opposite 10-bar extreme, skip a signal when the last one won | Faith, Way of the Turtle, System 1 | re-grade of C8s |
| T55 | 1h: 55-bar break, stop 2N, out on the opposite 20-bar extreme, no skip | Faith, System 2 | new on 1h |
| DT | 1h: 20-bar break, 2N stop, 10-bar exit, only long when the 50-bar average is above the 200-bar average, only short when below | Faith's Donchian Trend system with the textbook 50/200 pair | new |
| MA | 1h: long when the 50-bar average crosses above the 200-bar, short when below; stop 2N; after a stop wait for the next cross | textbook golden / death cross with Faith's 2N stop | new |
| CTA | 1h: average of three normalised average crossovers 8/24, 16/48, 32/96; long above zero, short below; no stop (as published) | Baz, Granger, Harvey, Le Roux, Rattray 2015, Dissecting Investment Strategies | new |
| VOTE | 1h: 1 MNQ when at least two of (20/10 break without the skip, 55/20 break, CTA) point the same way, else flat | blend of speeds, the standard answer to picking one | new |
| TS | daily: sign of the 21-, 63- and 252-day price change, majority of the three; hold every session | Moskowitz, Ooi, Pedersen 2012, 1 / 3 / 12 months | new form |
| D200 | daily: long every session while the last close is above the 200-day average, else flat | textbook | new form |
| D20, D55 | T20 and T55 on daily bars | Faith | re-grade |
| NIGHT | long 18:00 -> 09:30 every night | overnight drift | re-grade |
| GAO | sign of (prior 16:00 close -> 10:00), in at 15:30, out 15:55, no stop | Gao, Han, Li, Zhou 2018 | re-grade |
| GAO2 | the same, only when 15:00 -> 15:30 agrees | same, section 5 | re-grade |

13 judged rules. Yardstick, not a pick: LONG = long every session 18:00 -> 15:55. A trend rule that only equals LONG is just the market going up.
Context only, never a pick: each weekday and turn of the month (last day + first three) as long sessions; every judged rule split by yesterday's VIX close (under 15, 15-20, 20-25, over 25).

## Neighbourhood (shown whole, no cell is ever picked)
- Donchian: entry 10, 15, 20, 30, 40, 55, 80; exit half the entry; stop 1N, 2N, 3N; bars 30m, 1h, 2h, 4h; with and without the skip = 168.
- 50/200: 20/100, 50/200, 100/300 on 30m, 1h, 2h for MA and DT = 18. CTA speeds halved / as is / doubled on 30m, 1h, 2h = 9. TS with 21, 63, 126, 252 alone = 4.
- Clock: 12 hour starts for T20, T55, DT, CTA, VOTE = 60.

## What counts as alive
At 4 / 2 ticks, 1 MNQ: makes money in 2021-25 and in 2026, also at 8 / 4 in 2021-25; beats random twins (p < 0.05 over all); the average of the 12 clocks makes money in 2021-25; at least 7 in 10 neighbours make money in 2021-25.
Random twins: same days, same number of trades, same share of longs, same stop distance, same holding time, random entry minute, 400 draws. Keeping the share of longs takes the market's rise out of the comparison.
Shown for each: every year, 2026 Jan-Jun and Jul-Dec, trades a week, win %, PF, $ a month, worst drop, losing months, without the 10 best trades, entries one 5-minute bar late, longs and shorts apart, ES from Apr 2025, and the slope and leftover against LONG.
One more look, fixed now: T20 and VOTE each next to the noise-area rule (research/noise27, rule P, unchanged) at 1 MNQ each: correlation by day, trades a week, $ a month, worst drop, eval odds.
Eval: Builder 50K (+$3,000, $2,000 end-of-day trailing floor that stops at +$100, open losses count, $1,000 soft day stop), 5-day blocks, one year, 4,000 paths, beside the same trades with their average removed.

2026 has been looked at many times in this repo, and T20's old numbers were read before this was written: both are checks, not fresh proof. The honest count of tries is printed next to every pick.

## Addendum 1, written after the first table and the attacks, before the runs below (2026-12-28, see the git time)
Seen so far: 0 of the 13 rules is alive. Two repairs, neither changes a rule: (i) a breakout whose entry bar also touches its exit level is counted as stopped (the judge), and the table also shows the result if it never was (31 of 1,100 T20 signals);
(ii) twins of a rule that is always long for the whole session are the rule itself, so their p is shown as "no test".
Next, all diagnostics unless said:
1. Pairs with the noise-area rule: T20 and VOTE as registered. MA (the hourly 50/200 cross) is added because it came out best, so its pair is a pick after the fact and is labelled so.
2. The noise-area trades split by yesterday's VIX, by price above / below the 200-day average, and by whether the trade agrees with the T20 / CTA side at that moment. Context, no filter is picked.
3. Trend rules split by where the entry was made (18:00-09:30 or 09:30-15:55), and money before costs.
4. Mondays: the long-Monday session looked large in the context table. Chance that the best of five weekdays does as well when the weekday labels are shuffled (5,000 draws), ES beside it.
5. The momentum shelf at real fills: every NQ trade file of the main rules in foundry trend, s-trend (session form), s-momentum, s-overnight, s-tod, calendar and s-calendar2, plus s-ibext, re-priced to 1 MNQ at 4 / 2 ticks and 8 / 4.
   Shown whole and sorted, with how many would be positive in both 2021-25 and 2026 if every rule had its own average taken out (luck).

## Addendum 2, written before the runs below (2026-12-28, see the git time)
Seen so far: breakouts entered 09:30-15:55 made money in 2021-25 for all five breakout / speed rules (+$4,900 to +$8,200) while the ones entered at night lost; Mondays long made +$11,980 in 2021-25 and +$13,719 in 2026 (best-of-five-weekdays p 0.006), ES too.
**Both were found by looking, so neither can be called proven tonight whatever comes out.** They get the full attack; if they stand they go on a paper log, nothing more.
A. DAY20: T20's rule with only the entries made 09:30-15:55, out at the stop, the 10-bar exit or 15:55, never re-entered at 18:00. The same cut on T55, DT, VOTE beside it. Same "alive" marks. Neighbours: Donchian 10 / 15 / 20 / 30 / 40 / 55 / 80 x 1N / 2N / 3N x 30m / 1h / 2h, with and without the skip (126), 12 clocks.
   Twins start only between 09:30 and 15:55. Overlap with the noise-area trades: share of days, same side, correlation, and the pair at 1 MNQ each.
B. MONDAY: long 1 MNQ Sunday 18:00, out Monday 15:55, no stop (as in the context table). Shown: night and day halves apart; every half-year; all five weekdays; entries 18:00 / 20:00 / 00:00 / 03:00 / 08:00 / 09:30 x exits 09:30 / 12:00 / 15:55 (all cells); stops of 1%, 2%, none; the eval; next to the noise-area rule.
   What would kill it: only one of the two halves of 2021-25 makes money, or it dies without the 10 best Mondays, or ES disagrees.
C. The old shelf: choose on 2021-25 only (profit factor at 4 / 2 ticks at least 1.1 / 1.15 / 1.2 / 1.3, net positive at 8 / 4, at least one trade a week), then read 2026. All four marks shown; no pick among them. Includes the noise-area rule. One MNQ per rule, all rules at once.
D. How much five years can show at all: the chance that a real edge of a given size passes p < 0.05 here.

## Addendum 3, a repair of the random-entry test (2026-12-28, see the git time)
The registered twins ("same days") are wrong for rules with a stop. Proof (`null.py`): before costs a random entry must make about $0. Same day without a stop: -$631. Same day WITH the stop: +$14,326 (T20). The days were chosen because a breakout happened, and a stop on such a day is free money.
Moved 1 to 20 trading days later (the shared harness's `placebo_later`, in use here since 2026-12-26): +$2,753. That is the judge from here on; the old p stays in the table beside it. Seen before this was written: the table and all of addendum 2.
Nothing else changes. DAY20 and MONDAY stay "found by looking" whatever the new p says.

## Addendum 4, after two messages from the audit lane, written before its runs (2026-12-28 late evening, see the git time)
Data traps checked against this lane: hourly and daily bars are built from NQ_5m, `load_ltf` and the harness's fill defaults are not used, both periods use 5-minute fills. One hit: the Monday 1% and 2% stops were taken from the back-adjusted price, which is too high in the early years. Re-run on the raw price (adjusted minus the later roll gaps).
Two random tests every lane now uses, on the 13 rules (except the always-long ones and Gao), the day-session cuts and MONDAY, 1,000 draws each:
(a) same days, same stop distance, the rule's own exits, RANDOM time and RANDOM side (50/50). (b) the rule's own entry times, side flipped at random.
Own exits = the stop, 15:55, and for breakouts the opposite 10 / 20-bar extreme, which only counts once price is on its right side after a random entry. Rules that leave on a signal keep their holding time instead.
Also printed for both: what the random trades make before costs. A fair test must give about $0; if it does not, that is said next to the p.
Known before this was written: the registered "same day" test (random time, the rule's share of longs, same holding time) gave DAY20 p 0.47 and made +$14,326 before costs on T20. Both new p values go in the report whatever they are.
Note after the first run of `twins.py` (22:40 ET): its control row (the rule's own trades walked again) gave +$44,487 for T20 instead of +$684, because own-time entries started at the bar's open and not at the breakout price. Fixed before any number was used; the control now gives every day-session rule, MONDAY and the signal rules to the dollar and the others within about $370.
