# Lane methods: are we testing wrong? Yes, in three places that matter (night of 12-28 to 12-29)

**The short answer.** The nightly idea mill cannot pass a good strategy: 0 of every made-up winner got through, even one that makes $1.50 for each $1 lost.
Re-testing ten thrown-out ideas in plain textbook form gave **no proven winner and two worth a free paper log**. The best-supported rule is still the one we already
have on paper, the noise area. All of it is paper research; nothing live was touched.

## Best things found (1 MNQ, real fills, Oct 2021 to Dec 22 2026)
| Rule | Trades a week | PF | $ a month 2021-25 | $ a month 2026 | Worst drop | Builder 50K eval passes in a year (same trades with no edge) | Verdict |
|---|---|---|---|---|---|---|---|
| **Noise area** (already on paper) | 5.6 | 1.27 | $251 | $410 | $2,355 | 60%, 132 days (19%) | only one that passes the new standard |
| **R7 Keltner break, 1-hour** | 2.4 | 1.32 | $252 | $439 | $3,824 | 54%, 106 days (21%) | WATCH |
| **R1 Fisher opening-range "A"** | 4.6 | 1.19 | $414 | $235 | $6,556 | 48%, 63 days (24%) | WATCH |
| Noise area + R7 together | 8.1 | 1.29 | $503 | $848 | $5,056 | 55%, 51 days (24%) | the frequency he asked for, on paper |

**The weak side, plainly.** One micro of any of these can drop more than the $2,000 a Builder 50K allows. In 2025-26 alone the pair passes only 40% of evals.
R7 made almost nothing in 2024 (-$208) and 2025 (+$361). R1 made $614 in the second half of 2026. Expect less than the table: see "honest size" below.

### R7, exact rule (Keltner break on 1-hour bars)
1. NQ 1-hour bars, all hours. Middle line = 20-bar exponential average of the closes. Bands = middle line plus / minus 2 x the 14-bar average true range (simple average).
2. A 1-hour bar that closes at 10:00, 11:00 ... 15:00 ET closes outside a band, and the bar before it did not: go with it. Above = long, below = short.
3. In at the open of the next 5-minute bar. Stop at the middle line (at least 10 points away). No target. Out at 15:55. First signal of the day only.

Record: 627 trades, 55% win, 28 losing months of 63, usual stop $277 (1 in 10 is over $547). Longs PF 1.24, shorts 1.38.
- For it: beats a coin flip on the same days (4 in 1,000 by luck; 3 in 100 after counting all ten ideas). Its 6 fixed neighbours: all 6 made money in 2021-25, 5 in 2026. All 30 settings
  of the wider grid made money in 2021-25, 28 in 2026. One bar late still makes $11,997. Worst fills still $16,249. Without its 10 best trades $7,652.
- Against it: strength 2.28, our bar for a re-tested idea was 3.0. Without its 30 best trades it loses $4,139. It wins on the same days as the noise area (77% of its trades), so
  the pair is less spread than it looks.
- **Honest size: about $185 a month in 2021-25 and $285 in 2026.** That is the average when the hour starts at :00, :05 ... :55; all 12 made money, and the normal :00 hour is one of the best.

### R1, exact rule (Fisher ACD "A up / A down")
1. Range = high and low of 09:30 to 09:45 ET. A = 10% of the average day-session range of the last 30 days.
2. First 5-minute bar to close above the range high + A = long; below the range low - A = short (bars closing by 15:00).
3. In at the next open. Stop 1 tick beyond the other side of the range (at least 10 points away). No target. Out at 15:55. One trade a day.

Record: 1,186 trades, 51% win, 25 losing months of 63, every year up: 2022 $8,370, 2023 $1,572, 2024 $2,946, 2025 $7,656, 2026 $2,122 then $614.
- For it: beats a coin flip (3 in 1,000 by luck; 2 in 100 after counting all ten). All 42 settings made money in 2021-25. One bar late still makes $19,817. Without its 10 best trades $8,688.
- Against it: strength 2.36 against a bar of 3.0. PF only 1.09 in 2026, its worst drop ($6,556) is in 2026, 30 of 42 settings up in 2026, and it lost $2,409 on ES in 2025.
- It is a close cousin of the plain 15-minute opening range, which made $21,106 in 2021-25 and lost $2,117 in 2026. Do not count both as separate finds.
- **Honest size: about $285 a month in 2021-25 and $225 in 2026** (the middle of its 42 settings).

## What we were doing wrong
**1. The idea mill is broken: it passes nothing, good or bad.** (`gatesim.py`, 1,600 made-up strategies a cell; `family.py`; `known.py`)
- 0.0% of planted edges pass, from PF 1.10 to PF 1.50, at 1 to 5 trades a week, in both trade styles. Planting a whole winning family (1,080 variants, 40 families a cell) also ends at 0%.
- 0 of 10 famous published rules pass, noise area included. Simply owning NQ fails too.
- Why: every idea is judged against 58,760 tries, and the mill's own money-losing ideas raise the bar. A new idea needs a Sharpe of **6.2** a year. The best idea it ever had: 1.9.
- **Since December it tested nothing new.** All 56,160 of its ideas were scored once in November. The last 2,600 "tests" were 800 old ideas run again, up to 8 times each, with
  the same answer all 800 times. Those are the "200 tested, 0 passed" lines. **Fixed on this branch** (`tools/ideamill.py`, its test passes): an idea runs once and counts once. No gate was loosened.
- **Loosening it would not help.** With a soft gate 9 of its real ideas pass, against 6 of the same ideas with random signs. Its ideas lose before costs, and it can only use one-candle or
  small-pattern stops with quick goals. It cannot even write down a normal "hold to the close" day trade.

**2. The house rule lets luck in and still loses good ones.** Money in 2021-25 plus both 2026 halves: passes 10 to 12% of rules with no edge and 23% of tuned ones, while dropping about 4 in 10 real
PF 1.20 to 1.30 edges. The new standard (`PROOF_STANDARD.md`) passes 2% of no-edge rules and keeps about 7 in 10 of the real ones, if the rule is tried once.

**3. The paper log promotes too early.** At 20 trades, looked at every night, it would promote **69%** of dead rules. The first number worth trusting is around 250 trades.

**4. One of our coin-flip tests was broken, but it cost us nothing.** The lead asked me to check this. The version that keeps the day and the side and only moves the time calls 0% of breakouts good, even real ones, and 100% of fades
good, even with no edge (`fair.py`, 1,200 fake markets). It was used in only two old studies (HQ continuation and HQ bias, October). One of their rules made money in every period and was marked down by it, so I scored it again
(`hqlead.py`): $36 a month on 1 micro in 2021-25 and $1,101 in all of 2026, the best of 186,624 versions. Still NO. The new standard already used the honest version, so R7, R1 and the noise area do not change.
- **Lead's claim "same-day random entries punish breakouts": half right.** With the same side, fully. With a random side, only for rules that pick big days: such a real edge is found 42% of the time instead of 55%.
- **Lead's claim "later days is the fair judge": nearly.** It is centred on $0, but it passes 6 to 11% of no-edge rules instead of 5%. The mirror passes 5 to 6% and is the one to use.
- **Past breakouts thrown out only by a same-day test: none.** The foundry moved its random trades to other days, not other times of the same day. An earlier study (12-26) had already re-scored 123 of its rules on later days only: 3 changed
  sides of the 5% line, none of them a winner. Of 128 old foundry rules, 28 made money in both periods. One passed (Power of Three, on paper); the other 27 were stopped by a losing window, ES, a weak Sharpe or an honest coin flip.

**5. The price trap did not hide a winner either.** Old prices have points added (25% too high in 2021, 31% in 2022, 14% in 2024: confirmed). Three old rejects are set by a % of price. On the real price they still lose
in 2021-25: gap fade to the full fill -$1,549, to half -$3,600, the 1% day push into the close -$849. Round numbers were already tested on real prices on 12-07 and lost. The noise area works in points, so it is not touched.

**And one thing that is not our testing:** real day-trade edges on one NQ micro are small. A true PF 1.20 at 3 trades a week is about $177 a month, PF 1.30 at 5 a week about $419.

## The ten thrown-out ideas (fixed rules, one version each)
| | Idea | Trades a week | 2021-25 | 2026 | Worst drop | Verdict |
|---|---|---|---|---|---|---|
| R1 | Fisher opening-range "A" | 4.6 | +$20,639, PF 1.23 | +$2,736 | $6,556 | WATCH |
| R2 | Dual Thrust | 1.0 | +$12,446, PF 1.84 | -$155 | $3,144 | NO, nearest miss: strongest in 2021-25, flat in 2026 |
| R3 | Trend day after the first hour | 0.7 | +$2,714, PF 1.19 | +$3,954 | $3,277 | NO, too rare to prove |
| R4 | New high / low made at lunch | 2.2 | +$5,632, PF 1.17 | +$634 | $5,176 | NO, a few big days |
| R5 | Lunch-range break | 3.8 | +$1,203, PF 1.03 | -$77 | $5,525 | NO |
| R6 | London move carries into New York | 1.7 | +$2,078, PF 1.04 | +$6,299 | $5,755 | NO, coin flip in 2021-25 |
| R7 | Keltner break, 1-hour | 2.4 | +$12,548, PF 1.30 | +$5,099 | $3,824 | WATCH |
| R8 | Last week's high / low break | 1.0 | +$5,055, PF 1.29 | -$1,583 | $2,658 | NO |
| R9 | Dalton acceptance (two 30-min closes) | 3.5 | +$5,579, PF 1.10 | +$4,167 | $6,683 | NO, close to a coin flip |
| R10 | VWAP 2-sigma break | 4.5 | +$1,037, PF 1.01 | -$264 | $8,219 | NO |

**Published rules, one version each:** noise area passes. 30-minute opening range is a near miss (+$13,360 / +$3,725, 5.4% by luck where the bar is 5%). 15-minute opening range +$21,106 / -$2,117.
5-minute +$3,532 / +$881. Last half hour (Gao) -$7,275 / -$772. RSI(2), IBS, overnight, turn of the month and owning NQ do not pass; the held-overnight ones do not fit an MFFU account anyway.

**What the exits taught.** The ten ideas made $13.68 a trade with a stop where the idea is wrong and a hold to the close, and lost $1.47 with the mill's one-candle stop and 2R goal. But I had
picked those ten. On all 22 of the mill's signals, unpicked: going with the move and holding made $1.59 a trade (+$26,391 in 2021-25, only +$654 in 2026); the mill's exits lost $4.45.
Betting against the move lost either way ($4.83 to $8.66 a trade). Going with the move and holding is the better half, not a strategy on its own.

## What it would take
1. **Older NQ data is worth more than any new idea.** NQ 5-minute bars from before Oct 2021 would test the noise area, R7 and R1, all frozen now, on years nobody here has seen. One evening instead of a
   year of paper. It needs an export from the owner's NinjaTrader; whether his data feed goes back that far is not checked.
2. **Log R7 and R1 on paper from now.** `paper.py` is ready and locked to these exact rules (0 trades so far, data ends Dec 22). The lead has to add it to the nightly run.
3. **Stop reading the mill as news.** It has no untried ideas left. Test a few published rules with the new standard instead.

## Versions tried
160 rule runs: 10 published rules, 10 fixed re-tests, 47 neighbours, 72 grid settings (42 + 30), 12 clock starts, 2 books with the noise area, 6 old %-ideas (3 rules, old and real prices), 1 old rule re-scored; 15 of them repeat a setting already counted. Plus 138 exit-study runs
(50 on the ten, 88 on the mill's signals), and 192 candidate standards compared on made-up strategies only. R7 and R1 are the rules written down before the run (`PREREG.md`), not the best cell of anything.

## Could not check
- No fresh data: 2026 has been looked at many times here, and I had read the ten ideas' old results (that is why their bar was 3.0).
- ES exists only from April 2025. R7 made money there in both years (+$1,179, +$3,418); R1 lost, then made (-$2,409, +$1,584).
- Fills are assumed (4 ticks in, 2 on a stop), not measured on his account. NQ 1-minute data for 2021-25 is missing, so the order of moves inside a 5-minute bar is a rule (stop first).
- Eval pass rates replay past days in shuffled weeks at 1 micro. They are estimates; MFFU's smaller rules are not all modelled.
- The made-up strategies use one trade shape for the standard (stop a quarter of the usual day range, hold to the close). Very different shapes, like multi-day holds, need their own check.

## Check on the work
My simulator and the repo's own one agree to the dollar on all ten ideas (`check.py`: 0 trades missing, 0 different). The noise area reproduces `research/noise27` exactly ($17,264, 1,449 trades). A full rerun gave
identical numbers. One command: `python -X utf8 research/night1228/methods/run_all.py` (about 6 minutes on 4 CPUs). The mill fix passes `tests/test_ideamill.py`; `test_market_learn` and `test_forward_paper` pass too.
`test_brain_learned` fails 1 of 28 ("brain/learn.json stale"), and it fails the same way on `pc` without my change.

## Lines for docs/TESTED_AND_REJECTED.md (for the lead to add when landing)
- 2026-12-29 night1228 methods, ten old rejects re-tested in textbook form (`research/night1228/methods/`, 1 MNQ, real fills, 2021-25 / 2026): NO: Dual Thrust +12,446 / -155, trend day after hour one +2,714 / +3,954,
  lunch extreme +5,632 / +634, lunch range +1,203 / -77, London into NY +2,078 / +6,299, prior-week break +5,055 / -1,583, Dalton two closes +5,579 / +4,167, VWAP 2 sigma +1,037 / -264. WATCH (paper only): Keltner 1-hour
  +12,548 / +5,099, Fisher A +20,639 / +2,736.
- 2026-12-29 the idea mill's gate passes 0% of planted edges up to PF 1.50 and 0 of 10 published rules; its 2,600 runs after the first full pass were repeats. A mill "0 passed" is not evidence against an idea.
