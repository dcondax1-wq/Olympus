# Data: what to get, what to skip (captain, from lane k-data, 2026-12-25)

**In plain words:** buy nothing. The best new data is free. One free file needs the owner's yes first, because nobody states where it came from.
Full list of 25 sources with prices and checks: `research/flowbase/k-data/RESULT.md`. This page claims no profit; it saves money and kills bad ideas on paper.

## In order of value
| # | Get | What it gives us | Cost | Who | $ meaning |
|---|---|---|---|---|---|
| 1 | Our own PC's recordings (finish EXPORT_ALL) | real buy and sell volume, our own feed, about 160 sessions we have not looked at | $0 | owner, one step at the PC | throws out bad rules before they meet a $91.80 eval |
| 2 | NinjaTrader Market Replay, NQ and ES | trades and order book for about the last 90 days. By forum answers it drops the oldest day daily, not confirmed | $0 | owner at the PC | the only free NQ book over weeks |
| 3 | Free NQ and ES 1-minute bars, 2016-05 to 2026-10 (Syncster, Hugging Face) | 5 NQ years (2016-21) that no rule of ours has seen; 2021-26 closes match ours within a tick 94-98% | $0 | **needs the owner's yes** | a fresh lie detector for price-only rules |
| 4 | Same source: 13 months of NQ trades | 194 full sessions before our own sample. The side is missing; rebuilt it agrees on 82% of 5-minute bars | $0 | **needs the owner's yes** | a first throw-out round; too rough for footprint cells |
| 5 | tickstream free sample, Feb and Mar 2025 | two months of NQ trades, volume 99.8% of ours, clear personal-use terms; its side is inferred | $0 | **needs the owner's yes** | small second check |
| 6 | Fund assets each evening (TQQQ, SQQQ) | how much leveraged funds must buy or sell near 16:00 | $0 | Claude | background only: 0 of 4 options and closing rules passed |

## Why no. 3 to 5 need a yes
CLAUDE.md allows only TradingView exports and NinjaTrader bars for futures. No. 3 and 4 also state no origin and no license text. If he says yes:
private use only, never committed, frozen rules run once, used to **reject**, and any pass confirmed on our own data.
No. 3 cannot judge order flow rules (bars only). No. 4 has 61 bad sessions of 278, listed in `k-data/fresh_days.json`.

## What more data can and cannot do
The year on the PC has about 265 sessions. A rule with a true profit factor of 1.3 needs 384 or more to be told from luck, most need 570 and up
(`d-nqflow/RESULT.md`). So a year can throw rules out, not crown one. No. 4 overlaps the PC's year, so the two do not add up to two years.

## Do not buy
| Offer | Price | Why not |
|---|---|---|
| ticksstart NQ order book | $300 now, $1,199 later | names no source and no CME license; helps with queue position, and we trade seconds or slower. d-nqbook found no book signal that pays |
| Databento monthly plan | $199 a month | the free $125 credit comes first, and only for one precise question |
| Funds' vendors (algoseek and similar) | $1,500 a month and up | not for our size |

If he ever wants to pay: Sierra Chart, one month from $26, documents NQ trades with buy and sell volume since 2011. Ask them about export first.

## Free and worth recording from now on
Every fill of our own bots with bid and ask at that moment: the only true record of what trading costs us (bot code, so the lead decides).
