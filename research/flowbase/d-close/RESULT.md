# d-close: what the opening and closing auctions tell us (final, Fri 2026-12-25)

**In plain words.** Every day at 15:50:00 New York time Nasdaq publishes how many shares still need a buyer or a seller at the close. The number is real: QQQ jumped
the way it pointed on 11 of 11 days, and the jump was over in one second. Six seconds later nothing we can measure was left. If NQ moves like QQQ, that second is worth
about $20 on one MNQ, and it goes to machines, not to us. The rule built on our own NQ history (go with the 15:50 bar) makes $3.17 a micro and costs $2.90, so it is
worth nothing. **What we do:** no trade from the auctions, no market order in the seconds around 15:50:00 and 15:55:00, and no $15 a month for the data feed.

## Numbers
11 full Nasdaq days: 2025-11-28 (half day), 12-08, 09, 10, 11, 12, 16, 17, 18, 2026-05-15, 05-18; plus 2022-05-09 (imbalance only, used for the NQ tests: n 12).
2026-06-12 did not finish downloading in time and is left out. 8 days had a buy imbalance at 15:50, 3 a sell. 1 bp = 0.01%.

| QQQ, first second, signed by the imbalance | 15:45:00 (normal) | **15:50:00** | 15:55:00 |
|---|---|---|---|
| move | +0.2 bp | **+4.0 bp** | +1.5 bp |
| right way | 7 of 11 | **11 of 11** (p 0.001) | 8 of 11 |
| after paying the spread | -0.1 | +3.5 | +1.2 |
| shares in that second (median) | 1,362 | 18,051 | 19,664 |

| what a person or our bot could get (BIG15 imbalance) | mean | right | p |
|---|---|---|---|
| QQQ 15:50:06 -> 15:55:00 | -0.2 bp | 5 of 11 | 0.92 |
| QQQ 15:50:06 -> 15:59:50 | +2.4 bp | 6 of 11 | 0.64 |
| QQQ 15:55:06 -> 15:59:50 | -0.7 bp | 6 of 11 | 0.82 |
| QQQ after the cross, 16:00:05 -> 16:04:55 | -0.2 bp | 6 of 11 | 0.95 |
| NQ 15:55 -> 16:00 | -0.2 bp | 8 of 12 | 0.96 |
| QQQ 09:28:06 -> 09:29:55 | +0.9 bp | 6 of 11 | 0.64 |
| NQ 09:30 -> 09:35 | +3.6 bp | 8 of 12 | 0.40 |
| NQ 09:30 -> 09:45 | +11.0 bp | 8 of 12 | 0.18 |

These are "not shown", not "disproved": 11 days with a daily spread of 17 bp can only see an average of about 15 bp. Leaving out the half day changes no verdict.
The jump is a price change, not a fill we could have had: the direction is only known when the message arrives.

**Size and timing (15 biggest names, median day).** Imbalance $1.8B at 15:50, $0.9B at 15:55, $0.15B just before the cross. Only 41% of stocks with a $1M+ imbalance
at 15:50 still show the same side at the end (flat counts as not the same). The closing cross is 37% of a big name's Nasdaq volume, the opening cross about 3%.
The opening imbalance is published from 09:25:00 and shrinks from $195M to $42M by 09:28. Monthly expiry is the exception: $2.7B on 2026-05-15.

**NQ 5m, 2021-10 to 2026-12, 1 MNQ, $2.90 a round trip, about 1,280 days.** All rejected; none is positive in all three required periods.

| rule | before costs | net 2021-25 | 2026 H1 | Jul 1 - Oct 16 | since Oct 17 |
|---|---|---|---|---|---|
| N1 go with the 15:50 bar, 15:55-16:00 | +$3.17 (p 0.03; 2026 alone 0.39) | -$35 | +$184 | +$311 | -$114 |
| N2 the same, big bars only | +$1.84 | -$331 | +$96 | +$151 | -$361 |
| N3 fade 15:50-16:00 after the close | -$2.24 | -$6,509 | -$1,273 | -$197 | +$1,378 |
| N4 the same, big moves only | -$4.16 | -$2,668 | -$1,271 | -$613 | +$1,613 |
| N5 with the 09:25 bar, 09:30-09:35 | +$1.65 | -$3,437 | +$898 | -$684 | +$1,626 |
| N6 the same to 09:45 | -$0.96 | -$7,186 | +$711 | -$615 | +$2,148 |

The gains since mid-October in N3-N6 are 29 to 45 trades after years of losses. z-skeptic's separate look at NQ 1-minute bars (`check_d_close_1550.py` on its branch; 247 days of 2026, rerun here with the same
result): the 15:50 minute moves 6.5 bp against 2.4 before it; entering at 15:51 gives -$5.17 a micro to 15:55 and +$0.34 to 16:00.

## How many days for a verdict
80% power, NQ's 2026 spread, 15:55-16:00: about **230 days** if the edge is 5x our cost ($14.50 a MNQ), **1,420 days** if 2x, 5,700 if it only equals the cost.

## Can we see it live, and what would $15 a month buy?
Nasdaq says the imbalance data is "available by subscription only"; TotalView lists at $15 a month for a non-professional (2026 price list; a broker may add a fee). It would
show every stock's imbalance as it is published. It would not make us faster than the one second in which the move happens. Not recommended: nothing survives costs at
our speed. Free: a news account posts the Nasdaq 100 total on X 55-58 s after 15:50 on three days checked, over 3 minutes on a fourth (timestamps of posts found by web search).

## What was started and stopped
A long history of those free posts was being collected from the account's public Telegram pages until I read Telegram's terms, which forbid scraping. Stopped, all posts deleted,
code removed, nothing joined to a price. **15 tests not run**, and no claim here uses those posts.

## Method and limits
`PREREG.md` came first (7620568b). `fetch.sh` + `itch_auction.cpp` stream a day and keep only imbalances, crosses and a per-second book of QQQ and 15 names; `auctions.py` runs the
tests, `nq_rules.py` the NQ rules, `report.py` writes `tests.csv` and `findings.jsonl`. Checked: our mid one second before the 2025-11-28 close matches the official closing price of QQQ,
NVDA and TSLA within 8 cents; the May files match NQ's 5-minute path of those dates. 43 tests run: 30 direction (3 of them repeats: ALL gave the same sides as BIG15, marked in tests.csv), 4 stock panels, 6 NQ rules,
3 on the jump (added after the first look, so descriptive). Exact sign-flip p by day.
Limits: 11 days, 9 of them in 3 weeks; Nasdaq's own auctions only, not NYSE's; one-second data, so "one second" is an upper limit. One download broke off and was at first
marked complete; it was caught before use, thrown away and loaded again.
