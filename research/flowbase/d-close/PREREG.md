# d-close: what do the auctions tell us? (PRE-REGISTRATION)

Written Fri 2026-12-25 before any message file was opened or any number computed. No rule below changes after a result; anything added
later is marked "exploratory" and counted.

**Question.** Nasdaq publishes the opening and closing auction imbalance (ITCH type I; the cross itself is type Q). How big and how early is
it, does it point the right way for QQQ and NQ, and what is left after costs?

## Before us (not re-run)
`research/foundry/s-tod` T5 (day move >= 1%, go with it 15:50 -> 16:00): FAIL, net -1,929 / -524 / -1,054 / +976. Also rejected: last hour with
the day, Gao 15:30-16:00, Baltussen 15:30-15:55, pre-open and opening-range families. None of them used the imbalance or the 15:50 reaction.

## Data
- **Set A, 13 days**: S112825 (half day: close 13:00, all closing times shift by -3 h), S120825, S120925, S121025, S121125, S121225, S121625, S121725,
  S121825, itch50_05_15 (2026), itch50_05_18 (2026), S061226; plus NOII/S050922 (imbalance messages only: no trades, so only the NQ tests).
- **Set B, replication for QQQ only, if time allows**: the free full days of 2019-2021 on the same site (up to 10). NQ 5m starts 2021-10, so no NQ test.
- NQ: data/NQ_5m.csv (all days of set A), data/NQ_1m.csv (from 2025-12-28: only the three 2026 days).
- Names: QQQ + BIG15 = NVDA AAPL MSFT AVGO AMZN GOOGL GOOG META(FB) TSLA NFLX PLTR COST AMD MU CSCO. ALL = every stock with an I message.
- Price = mid of Nasdaq's own best bid / offer rebuilt from the orders. ITCH clock = ET.

## Signal (one definition)
D(t) = sum over the group of signed imbalance shares (buy +, sell -) x reference price, each name's last I message with time <= t.
Main group **BIG15**. Shown beside it, counted: QQQ alone, ALL. Side = sign of D. No size threshold.

## Part 1: description (no p-values)
$ size of paired and imbalance shares by time; share of names whose sign at 15:50:05 is still the sign at 15:55:05 and in the last message before the
cross; same for 09:25:05 / 09:28:05 / 09:29:55; share of the day's Nasdaq volume done in the cross; QQQ's absolute move in the first 1, 5, 10, 60 seconds
after 15:50:00 against the same spans at the other 5-minute marks 14:00-15:45; how much of the move is over before one can act.

## Part 2: direction, set A (the tests; day = one observation; exact two-sided sign-flip p on the mean signed move)
Move is signed by D. Signals read at second :05, entry one second later (:06).
| id | signal at | move measured |
|---|---|---|
| C1 | 15:50:05 | QQQ 15:50:06 -> 15:55:00 |
| C2 | 15:50:05 | QQQ 15:50:06 -> 15:59:50 |
| C3 | 15:55:05 | QQQ 15:55:06 -> 15:59:50 |
| C4 | last before the cross | QQQ 16:00:05 -> 16:04:55 (reversal?) |
| C5 | 15:50:05 | NQ 5m: open of the 15:55 bar -> open of the 16:00 bar |
| O1 | 09:28:05 | QQQ 09:28:06 -> 09:29:55 |
| O2 | 09:29:55 | QQQ 09:30:05 -> 09:35:00 |
| O3 | 09:29:55 | QQQ 09:30:05 -> 09:45:00 |
| O4 | 09:28:05 | NQ 5m: open of the 09:30 bar -> open of the 09:35 bar |
| O5 | 09:28:05 | NQ 5m: open of the 09:30 bar -> open of the 09:45 bar |
10 tests x 3 groups = **30**. BIG15 is the verdict, the other two are context.

## Part 3: stock by stock (more power), set A
For every stock with reference price >= $5 and paired + imbalance >= $1M: x = signed imbalance / (paired + |imbalance|). Per day the Spearman rank
correlation of x with the stock's own move; then mean and t over days.
| id | x at | move |
|---|---|---|
| P1 | 15:50:05 | cross price / reference price at 15:50:05 |
| P2 | 15:55:05 | cross price / reference price at 15:55:05 |
| P3 | 09:28:05 | opening cross price / reference price at 09:28:05 |
| P4 | 15:50:05 | BIG15 only: the mid 15:50:06 -> 15:59:50 minus QQQ's |
**4 tests.** The reference price is held inside the book's bid / ask, so P1-P3 include a half-spread bias; P4 is free of it.

## Part 4: NQ 5m 2021-10 .. 2026-12 (the only part that can prove or kill a rule)
The imbalance is not in our history, the price's reaction to it is. 1 MNQ, $1.90 + 1 tick each fill ($2.90 a round trip), no stop (window <= 15 min; the worst
trade is shown). RTH full days only; days with a missing bar are skipped.
| id | rule |
|---|---|
| N1 | after the 15:50 bar closes: go with its direction (close - open), 15:55 open -> 16:00 open |
| N2 | N1 only when the 15:50 bar's move is in the top third of the prior 60 days (absolute, in % of price) |
| N3 | fade the 15:50 open -> 16:00 open move, 16:00 open -> 16:10 open (all flat by MFFU's 16:10) |
| N4 | N3 only when that move is in the top third of the prior 60 days |
| N5 | with the 09:25 bar's direction, 09:30 open -> 09:35 open |
| N6 | the same, 09:30 open -> 09:45 open |
**6 tests.** Shown for 2021-25 / 2026 H1 / Jul 1 - Oct 16 / fresh. p = 2,000 sign shuffles, two-sided. A rule goes on to the full CG-1 bar (placebo side and
time, DSR, ES, neighbours, best month) only if net > 0 in 2021-25, 2026 H1 and Jul 1 - Oct 16; otherwise it is rejected here.
A loser is never flipped into a new rule.

## Costs and power
QQQ numbers are shown in basis points, with the NQ cost line beside them ($2.90 a MNQ round trip in basis points of NQ). They are context, never an NQ result.
Days needed for a verdict (80% power, 5% two-sided) = (2.80 x sd / edge)^2, from the NQ 5m standard deviation of the same window, for edges of 1x, 2x and 5x cost.

**Total: 40 tests** (set B repeats C1-C4, O1-O3 for BIG15 only: +7 if run).
Thirteen days cannot prove an edge. Whatever Part 2 shows is graded C at best; Part 4 may reach A or D.

# Addendum A (Fri 2026-12-25, ~14:50 ET): the free public imbalance post, a long sample

Found while asking "is it visible live for free": the news account FinancialJuice posts the closing imbalance of the S&P 500, Nasdaq 100, Dow 30 and Mag 7
in $ about 55-65 seconds after 15:50 ET, on a public channel with history. Written before any post was joined to any price. What I had seen by now: the
post texts and times of 2026-11-18..12-24 (no returns), and the results of Part 4 (N1-N6 all rejected; N1 gross +$3.17 a trade before $2.90 cost).

Sample: every trading day with a post stamped 15:50:00-15:54:30 ET, as far back as the posts go. Side = sign of the Nasdaq 100 number (**main**).
Cost $2.90 per MNQ. p = 2,000 sign shuffles, two-sided. All days with the needed bars.
| id | rule |
|---|---|
| M1 | NQ 1m (2026 only): first 1m open at least 5 s after the post -> 15:55 open, with the side |
| M2 | the same entry -> 16:00 open |
| M3 | NQ 5m, whole sample: 15:55 open -> 16:00 open, with the side |
| M4 | NQ 5m: against the side, 16:00 open -> 16:10 open |
| M5 | NQ 5m: against the side, 18:00 open -> next 09:30 open (the overnight give-back the papers describe) |
Each for (a) all days, (b) only days with the absolute Nasdaq 100 number in the top third of the prior 60 posts, (c) side = sign of the S&P 500 number, all days:
5 x 3 = **15 tests**. Description only: NQ's signed move 15:50 open -> entry (what is gone before the post), hit rate, rank correlation of size with the move.
Goes to the CG-1 bar only if (a) or (b) is net > 0 in both halves of the sample, p <= 0.05, and net > 0 in 2026 H1 and Jul 1 - Oct 16; otherwise rejected.
Set A check: does the post's sign agree with D(15:50) rebuilt from the exchange's own messages on the same days?
The opening post arrives about 60 s AFTER 09:30, so it cannot be a pre-open signal: not tested.
Posts are quoted nowhere and not committed; only statistics are.

# Addendum A WITHDRAWN (Fri 2026-12-25, ~15:20 ET), not run
The public channel's terms of service (telegram.org/tos/content-licensing) prohibit scraping, harvesting and aggregating its content. I started collecting before
reading them; that was my mistake. The collection was stopped, every collected post deleted, the collector and test code removed. No post was joined to any price, so
no result exists and M1-M5 count as 0 tests run. What stays: posting times of the same account's X posts found through a normal web search (55-58 s after 15:50 on three 2026 days, 3 min 11 s on a fourth).
A long imbalance history needs a licensed source.

# Addendum B (same time): checks on the one-second jump, asked for by the captain. Description, set A, no new trading rule
On the same days, at 15:45:00, 15:50:00 and 15:55:00: QQQ's absolute mid move over the first 1 s and 5 s, the spread just before, traded volume in that second, and the
move measured bid-to-ask (buy at the ask / sell at the bid one second BEFORE, so the spread is paid). Signed by D(15:50:05), which is only known after the jump.
2025-11-28 (half day, futures halt that morning) is shown apart: every Part 2 table is also given without it.
