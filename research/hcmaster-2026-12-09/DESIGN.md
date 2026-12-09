# HC master: pre-registration (written BEFORE any check-period run)

Paper research only. Nothing here trades, sizes, arms, routes or touches live config / control.
Strategy: **HC** = first-hour CVD continuation, frozen in `engine/of_candidates.py` (`signal("HC", s)`), price-only twin **HP**.

## The exact base rules (read from the code)

| piece | rule |
|---|---|
| session | weekday RTH 5m bars 09:30-15:55 ET, >= 40 bars, bar 11 must be the 10:25 bar |
| signal | price move = close of the 10:25 bar - open of the 09:30 bar (the first hour, 12 bars). HC: CVD of those 12 bars (sum of buy - sell) has the SAME sign as the move. HP: the move only (no flow). move = 0 -> no trade |
| entry | market at the 10:30 bar's open, in the direction of the move; one trade a day |
| stop | 1 tick beyond the first-hour range (long: 09:30-10:25 low - 1 tick; short: high + 1 tick) |
| size / skip | 1 micro MNQ ($2/pt); skip when risk is outside 3..200 points |
| target | one target at 2R |
| time exit | the 15:55 bar's close |
| fills | a bar touching both stop and target = stop; stop and target fill at their price |
| costs | $2.90 a trade ($1.90 commission + 1 tick slippage each side) |

## What step 2 found (pick period 2021-10-18..2024-12-31 of the NQ1! 5m bars only, HP: 769 trades, PF 1.33)

(`anatomy.json`, `run_anatomy.py`; the check periods were not looked at for this.)

- The money: 350 trades held to 15:55 made +$31.1k (+0.40R each), 126 targets +$36.1k, 293 full stops -$48.5k.
- Losers: 40% never reached +0.25R (the first hour WAS the move and it turned); 37% were +0.5R first; **15% were +1R first
  and still hit the full stop** (~59 trades, ~-$8k).
- Winners need room: median MAE 0.31R, 80th pct 0.63R; a stop at the first-hour mid or the 10:00-10:25 swing kills them.
- Quiet days lose the edge: overnight range < 0.50 x ATR14 (lowest tercile) PF 1.12, mean R +0.02 vs 1.29-1.56 on the rest;
  first-hour range < 0.45 x ATR PF 1.17.
- Weak first-hour closes lose the edge: 10:25 close in the inner part of the first-hour range (lowest tercile, < 0.68 of the
  range in the trade's direction) PF 1.26 / +0.08R vs PF 1.44 / +0.12R when it closed near the extreme.
- No pattern worth using (or already rejected for other rules): weekday, VIX band, gap, prior-day / 5-day / 20-day trend,
  news days (25 trades), VWAP distance. Target size barely matters (1R..3R or none: PF 1.28-1.33).
- On the 44 real order-flow days (in-sample, direction only): HC 16 trades PF 2.93 +$2,098, HP 22 trades PF 3.25 +$3,142: the
  6 trades the CVD filter dropped made +$1,044. Flow is not what makes HC win on these days.

Exploration count (honest, for the DSR): 18 variants looked at on 2021-24 (targets 1/1.5/3/none, BE 1R/1.5R with and without
target, 2 tighter stops, 5 filters, 2 combinations). Plus the 3 changes + HC2 below and the base = **N = 25** for the DSR.

## The 3 changes (parameters fixed here)

| id | change | mechanism (from step 2) | exact rule |
|---|---|---|---|
| **C1 BE1** | breakeven at +1R | 15% of losers were +1R first, then took the full stop | once a 5m bar's high (long) / low (short) reaches entry +/- 1.0 x risk, the stop becomes entry +/- 1 tick from the NEXT bar on. Target 2R and 15:55 exit unchanged; a bar touching both = stop |
| **C2 QON** | skip quiet overnights | continuation needs a market that is moving; narrow overnight = rotation day | no trade when (overnight high - overnight low) < 0.50 x ATR14. Overnight = the 15.5 h before 09:30 (= `of_candidates` onh / onl). ATR14 = mean of the prior up-to-14 RTH session ranges (09:30-15:55 high - low), needs >= 5 prior sessions, else no trade |
| **C3 SCL** | strong first-hour close | the first hour should still be in control at 10:25, not already giving back | no trade unless the 10:25 close sits in the outer third of the 09:30-10:25 range in the trade's direction: long (c - low)/(high - low) >= 2/3; short (high - c)/(high - low) >= 2/3 |
| **HC2** | HC + C1 + C2 + C3 | | price twin **HP2** = HP + C1 + C2 + C3 |

## How it is judged (fixed now)

- Data: NQ1! 5m futures bars (TradingView export, `data/NQ_5m.csv` via `research/kit`), 2021-10-18..2026-12-03. Never Yahoo/CFD.
- On bars the base is HP (no order flow on bars) and each change is applied to HP; HC2's price part = HP2.
- Pick period 2021-10-18..2024-12-31 (already used above). **Check periods: 2025, 2026 H1 (Jan-Jun), 2026 H2 (Jul-Dec 3)**, each alone.
- **A change survives only if, in EVERY check period, its PF and its mean R are both higher than the base's, and its net $ is
  > 0** (costs in, 1 MNQ).
- Luck tests on HP2 (all check periods together): random-direction placebo (same days, same stop distance, same exits,
  2,000 draws) and random-day placebo (same side / stop distance / exits on a random other session within +-20 calendar
  days, 500 draws), p = share of draws with net >= actual; deflated Sharpe (kit `stats.deflated_sharpe`, daily P&L incl.
  zero days, N = 25). Kit survivor bar for a real lead: placebo p < 0.05 both, DSR >= 0.95.
- **Wiring for the PC:** HC2 (+ HP2) are added as frozen names to `engine/of_cont.py` ONLY if HP2 survives the rule above in
  all three check periods. Otherwise nothing is wired and each failed change gets one line in `docs/TESTED_AND_REJECTED.md`.
- Money (step 4) for base, C1, C2, C3, HP2 per period: trades/week, PF, net $, $/month, max DD (1 MNQ), and the
  `research/kit/mc.py` Builder 50K eval ($3,000 target, $2,000 trailing room, 1,000 paths, 120 sessions, 5-day blocks):
  pass %, fail %, median days to pass. Sizing = the kit's live-style eval sizing (room_f 0.4 of the room, <= 40 micros);
  the frozen HC code's own 1 MNQ is also shown.
- Then HC2 vs HC on the 44 real order-flow sessions (2026-09-28..11-26), direction only (ATR14 from the futures bars for
  those dates, overnight from the order-flow summaries).
