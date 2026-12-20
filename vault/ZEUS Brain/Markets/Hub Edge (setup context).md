---
tags:
  - zeus/markets
  - markets/hub
  - hub/edge
type: "hub"
hub: "edge"
date: "2026-12-18"
---

# Data hub: Edge (setup context)

> [!info] Headline
> Context ranks setups (ATLAS top-third trades won 2.2x as often as the bottom third, out of sample) but no skip or size rule made more money: 0 of 12 passed, so this is watch only; LIT shorts high (22% vs 17% usual); ATLAS longs low (7% vs 21% usual) today.

> [!success] Proven: 179 of 627 right (29%)
> walk-forward, out-of-sample: wins among trades the model put in its top third (LIT + ATLAS 2022-26); all trades won 20%

## What it learned

| Stat | Value | n |
|---|---|---|
| LIT model 2022-25 (walk-forward) | AUC 0.52; top third won 16% vs bottom 15% (all 14%); Brier 0.130 vs 0.125 naive | 427 |
| LIT model 2026 (walk-forward) | AUC 0.65; top third won 38% vs bottom 14% (all 25%); Brier 0.191 vs 0.197 naive | 127 |
| ATLAS model 2022-25 (walk-forward) | AUC 0.62; top third won 29% vs bottom 13% (all 19%); Brier 0.149 vs 0.153 naive | 1128 |
| ATLAS model 2026 (walk-forward) | AUC 0.63; top third won 47% vs bottom 26% (all 34%); Brier 0.233 vs 0.243 naive | 198 |
| Context rules tested (pre-registered, Holm) | 0 of 12 pass | 12 |
| LIT live $/month (Jan-Jun / Jul-Nov / 2021-25) | $5,456 / $1,698 / $-85 | 554 |
| ATLAS live $/month at $500 (Jan-Jun / Jul-Nov / 2021-25) | $7,705 / $3,234 / $-1,514 | 1326 |
| Closest rule (LIT B1) | $4,062 / $1,825 / $-32 a month: H1 $4,062/mo vs $5,456; stress H1 | 12 |
| Lean called the 09:30-16:00 direction | 53% vs 48% for 'always up' | 163 |
| Session range inside 0.6-1.4x expected | 72% | 241 |

## Its latest read

- **LIT long quality**: 12% win chance (normal) (typical LIT setup near 05:17 ET, target 262 pts; bot average 17%; bias +1, room -0.05x target. watch only: do not change size on this)
- **LIT short quality**: 22% win chance (high) (typical LIT setup near 05:17 ET, target 262 pts; bot average 17%; bias -1, room 2.84x target. watch only: do not change size on this)
- **ATLAS long quality**: 7% win chance (low) (typical ATLAS setup near 05:22 ET, target 202 pts; bot average 21%; bias +1, room -0.07x target. watch only: do not change size on this)
- **ATLAS short quality**: 25% win chance (normal) (typical ATLAS setup near 05:22 ET, target 202 pts; bot average 21%; bias -1, room 3.68x target. watch only: do not change size on this)
- **Higher-timeframe lean**: up (+1) (prior close location +1 + overnight inventory +0; graded below vs 'always up')
- **Expected range**: 748 pts (average of the last 14 sessions; the room rule uses session extreme +/- this)

_Method: walk-forward L2 logistic on 12 pre-trade context facts; rules pre-registered in research/edge-context-2026-12-02_

_As of 2026-12-18T16:05-05:00._

Back to [[ZEUS Markets]] · [[ZEUS Home]]
