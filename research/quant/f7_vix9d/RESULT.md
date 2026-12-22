# F7 with VIX9D standing in for VIX1D: result (2026-12-22)

## Plain words
**No. F7's idea does not hold in 2021-22 with the stand-in.** 131 nights traded in 2022: PF 0.79, -$3,730 per MNQ, -$180 a month
at $250 risk, max drawdown $6,088, placebo p 0.85 (random side) / 0.52 (random nights): no better than a coin flip.
(The first possible trade is 2022-01-11, so P0 is really calendar 2022.)

**But the stand-in is weak, so this does not disprove the VIX1D rule.** Even in 2023-26, where both exist, VIX9D picks only 57%
of VIX1D's nights and does much worse (2023-25 PF 1.04 against 1.50; 2025 loses). What it does say: the close cousin of the
signal shows no overnight edge in 2022. F7 still has no real
out-of-sample proof. Keep it paper only and let the forward nights decide.

## VIX9D version (the pre-registered test)
| Period | Trades | Trades/wk | PF | Net $ per MNQ | $/month at $250 risk | Max DD $ (1 MNQ) | Placebo p side / night |
|---|---|---|---|---|---|---|---|
| P0 2021-10..2022-12 | 131 | 2.58 | 0.79 | -3,730 | -180 | 6,088 | 0.8507 / 0.5224 |
| 2023-2025 | 224 | 1.43 | 1.04 | +950 | +49 | 6,339 | 0.4975 / 0.2736 |
| 2026 Jan-Jun | 53 | 2.05 | 1.35 | +3,279 | +265 | 2,018 | 0.3433 / 0.2935 |
| 2026 Jul1-Oct16 | 12 | 0.78 | 1.52 | +1,397 | +196 | 1,419 | 0.3035 / 0.2239 |
| Fresh Oct17-Dec17 | 38 | 4.29 | 1.29 | +2,645 | +541 | 4,042 | 0.3483 / 0.1393 |

By year:

| Year | Trades | Trades/wk | PF | Net $ per MNQ | $/month at $250 risk | Max DD $ (1 MNQ) | Placebo p side / night |
|---|---|---|---|---|---|---|---|
| 2022 | 131 | 2.58 | 0.79 | -3,730 | -180 | 6,088 | 0.8507 / 0.5224 |
| 2023 | 70 | 1.34 | 0.92 | -408 | -15 | 1,731 | 0.3582 / 0.1741 |
| 2024 | 84 | 1.61 | 1.81 | +5,075 | +313 | 1,278 | 0.0746 / 0.1642 |
| 2025 | 70 | 1.34 | 0.69 | -3,716 | -153 | 6,209 | 0.9254 / 0.5323 |
| 2026 | 103 | 2.05 | 1.34 | +7,320 | +291 | 4,042 | 0.2139 / 0.0995 |

Whole sample placebo p 0.4179 / 0.0995.

## VIX1D version (the original, same code, same splits)
| Period | Trades | Trades/wk | PF | Net $ per MNQ | $/month at $250 risk | Max DD $ (1 MNQ) | Placebo p side / night |
|---|---|---|---|---|---|---|---|
| 2023-2025 | 221 | 1.41 | 1.5 | +11,144 | +270 | 5,563 | 0.0299 / 0.0199 |
| 2026 Jan-Jun | 47 | 1.82 | 1.98 | +6,854 | +483 | 1,669 | 0.0448 / 0.0348 |
| 2026 Jul1-Oct16 | 16 | 1.04 | 3.58 | +4,360 | +616 | 636 | 0.0249 / 0.0149 |
| Fresh Oct17-Dec17 | 28 | 3.16 | 1.23 | +1,917 | +456 | 3,135 | 0.3731 / 0.2189 |

By year:

| Year | Trades | Trades/wk | PF | Net $ per MNQ | $/month at $250 risk | Max DD $ (1 MNQ) | Placebo p side / night |
|---|---|---|---|---|---|---|---|
| 2023 | 59 | 1.13 | 1.44 | +1,723 | +182 | 1,064 | 0.0398 / 0.0149 |
| 2024 | 78 | 1.49 | 2.04 | +6,502 | +388 | 1,278 | 0.0398 / 0.0249 |
| 2025 | 84 | 1.61 | 1.24 | +2,919 | +238 | 5,563 | 0.1692 / 0.0896 |
| 2026 | 91 | 1.81 | 1.77 | +13,131 | +517 | 3,135 | 0.0199 / 0.0149 |

Whole sample placebo p 0.005 / 0.005. Re-running the code reproduces the study's saved trades: True.

## Same nights? (2023-26)
| Period | VIX9D nights | VIX1D nights | Both | % of VIX1D's | % of VIX9D's | Net $ shared nights | Net $ VIX9D only | Net $ VIX1D only |
|---|---|---|---|---|---|---|---|---|
| 2023-2025 | 224 | 221 | 116 | 52% | 52% | +2,279 | -1,328 | +8,865 |
| 2026 Jan-Jun | 53 | 47 | 29 | 62% | 55% | +5,099 | -1,820 | +1,755 |
| 2026 Jul1-Oct16 | 12 | 16 | 6 | 38% | 50% | +2,575 | -1,177 | +1,786 |
| Fresh Oct17-Dec17 | 38 | 28 | 27 | 96% | 71% | +2,840 | -195 | -923 |
| All 2023-26 | 327 | 312 | 178 | 57% | 54% | +12,792 | -4,521 | +11,483 |

About a third of all nights get picked by either version, so 57% shared is above chance but far from the same rule.

## Caveats
- VIX1D data really starts 2022-05-13, not 2023. F7 has no 2022 trades because its trailing-year percentile counts the blank
  days as "not below", so nothing can reach the top third until early 2023 (and the threshold stays stricter than a true top
  third until about May 2023). Left as implemented; not "fixed" and re-run, to keep to one variant.
- 2022 uses less than a full trailing year for the VIX9D threshold (the study's daily frame starts 2021-10-19).
- One year, one bear market: 2022 alone cannot separate "no edge" from "long-only lost in a falling year"; the random-night
  placebo (p 0.52) does say the chosen nights were no better than other nights.
- The VIX9D version also trades more in the fresh window (4.3 a week).

Files: PREREG.md, run.py (`python -X utf8 research/quant/f7_vix9d/run.py`), out.json, trades_vix9d.csv.

## Original VIX1D signal on the nights it could not trade (2022-05-13..2023-05-12)
PREREG_vix1d_2022.md, `run_vix1d_2022.py`. Real VIX1D/VIX, expanding percentile, 60 earlier values before the first night (2022-08-08).

| Period | Trades | Trades/wk | PF | Net $ per MNQ | $/month at $250 risk | Max DD $ (1 MNQ) | Placebo p side / night |
|---|---|---|---|---|---|---|---|
| 2022-08..12 | 33 | 1.58 | 1.77 | +1,974 | +305 | 1,118 | 0.34 / 0.06 |
| 2023-01..05-12 | 25 | 1.33 | 0.80 | -442 | -24 | 1,079 | 0.39 / 0.51 |
| Together | 58 | 1.46 | 1.32 | +1,532 | +149 | 1,414 | 0.24 / 0.04 |

**The sample is too small to prove anything.** It leans mildly in F7's favour: positive in late 2022, a small loss in early 2023,
random side not beaten (p 0.24). The night-choice p of 0.04 is borderline and rests on 58 trades. 40 of the 58 nights are new;
the other 18 (all 2023) were already in the original's trades.
