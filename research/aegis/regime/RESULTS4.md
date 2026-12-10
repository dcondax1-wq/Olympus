# AEGIS regime, round 4: ATLAS's real slippage, what it does to 2021-25, and a small-stop rule

2026-12-10, lane `regime`, branch `night-aegis-regime`. PAPER RESEARCH ONLY: nothing live changed (`engine/costs.py` untouched).
Method fixed first in `PREREG4.md` (commit c2c3ac5d8). Numbers: `results4.json` from `run_round4.py` (30 s; ATLAS replay 0
mismatches). ATLAS = EMA London + MACD + S/R at $500 a trade, micros unchanged; only the cost per micro changes.

## The short version

| What | Result |
|---|---|
| Real ATLAS entries in the cloud | **15 account fills, 9 signals, 24 micros, Nov 6 - Dec 2.** Per signal: median **+2.25 ticks**, mean **+4.9**, P90 +16.2 worse than the backtest's own fill (95% band of the mean -1.8 to +11.6). |
| Two different months | Nov 6-20 (4 signals, ATLAS's own funded account): +9 / +11 / +15 / +21 ticks, mean +14. Nov 27 - Dec 2 (5 signals, Rapid + combo accounts): 0 / +2.25 / 0 / -13.8 / -0.4, mean -2.4. |
| Real ATLAS stop exits | **None measurable.** The ledger books exits at the model's prices (the Nov 6 and Nov 18 stop P&Ls equal model entry to model stop with $2.40 a micro, within a cent); NinjaTrader's exit prices stay on the PC (`logs/exec_audit/orders.jsonl`). |
| Honest cost case | Entry = measured mean (+4.9 ticks), exits = LIT's 2-tick rule (+1). Today's 12 in / 10 out sits at the top of the band, on 4 fills from one fast fortnight. |
| ATLAS 2021-25 under it | **+$5,294 (PF 1.01, +$104 a month, max DD -$42,074): break-even, not a big loser.** At today's costs it is -$77,290; with LIT's rule +$36,468; at the band's top (+11.6 ticks) -$37,458. |
| ATLAS 2026 under it | +$75,179 (Jan-Jun +$51,844, Jul 1 - Dec 3 +$23,335) vs +$67,377 at today's costs. |
| Small-stop rule (skip / half size under 15-30 pts) | **REJECT.** No variant beats today on Jan-Jun 2026 (best: half size under 15 pts, -$3,239). Every variant helps 2021-25 (+$6.0k to +$28.4k) because 2026's small-stop trades won and 2021-25's lost. |

## 1. Every ATLAS live entry fill (ticks worse than the backtest's fill, which already pays 1 tick; + = worse)

Member and model price from the identity-checked replay trade entered in the same ET minute (a LIT trade in that minute = LIT,
left out: the Dec 1 09:04 Rapid fill). Account names shortened; no account numbers.

| ET minute | Member | Account | Micros | Model | Fill | Ticks | Source |
|---|---|---|---|---|---|---|---|
| 2026-11-06 04:00 | EMA sell | ATLAS funded 25K | 2 | 27,037.75 | 27,035.50 | +9 | research/atlasfill/forensics.json (PC day folder, cross-checked) |
| 2026-11-17 08:20 | EMA sell | ATLAS funded 25K | 2 | 27,367.50 | 27,364.75 | +11 | same (cross-checked) |
| 2026-11-18 04:50 | MACD sell | ATLAS funded 25K | 2 | 27,395.50 | 27,391.75 | +15 | same (cross-checked) |
| 2026-11-20 03:45 | EMA sell | not named | 1 | 26,380.75 | 26,375.50 | +21 | research/atlasfill/forensics.json |
| 2026-11-27 10:10 | S/R buy | Rapid 25K | 1 | 26,287.25 | 26,287.25 | 0 | research/fastentry-2026-12-02/recent_fills.json (PC status 'at') |
| 2026-11-30 02:10 | MACD sell | Builder 25K #2 (combo) | 1 | 27,127.00 | 27,127.00 | 0 | same |
| 2026-11-30 02:10 | MACD sell | Builder 50K (combo) | 3 | 27,127.00 | 27,126.25 | +3 | same |
| 2026-11-30 11:25 | S/R sell | Rapid 25K | 1 | 27,072.75 | 27,072.75 | 0 | same |
| 2026-12-01 03:00 | EMA buy | Builder 25K #2 (combo) | 1 | 27,176.25 | 27,176.25 | 0 | same |
| 2026-12-01 03:00 | EMA buy | Builder 50K (combo) | 2 | 27,176.25 | 27,172.12 | -16.5 | same (the PC's fill check agrees) |
| 2026-12-01 03:00 | EMA buy | not named | 1 | 27,176.25 | 27,170.75 | -22 | same, PC fill check 'fq' only |
| 2026-12-02 02:30 | MACD buy | ATLAS funded 25K | 2 | 27,257.50 | 27,258.00 | +2 | tools/web_public/trading/trades.json (ledger; the PC fill check agrees) |
| 2026-12-02 02:30 | MACD buy | Builder 25K #2 (combo) | 1 | 27,257.50 | 27,257.25 | -1 | same |
| 2026-12-02 02:30 | MACD buy | Builder 50K (combo) | 3 | 27,257.50 | 27,257.25 | -1 | same |
| 2026-12-02 02:30 | MACD buy | Rapid 25K | 1 | 27,257.50 | 27,256.75 | -3 | same |

- Cross-check: the 3 PC day folders on this machine (Nov 6 / 17 / 18, `data/pc_days/*/trades.jsonl.gz` in the old checkout,
  read-only) give the same 9 / 11 / 15 ticks, and every stop order went in at the model's stop price.
- Conflicts: for Dec 2 the PC status line shows 27,257.50 for three accounts where the ledger shows 27,258.00 / 27,257.25 /
  27,256.75; the ledger was kept (the PC's own fill check agrees with it).
- The "2-15 ticks worse" PROMETHEUS reported (branch night-prometheus, `research/aegis/health/HEALTH.md`, built by
  `tools/strategy_health.py` from `tools/web_public/trading/trades.json`) is 4 of these signals: +9, +11 (EMA), +15, +2 (MACD)
  on the ATLAS funded account. It does not include Nov 20 or the Nov 27 - Dec 1 fills.

| Measure | n | Median | Mean | P90 |
|---|---|---|---|---|
| Per signal (micros-weighted inside a signal) | 9 | +2.25 | **+4.90** (95% band -1.8 to +11.6) | +16.2 |
| Per account fill | 15 | 0 | +1.17 (+1.75 micros-weighted, 24 micros) | +13.4 |
| Nov 6-20 signals | 4 | +13 | +14.0 | +19.2 |
| Nov 27 - Dec 2 signals | 5 | 0 | -2.4 | +1.4 |
| EMA / MACD / S/R signals | 4 / 3 / 2 | +10 / +2.25 / 0 | +6.8 / +5.6 / 0 | |

Why the two fortnights differ is not known from these files (fast 5m-close minutes in Nov 6-20; different accounts; whether
fast entry was on is not recorded here). With 9 signals it could be either luck or a change.

## 2. ATLAS under each cost case ($500 a trade; ticks beyond the backtest's fill: entry / stop or market exit)

| Case | Extra ticks | Jan-Jun 2026 | Jul 1 - Dec 3 2026 | 2021-25 net (PF, $/month, max DD) | 50K 2-wk pass / fail Jan-Jun |
|---|---|---|---|---|---|
| Today, engine/costs.py (12 in / 10 out) | +11 / +9 | +$46,963 | +$20,414 | -$77,290 (0.83, -$1,514, -$94,660) | 53.1% / 17.2% |
| Measured P90 (stress) | +16.2 / +9 | +$44,808 | +$19,137 | -$110,372 (0.78, -$2,162, -$124,422) | 53.1% / 19.5% |
| Band top (mean + 1.96 sd) | +11.6 / +1 | +$49,058 | +$21,686 | -$37,458 (0.91, -$734, -$67,775) | 53.9% / 16.4% |
| **Measured mean (honest)** | **+4.9 / +1** | **+$51,844** | **+$23,335** | **+$5,294 (1.01, +$104, -$42,074)** | **57.8% / 11.7%** |
| Measured median | +2.25 / +1 | +$52,942 | +$23,986 | +$22,153 (1.06, +$434, -$36,187) | 58.6% / 11.7% |
| LIT's rule (1 in / 2 out) = band bottom | 0 / +1 | +$53,875 | +$24,538 | +$36,468 (1.10, +$714, -$31,188) | 58.6% / 11.7% |

Per member, honest case, 2021-25: EMA -$8,803 (PF 0.95), MACD +$11,261 (1.09), S/R +$2,836 (1.03); 2026: EMA +$31,997,
MACD +$28,523, S/R +$14,659. Trades/week unchanged by costs: ATLAS 4.61 / 3.66 / 5.67 (Jan-Jun / Jul-Dec / 2021-25).

**Bottom line.** The honest case is the measured mean with LIT's stop rule: under it ATLAS is about break-even in 2021-25
(+$5,294 over 50 months) and the 2026 numbers are about $8k better than today's model says. The 2021-25 sign still
depends on the entry cost (band -1.8 to +11.6 ticks): it flips to a loss at about +5.7 ticks. Today's 12 in / 10 out
is not proven wrong; it rests on the 4 Nov 6-20 fills, which averaged +14 ticks. Stops are unmeasured either way.

## 3. Small-stop rule (pre-registered; honest costs; one X for all three members)

| Variant | Jan-Jun 2026 net (trades/wk, PF) | Jul 1 - Dec 3 net (trades/wk, PF) | 2021-25 net (PF, max DD) | 50K pass Jan-Jun | Trades hit Jan-Jun / Jul-Dec / 2021-25 ($ before) |
|---|---|---|---|---|---|
| Today | +$51,844 (4.61, 3.02) | +$23,335 (3.66, 2.26) | +$5,294 (1.01, -$42,074) | 57.8% | - |
| SKIP under 15 | +$45,534 (4.34, 2.87) | +$20,124 (3.57, 2.13) | +$16,747 (1.05, -$27,217) | 45.3% | 7 / 2 / 197 (+$6,310 / +$3,212 / -$11,453) |
| SKIP under 20 | +$42,562 (4.10, 2.81) | +$21,791 (3.44, 2.34) | +$25,816 (1.10, -$16,867) | 44.5% | 13 / 5 / 372 (+$9,282 / +$1,544 / -$20,522) |
| SKIP under 25 | +$41,462 (3.83, 2.99) | +$19,184 (3.26, 2.27) | +$29,094 (1.15, -$12,459) | 44.5% | 20 / 9 / 527 (+$10,382 / +$4,151 / -$23,800) |
| SKIP under 30 | +$35,201 (3.32, 2.95) | +$20,767 (3.08, 2.53) | +$33,686 (1.22, -$9,813) | 35.2% | 33 / 13 / 658 (+$16,642 / +$2,568 / -$28,392) |
| HALF under 15 (the pick) | +$48,605 (4.61, 2.95) | +$21,680 (3.66, 2.19) | +$11,296 (1.03, -$33,609) | 48.4% | as SKIP 15, half size |
| HALF under 20 | +$47,141 (4.61, 2.92) | +$22,552 (3.66, 2.30) | +$16,209 (1.05, -$27,488) | 47.7% | as SKIP 20, half size |
| HALF under 25 | +$46,640 (4.61, 3.02) | +$21,106 (3.66, 2.26) | +$17,655 (1.06, -$25,757) | 47.7% | as SKIP 25, half size |
| HALF under 30 | +$43,484 (4.61, 3.01) | +$21,955 (3.66, 2.38) | +$20,284 (1.08, -$24,024) | 44.5% | as SKIP 30, half size |

Verdict: **REJECT** at the pick stage (no variant beats today on Jan-Jun; the pick HALF < 15 also lowers Jul-Dec by $1,655,
PF in both 2026 halves and the 50K pass 57.8% -> 48.4%). Sign-flip p 0.17-0.34 raw, Holm 1.0 for all 8. At today's
costs the picture is the same: every variant earns less in Jan-Jun 2026 and helps 2021-25. The small-stop
trades are winners in 2026 and losers in 2021-25, the same regime split as the 12-08 volatility gates; added to
`docs/TESTED_AND_REJECTED.md`.

## Caveats
- 9 signals is a small sample: the honest mean's band (-1.8 to +11.6 ticks) spans "ATLAS made +$36k" to "lost -$37k" in
  2021-25. No live exit fill price exists in the cloud, so stops use LIT's 2-tick rule (stress case keeps 10).
- The combo-account fills (Builder 50K / 25K #2) are ATLAS signals routed through the LIT lane's accounts; the PC labels
  some of them LIT. Attribution here is by the replay's minute, not the PC's label.
- Eval speed is the Builder 50K reference (`tools/runlib.eval_speed`), as in rounds 1-3, not the ATLAS 25K scorer.
- Nothing here changes `engine/costs.py`: the lead's rule (2026-11-26) keeps ATLAS at 12 / 10 until about 10 real stop fills
  are logged; the entry number could come down only with more measured fills.
