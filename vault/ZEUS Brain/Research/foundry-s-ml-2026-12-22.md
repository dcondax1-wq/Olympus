---
tags:
  - zeus/research
  - family/other
  - verdict/research
type: "research"
date: "2026-12-22"
source: "research/writeups/foundry-s-ml-2026-12-22.md"
aliases:
  - "Foundry wave 2, s-ml"
---

# Foundry wave 2, s-ml

> [!abstract] Verdict: research
> (no status line)

**Full title:** Foundry wave 2, s-ml: machine learning done honestly (2026-12-22)

## Summary

**Result: 0 of 5 pass (0 STRONG, 0 WATCH).** Lopez de Prado's method by the book (triple-barrier labels, purged walk-forward with a 5-day embargo, trade threshold chosen on training folds only) on NQ with GEX / DIX / VIX / overnight / intraday features, daily and hourly, plus a take/skip model on live ATLAS's own trades with a money label. Out of sample the direction models are right 51-52% of the time: not enough to beat costs. Best: hourly logistic, +$2,170/month in the fresh window but it lost in 2021-25 and 2026 H1. The ATLAS filter cut $3,845 in 2021-25 and $2,648 in 2026 H1; random skips did as well. Details: `research/foundry/s-ml/RESULT.md`. Lesson (4th time): ML on price + daily gauges finds no NQ direction edge and does not improve ATLAS; only new information (order flow, full ES history) is worth a re-run: `python -X utf8 research/foundry/s-ml/run_ml.py`.

## Links

- Family: [[Family other]]
- Day: [[Day 2026-12-22]]
- Source: `research/writeups/foundry-s-ml-2026-12-22.md`
- Back to [[ZEUS Home]]
