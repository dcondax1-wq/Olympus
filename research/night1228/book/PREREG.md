# Lane `book`: which one to three rules together trade about daily, and what do they pay? (plan, written before the first run)

Research on paper. Nothing live changes. Base commit 78a1cb52. Written after reading: TRADING.md, book.md, noise27/RESULT.md, why-tests-lose, foundry LEADERBOARD,
s-book, s-combo, s-prop, s-funded, s-size, s-ibext, wave26 s-book / s-redteam / s-orbdeep / s-prop / s-days.

## Already known (not run again)
- Machine-picked books from the big shelf fail: 133 rules, best 8 each month, -$1,809 over 2023-26 (wave26 s-book); 8 near misses lost Jul-Oct 2026 (foundry s-book).
- A book of four at $250 a trade made +$52,550 / +$10,070 but its members were picked for winning every year (s-combo, s-redteam).
- Textbook 5-minute ORB, gap fill, prior-day sweep were rejected at $250 a trade and 1 tick a fill. They are here only because the brief asks for an ORB, a sweep and a gap rule.
**New here:** the noise-area rule was never in any book; everything at a flat 1 MNQ; real fills on every rule; one account's no-hedge rule applied trade by trade; the prop-side rules.
**I have seen** the 2026 numbers of rules 1-12 in the old reports. So 2026 is a check, not proof, for all of them.

## Data and fills
NQ 5m futures (`data/NQ_5m.csv`, Oct 2021 - Dec 22 2026; Dec 23 is not complete). Trade day = 18:00 to 17:00 New York. Only full cash sessions (78 five-minute bars) for day rules.
Decision on a closed 5m bar, entry at the next bar's open. No trade across a contract switch. Stop checked before target in the same bar; a gap through the stop fills at the open.
**Middle fills (judge):** $1.90 a micro, entry 4 ticks worse, stop 2 ticks worse, time exit 1 tick worse, target must be traded through by a tick and fills at the target.
**Worst fills:** 8 in, 4 on stops. Size: always 1 MNQ a signal, whatever the stop.
Periods: 2021-25, each year, 2026 Jan-Jun, 2026 Jul-Dec.

## The 16 rules (one setting each; nothing tuned here)
ADR20 / ADR30 = mean cash-session range of the prior 20 / 30 days. ATR14 = mean true range of the prior 14 cash sessions. Flat 15:55 unless said.
| id | source | rule |
|---|---|---|
| NOISE | Zarattini, Aziz, Barbon 2024 | exactly noise27 rule P (half-hour checks from 10:00, band 1.0, trail at band / VWAP at each check, re-entries allowed) |
| IBX | Dalton; foundry s-ibext | gap >= 0.10 ADR20, no high-impact news day; first 5m close 10:30-15:00 outside the 09:30-10:30 range in the gap's direction; stop range middle; target 2x |
| IB60 | textbook first-hour break | first 5m close 10:30-15:00 outside the 09:30-10:30 range, either side; stop range middle; no target; one a day |
| ORB30 | textbook | same with the 09:30-10:00 range, window 10:00-12:00, stop at the other side, no target |
| ORB5 | Zarattini & Aziz 2023 | direction of the 09:30 candle, enter 09:35, stop at the candle's other end, target 10x the stop |
| ACDA | Fisher | first 5m close 09:45-15:00 more than 0.10 ADR30 outside the 09:30-09:45 range; stop the range's other side |
| ACDC | Fisher | after an A on one side, the first close beyond the A line on the other side; same stop |
| OD | Dalton open drive | first 15 min move >= 0.10 ADR20 from the open and never more than 0.05 ADR20 against it; enter 09:45; stop beyond the 15-min range; target 2x |
| O5 | Dalton, large overnight gap | gap >= 0.5 ATR14; at 10:00 go with the 09:30-10:00 direction; stop beyond that range; no target |
| PO3 | ICT Power of Three (foundry S4) | London (02-05) takes one side of Asia (20-24) only; 08:30-10:55 first close back across the midnight open the other way; stop beyond London's extreme; target 2x |
| LON | Lien, London continuation | 03:00-09:30 move >= 0.25 ATR14: go with it at 09:30; stop beyond London's extreme (03:00-09:25); no target |
| LUN | foundry T7 | first 5m close 12:00-13:25 beyond the day's cash high / low so far: go with it; stop beyond the last 60 min's extreme, at least 0.10 ATR14; no target |
| PM14 | Gao et al. 2018 idea, foundry T2 | 14:00: go with the day's move from the open; stop beyond the 13:00-14:00 extreme, at least 0.10 ATR14; no target |
| NIGHT | Kelly & Clark 2011, Branch & Ma 2012 | yesterday's cash session closed below its open: buy 18:00, stop 0.5 ATR14, out 09:30 (inside one MFFU day) |
| SWP | textbook failed break of yesterday's high / low | 09:30-15:00: price trades beyond yesterday's cash high (low), then a 5m close back inside within 6 bars: fade it; stop 1 tick beyond the extreme; target 2x; once a side a day |
| GAPF | Andrews / Reznicek gap fill | open inside yesterday's range, gap >= 0.10 ATR14: fade at 09:30 to yesterday's close, stop as far as the target |
ATLAS and LIT (stored trades, 1 micro, 8 ticks in / 1 out as measured) are shown as references and for correlation only, never picked.

## Building the book (a machine does it, on 1 MNQ middle fills)
1. Keep a rule if it made money in 2021-25 AND in 2026 (the brief's test).
2. Order the keepers by daily Sharpe of 2021-25. Walk down; add a rule if its daily result correlates less than 0.30 (2021-25) with every rule already in. Stop at 3. Books B1, B2, B3 are the first one, two, three.
3. **Recommended = the largest book where each rule added raised the chance of a first payout on the Builder 50K, days like 2021-25.** 2026 does not decide it.
One account: 1 MNQ a signal, same-side signals add up, a signal against an open position is skipped (MFFU bans long and short at once).

## Is it real? (all reported, whichever way they fall)
a. The same walk using 2021-25 only (no look at 2026), judged on 2026. b. Walk-forward: every Jan 1 and Jul 1 from 2023 the same walk on earlier days only, traded for the next half-year.
c. Luck bar: 2,000 fake histories (each rule's average removed per period, 5-day blocks drawn, same days for all rules), the same walk each time: how often does the picked book look as good as ours?
d. For the book and each member: 500 random-entry twins (same days, same stop, same exits), without the 10 best trades, one bar late, worst fills, ES from Apr 2025, one step each side of every setting.
"Good" = positive in 2021-25, both 2026 halves, at worst fills, without the 10 best, and random twins p < 0.05 over all. Anything less is said plainly.

## The accounts
Fresh Builder 50K ($91.80) and Builder 25K ($63), docs/ACCOUNT_RULES.md: end-of-day trailing floor with open losses counted on 5m bars, eval target, then funded from $0,
first payout at the minimum ($500 at $2,600 / $250 at $1,350), later ones at the maximum ($2,000 at $4,100 / $1,000 at $2,100), best day <= 50% of the cycle, 2 traded days, 80% split, stop after payout 4.
10,000 paths, 5-day blocks, seed 28, one year; pools 2021-25, 2025-26, 2026, all. Shown: pass % and median trading days, first payout %, $ to the owner a month after fees when a dead account is bought again at once.
Beside each: the same trades with half the average removed and with all of it removed.

## Prop-side rules (whole tables, never the best cell)
Size 1 / 2 / 3 / 4 MNQ on the 50K, 1 / 2 on the 25K. Stop for the day after a closed loss of 100 / 150 / 200 / 300 / 400 / 600 / none. Stop after a closed gain of 150 / 300 / 500 / 800 / none.
At most 1 / 2 / 3 / 4 / any trades a day. Skip a trade when 1 MNQ risks more than 100 / 150 / 200 / 300 / none.
A setting is advised only if first-payout odds rise in BOTH 2021-25 and 2025-26 and the cells next to it agree.

## Count
16 rules + 3 books + 1 clean book + 1 walk-forward + the prop tables (about 25 cells x 2 accounts) + the settings one step each side. The final count is printed in REPORT.md.

## Addendum 1 (2026-12-28 ~22:36 ET, after the first results, before these runs; asked for by the lead)
**Traps checked first:** no rule here uses % of price (gaps, ranges and stops are in points against point averages), only `NQ_5m.csv` is read, 5-minute fills in every period, the stop IS checked inside the entry bar.
**Pair P = NOISE + IBX, 1 MNQ each** (orb lane's main pair; I already know its members' totals, not its account numbers). Fixed list, all reported:
1. IBX as rebuilt here from the written rule; both readings of the entry bar: (i) stop and target live inside it (ours), (ii) neither checked until the next bar. Also for NOISE and books A, B, C.
2. The pair by year, PF, trades a week, worst drop, months, worst fills, without the 10 best, one bar late, ES.
3. Neighbours: the pair with each of IBX's 5 and NOISE's 7 nearby settings, one at a time.
4. `placebo_later`: every trade moved 1 to 20 full sessions later at the same clock time, random side, same stop and target distance, same kind of exit; 20,000 draws, for every member and every book. Before costs the moved trades must average near $0, else the test is not used. Beside it the same entry times with a random side (already run).
5. Accounts for the pair with IBX as tested, with half its average removed, and with all of it removed; the same for NOISE alone.
**Marks:** the pair is worth more than the noise rule alone only if, with IBX cut in half, eval pass AND first payout on the 50K are higher than NOISE alone in both 2021-25 and 2025-26 days.
The registered pick (book A) does not change because of this; if placebo_later gives a book p >= 0.05 over all, or reading (ii) and (i) disagree on the sign of any period, that is said at the top of its row.

## Addendum 2 (2026-12-28 ~22:55 ET, before the reruns; after the independent check, branch night-1228-check)
I have seen the check's corrected totals for books A, B, C. Nothing below changes a rule; it puts the first-hour break's news days right.
1. **News days** = Fed decision days, CPI days, jobs-report days, nothing else, from one file here, `news_days.csv`: the rows of those three kinds in `data/news/events.csv`, plus the 48 CPI / jobs days of Oct 2021 - Sep 2023 it lacks, plus **CPI on 2026-10-14**, which it also lacks (the check missed it; it is in `data/news/ff_archive.csv`). Tested first: every Fed date 2021-2027 equals federalreserve.gov, and the 08:30 bar's volume jumps on the added days. The shared file is not edited.
2. **"Without the 10 best trades"** is counted inside each period (10 out of 2021-25, 10 out of Jan-Jun 2026, 10 out of Jul-Dec 2026), beside the old all-years count.
3. Every stage is rerun with the new list, the same seeds and the same marks. The picking walk is rerun too; if it picks another book, that is reported.
4. **Paper log:** books B (O5 + IBX + NOISE) and C (O5 + IBX) are the main ones, A for the record. Stop lines = 1.15 x each book's worst drop on the corrected run, rounded to $50. The news list goes into the frozen fingerprint. Re-frozen before the first counted day (Dec 29 2026, 09:30 ET). Putting B and C first is a choice made after seeing 2026, by the lead, not by my registered rule (that rule picked A).
