# Mean reversion on NQ: nothing here is good enough to trade (night of 2026-12-28)

**In one line:** the best of 119 versions, buying NQ after a weak close, made +$191 a month in 2021-25 and +$553 in 2026 on 1 MNQ, but one trade a week, and without its 10 best trades it loses. It fails the test I wrote before looking at it. Picks: **0**.

All numbers: 1 MNQ, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse. NQ Oct 2021 - Dec 23 2026. Rules were fixed first (`PREREG.md`, commit 004bc7d6).

## What was tested
**Main question: buy the dip, ten published rules together, no picking between them.** Long 1 MNQ from 18:00 to 15:55 ET on every day any rule says so. **Answer: NO.** It lost $7,535 in Jul-Dec 2026, and the same number of random days does as well 29 times in 100.

| 1 MNQ | trades a week | win % | PF 2021-25 / 2026 | $ 2021-25 (a month) | Jan-Jun 2026 | Jul-Dec 2026 | worst drop | losing months | $ at worst fills, all | 50K pass in a year (no edge), days |
|---|---|---|---|---|---|---|---|---|---|---|
| **All ten dip rules (main test)** | 2.1 | 53 | 1.15 / 0.98 | +10,690 (+207) | +6,373 | -7,535 | -11,801 | 23 of 63 | +8,400 | 27% (22%), 46 |
| **Weak close alone (IBS < 0.2)** | 0.9 | 52 | 1.28 / 1.62 | +9,876 (+191) | +2,697 | +3,967 | -4,549 | 22 of 60 | +16,039 | 38% (21%), 84 |
| Connors RSI(2) < 10 | 0.55 | 54 | 1.20 / 1.34 | +3,463 (+67) | +2,377 | +1,366 | -3,481 | 11 of 31 | +6,912 | - |
| Double 7s | 1.5 | 53 | 1.09 / 0.94 | +3,888 (+75) | +5,882 | -8,682 | -11,507 | 18 of 43 | +282 | - |
| Long every day (yardstick) | 5.0 | 52 | 1.03 / 1.05 | +4,781 (+93) | +11,034 | -7,327 | -14,123 | 27 of 63 | +5,815 | - |
| Gap fade to yesterday's close | 2.0 | 49 | 0.89 / 0.84 | -2,482 (-48) | -1,242 | +88 | -5,355 | 37 of 63 | -4,958 | 0% (1%) |
| Gap fade, half way | 2.0 | 60 | 0.72 / 0.66 | -4,733 (-92) | -1,372 | -512 | -7,062 | 41 of 63 | -7,880 | 0% (0%) |
| VWAP 2-sigma fade | 4.1 | 22 | 0.81 / 0.93 | -5,353 (-104) | -713 | +7 | -7,634 | 39 of 63 | -9,096 | 0% (2%) |
| VWAP band, back inside | 4.7 | 36 | 0.82 / 0.91 | -4,714 (-91) | -1,723 | +815 | -7,533 | 46 of 63 | -8,885 | 0% (1%) |
| Dalton 80% rule | 1.0 | 56 | 0.93 / 0.48 | -983 (-19) | -295 | -2,058 | -4,557 | 38 of 63 | -3,893 | 0% (1%) |
| Overnight high / low fade | 3.1 | 39 | 0.94 / 0.84 | -1,861 (-36) | +1,018 | -3,128 | -4,923 | 32 of 63 | -6,125 | 3% (7%) |
| Prior-day high / low fade | 2.7 | 31 | 0.96 / 0.59 | -1,080 (-21) | -2,341 | -2,614 | -6,213 | 34 of 63 | -7,968 | 1% (5%) |

Pass % = a fresh Builder 50K, 5,000 one-year paths; in brackets the same trades with their average taken out, so the gap is the edge.

## Why it does not work, and what NQ really does
1. **Fading inside the day has nothing in it, even before costs.** In 2021-25 the seven fades averaged between -3.0 and +1.5 points a trade before costs; a trade costs 2.2 points. None beats random entries on the same days (p 0.38 to 0.98). With my own entry times and the side picked by a coin, one of the seven does better than the coin (VWAP band, back inside, p 0.04) and still loses $5,622; the other six do not (p 0.37 to 0.82). Better fills or tighter settings cannot fix that; 14 of the 17 neighbour settings also lose in 2021-25 (the other three make at most $1,045 in total).
2. **Inside the day NQ leans toward carrying on.** After a bigger-than-usual two-hour drop it fell another 14 points on average over the next two hours in 2021-25 (424 cases, t 3.1). Same direction in both halves of 2026, too few cases there to prove it. This is one of 144 cells looked at, so a hint, not a rule. It fits the noise-area trade, which goes with the move.
3. **Giving back shows up over days, mostly after drops.** Weak days tend to be followed by a bounce; after strong days there is no reliable fall. Shorting strong closes lost $6,992.

## The nearest miss, looked at harder (after the fact, so it could only ever have become a paper lead)
**Exact rule:** at 16:00 ET take the day's 09:30-16:00 high, low and close. If (close - low) / (high - low) is under 0.20, buy 1 MNQ at 18:00 ET, sell at 15:55 ET the next day. No stop. Trades: `trades_IBS_M.csv`.

| Check | Result | |
|---|---|---|
| Is the best of ten rules this good by luck? | 26 times in 100 (limit was 15) | FAIL |
| Without its 10 best of 251 trades | -$1,595 | FAIL |
| Years 2022 / 23 / 24 / 25 / 26 | -$4 / +1,811 / +95 / +7,200 / +6,664 | 4 of 5, passes |
| 5 minutes late / 1 hour late | +$16,461 / +$14,569 | passes |
| ES, Apr 2025 on, 1 MES | +$2,445, 62 trades, loses Jan-Jun 2026 | thin |
| Threshold 0.10 / 0.15 / 0.20 / 0.25 / 0.30 | all five make money in all three periods | good sign |
| Worst single trade | -$2,941 on 1 MNQ: more than a whole 50K drawdown | not fit for an eval as it is |

**Beside the noise-area trade on one 50K:** they are almost unrelated (0.06) and together make more ($531 a month against $271), but the pass rate **drops from 60% to 47%**, because one bad IBS night is about nine times the worst noise-area trade. Do not add it.
**Outside evidence:** a [13-year follow-up on 15 ETFs](https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/) (threshold 0.10, no costs) finds the buy side alive and the short side weak, the same shape as here.
RSI(2) on QQQ [beat random dip days only slightly](https://github.com/ripbacktest/ripbacktest-tests): +0.49% against +0.35% a trade.
**What it would take:** about 580 trades to prove an edge this size; it makes 47 a year, so about 12 years. A paper log cannot settle it. Longer futures history could: NQ and ES daily bars back to 2000, if he can export them from TradingView.

## Which rules MFFU allows
| Rule | On MFFU? |
|---|---|
| RSI(2), Double 7s, and the other dip rules as the books write them (held for days) | **No.** MFFU closes everything at 16:10 ET. RSI(2) that way: 42 trades in 5 years, +$12,323, PF 3.35 in 2021-25, worst open loss $3,214. Only for a personal account, and too few trades to trust |
| Any dip rule from 18:00 to 15:55 (the table above) | Yes on Builder. **Not on a funded Rapid** on CPI, jobs and Fed days: it must be flat around the news |
| All seven fades | Allowed (flat by 15:55), but they lose |

## Limits
- 2021-25 and 2026 had both been looked at before tonight for most of these rules. None of this is fresh proof.
- The rules with a 200-day average start in Aug 2022. ES has data only from Apr 2025.
- Four of the ten dip rules (3-day high/low, %b, TPS, cumulative RSI) are written from memory of the Connors books; the page meant to confirm them was gone.
- The older gap tests here measured the gap against back-adjusted prices, up to a third too high in 2022. Fixed here; the answer is the same.
- The 1-minute rerun of the 80% rule over five years is still not possible: 1-minute data starts Dec 2025.
- `data/GEX_1d.csv` holds S&P 500 closes from 2011 that could test RSI(2) and Double 7s on ten unseen years. Not used: the rule is futures data only. Owner's call.

**Checks on the code (`verify.py`):** no signal changes when later data is removed (0 of 40); the three fades compared against the repo's simulator match within $1 on at least 98.9% of trades; IBS recounted from the raw file with separate code gives the same dollars; noise27 reproduced exactly (1,449 trades, +$17,264).
**Audit lane's data traps:** gap % already used the prices really traded, daily bars were built from the 5m file, 5m fills in both periods, `load_ltf` not used, costs as in the brief.
**Versions tried: 119** (93 dip rules, 24 fades, 2 relatives). Rerun: `python -X utf8 research/night1228/meanrev/run_all.py`.

## Line for docs/TESTED_AND_REJECTED.md (for the lead to add, so eight lanes do not collide in one file)
- 2026-12-28 NIGHT meanrev, textbook mean reversion at 1 MNQ and real fills (`research/night1228/meanrev/`, PREREG 004bc7d6 + addendum 1, 119 versions; net $ 2021-25 / 2026 H1 / H2): ten published dip rules together, 18:00-15:55: +10,690 / +6,373 / -7,535, random days as good p 0.29, NO. IBS < 0.2 alone +9,876 / +2,697 / +3,967, best-of-ten luck p 0.26, without its 10 best trades -1,595, and it cuts the noise-area 50K pass rate 60% -> 47%, NO. Fades of the gap, half gap, VWAP 2 SD (both forms), 80% rule, overnight and prior-day high / low: all lose in 2021-25, -3.0 to +1.5 points a trade before a 2.2-point cost, p 0.38-0.98 against random entries, 0.04-0.82 against a coin-flip side. Do not redo without NQ / ES daily history before 2021.
