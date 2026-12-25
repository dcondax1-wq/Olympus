# Flow base, lane k-options: dealers and forced flow - RESULT

**In plain words:** The big forced trades are real (dealers hedging options, leveraged funds resetting at the close, balanced funds rebalancing), but knowing about them does not give us
a trade on NQ. We wrote down six new questions before looking and tested them on 2021-26. One is a clear yes: when dealer gamma is low, NQ's day is bigger. But VIX and the
last few days' ranges already say almost all of that; gamma improves the forecast by 0.3 points a day, about $0.60 on one micro. None of the four trading rules passes. The best
one (go against stocks after a run, because balanced funds must sell) made $15,943 on one MNQ in five years with an $8,379 drawdown, which would break a 50K evaluation, and it lost on
ES. In dollars: no new strategy, no gamma subscription to buy, and no change to LIT or ATLAS.

## The six questions
Rules registered in PREREG.md, commit 61f45e5c, before any run. p is two-sided; Holm corrects over the six.

| id | question | answer | number | p / Holm |
|---|---|---|---|---|
| Q1 | Does gamma add to VIX and recent ranges for today's range? | Yes, but too little to use | squared error -0.99% on 1,018 unseen days; mean error 93.6 -> 93.3 points. By period: 2021-25 -1.6%, 2026 H1 **+2.0% (worse)**, Jul-Oct16 **+2.6% (worse)**, fresh -3.6% | 0.0015 / 0.009 |
| Q2 | Does gamma decide follow-through or give-back, and at which half hour? | No, at no half hour | interaction +0.005 (smallest visible 0.044); 12 half hours, best corrected p 0.79 | 0.73 / 0.73 |
| Q3 | Is the closing push given back next session? | Not provable | -8.0 bp per sd (smallest visible 15.7) | 0.16 / 0.49 |
| Q4 | Do 60/40 funds' trades predict the next session? | Closest, not proven | -8.4 bp per sd (smallest visible 13.1; paper: about -16 on the S&P) | 0.07 / 0.36 |
| Q5 | Up into monthly settlement, back by noon? | Not provable | 62 expiries: overnight -0.7 bp, 09:30-12:00 -15.9 bp (other Fridays -2.6 / +2.4); smallest visible gap 50 bp | 0.24 / 0.49 |
| Q6 | Does NQ keep going when trend funds' averages flip? | No; it leans the other way | -6.0 bp per sd (smallest visible 10.9) | 0.12 / 0.49 |

"Not provable" is not "false": five years cannot see effects of the published size in Q3-Q5.

## The four rules (1 MNQ, stop 1 x ATR14, $1.90 + 1 tick a fill): 0 of 4 pass CG-1
| rule | trades | 2021-25 | 2026 H1 | Jul1-Oct16 | fresh to Dec 23 | PF | max drawdown | placebo side / time | ES (1 MES) | fails on |
|---|---|---|---|---|---|---|---|---|---|---|
| R3 fade the closing push | 244 | +$3,023 | -$1,701 | -$1,659 | +$1,018 | 1.01 | $7,112 | 0.46 / 0.19 | +$357 | periods, placebo, DSR, best month |
| R4 60/40 rebalancing | 699 | +$9,857 | +$217 | +$5,174 | +$694 | 1.14 | $8,379 | 0.065 / 0.005 | -$1,566 | placebo side, DSR 0.90, ES |
| R5 expiry morning | 124 | +$2,766 | -$264 | -$627 | -$164 | 1.12 | $2,792 | 0.29 / 0.25 | +$8 | periods, placebo, DSR, best month |
| R6 moving-average flips | 236 | -$2,754 | -$3,428 | +$1,056 | -$4,525 | 0.80 | $11,748 | 0.91 / 0.93 | -$1,099 | all six |

R4 after the fact (addendum A, registered after the main run and before its own): with the last 1 and 5 days' S&P moves in the same regression, the signal's t goes from -1.80 to -0.03. We cannot tell it apart
from ordinary short-term reversal. The stop averages $724-$841 on one micro, three times our $250 risk, so none of these fits a small account anyway.

## When in the day it hits NQ
| time (ET) | flow | what we know |
|---|---|---|
| 09:30, third Friday | a.m. settlement of monthly index options | S&P opened 18 bp high 2003-21, given back by about noon; NQ 14 bp in the paper, not visible in our 62 |
| all day | dealer gamma | changes the SIZE of moves, not their direction or follow-through |
| 14:30-16:00 | low-gamma days are most stretched here | 15:00 half hour 45% bigger than on high-gamma days after scaling by VIX (09:30: 20%). Described, not tested |
| 15:30-16:00 | leveraged funds reset, dealers hedge | a 3x fund trades 6% of assets per 1% move: TQQQ about $2.2bn. Everyone knows it; going with it lost here (s-tod T5, s-momentum M4) |
| after the close, next 1-10 days | balanced funds rebalance | about 16 bp per sd on the S&P (1997-2023); not proven on NQ |

## Proven, open, story
- **Solid outside our data:** the leveraged-fund formula; closing momentum on short-gamma days (futures, 1974-2020); the S&P expiry bump; next-day rebalancing pressure; the shrinking index-add effect.
- **Weak or contested:** 0DTE options as a cause of big moves. Cboe puts average dealer hedging at 0.04-0.17% of S&P futures liquidity, and one study finds slightly lower volatility. Cboe sells these options.
- **Story until shown:** charm and vanna by the hour, call and put walls, "CTA trigger levels", buyback blackouts. We found no peer-reviewed record for them as NQ signals, in a short search.

## What we can see for free
- Daily S&P gamma (SqueezeMetrics file, already in `data/GEX_1d.csv`): works, back to 2011.
- S&P / QQQ gamma walls and flip on vendor pages: delayed, no history, no NDX page found. Reading only.
- Cboe delayed option chains: refused this machine (403) for NDX, SPX and QQQ. Not worked around.
- Not free, so not tested: gamma by strike through the day.

## Method and limits
- 36 looks: 6 questions, 12 half hours, 12 rule versions, 4 ES runs, 2 post-hoc controls. All shown in `results.json`, `addendum_a.json`.
- Look-ahead: 25 random days rebuilt from data cut off the day before (gamma, 60/40 and trend signals): 0 of 75 values differ.
- Gamma is the S&P's, not the Nasdaq-100's. Q4 sets bond returns to zero. Q2 starts in autumn 2022 because VIX needs a year of history first. ES starts 2025-04-14, so its test is weak.
- Read in full or large part: the settlement, rebalancing and hedging-demand papers (key sections), Cboe, the Fed paper. Others are marked abstract only or second hand in `findings.jsonl`.

## My calls
Four new trading rules, not six, because Q1 and Q2 ask about size and shape. One micro always, since the stop is wider than $250. No follow-up on R4: its control failed.

Re-run: `python -X utf8 research/flowbase/k-options/run.py` (14 s), `--smoke` (6 s); `python -X utf8 research/flowbase/k-options/addendum_a.py`.
