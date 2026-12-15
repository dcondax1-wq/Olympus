# Edge scan 2026-12-15: published intraday NQ/ES edges (PRE-REGISTERED before any run)

Paper research only. Written and committed BEFORE any backtest of these rules. 5 ideas x 3 variants = **15 variants**, all reported.

## How the 5 were picked
Lead's candidate list vs `docs/TESTED_AND_REJECTED.md` + `research/writeups/edge-*` + the 12-07 quant hunt:
already tested and rejected, NOT re-run: Gao intraday momentum / last-30-min (all forms), overnight-return reversal at the open
(overnight_inventory_fade, gap fade, Globex drift follow/fade at 10:00), month-end last-2-days flow, Monday/Friday/weekday
(edge C, Friday fade), vol-managed sizing (quant vol lane), NQ-ES spread / pairs, OpEx week/Friday direction, GEX day switch,
Heston-Korajczyk-Sadka half-hour periodicity, unconditional overnight drift, Zarattini noise band (already a bot).
New ideas with published evidence that were NOT found in any of those files:

| # | Idea | Source |
|---|---|---|
| E1 | European-open drift 01:30-03:30 ET, stronger after a US selloff (dealer inventory) | Boyarchenko, Larsen & Whelan, "The Overnight Drift", RFS 36(9) 2023; Bondarenko & Muravyev, "Market return around the clock", JFQA 58(3) 2023. NOTE: the authors' own 2026 NY Fed post says the 2-3am drift is ~0 since 2021. |
| E2 | Large opening move reverses (fade the first 30 min) | Grant, Wolf & Yu, "Intraday price reversals in the US stock index futures market: a 15-year study", JBF 29(5) 2005; Yu, Rentzler & Wolf, "NASDAQ-100 index futures: intraday momentum or reversal?", JOIM 3(3) 2005 |
| E3 | FOMC-cycle even weeks earn the equity premium | Cieslak, Morse & Vissing-Jorgensen, "Stock returns over the FOMC cycle", JF 74(5) 2019 |
| E4 | Option-expiry pinning to strikes | Golez & Jackwerth, "Pinning in the S&P 500 futures", JFE 106(3) 2012 (options on futures settle on the futures, so futures strikes are valid; no cash basis issue) |
| E5 | Tug of war: the intraday (RTH) component of returns persists day to day | Lou, Polk & Skouras, "A tug of war: overnight versus intraday expected returns", JFE 134 2019; Yu, Rentzler & Wolf 2005 |

## Common rules (all variants)
- Data: `data/NQ_5m.csv` (TradingView NQ1!, back-adjusted, roll seams respected), 2021-10-18 .. 2026-12-11. FOMC dates
  `data/news/events.csv`. GEX `data/GEX_1d.csv` (used with a 1-day lag). Futures only.
- Engine: `harness.py` (copy of the 12-07 quant harness): next-5m-bar-open entry, 1 tick slippage every fill, $1.90 RT per
  micro, stop before target inside a bar, never across a roll.
- Size: $250 risk per trade, micros = max(1, floor(250 / (stop pts x $2))), capped at 40. Flat by 15:55 ET unless stated.
- ATR14 = 14-day mean of RTH high-low (prior days only).
- Splits: **2021-25** (2021-10..2025-12), **2026 H1** (Jan-Jun), **2026 H2** (Jul-Dec 11).

## Variants
E1 European-open drift. Signal 01:30 ET (trading day D), long, exit 03:30 ET (time). Stop 1 tick under the 00:30-01:30 low,
   at least 0.10 x ATR14 away. Prior RTH return = D-1 RTH close - RTH open.
 - E1a every day. E1b only if prior RTH return < 0. E1c only if prior RTH return <= -0.5 x ATR14.
E2 Opening reversal. m = 09:55-bar close - 09:30 open; s = mean |m| over the prior 20 days. At 10:00 fade m (side = -sign m),
   stop 1 tick beyond the 09:30-10:00 extreme on m's side, target = the 09:30 open, else out 15:55.
 - E2a |m| >= 1.0 s. E2b |m| >= 1.5 s. E2c |m| >= 1.0 s AND the overnight move (18:00 open -> 09:25 close) has m's sign.
E3 FOMC cycle. Day k = trading days since the latest FOMC decision day (decision day = 0; the day before a decision = -1).
   Even week = k in {-1,0,1,2,3, 9..13, 19..23, 29..33}. Long only.
 - E3a long 09:30 -> 15:55 on even-week days, stop 1 tick under the overnight (18:00-09:25) low, at least 0.25 x ATR14.
 - E3b long 18:00 (start of day D) -> 15:55, stop 1.0 x ATR14 below entry.
 - E3c E3a only when the prior 5 RTH closes are down in total (Fed-put reading).
E4 Pinning. At 14:30 ET: L = nearest 100-pt NQ level, d = L - price (14:25 bar close). If 8 <= |d| <= min(60, 0.35 x ATR14):
   trade toward L, target L, stop |d| on the other side, out 15:55.
 - E4a 3rd Friday of the month only. E4b every Friday. E4c every weekday with prior-day GEX >= its 250-day median.
E5 Tug of war. side = sign(D-1 RTH close - D-1 RTH open). Enter 09:30 open, out 15:55, stop 1 tick beyond the overnight
   (18:00-09:25) extreme against the side, at least 0.25 x ATR14.
 - E5a every day. E5b only if |D-1 RTH return| >= 0.5 x ATR14. E5c only if the overnight move has the opposite sign of side.

## PASS bar (all of it, per variant)
1. Net $ > 0 and PF >= 1.15 in EACH of 2021-25, 2026 H1, 2026 H2.
2. 2-4 trades/week over 2026 (owner rule; fewer = can only be a paper add-on, not a card).
3. Placebo p (200 draws; time placebo for the long-only E1/E3, direction placebo for E2/E4/E5) < 0.05 after Holm over 15.
4. Reported for every variant: trades/wk, PF, net $, $/month, max DD $, MFFU 50K eval pass/fail + median days to pass
   (target +$3,000, $2,000 EOD trailing floor locking at +$100, closed-trade equity, a new eval started every 5 trading days,
   60-session cap; price $91.80).
"Nothing survives" is an allowed answer. No live file is touched.
