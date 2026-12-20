# Lane day-1220-quant-levels: result (2026-12-20)

Paper research only. No engine/, server.py, control/ or live_model*.json change. Pre-registration: PREREG.md (committed before
the first run). Inventory (step 1): INVENTORY.md. Code: tools/quant/true_levels.py, run_variants.py + score.py here,
tools/refresh_backtests.py (roll-aware parity, --rebase-true), tests/test_true_levels.py. Data to 2026-12-17.

## Answer in one line
Putting the VIX-band targets where they really were does NOT change the base rate: LIT still makes nothing in 2021-25
(PF 1.00 -> 0.97, -$126 -> -$3,373 over 4 years) and ATLAS stays thin (PF 1.11 -> 1.12, +$21.4k -> +$22.9k, worst drawdown
$17.6k -> $12.5k). 2026 barely moves (LIT Jan-Jun +$32.1k -> +$33.5k). "Only works in 2026" stands for both.

## Proof the tool is exact
- Zero offsets = today's run, byte for byte (LIT 208 trades, band values bit-identical; tests/test_true_levels.py).
- Band at the stored files' own anchor (the 12-11 NQH27 roll taken off) reproduces EVERY stored trade:
  LIT research/lab/backtest_live.json 631 of 631 (prices exactly +276.75, R / $ / times identical), ATLAS members
  research/second/ema_best / md_best / sr_best 636 / 387 / 372 of the same (entry, exit, R). So the 12-14 parity break was
  the VIX band moving with the roll, nothing else.

## Variants (5, as pre-registered). Costs: $1.90 a micro round trip + 1 tick. LIT size = its $800 rule; ATLAS $250 a trade.
Evals: LIT on a Builder 50K at the live two_week sizing (room_f 0.4 to session 80), $91.80; ATLAS on a Builder 25K at $250 a
trade ($1,500 target, $1,000 trailing, $600 day stop: a rough model), $63. 500 block-bootstrap paths each, 60 sessions.
V0 = today's backtest. V1 = LIT true band. V2 = ATLAS true band. V3 = V1 on 5m only. V4 = V0 on 5m only (V3's control).

| Variant | Period | Trades/wk | Win % | PF | Net $ (live rule) | $/month | Max DD $ | Net $ per 1 micro | Eval 2-wk pass / fail / ever % · median days · $ per pass |
|---|---|---|---|---|---|---|---|---|---|
| V0-LIT | 2021-10..2025-12 | 2.38 | 53.7 | 1.0 | -126 | -2 | 20,297 | +555 | 11.2 / 0.8 / 27.4 · 14.0 · $335 |
| V0-LIT | 2026 Jan-Jun | 3.12 | 58.8 | 4.73 | +32,050 | +5,258 | 2,213 | +4,049 | 40.8 / 1.0 / 83.2 · 11.0 · $110 |
| V0-LIT | 2026 Jul 1-Oct 16 | 2.56 | 50.0 | 2.89 | +9,885 | +2,661 | 1,419 | +2,865 | 47.4 / 0.4 / 85.2 · 9.0 · $108 |
| V0-LIT | FRESH Oct 17-Dec 17 | 1.36 | 33.3 | 0.02 | -1,502 | -717 | 1,503 | -754 | 0.0 / 0.0 / 0.0 · - · - |
| V1 | 2021-10..2025-12 | 2.31 | 53.4 | 0.97 | -3,373 | -66 | 20,676 | -306 | 8.8 / 0.8 / 25.8 · 15.0 · $356 |
| V1 | 2026 Jan-Jun | 3.12 | 58.8 | 4.9 | +33,466 | +5,491 | 2,213 | +4,665 | 42.8 / 0.6 / 85.6 · 10.5 · $107 |
| V1 | 2026 Jul 1-Oct 16 | 2.56 | 50.0 | 2.87 | +9,812 | +2,642 | 1,419 | +2,826 | 46.8 / 0.4 / 85.0 · 9.0 · $108 |
| V1 | FRESH Oct 17-Dec 17 | 1.36 | 33.3 | 0.02 | -1,502 | -717 | 1,503 | -754 | 0.0 / 0.0 / 0.0 · - · - |
| V4 | 2021-10..2025-12 | 2.37 | 53.8 | 1.0 | +381 | +7 | 20,297 | +649 | 11.2 / 0.8 / 27.4 · 14.0 · $335 |
| V4 | 2026 Jan-Jun | 2.11 | 51.9 | 1.69 | +5,190 | +851 | 3,300 | +437 | 11.4 / 0.0 / 36.2 · 17.0 · $254 |
| V4 | 2026 Jul 1-Oct 16 | 1.47 | 39.1 | 1.38 | +1,500 | +404 | 1,313 | +715 | 16.8 / 0.2 / 55.0 · 17.0 · $167 |
| V4 | FRESH Oct 17-Dec 17 | 0.68 | 50.0 | 0.0 | -446 | -213 | 446 | -446 | 0.0 / 0.0 / 0.0 · - · - |
| V3 | 2021-10..2025-12 | 2.31 | 53.5 | 0.97 | -2,866 | -56 | 20,676 | -212 | 8.8 / 0.6 / 25.8 · 15.0 · $356 |
| V3 | 2026 Jan-Jun | 2.11 | 51.9 | 1.85 | +6,447 | +1,058 | 3,080 | +1,051 | 16.2 / 0.0 / 44.2 · 16.0 · $208 |
| V3 | 2026 Jul 1-Oct 16 | 1.41 | 36.4 | 1.32 | +1,258 | +339 | 1,313 | +483 | 11.4 / 0.2 / 49.6 · 19.0 · $185 |
| V3 | FRESH Oct 17-Dec 17 | 0.68 | 50.0 | 0.0 | -446 | -213 | 446 | -446 | 0.0 / 0.0 / 0.0 · - · - |
| V0-ATLAS | 2021-10..2025-12 | 5.65 | 36.6 | 1.11 | +21,361 | +417 | 17,572 | +8,058 | 26.4 / 48.0 / 36.0 · 5.0 · $175 |
| V0-ATLAS | 2026 Jan-Jun | 4.61 | 55.9 | 3.21 | +28,920 | +4,745 | 1,532 | +8,725 | 62.0 / 9.0 / 83.8 · 6.0 · $75 |
| V0-ATLAS | 2026 Jul 1-Oct 16 | 3.65 | 54.4 | 2.32 | +7,618 | +2,051 | 1,991 | +3,435 | 40.8 / 7.4 / 76.6 · 10.0 · $82 |
| V0-ATLAS | FRESH Oct 17-Dec 17 | 3.64 | 37.5 | 2.02 | +5,231 | +2,496 | 1,303 | +1,440 | 48.6 / 26.0 / 62.8 · 6.0 · $100 |
| V2 | 2021-10..2025-12 | 5.58 | 36.7 | 1.12 | +22,876 | +446 | 12,522 | +8,205 | 24.8 / 45.8 / 34.2 · 5.0 · $184 |
| V2 | 2026 Jan-Jun | 4.61 | 55.9 | 3.26 | +29,662 | +4,866 | 1,532 | +9,085 | 62.6 / 9.0 / 85.0 · 6.0 · $74 |
| V2 | 2026 Jul 1-Oct 16 | 3.65 | 54.4 | 2.3 | +7,458 | +2,008 | 2,051 | +3,372 | 40.2 / 7.4 / 76.2 · 10.0 · $83 |
| V2 | FRESH Oct 17-Dec 17 | 3.64 | 37.5 | 2.0 | +5,160 | +2,463 | 1,303 | +1,415 | 48.6 / 26.0 / 62.8 · 6.0 · $100 |

| Variant | 2021 (Nov-Dec) | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| V0-LIT | -3,600 (PF 0.15) | +13,892 (PF 1.91) | -13,619 (PF 0.61) | +281 (PF 1.01) | +2,920 (PF 1.17) |
| V1 | -3,600 (PF 0.15) | +12,137 (PF 1.82) | -13,936 (PF 0.59) | -369 (PF 0.99) | +2,395 (PF 1.14) |
| V4 | -3,600 (PF 0.15) | +13,892 (PF 1.91) | -13,619 (PF 0.61) | +281 (PF 1.01) | +3,427 (PF 1.2) |
| V3 | -3,600 (PF 0.15) | +12,137 (PF 1.82) | -13,936 (PF 0.59) | -369 (PF 0.99) | +2,902 (PF 1.17) |
| V0-ATLAS | +4,891 (PF 1.9) | +1,335 (PF 1.03) | +6,481 (PF 1.14) | -2,209 (PF 0.96) | +10,863 (PF 1.27) |
| V2 | +5,829 (PF 2.07) | +321 (PF 1.01) | +5,832 (PF 1.12) | +853 (PF 1.02) | +10,042 (PF 1.25) |

ATLAS by member, 2021-25 (V0 -> V2): EMA PF 1.07 -> 1.12 (+$5.0k -> +$8.9k), MACD 1.17 -> 1.13 (+$10.9k -> +$8.5k), S/R
unchanged (aims at 2R). Mixed, net small.

## Verdicts (decision rule fixed in PREREG)
- V1 (LIT true band): 2021-25 PF 0.97 < 1.15, net > 0 in 2 of 4 years (2022, 2025). Base rate unchanged. Slightly WORSE than V0.
- V2 (ATLAS true band): PF 1.12 < 1.15 although all 4 years 2022-25 are now > 0 (2024 -$2.2k -> +$0.9k). Base rate unchanged
  by the rule; ATLAS 2021-25 looks a bit steadier (drawdown -$5k), not a different bot.
- V3 vs V4 (5m only, like for like): the true band costs LIT $3.2k over 2021-25 and adds $1.3k in 2026 H1. On 5m execution LIT
  is weak everywhere (2026 Jan-Jun PF 1.7-1.85): the 1m entry is still the edge, as the edge lane found.
- No variant is a live change. The live bot already uses true levels (today's real 18:00 open).

## Why the true band is not better for LIT
A smaller (true) band means a closer target. 13 old trades (mostly 2022-23) lose their 1.5R minimum and drop out; the rest
take profit earlier. In 2022 the wide wrong band happened to help (+$13.9k -> +$12.1k); in 2023 it made no difference
(-$13.6k either way). The 2021-25 problem is the entries, not the target.

## Step 4: the nightly fresh replay works again
tools/refresh_backtests.py lit now re-runs at the stored file's anchor and compares prices minus the uniform roll offset:
parity OK (631 of 631), 13 fresh LIT trades after 2026-10-14 (-$1,645 at $1.40 commission) are written again. ATLAS's overlap
check passed already (times only, 5 days); it now falls back to the stored anchor's prices if a later roll breaks it.
Rebase (the lead's call, not done): `python -X utf8 tools/refresh_backtests.py --rebase-true` writes
research/quant/levels/backtest_live_true.json (the stored span, true band, meta vix_band "true" + rolls_known). After it is
copied over research/lab/backtest_live.json, rolls never move R or $ again (only prices, which the parity takes off).
Before -> after (engine $, $1.40 commission): all 631 -> 618 trades, +$45,085 -> +$42,138, PF 1.40 -> 1.38;
2022 +$13,933 -> +$12,439; 2023 -$13,025 -> -$13,271; 2024 +$671 -> +$118; 2025 +$3,210 -> +$2,782; 2026 +$43,820 -> +$43,597.
Why the anchor-parity first (not the rebase at once): it keeps every reader of the stored file (site, pins, prometheus) on the
numbers they were checked against; the rebase changes 2021-25 by a few $k and needs the lead's re-baseline of those pins.
