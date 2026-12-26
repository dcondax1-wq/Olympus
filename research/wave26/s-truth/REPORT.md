# Is ATLAS's edge real, and what should you expect a month?

**Short answer: UNPROVEN. The pattern looks real, but it has been too thin to pay for your fills in most years. Plan on about $147 a month at $250 a trade, and the true figure could be anywhere from -$353 to $647.** That is after the fills you really get.
The last six months ran far above that ($1,517 a month). They are real results of the rules, but six months cannot prove the pace lasts.

## The money ($250 a trade, ATLAS as it runs today, $ a month)

| Period | Trades | Cheap fills (1 tick) | 2x | 3x | Your real fills (8 in, 1 out) | Heavy fills (12 / 10) | Biggest drop, real fills |
|---|---|---|---|---|---|---|---|
| 2021-25 | 997 | $252 | $160 | $67 | **-$95** | -$680 | $17,665 |
| Jan-Jun 2026 (rules were picked here) | 104 | $3,220 | $3,172 | $3,124 | **$3,025** | $2,731 | $1,252 |
| Jul - Dec 22 2026 | 76 | $1,635 | $1,606 | $1,577 | **$1,517** | $1,343 | $1,179 |
| Only after Oct 16 2026 (never seen by the search) | 30 | $1,818 | $1,793 | $1,767 | **$1,713** | $1,559 | $1,163 |

By year, cheap / real fills: 2021 $293 / $215, 2022 $94 / -$175, 2023 $95 / -$342, 2024 $166 / -$218, 2025 $412 / $120, 2026 $2,381 / $2,227.
2021-25 had 25 losing months out of 51 and an 11-trade losing run, and its ten best trades made more than the whole period's profit.

| Member, cheap / real fills | 2021-25 | Jan-Jun 2026 | Jul - Dec 22 2026 | After Oct 16 (trades) |
|---|---|---|---|---|
| EMA | $183 / -$54 | $1,530 / $1,390 | $1,012 / $931 | $944 / $887 (15) |
| MACD | $131 / $28 | $1,657 / $1,603 | $306 / $265 | $625 / $577 (12) |
| S/R | $90 / $7 | $914 / $881 | $331 / $303 | $316 / $292 (9) |

(Members alone, so they do not add up to the account: it takes one trade at a time and two a day.)

## Why "unproven"
Rules for the word were fixed before the run. "Real" needed four things: beat the coin flips (yes), beat the fake markets (yes), make money at real fills in 2021-25 (**no**, -$95 a month), and a low end above $0 (**no**, -$353).
The fake markets with a search (below) make the 2021-25 pass weaker than it sounds.
"Not real" needed a failed fake-market test or an average at or below $0, and neither happened.

## What to expect
Formula fixed before the run: real fills, half-year blocks, Jan-Jun 2026 left out because the rules were picked on it.

| | Low (5%) | Middle | High (95%) | Chance of losing |
|---|---|---|---|---|
| Long-run average month | -$353 | **$147** | $647 | |
| One single month | -$2,807 | -$12 | $3,630 | 50% |
| Six months together | -$8,670 | $699 | $10,812 | 45% |

With perfect 1-tick fills the average month is $447 (-$14 to $908). **The gap, $300 a month, is only fill quality.**
Other ways to do the sum (checked afterwards) give -$10 to $364 at real fills, so "somewhere near zero to a few hundred" does not hang on my formula.

**On a Builder 25K at real fills** (bot's own sizing, 6 months, 2,000 made-up runs a row, your $63 price)

| | Passes the eval | One $63 buy reaches a first payout | That buy, to you after 6 months (average) | Funded account reaches a first payout | Funded account lost within 6 months |
|---|---|---|---|---|---|
| Every half-year equally likely (fits the honest number) | 37% | 20% | $121 | 36% | 66% |
| If markets are like 2021-25 | 21% | 3% | -$49 | 21% | 81% |
| If they stay like Jul - Dec 2026 | 86% | 71% | $712 | 89% | 10% |

So a $63 try pays for itself on average ($121), but about 4 in 5 tries pay nothing. The average comes from a few good runs, and in a market like 2021-25 each try loses about $49 of the $63.
Each run draws its days from one stretch of the market, so it assumes the mood does not change halfway. This table uses the published (shifted) price level.

## Is it luck?
**The pattern since July is probably not luck. The older years prove little, and six months cannot show how big the edge is.**
- **Fake markets with no pattern.** 200 copies of the real five years, each bar turned up or down by a coin, so the swings are the same but direction means nothing. ATLAS's own code ran on all of them (cheap fills).
  The real market beat all 200 in R a trade, in 2021-25 (+0.075R against -0.061R on average) and in Jul-Dec 2026 (+0.634R against -0.018R): p 0.005, the smallest 200 copies can show. After Oct 16: p 0.045.
  One member at a time it is weaker: 2021-25 p 0.09 EMA, 0.055 MACD, 0.065 S/R; Jul-Dec p 0.01, 0.15, 0.07.
- **Fake markets, with a rule search on each.** 100 fake markets, each searched the same way with a smaller list (8,448 settings instead of about 616,000).
  This is the fairer test, because ATLAS's settings were chosen for looking good. Average R a trade, cheap fills:

  | | ATLAS | Best settings found in fake markets, average | Chance by luck |
  |---|---|---|---|
  | 2021-25 | +0.075 | +0.048 | **0.11** |
  | Jan-Jun 2026 | +0.935 | +0.328 | 0.02 |
  | Jul - Dec 22 2026 | +0.634 | -0.019 | **0.01** |

  So 2021-25 is **no real support**: settings that had to look "not negative" there do nearly as well with no pattern at all. About a third of the Jan-Jun profit is what picking alone gives.
  Jul-Dec 2026 is where the evidence is. The settings were not picked on it, though Jul - Oct 16 was the check they had to pass. The full-size search would give luck more room than this.
- **Coin-flip side** (ATLAS without the "never against LIT" rule, cheap fills). Same trades, side by coin flip: 2021-25 beats 97% of flips (p 0.033), Jul-Dec 2026 beats 99.9% (p 0.001), after Oct 16 98% (p 0.020). Alone, only S/R is clear in 2021-25 (p 0.019; MACD 0.15, EMA 0.39).
- **Random day, same clock time.** 2021-25 p 0.013, Jul-Dec p 0.001, after Oct 16 p 0.035.
- **How hard was the search?** About 616,000 versions were tried. The best of that many worthless versions would score about t 4.5 by luck; the three picks scored 1.90 (EMA), 2.32 (MACD) and 3.50 (S/R) in Jan-Jun 2026. So the Jan-Jun result proves nothing by itself.
  Of the 52 MACD versions that looked as good in Jan-Jun, 2% of the profit was left in Jul-Oct.
- **Small changes.** 44 of 45 one-step changes to the numbers keep the member above zero in all three periods at cheap fills. The rules are not balanced on a knife edge. At real fills none of the 45 makes 2021-25 profitable.
- **S&P (ES), same rules.** -2.3R over 486 trades. The 2026 boom did not show there (-11.4R over 275 trades).

## What it hangs on: how much NQ moves (found afterwards, a lead and not a rule)
In 2021-25, when NQ moved over about 347 points a day on average in the 20 days before, ATLAS made +0.115R a trade at real fills (325 trades). Below that it lost 0.083R a trade (650 trades).
Shuffling the months gives p 0.02 for the account and 0.003 for MACD (4 looks). All 76 trades since July came in the busy kind. NQ now moves about 668 points a day.
Not a filter to add: earlier volatility filters were rejected, 2024's busy days lost, and 347 points is a smaller % move today than in 2022. It is a warning light: if NQ goes quiet, do not expect 2026's pace.

## Honest limits
1. Only 30 trades are truly unseen. To tell ATLAS from zero at real fills takes about 88 more trades (6 to 7 months) if it keeps July's pace, 350 at half of it, 1,398 at a quarter.
2. 2021-25 was also used in the search ("not negative there"), so it is not clean either.
3. "8 ticks in" comes from 29 live fills. Every tick saved on entry was worth about $50 a month in 2021-25.
4. The full 616,000-version search could not be repeated on fake markets; 100 of a planned 120 smaller ones were done in time.
5. Tries counted: 75 wobble, price-level and drop-a-member rows, plus 4 looks at volatility. No rule was picked or changed. Dropping any one member is not better in every period.
6. Past best six months before 2026: +$8,762, then -$4,717 in the next six.

## Checks that the test itself is right
1,439 of 1,439 member trades match the bot's own list with 0 point differences; the account total is $37,905 against $37,906 published. 90 of 90 trades were found again with the future cut off, so nothing looks ahead.
The tables use the true price level for the VIX target, as the live bot does (the published list uses the shifted price: $198 instead of $252 a month in 2021-25).

Files: `PREREG.md` (rules, before the run), `*.py`, `*.json`. Test: `tests/test_w26_s_truth.py`. Nothing live was changed.
