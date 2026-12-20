---
tags:
  - zeus/markets
  - markets/hub
  - hub/twins
type: "hub"
hub: "twins"
date: "2026-12-18"
---

# Data hub: Twins (trade memory)

> [!info] Headline
> The bot's memory finds the past trades most like today's, but it does NOT pick winners: in honest walk-forward tests the twins' average did not rank LIT or ATLAS trades, so read it as context, never as a reason to skip or size.

> [!success] Proven: 144 of 325 right (44%)
> 2026 walk-forward: twins said 'better' or 'worse than a typical trade of this bot'; right this often. Naive 'always worse than typical' (most trades end below the average, a few big winners lift it) was right 219 of 325. Only trades closed before each call were used.

## What it learned

| Stat | Value | n |
|---|---|---|
| LIT 2021-25: does twin R rank trades? | rank corr -0.12 (Holm p 1.00) | 410 |
| LIT Jan-Jun 2026: does twin R rank trades? | rank corr -0.14 (Holm p 1.00) | 80 |
| LIT Jul-Nov 2026: does twin R rank trades? | rank corr +0.11 (Holm p 0.95) | 47 |
| LIT 2026 better/worse calls right | 55 of 127 (43%) | 127 |
| ATLAS 2021-25: does twin R rank trades? | rank corr +0.01 (Holm p 0.27) | 1062 |
| ATLAS Jan-Jun 2026: does twin R rank trades? | rank corr +0.02 (Holm p 1.00) | 118 |
| ATLAS Jul-Nov 2026: does twin R rank trades? | rank corr -0.17 (Holm p 1.00) | 80 |
| ATLAS 2026 better/worse calls right | 89 of 198 (45%) | 198 |

## Its latest read

- **LIT latest signal**: Mon Nov 16 06:16 ET long @ 27798.75, stop 63.50 pts (backtest = live rules; it ended stop -1.02R)
- **LIT twins say**: 43% win, +0.40R avg, 20% target (30 closest of 596 past LIT trades; typical LIT trade +0.17R)
- **LIT twins path**: heat 1.03R (mid), best 0.72R (mid) (target ~189 min, stop ~76 min)
- **ATLAS latest signal**: Mon Nov 30 11:25 ET short SR @ 27072.75, stop 69.00 pts (backtest = live rules; it ended stop -1.08R)
- **ATLAS twins say**: 30% win, -0.17R avg, 30% target (30 closest of 1318 past ATLAS trades; typical ATLAS trade +0.01R)
- **ATLAS twins path**: heat 1.05R (mid), best 1.14R (mid) (target ~30 min, stop ~15 min)
- **How to use it**: context only (twin stats did not beat 'every trade is a typical trade' (2021-26, costs in))

_Method: k=30 nearest past trades of the same bot (exited before entry), 17 entry-time features z-scored on the past pool; study research/twins-2026-12-02 (plan written before results)._

_As of 2026-12-18T23:30:29-05:00._

## Verdict per strategy

- [[ATLAS]]: DOES NOT RANK
- [[Zlarior (LIT)]]: DOES NOT RANK

Back to [[ZEUS Markets]] · [[ZEUS Home]]
