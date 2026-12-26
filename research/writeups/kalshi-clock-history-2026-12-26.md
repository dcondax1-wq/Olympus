---
title: Gold/silver clock against a year of real prices (2026-12-26): UNCLEAR, much weaker before August; stays on paper
family: kalshi
date: 2026-12-26
status: finding. Rule written first. 4:45 PM leg won 54.7% on 158 days the idea never saw (the rule asked for 57%); 5:15 AM gold down won 61.4%. No live change.
---

# Did the gold/silver clock work before we found it?

## In plain words
- The clock was found on Kalshi's own windows from Aug 3 to Nov 18, 2026. Nobody had looked at gold and silver themselves before that.
- **4:45 PM, gold and silver up (most of the paper profit): 54.7% before August, 75.3% on the days it was found, 76.1% since.** At the newest
  Kalshi prices it needs 54.7% just to break even, so before August it would have made $0. It either woke up in August or it will fade back.
- **5:15 AM, gold down: 61.4% before August.** Of all 96 quarter hours in the day it was the one where gold fell most often, on days the idea never saw.
- **Other times of day do not carry over.** 8 other windows looked good before August. Afterwards they won 51.5% of 800.
- **Verdict by the rule written first: UNCLEAR.** Paper only. Nothing changes in the bot.

## Numbers
| Won, both legs of a time counted together | Before Aug 3 (never seen) | Aug 3 - Nov 18 (found here) | Nov 19 - Dec 23 |
|---|---|---|---|
| 4:45 PM gold + silver up | 54.7% (48.0 to 61.4), 158 days | 75.3%, 77 days | 76.1% (60.9 to 89.1), 23 days |
| 5:15 AM gold down | 61.4% (53.8 to 69.0), 158 days | 71.4%, 77 days | 56.5% (34.8 to 78.3), 23 days |

Fair estimate for each (unseen days before and after put together): 4:45 PM 57.5%, 5:15 AM 60.8%. Kalshi's price plus fee on the newest 15 days
(to Dec 18) needs 54.7% and 56.4%. That leaves 3 to 4 cents a bet before any slippage: about $2 a week at $2.50 a bet, inside the noise.

## What was checked
- Prices: Binance gold and silver perpetuals, 1-minute bars, Dec 11 2025 to Dec 25 2026 (free public archive). Not the index Kalshi settles on,
  but the direction matched Kalshi's own result on 90 of 99, 90 of 99 and 93 of 97 windows.
- Older years: tokenised gold (PAXG) 2021-2025 showed no edge at either time (45 to 57% and 43 to 54% a year), but a fifth of its windows did not move at
  all, so it is weak evidence.
- Not checked: what Kalshi would have charged before August (the markets have no tape in this repo before Aug 3).

## What to do with it
1. Keep both times on paper, equal weight. Do not raise the stake because 4:45 PM looks better: that lead is mostly from the days it was found.
2. Stop line stays: under 58% won over 60 bets, or a price over 58c.
3. Do not search for more times of day on this data. That was tried here and does not hold.

Rule: `research/kalshi_clock_history/RULE.md`. Run: `python -X utf8 research/kalshi_clock_history/run.py <empty folder>` (20 seconds). Numbers: `results.json`.
