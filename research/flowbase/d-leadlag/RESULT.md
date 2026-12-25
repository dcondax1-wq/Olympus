# d-leadlag: does ES move before NQ, and can we use it?

**In plain words.** ES and MNQ move as one market. On the one real day we have (Mon 2026-11-09), 78% of a joint move happened within one
thousandth of a second in both markets and 93% within a hundredth. Neither is a real leader: inside that thousandth ES was first 57% of the time,
MNQ 43%; over a full second it is 50/50. After an ordinary ES jump (2 ticks), the part of the MNQ move still to come was worth about **$0.48 a micro**, and all but 2 cents of it
was gone after 0.1 second. A round trip costs $1.90 plus about $0.87 of spread. Only the rare big jumps (4 ticks, 258 that day) reached $2.79: break-even, and only with zero delay. All 24 timed versions lost money, $2.30 to $8 a trade on average. On 5-minute and
1-minute bars (2025-04 to 2026-12) none of 11 tests passed. **Meaning: drop "ES leads NQ" as an entry or a filter at any speed we can reach.**

One day describes how the machine works. It does not prove an edge, and here it does not need to: there is nothing left to trade.

## Part 1: one day, every order (ESZ6 19.4 M and MNQZ6 81.0 M records)
**Do the two files share a clock? Yes, to about 2 microseconds.** The fastest delivery each minute is 71.0 us in both files; the difference is -0.03 us
(5th to 95th percentile -1.7 to +1.7 us), with no drift. Reactions peak at zero distance (within 5 us) in both directions. That is too quick for
an answer: it is mostly the same traders hitting both markets at once. Real answers show as a small bump 200 to 500 us later.
This assumes both feeds take the same path to the recorder; the peak at zero supports it.

| when (ET) | ES first, within 1 ms (95%) | joint move done within 1 ms | within 10 ms |
|---|---|---|---|
| whole day session | 57% (55-59) | 78% | 93% |
| 09:30-10:00 | 57% (56-57) | 82% | all |
| 10:00-11:30 | 54% (52-56) | 78% | 93% |
| 11:30-14:00 | 56% (54-59) | 78% | 89% |
| 14:00-15:30 | 64% (60-67) | 72% | 86% |
| 15:30-16:00 | 58% (56-60) | 78% | 92% |
| busiest quarter of the day | 58% (56-60) | 78% | 95% |
| quietest quarter | 60% (59-61) | 77% | 87% |
| night 18:00-09:30 | 64% (62-66) | 76% | 88% |

The open and close look like the rest of the day. The night leans most to ES, but the lag is still about a millisecond.

**After a jump of the leader** (ES 2 ticks or 4 ticks within 0.1 s; MNQ jumps of the same size)
| jump | n | follower already done at that instant | after 1 ms | $ still to come for 1 MNQ: next 1 ms / 100 ms / 1 s |
|---|---|---|---|---|
| ES 2+ ticks, day | 4,279 | 84% | 98% | 0.41 / 0.46 / 0.48 |
| ES 4+ ticks, day | 258 | 71% | 83% | 1.16 / 2.79 / 2.49 |
| ES 2+ ticks, night | 4,740 | 72% | 92% | 1.03 / 1.45 / 1.58 |
| MNQ 7+ ticks, day | 8,882 | 91% (ES) | 99% | |
| MNQ 15+ ticks, day | 1,005 | 95% (ES) | 99% | |

("Done" = share of the follower's move at 100 ms. $ are at mid price, before spread and commission.)

**Buying MNQ after an ES jump, spread and $1.90 paid** (all 24 cells are in `events.json`)
| delay | 2 ticks: out after 1 s / 5 s / 60 s | 4 ticks: 1 s / 5 s / 60 s |
|---|---|---|
| 1 ms | -2.95 / -3.15 / -3.80 | -2.56 / -2.30 / -6.90 |
| 100 ms | -2.95 / -3.09 / -3.77 | -3.29 / -3.10 / -7.96 |
| 1 s | -2.96 / -3.25 / -3.82 | -2.99 / -2.96 / -7.99 |
| 5 s | -3.06 / -3.22 / -3.77 | -3.12 / -3.82 / -7.06 |

With the repo's extra tick per fill, each is $1 worse. **Stricter count** (no overlapping trades, error bars by 30-minute block, `robust.json`): all 24 still
average a loss, -$1.47 to -$9.39. The 1 s holds are clear losses. The 60 s holds have only 306 and 76 separate trades, so their ranges include zero:
there the honest answer is "no sign of an edge", not "proven loss". The first count also hinted that the move fades after 60 s; that vanished, so ignore it.

**On trade prices instead of quotes** the two look slower: 34% of the joint move within 1 ms, 80% within 0.1 s, ES first 71% within 1 ms but 37% within 1 s.
Last-trade prices jump between bid and ask and go stale between trades, so quotes are the better clock. The fast answer above is about quotes.

**The "NQ still owes a move" gap** (beta x ES minus MNQ over 1 s or 5 s; 8 cells, fitted on odd half hours, judged on even ones): explains
0.01% of the next move at best, sometimes less than nothing; no p below 0.15. Seven of 8 cells lose; the last is +$0.64 with a range of -$5.67 to +$9.14.

## Part 2: bars, 2025-04 to 2026-12 (11 tests, 0 passed)
| test | n | result | p | net $ a micro |
|---|---|---|---|---|
| NQ next 1 min after a 5m gap against ES | 18,858 | catches up 1.3% of the gap | 0.39 | -0.61 |
| next 2 min | 18,857 | 1.2% | 0.60 | -0.81 |
| next 5 min | 18,857 | -2.2% | 0.49 | -3.15 |
| big ES bar -> NQ next 5m, 09:30-10:30 | 107 | +4.4 bp | **0.018** | **+21.92** |
| same, 10:30-15:00 | 609 | 0.0 bp | 0.98 | -3.14 |
| same, 15:00-16:00 | 127 | +1.1 bp | 0.51 | +3.71 |
| big NQ bar -> ES next 5m, 09:30-10:30 | 83 | +0.9 bp | 0.45 | -0.71 |
| same, 10:30-15:00 | 595 | +0.4 bp | 0.47 | -3.32 |
| same, 15:00-16:00 | 136 | +0.7 bp | 0.55 | -1.38 |
| night, ES bar -> NQ next bar | 80,088 | +0.056 per 1 | 0.081 | -3.15 |
| night, NQ bar -> ES next bar | 80,088 | 0.000 | 0.98 | -4.43 |

- **The one to be careful with:** after a big ES bar in the first hour, NQ went on in that direction, positive in all four periods. It still fails:
  p 0.018 against the 0.0045 needed for 11 tests, a typical (median) trade makes $10, 53% win, 62% of the profit came from one month, and 2025 (the largest
  slice) made $1.16. The same rule on NQ's own big bars, 2021-26 (n 279, checked afterwards, so test 12), makes nothing (-$0.07).
  Without the weeks after 2026-10-16 (NQ file changes to MNQ bars, ES has a hole) it shrinks to
  +$11.09, p 0.20 (n 86). It needs the PC's ES history for 2021-25. Until then it is a weak idea, not a rule.
- **The night:** ES -> NQ was visible in 2025 (p 0.005) and 2026 H1 (p 0.015), then turned negative in both later periods. Up to 2026-10-16 taken together it is
  statistically visible (p 0.0003) but still loses $1.94 a trade after costs. It never paid.
- No other test changes its verdict when the weeks after 2026-10-16 are left out (`ALL_TO_OCT16` in `bars.json`). The 5-minute "no lag" itself was
  already known (`research/foundry/s-leadlag`); the 1 and 2 minute, big-bar and night readings are new.
- The 1-minute test could have seen a catch-up of about 4.4% of the gap (80% power), so a useful lag there is ruled out, a tiny one is not.
- No ES 1-minute history exists in the repo, so ES 1m against NQ 1m over months is still untested. Part 1 says the lag is far shorter than a minute.

## A trap worth remembering
The textbook lead-lag measure (Hayashi-Yoshida) said "ES leads clearly" (lead ratio 1.96 over the session, 1.0 = even; peak at 0.2 ms). We fed it a fake ES made from MNQ itself on
ES's coarser tick, which can only be late. It scored that a leader too (1.59). It rewards the market whose price changes less often.
Published "ES leads" numbers made this way need the same check. The figures above use a mirror-fair measure that calls the fake copy late, as it is.

## Limits
- One Monday, ordinary news. Another day, or a big data release, may differ.
- The file holds **MNQ, not NQ**. NQ may move before MNQ, so a true ES-to-NQ lag could be shorter still. In the other direction, ES's coarse tick makes ES look a little late.
- ES bars start 2025-04. Rows after 2026-10-16 are MNQ chart bars (`data/SEAMS.md`).

## Method and changes from the plan
Book rebuilt order by order in C++, read only after an event's last record, exchange time (`ts_event`). Record counts match the publisher's; the first
print of an event is at our best bid or ask 99.997% (ES) and 99.95% (MNQ) of the time. Error bars: whole 5-minute blocks resampled.
Changes from PREREG.md: (1) Hayashi-Yoshida was run as planned (`lag.json`) but is not the headline, because it failed the control above; `jump.py` was
added after that was seen; (2) test 12 was added afterwards; (3) capture time repeated: 57% ES first within 1 ms, the same answer, but MNQ's feed
is slower in busy moments (slowest 1%: 2.3 ms against 0.65 ms for ES), which blurs the microseconds.
**Tests: 43 planned (24 + 8 + 11) + 1 afterwards = 44, plus 36 stricter repeats of the same tests (24 + 12).** Raw p values of all 80: `tests.csv`.

Rerun: `python run.py --smoke` (seconds, no download: finds a planted 300 us lag in both directions) or `python run.py <temp folder>` (everything).
Only statistics are committed; raw records and rebuilt books stayed in the temp folder (license).
