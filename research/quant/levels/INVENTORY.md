# Step 1: every %-of-price or absolute-level quantity on the LIT / ATLAS paths (2026-12-20)

Rule: data/NQ_*.csv is additively back-adjusted (data/NQ_rolls.json). A point DISTANCE between two bars is exact. A quantity
that is a % of PRICE (or an absolute price level compared with a fixed grid) is wrong in old years by the roll offset.

How wrong (data/NQ_1d.csv opens; `python -X utf8 tools/quant/true_levels.py offsets`): adjusted price is too high by
| year | offset pts (avg) | a %-of-price quantity too big by (avg / max) |
|---|---|---|
| 2021 | 3,981 | 24.8% / 26.3% |
| 2022 | 3,935 | 31.1% / 36.1% |
| 2023 | 3,476 | 24.8% / 34.6% |
| 2024 | 2,612 | 13.8% / 18.5% |
| 2025 | 1,619 | 7.3% / 10.4% |
| 2026 | 663 | 2.4% / 4.4% (0 after the 12-11 roll) |

| Where | Quantity | Kind | Distorted? | Effect on trades |
|---|---|---|---|---|
| engine/lit.py:272 Market._context | `vix_move`, `vxn_move` = VIX(VXN)/100/sqrt(252) x open18 | % of price | YES, by the table above | LIT's only target class (live_model "classes": ["vix"]): target too far, and the min 1.5R check passes trades it should not. 13 of 631 stored trades exist only because of it; others hit / miss the target differently |
| engine/lit.py:1443 targets_x | `open18 +/- vix_k x vix_move` | level + the band | via vix_move only (open18 itself is a level in the same space as entry: exact) | as above |
| engine/lit.py:578-579 candidates | `vix_ext`, `vxn_ext`, `vix_room` | ratio to the band / band distance | YES | none today: no live parameter reads them (research filters only); NOT patched |
| engine/lit.py sizing (qty_for) | $800 / stop pts | points | no | - |
| engine/lit.py ATR, depth_atr, disp, idm_a | ratios of ranges | ratios | no | - |
| engine/lit.py PDH/PWH/PMH, session boxes, NWOG/NDOG, opens | levels | levels in the bar's own space | no (all from earlier bars of the same continuous series; across a roll they were already shifted together) | - |
| tools/second_ema.py:149 day_ctx | `vmove` = VIX/100/sqrt(252) x open18 | % of price | YES | ATLAS EMA target (exit tgt "vix") |
| tools/second_md.py:449 sim_x (through engine/lit Market ctx) | `vix_move` | % of price | YES | ATLAS MACD target (sim tgt "vix") |
| tools/second_sr.py:98 | `vixmove` | % of price | yes, but unused | ATLAS S/R aims at 2R (key tg 2.0): no effect |
| tools/retail_standalone.py:699 | round numbers (00 levels) | absolute grid | already handled: built from the unadjusted price (d["adj"]) | - |
| engine/second.py:839 _md_brain | the band shown on the live card | % of price | live: no (real prices) | display only |
| engine/lit_live.py, engine/brain.py, engine/lit_watch.py, engine/lit_brief.py | vix_move from the live window | % of price | LIVE: no. The live window's 18:00 open is the traded contract's own price | none |
| tools/lit_final.py | no own % quantity (runs engine/lit.run_x) | - | - | - |

Live bot: NOT affected. It computes the band from today's real 18:00 open (the current contract). Only backtests are.
