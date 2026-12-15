---
tags:
  - zeus/trade
  - bot/atlas
  - src/backtest
  - result/loss
  - cause/wick
type: "trade"
bot: "ATLAS"
src: "backtest"
date: "2026-09-02"
time: "02:40"
week: "2026-W36"
side: "LONG"
exit: "CUT"
r: -0.39
pnl: -179.6
result: "loss"
account: "atlas"
member: "MACD"
cause: "wick"
span: "Jul-Oct 2026"
---

# ATLAS long · 2026-09-02 02:40 ET

> [!failure] -$180 · -0.39R · CUT · backtest
> [[ATLAS]] · [[Day 2026-09-02|2026-09-02]] · [[Week 2026-W36|2026-W36]] · reasons from the NQ 1m bars (data/NQ_1m.csv)

## The trade

|  |  |
|---|---|
| Entry | 29369.25 |
| Stop | 29311.0 |
| Target | 29734.19 |
| Exit price | 29347.75 |
| Micros | 4 |
| Risk $ | $466 |
| Minutes in | 15 |
| Best (MFE) | +5.16R |
| Worst (MAE) | -4.38R |

## Why it lost (reason codes)

- Main cause: [[Lesson shaken out|wick]]: Shaken out: stopped, then price went on to our target.
- Checklist: clean (a careful human would have taken it too)

## After the exit (hindsight, never used by a rule)

|  |  |
|---|---|
| Target reached later that session | yes |

## Links

- Strategy: [[ATLAS]]
- Member: [[ATLAS member MACD (macd_sweep)|MACD]]
- Account: [[Account ATLAS]]
- [[ZEUS Trades]] · [[ZEUS Lessons]] · [[ZEUS Home]]
