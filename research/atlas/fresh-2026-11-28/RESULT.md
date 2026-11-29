# ATLAS fresh replay Oct 14 - Nov 26 2026 (research only, nothing live touched)
Source: research/strats_refresh/atlas.json (20 trades, fixed $250/trade, parity OK). Comparison: research/anatomy/trades_atlas.json. Script: analyze.py, numbers: results.json.
Caveat: LIT's armed-setup block is NOT applied to the fresh trades (no record), so fresh is slightly more trades than live would take. N=20, so every split below is thin.

## Headline
| Window | Trades | /wk | Net $ | Win | PF |
|---|---|---|---|---|---|
| Fresh Oct14-Nov26 (6.3 wk) | 20 | 3.2 | +2,682 | 35% | 1.80 |
| 2026 H1 (Jan-Jun) | 112 | 4.3 | +25,737 | 54% | 3.02 |
| 2026 Jul-Oct13 | 51 | 3.4 | +8,228 | 57% | 2.73 |
| 2021-25 | 1,125 | 5.1 | +15,162 | 37% | 1.09 |

Fresh is real but far weaker than 2026 H1/H2 (win rate 35% vs 54-57%, $134/trade vs $230/$161). It is **4 trades**: 3 EMA targets (+$1,716, +$1,659, +$1,450) and 1 MACD hedge (+$702). Drop the best 1 trade: +$965. Drop the best 2: -$693. 13 of 20 trades were stops (-$3,339).

## By member
| Member | n | Net $ | Win | PF | 2026 H1 PF | Jul-Oct PF |
|---|---|---|---|---|---|---|
| EMA | 10 | +3,539 | 50% | 3.75 | 2.55 | 5.10 |
| MACD | 6 | -583 | 17% | 0.55 | 3.44 | 1.94 |
| S/R | 4 | -274 | 25% | 0.64 | 3.49 | 1.94 |

EMA carries it (all 3 big winners, within its normal range). MACD and S/R both lose (10 trades, -$857, 2 wins in 10); both were strong in H1, so that is a clear fade, but N=6 / 4.

## By side
| Side | n | Net $ | PF |
|---|---|---|---|
| Short | 11 | +3,778 | 3.45 |
| Long | 9 | -1,097 | 0.39 |

EMA short = 6 trades +$4,312 (PF 9.4). EMA long 4 trades -$773. MACD short 2 trades both stopped (-$515). Fresh money was shorts (market sold off in the window).

## By session (ET entry)
| Session | n | Net $ | Win |
|---|---|---|---|
| NY pre 08:00-09:30 | 4 | +3,167 | 100% (all 4 big winners) |
| London 02-05 | 10 | +303 | 20% |
| NY AM 09:30-11:30 | 5 | -528 | 20% |
| London late 05-08 | 1 | -260 | 0% |

History: London 02-05 is the engine's session (H1 PF 4.09, 2021-25 PF 1.38); fresh London is only break-even at 20% wins. NY pre is where the money came from (history there is tiny: 3 and 2 trades in H1/Jul-Oct).

## By day of week
| Day | n | Net $ | Win |
|---|---|---|---|
| Tue | 7 | +3,594 | 57% |
| Fri | 5 | +1,144 | 60% |
| Mon | 1 | -257 | 0% |
| Thu | 2 | -510 | 0% |
| Wed | 5 | -1,289 | 0% |

No stable day pattern: 2021-25 has Wed best (+$19.8k), H1 has Mon best; fresh Wed is 0 for 5. Noise at this N, do not act on it.

## Takeaways
1. Earning, but concentrated: 3 EMA short wins in NY pre = the whole profit. Without the top 3 trades ATLAS lost about $2,100 in the window.
2. Members losing: MACD (-$583) and S/R (-$274), 2 wins in 10 combined. Watch, no change (strategy-test protocol needs H1 + Jul-Oct both better; nothing shown here).
3. Rate 3.2 trades/week is inside the 2-4 target. About $1,850/month at the fresh pace; H1-like $4-5k/month only if MACD and S/R recover.
4. No rule change proposed. Next: re-check member drift (MACD / S/R) after 4 more weeks of data.
