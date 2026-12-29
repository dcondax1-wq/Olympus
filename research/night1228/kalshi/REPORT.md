# Kalshi lane, night of 12-28: is the gold / silver clock real, and can it grow?

Paper research. Kalshi's own prices and fees, no key, no order. All money below is after Kalshi's fee at the real ask 20 seconds in.

## The answer in four lines
1. **Keep the K8 clock exactly as it is.** 303 bets since Aug 3: 72% won, **+$247 at $2.50 a bet**, profit factor 2.25, worst drop $15. On the 73 bets after the days it was found on: 66% won, **+$37, profit factor 1.64, $28 a month**.
2. **It is not a law of the market.** From late March to June 2026 the same three windows were right only 41% of the time. It shows up in July at the earliest and clearly only from August. What switched on can switch off, so the stop rule matters more than the bet size.
3. **Nothing else passed.** 184 other betting rules tried (more windows, more markets, S&P / Nasdaq, better entry prices, ladders): 0 good enough to add. Three go on a watch list with no money.
4. **The one real gain is the stop.** Today's "down $19 = off for good" stop kills a WINNING bot in about 2 of 3 simulated 3-month runs (same edge as the new days, normal luck). A stop that counts wins and losses keeps it alive.

## What to expect a month (about 2.7 bets a weekday, 13 a week, 4.5% of the account a bet)
| Account, stop | New days repeat | Same edge, normal luck | Cautious | No edge at all |
|---|---|---|---|---|
| **$55**, today's stop | $25 | $18 | $4 | -$1 |
| **$55**, count stop + floor | $47 | $57 (middle run $46) | $12 (middle $6) | -$3 |
| **$500**, today's stop | $244 | $153 | $30 | -$8 |
| **$500**, count stop + floor | $312 | $338 | $92 (middle $69) | -$25 |

- "New days repeat" = the 28 weekdays since Nov 19 replayed. "Same edge" = the new days' 12 cents a contract over the price, on 303 bets' worth of prices with wins and losses drawn fresh. "Cautious" = 5 cents, March-July and the new days averaged by number of bets.
- The price of the better stop: in the bad 1-in-20 run with no edge the $55 account loses about $29 in 3 months (today's stop: $18); the $500 account about $265 (today: $165).
- The count stop is slower to notice a dead edge: with no edge it has switched off after 3 months in 55% of runs (today's stop: 99%). That is what the half-money floor is for.
- $500 is close to the ceiling of the silver leg: the best price there holds about $32 (as little as $17), and the bet is $22.50. Gold holds $600 or more. Above about $650 silver stops growing.

## PICK 1: the K8 clock, unchanged
| Rule | Exactly |
|---|---|
| Gold DOWN | the 15-minute gold market that opens 10:15 London (05:15 New York), buy NO 20 seconds in |
| Gold UP | the one that opens 16:45 New York, buy YES 20 seconds in |
| Silver UP | the one that opens 16:45 New York, buy YES 20 seconds in |
| Price | only at 70c or less, one try, no chasing |
| Out | never sold, held to the result 15 minutes later |
| Size | 4.5% of the account ($2.50 at $55) |

| Days | Bets | Won | Average price | Net at $2.50 | PF | Worst drop |
|---|---|---|---|---|---|---|
| Aug 3 - Nov 18 (found here) | 230 | 73.5% | 51.5c | +$210.38 | 2.50 | $12.18 |
| Nov 19 - Dec 28 (nobody had seen) | 73 | 65.8% | 53.7c | +$37.06 | 1.64 | $8.47 |
| All | 303 | 71.6% | 52.1c | +$247.44 | 2.25 | $15.09 |

Months: Aug +$23, Sep +$65, Oct +$75, Nov +$63, Dec +$21. Every bet with its times: `trades_K8.csv`. Being a minute late does not hurt: the 60-second price made +21% per $1 on the new days (65 bets).
The two paper-only legs should stay off: since Nov 19 silver 05:15 DOWN is -4% and silver 16:00 DOWN is -32% per $1.

## PICK 2: a stop that counts results (needs your yes, it changes a live setting)
- Keep the day stop (15%) and the week stop (25%).
- Replace "off for good when down 35% from the best point" with: **off when the results say 10 to 1 that the edge is gone** (22 wins or fewer in 60 bets, 45 in 100, 76 in 155).
- Add a floor: **off for good when half the starting money is gone.**
- Work the bet size out again from the account every 2 weeks (4.5%, never over $30).
- 30 size / stop pairs tried per account size. Stops half as wide as today's kill the bot almost every time. Kelly sizing is not clearly better than a flat 4.5%: with the full edge it earns more, with the cautious edge less.

## Watch list, paper only, NOT PROVEN
| Rule | Why watched | New days | What it needs |
|---|---|---|---|
| Copper and platinum UP 16:45 | same clock as gold and silver | +27% and +28% per $1, p .07 and .11 | 60 more bets each at +10% or better |
| S&P 15-minute UP 11:45 | S&P futures lean that way since 2021 (54%) | +31%, 24 bets, p .06 | the same |
| Gold DOWN 05:15 only at 55c or less | cheap entries carried the new days (all legs at 55c or less: +35%, 43 bets; dearer: about zero) | on the finding days the dearer bets were the better ones, so not a rule yet | 60 more bets |

With 184 rules tried, a few this good are expected from luck alone.

## How much of K8 is luck?
| Test | Result |
|---|---|
| Best of all 182 gold / silver windows, whole record | the three live windows rank 1, 2 and 3. Luck makes a best window that good about 1 time in 2,000 |
| Nov 19 - Dec 28, days after the choice | +22% per $1 against +39% before: **a bit under half of the size was picking luck**. A window with no edge does this well 1% to 5% of the time, depending on how it is counted |
| Without the 5 best new days | +$4.75 on 58 bets: the new money sits in few days |
| **Before the finding days, Mar 25 - Jul 30** (Kalshi's daily gold / silver ladder, never read before) | **not there**: 72 right of 140, about zero |
| The same by month (seen after the test, so a lead) | to the end of June 40 right of 97 (41%); July 32 of 43 (74%), a month nobody picked from. But that is mostly the gold morning (14 of 17): evening bets at the ladder's real ask won only 3 of 10 in July (7 of 10 in Aug - Sep), so July is a hint, not proof |
| The 29 cloud bets alone | 20 wins of 29 happens 10% of the time with no edge. They prove little; the 73 new bets are the better witness |

Reading: most likely real since August, a bit over half as strong as the first record says, and not permanent. The ladder check could be trusted: on 24 evening readings in August and September it read the 16:45 price within 1 to 2 hundredths of a percent.

## Why it works
- The price drifts our way through the whole 15 minutes, it is not one jump: gold 05:15 goes 52c to 77c on average on the finding days, on the new ones 54c to 69c by minute 14, then 13c back in the last minute; gold 16:45 went 53c to 79c on the new ones.
- 05:15 New York is the quarter hour just before London's 10:30 gold auction; 16:45 is the last quarter hour before the 17:00 close. Published work finds pressure around the metal fixes ([gold PM fix](https://ideas.repec.org/a/wly/jfutmk/v34y2014i11p1003-1039.html), [silver fix](https://www.stern.nyu.edu/sites/default/files/assets/documents/Any%20Silver%20Linings%20-%20WORKING%20PAPER%20-%2020140707%20-%20Merged.pdf)), but none measures these two windows.
- The "before an auction" idea does not carry over: eight other auction windows bet the same way made +1.7% (range -12 to +16), and the 16:45 idea on six other markets (oil, gas, copper, platinum, palladium) made -10.6%. So the reason is not known, only the pattern.

## What was tried and failed
| Family | Versions | Result on the new days |
|---|---|---|
| More windows by reason (auctions, closes, other metals, oil, gas) | 28 + 4 turned round | best is what luck gives 60% of the time |
| A machine that keeps picking the best past windows | 8 | all 6 that bet lost, -6% to -34% per $1 |
| Last quarter hour's move, follow or fade | 28 | none passed |
| Buying at a price level inside the quarter hour | 60 | none solid |
| S&P quarter hours picked on 2021-25 futures | 26 | six picked: +4.5% together (range -11 to +19) |
| S&P / Nasdaq afternoon rules for the 4 PM markets | 9 | best was right 59% in 2021-25, then 54% and 41% in 2026 |
| Price caps 50 to 65c | 5 | better per bet lately, not on the finding days |
| Waiting for a dip | 8 | still positive, always less money than buying at once |
| The same drift through the daily and hourly ladders | 8 | hourly gold / silver 05:16 DOWN: -25% and -34% (49 bets), the morning drift is gone by 06:00. Daily 5 PM: only 32 bets in 28 days had a usable strike (+4c a contract), too few to matter |
| Any random gold / silver quarter hour | control | -4.1% per $1: the cost of betting |

## The biggest lesson
A clock can look 1-in-2,000 and still be only five or six months old. The March - July ladder cost nothing to download and answered in one evening what the live record needs months for.

## Not checked
- No gold or silver futures history is in the repo and no free one was found, so nothing before March 2026 is tested.
- In April and May the ladder was thin (only 23 of the 80 evening readings come from before June); June and July have the most.
- How a $20+ silver order really fills. Paper buys at the shown price.

Rerun: `bash run_all.sh` (public data, no key). Rules written down before the results, with every later change: `PREREG.md`. Numbers: `results.json`.
