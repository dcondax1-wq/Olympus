# EMPIRE breakout result (2026-11-30, research only, paper)

**Verdict: NO.** No variant makes money in all three spans. Pre-registered pick (best Jan-Jun 2026 with PF >= 1.2) = V3,
which had 5 trades in Jan-Jun and lost in both check spans. Holm p over 5: 0.31 - 1.0. Nothing live changes.
Design committed first: DESIGN.md (e726a2a0, pushed before any run). Code `breakout.py` -> `results.json`, `trades.json`.

Costs in (MNQ $2/pt, $1.40 / micro, 1 tick each side), $400 risk a trade (Builder 50K), flat 15:55, one trade a day.
Gate "high ATR" = prior 5 sessions' 5m ATR >= 1.25x its 250-session median: on 54% of Jan-Jun 2026, 42% of Jul-Nov,
22% of 2021-25, 57% of the drought (Oct 15 - Nov 27).

| variant | Jan-Jun 26 tr/wk / PF / net | Jul-Nov 26 tr/wk / PF / net | 2021-25 tr/wk / PF / net | drought net (post hoc) | max DD worst | Holm p |
|---|---|---|---|---|---|---|
| V1 ORB30 hi-ATR | 2.15 / 0.94 / -$515 | 1.35 / 1.01 / +$71 | 1.06 / 0.94 / -$2,525 | +$1,417 | -$6,650 | 1.0 |
| V2 ORB15 hi-ATR | 2.68 / 0.67 / **-$5,331** | 2.02 / 1.55 / +$3,928 | 1.09 / 1.05 / +$2,373 | **+$1,990** | -$7,325 | 0.64 |
| V3 trend 30m hi-ATR (picked) | 0.20 / 1.50 / +$274 (5 tr) | 0.05 / 0 / -$235 | 0.16 / 0.64 / -$2,077 | 0 trades | -$2,695 | 1.0 |
| V4 trend 60m hi-ATR | 0.24 / 0.40 / -$515 | 0.19 / 4.75 / +$1,208 | 0.16 / 1.64 / +$2,944 | +$325 | -$1,625 | 0.31 |
| V5 overnight-range break hi-ATR | 2.07 / 0.70 / -$3,663 | 1.73 / 1.08 / +$587 | 0.94 / 1.18 / +$7,622 | +$834 | -$7,146 | 0.52 |

$/month: V2 -$910 / +$793 / +$48; V4 -$88 / +$244 / +$59; V5 -$625 / +$118 / +$153 (Jan-Jun / Jul-Nov / 2021-25).
Builder 50K standalone eval pass (fresh eval every session, 60 sessions): V2 0% / 100% / 30%; V5 0% / 0% / 42%; V4 too few trades.

## Portfolio lens
- Uncorrelated, as hoped: daily $ correlation with LIT -0.09 .. +0.04, with ATLAS -0.09 .. +0.19 in every span.
- $ on LIT-idle days: V2 +$2,767 Jul-Nov (+$559/mo) and +$1,964 in the drought, but **-$2,512 Jan-Jun**; 2021-25 +$63/mo.
- LIT + V2 on one Builder 50K (LIT at engine size): Jan-Jun pass 99% -> 61%, DD -$2,196 -> -$4,603 (hurts); Jul-Nov 100% -> 100%,
  net +$3.9k (helps). Same story for V1 / V5: the gate turns on in 2026 H1 too, and the breakouts lost there.

## Does the gate do the work?
Partly. Ungated V2 loses in Jan-Jun (-$3,631) AND Jul-Nov (-$3,135); gated it wins Jul-Nov (+$3,928). Ungated V5 loses in all
three spans (2021-25 -$11,423); gated it wins Jul-Nov and 2021-25 (+$7,622). So high-ATR breakouts do better than ordinary ones,
but Jan-Jun 2026 (high ATR on half the days, choppy) lost money in every breakout version. Not enough to trade.

## What would change the answer
- V4 (trend continuation after the first hour, high ATR) is the only one positive in both check spans (PF 4.75 / 1.64) but it
  lost Jan-Jun and trades ~0.2 a week (a handful a quarter): too thin to prove; watch only, re-check after 2026 Q4.
- Factory spec written: `tools/factory/specs/hiatr_orb15.py` (V2, gate approximated with the 30 daily ranges the factory gives).
