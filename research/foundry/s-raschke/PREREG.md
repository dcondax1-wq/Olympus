# Foundry wave 3, lane s-raschke: PRE-REGISTRATION (written before any run)

Family: Linda Raschke & Larry Connors, "Street Smarts" (1995), plus Raschke's later 3-10 oscillator "First Cross".
Rules of WAVE_BRIEF.md + WAVE2_BRIEF.md apply: research only, non-tuned, ONE parameter set from the source, neighbours for
sensitivity only, costs in ($1.90 per micro round trip + 1 tick slippage every fill, tools/quant/harness.py simulate),
$250 risk a trade (qty = floor(250 / (stop distance x $/pt)), 1..40 micros), STRONG / WATCH / FAIL tiers exactly as WAVE2_BRIEF.

## Already tested: SKIPPED (not re-run)
| idea | where it was rejected |
|---|---|
| Turtle Soup 20-day, intraday 5m day-flat | TESTED_AND_REJECTED 2026-12-21 ICT lane (+$20/mo 2021-25, neighbour loses) and revert lane (PF 0.40 2021-25) |
| Turtle Soup Plus One, day-flat | revert lane 2026-12-21 (PF 0.32 2021-25) |
| 80-20s | revert lane 2026-12-21 (PF 0.79 / 0.0 / 0.55 / 0.0) and night 11-30 |
| Momentum Pinball | trend lane N3 2026-12-21 (PF 0.91 2021-25) and night 11-30 |
| Holy Grail 15m | trend lane N1 2026-12-21 (PF 1.09 / 0.31 / 2.91 / 0.64) |
| Holy Grail daily (day-flat AND multi-day) | trend lane N1d: 3 trades in 5 years; a multi-day hold uses the same 3 entries, so not materially new |
| Holy Grail (revert lane form) | revert lane 2026-12-21 (PF 0.68 2021-25) |
| ADX Gapper | trend lane N2 2026-12-21 |
| Anti (3-10 hook against the 16 slope) | night 11-30 factory: fails both 2026 halves, so cannot pass STRONG/WATCH on any longer data |
| Raschke trend day after the first hour | trend lane N4 2026-12-21 |
| Connors RSI(2) / 3-day high-low / Double 7s | s-dailyrev 2026-12-22 and 2026-12-07 |
| 2-period ROC "trend day" pivot (Street Smarts ch. 8) | NOT tested: the exact published pivot rule could not be verified from the text available here; inventing a rule would break rule 1. Covered in spirit by the Taylor 3-day cycle below (same author lineage, same 2-3 day rhythm). |

## The 7 new strategies (main parameter set = the source's; neighbours = one step down / up, sensitivity only)
Common: RTH = 09:30-16:00 ET. Daily bars = RTH OHLC built from the 5m bars. Intraday entries only 09:30-15:00 ET.
Stop-entry fills: the first 5m bar that trades through the trigger, filled at the NEXT 5m bar's open (as the trend lane did)
+ 1 tick slippage. Day-flat rows exit 15:55 ET. Swing rows exit 15:55 ET on the stated day. One position at a time per row.

### T1 Taylor 3-day cycle, buy day / short-sell day, held to the "sell day" (George Taylor 1950 "Book Method", as mechanised by Raschke: look for a buying day 2 days after a swing high, a shorting day 2 days after a swing low)
- Swing high = daily RTH bar whose high is above the highs of the bars on both sides. Buy day = the 2nd day after it.
- On the buy day: price trades BELOW the prior day's low, then back up THROUGH it (prior low + 1 tick): buy.
  Stop 1 tick below the buy day's low made before the entry. Exit = 15:55 ET the next RTH day (the "sell day"). No target.
- Mirror: swing low; short-sell day = 2nd day after; trade above the prior day's high then back below it: sell; cover next day 15:55.
- Main: 2 days after the swing. Neighbours: 1 day / 3 days.
- Holds overnight (one night).

### T1i Taylor buy/short-sell day, day-flat (MFFU-legal form of T1)
- Same entries as T1, exit 15:55 ET the SAME day. Main 2, neighbours 1 / 3.

### F1 Raschke 3-10 oscillator "First Cross", 15-minute RTH bars
- fast = SMA3(close) - SMA10(close); slow = SMA16(fast) (simple averages, Raschke's construction), on RTH 15m bars, continuous across days.
- Long setup arms when slow crosses ABOVE zero (slow[t-1] <= 0 < slow[t]); stays armed until slow crosses back below zero or a trade is taken.
- Pullback = the first bar after arming with fast <= slow ("fast line corrects into the slow line").
- Trigger = the first later bar where fast turns up (fast[t] > fast[t-1]) while slow is still > 0: buy stop 1 tick above that bar's high,
  valid during the next 15m bar only. Stop = 1 tick below the lowest low since the pullback bar. Target = the highest high between the
  zero cross and the pullback (the momentum high); skip if target <= trigger. Mirror for shorts. Flat 15:55 ET.
- Main: slow SMA 16. Neighbours: 14 / 18.

### F2 First Cross, 60-minute RTH bars (anchored 09:30)
- Same rules as F1 on 60m bars. Main 16, neighbours 14 / 18.

### H1 Holy Grail, 60-minute RTH bars (Street Smarts; 15m and daily already rejected, 1h never tested)
- ADX(14) of the prior bar > 30 and rising; +DI > -DI (long) and the bar touches the EMA(20): buy stop 1 tick above that bar's high
  during the next bar; stop 1 tick below that bar's low; target = highest high of the prior 20 bars (skip if <= trigger). Mirror for shorts.
  Flat 15:55 ET. (Same code as trend lane N1, only the bar size changes.)
- Main ADX 30. Neighbours 25 / 35.

### S1 Turtle Soup, daily bars, held as the book says (hours to several days)
- Day i trades below the prior 20-day low (lowest RTH low of days i-20..i-1), and that prior 20-day low was made at least 4 sessions earlier.
- Buy stop at the prior 20-day low + 1 tick, same day, only after the new low. Stop 1 tick below day i's low made before the fill.
- Exit: the book says a trailing stop over "a few hours to several days" (2-6 bars); pre-registered as the middle: 15:55 ET on the
  4th RTH day after entry (entry day = day 0), or the stop. No target. Mirror for 20-day highs.
- Main lookback 20. Neighbours 15 / 25.
- Holds overnight / over weekends.

### S2 Turtle Soup Plus One, daily bars, held
- Day i CLOSES at or below the prior 20-day low (made at least 3 sessions earlier). Day i+1: buy stop at that earlier 20-day low + 1 tick.
  Stop 1 tick below the lower of day i's low and day i+1's low before the fill. Exit as S1 (15:55 on the 4th day after entry) or the stop.
  Mirror for highs. Main 20, neighbours 15 / 25.
- Holds overnight / over weekends.

## Variant count
7 strategies x (main + 2 neighbours) = **21 variants** on NQ. ES runs of the main set (7) are the out-of-market check (counted too: **28 runs**;
the lead uses 21 for the deflated Sharpe, n_variants = 21).

## Judgement (pre-registered set only)
Periods = H.PERIODS (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17). STRONG / WATCH / FAIL exactly as WAVE2_BRIEF.
ES 5m data starts 2025-04, so "ES 2021-25" = ES Apr-Dec 2025. Placebo 200 (side and time), DSR with n_variants 21,
month share, eval pass odds (50K: +$3,000 target / $2,000 trailing; 25K: +$1,500 / $1,000; 2000 bootstrap paths of daily P&L, 120 days),
correlation with live LIT/ATLAS days. prop_note: swing rows (T1, S1, S2) hold overnight; MFFU auto-closes at 16:10 ET on every account,
so only day-flat rows (T1i, F1, F2, H1) fit MFFU.
