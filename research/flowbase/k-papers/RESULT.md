# k-papers: what science says about order flow

**In plain words.** We went through 146 papers (142 new to us). They agree on one thing: order flow tells you very well what price is doing **right now**, and almost nothing about what it does
after the second or so we need to act. In the S&P future a burst of buying is in the price within about one second. A round trip costs us $2.90 a micro at best; the average burst of
flow is worth about $2.70, and it is gone before our order arrives. So there is no paper that hands us a flow signal at our speed. What is left for a small, slow trader is less exciting
and still worth money: do not overpay for fills, do not have orders waiting in the seconds before news, use flow to judge **how big** a move will be and not which way, and hold longer.
**The best money lead is not order flow at all:** a 2026 paper reports $10.26 a day per micro after costs (about $215 a month) from a simple "price left its normal zone for this hour" rule on NQ, positive in
all seven years (two of them barely). That number is the author's own backtest, the bad-case drawdown is $3,406 per micro, and the same idea lost money on the S&P fund in the last year measured. It needs our own test on
months the author never saw. **Nothing here changes LIT or ATLAS today.**

Tests run on NQ in this lane: **0**. This is reading, not proof.

## The 10 strongest effects, ranked by what is left for us (1 to 5 seconds, 1 to 40 micros)

At NQ 28,075 one basis point is $5.61 on a micro. Our cheapest round trip ($1.90 fees and one tick on each fill) is $2.90, or 0.52 basis points. "Left for us" is our judgment, the numbers are the papers'.

| # | effect | how strong in the papers | what is left for us | grade |
|---|---|---|---|---|
| 1 | **Fills cost more than they look.** A limit order fills mostly when price is about to go through it | -0.45 tick after a fill (Treasury future); -0.78 to -1.16 bp one second later at the back of the queue (live Bitcoin orders) | A saving, every trade. One tick saved on one fill is $0.50 a micro, $20 on 40 micros. First step is an honest NQ measurement (lane d-fills) | B |
| 2 | **Noise-band trend on NQ**, minutes to hours, not a flow signal | +$10.26 a day per micro net, Sharpe 1.14, 2020 to Jul 2026, in-sample. On SPY: Sharpe 1.28 for 15 months after publication, then -0.46 | The best net-of-cost NQ result we found. Our own 2026-10-26 test of the family was positive too (PF 1.24 in 2021-25, 1.52 in 2026) but with drawdowns prop rules punish | B, not proven |
| 3 | **How big the next move is** (orderly tape, book stress, time of day) | next 5 minutes 2.89 times bigger when the tape turns orderly, direction 45% right (SPY, only 36 days); stress 10 minutes ahead r2 0.75 | Stop and size help, no entries. k-options found gamma adds only about $0.60 a day on top of VIX, so the bar is high | C |
| 4 | **The book empties before news** | last 10 seconds: spread +5.3%, best size -8.7% (ES, 78 releases) | Avoid it: no market order or stop placement in those seconds. A saving on a few days a month | B |
| 5 | **Pull the limit order when the book leans against it** | saves up to 0.21 bp, on 10 of 12 stocks; delay eats most of it | At most $1.20 a micro per limit order, likely much less at our speed | C |
| 6 | **Stops push price through levels** | +0.7 bp in the 15 minutes after a round number breaks (FX, 1990s) | About $4 a micro before $2.90 of cost. Too thin alone; useful to understand sweeps (lane b-stops) | C |
| 7 | **Quarter-hour robots** | +0.51 bp a trade before costs, 56.6% right (crypto) | $2.90 against $2.90 of cost: zero, unless NQ is stronger. Cheap to test once | C |
| 8 | **The last half hour follows the day** when dealers are short gamma | NQ t 7.97 up to 2020 | Nothing: it failed on our NQ data since 2021, here and in k-options | B then, dead now |
| 9 | **Order flow and book imbalance give direction** | the strongest effect in the whole field: 65% of the same-10-second move | Nothing: minute-ahead forecasts are worse than guessing (r2 below zero; the authors show a profit only before costs), and d-nqbook measured the NQ version at $0.11 a micro, 80% gone in 0.1 second | B, not for us |
| 10 | **Speed races and deep book models** (ES against NQ, neural nets) | six firms win over 80% of races that last millionths of a second; all 15 tested AI models got much worse on new data | Nothing | B, not for us |

## Do effects die? Yes, and here is how fast

| effect | then | now |
|---|---|---|
| any published stock effect (97 of them) | 100% | 74% on new data, 42% after publication |
| S&P 500 inclusion jump | 7.6% in the 1990s | 0.8% in the last decade |
| fast trend, 5 days, about 100 futures | Sharpe 0.84 | 0.12 after 2009 |
| rise at 2 to 3 am in ES and NQ | about 3.7% a year (ES) | about zero since 2021 |
| rise before Fed decisions | large to 2011 | about zero after 2015 |
| machine learning on US stocks, intraday | profitable to 2009 | never after (tested to 2017) |
| time for flow to be absorbed | 5 to 60 minutes (around 2000, stocks) | about 1 second (ES) |

**Rule to use from now on:** cut a paper's number by 58%, then take off our cost. If nothing is left, do not test it. For the noise-band rule that means planning on about $4 a day per micro, not $10 (that number already has costs in).

## Where the papers disagree with what is taught

- A big number in the book at a round price does not hold price in 2025 stock data. d-nqbook sees the same extra size on NQ (3.6 times at 00).
- The ICT accumulation-manipulation-distribution day on NQ only repeats the daily trend: 62-71% right with it, 25-30% against it.
- 14 families of 5-minute MNQ rules, 0 pass. 225 opening-range versions on nine futures, 0 pass. AI forecasting models, 0 of 160 cells. This matches our own rejected list.
- VPIN adds nothing once you know volume and volatility.

## Prop accounts: one paper to take seriously, carefully

A 2026 simulation sent coin-flip trades of 8 micros through a $50K prop account: +$1,490 an account on average, because the most you can lose is the fee. 39.7% of accounts still lost money, the two halves of the data differ a lot,
and it is another firm's rules. The lesson is that rules and fees can be worth more than a small edge. It is worth one run with our own firm's rules before anyone believes it.

## What we would test next, in order

1. The noise-band rule of Chuk 2026 on Aug to Dec 2026 NQ bars, which the author never saw. One rule, no tuning, one try. **We only have the abstract, not the exact rule** (SSRN refuses robots). Either a person
   downloads the free PDF, or we use the version we already tested on 2026-10-26 (`research/writeups/diversifier-search.md`), for which only the bars after that date are new.
2. Drift after a limit fill on NQ, split by which way the book leans (d-fills has started on fills).
3. Orderly tape against the size of the next 5 minutes, only counted if it beats VIX plus time of day.
4. First ten seconds of each quarter hour on NQ. Expected answer: too small.

## How this was made

- Table: [PAPERS.md](PAPERS.md), every paper with claim, market, horizon, size after costs, fade, can we test it, link. Facts for the knowledge base: `findings.jsonl` (51). It extends `research/orderflow/LITERATURE.md`, which is left untouched because the merge check only accepts files in this folder; it needs one pointer line there.
- Search: arXiv listings, OpenAlex and Crossref for journals, author and central-bank pages for full texts. Sites that refused us (SSRN, NBER) were not used; those papers rest on public abstracts.
- **38 papers were opened as full text and read where the numbers are, 105 are abstract only, 3 are title only.** Titles, authors and years of 142 were checked again by script against arXiv or Crossref; the other four come from their publisher or library page.
- Weak spots: many 2026 papers are not peer reviewed. Several key NQ papers (Chuk, Pascual, Fetna, Youngblood) are abstract only. The ranking is judgment. The dollar figures turn basis points from other markets into NQ dollars to show scale; they are not NQ results.
- Rerun: `python -X utf8 research/flowbase/k-papers/build.py` (about a second; `--smoke` checks and writes nothing).
