**Verdict: REJECT all 14 skip rules. LIT's losers look the same as its winners at entry; no feature tells them apart.**
12 months (Dec 1 2025 - Dec 3 2026): 142 trades, 2.7/wk, PF 3.36, +$40,815 (+$3,271/mo), max DD -$2,266. 65 losers cost -$17,294.
Every loser is a plain -1R stop (49, -$14,921) or a 15-minute cut (15, -$2,299). None was ever +1R first (the BE rule saves those).
Half the losers (32 of 65) never went +0.25R our way: the read was simply wrong, and nothing at entry flags them.
Trend / EMA / MACD / level / late-entry / chop / news filters all cut more winner $ than loser $ (Jan-Jun -$163 to -$4,551/mo).
Real leak is not the losers: 43 trades reached +1R then scratched at BE (~$0), and the Oct 17-Dec 3 slump is 0 target hits in 10 trades.

# WAVE 1211 lane lit-autopsy: why LIT loses, trade by trade

Pre-registered: `DESIGN.md` (commit 182ac8a5, before any feature or result). Code: `feats.py` (shared feature set), `autopsy.py`
(ledger + causes + big 20), `rules.py` (14 skip rules). Data: `ledger_12m.csv` (142 trades, every brief column), `ledger_2021_25.csv`
(511 trades, 5m), `causes.json`, `big20.md`, `rules.json`. Backtest-derived tables only.

Base = live LIT exactly as the bot runs it (`live_model_lit.json` through `tools/aegis_litbase.run` -> `engine/lit.py run_x`, 1m entries
from 2025-12-29, 5m before; identity-checked by AEGIS = stored run `lit_live`). Costs $1.90/micro RT + 1 tick on market entries and
stop/BE/EOD/15-min exits. Size = the LIT size rule of the run ($800 risk to a 20-pt stop, less for wider stops). Eval: fresh Builder
50K at run size, 25K at half size, started every session, 30 sessions forward (the two come out identical: the 25K is a half-scale 50K).

## Base by period

| period | trades/wk | win % | PF | net $ | $/month | max DD | 50K (25K same at half size): pass 10d / fail 10d / pass 30d / fail 30d / median days |
|---|---|---|---|---|---|---|---|
| Jan-Jun 2026 (pick) | 3.12 | 58.8 | 4.92 | +33,666 | +5,523 | -2,266 | 30.5 / 1.6 / 66.4 / 13.3 / 11 |
| Jul 1-Oct 16 (check) | 2.56 | 50.0 | 2.88 | +9,836 | +2,648 | -1,577 | 23.1 / 0 / 57.7 / 0 / 14 |
| Oct 17-Dec 3 (forward) | 1.47 | 30.0 | 0.02 | -1,382 | -854 | -1,385 | 0 / 0 / 0 / 0 / - |
| 12 months | 2.71 | 54.2 | 3.36 | +40,815 | +3,271 | -2,266 | 23.7 / 2.3 / 51.5 / 13.0 / 12 |
| 2021-25 (5m reference) | 2.38 | 53.6 | 0.99 | -664 | -13 | -20,662 | 6.2 / 13.9 / 18.5 / 49.0 / 15 |

("win %" counts the 43 BE scratches as wins; real target hits are 26 of 142.)

## Where the money goes (12 months, 142 trades)

| exit | trades | R | $ |
|---|---|---|---|
| TARGET | 26 | +131.5 | +53,163 |
| EOD (flat 15:55 in profit) | 9 | +15.0 | +4,841 |
| BE scratch (was +1R, came back) | 43 | +0.1 | +31 |
| 15-minute cut | 15 | -7.3 | -2,299 |
| STOP | 49 | -50.4 | -14,921 |

- Losers by how far they went our way first: 32 never reached +0.25R, 15 reached 0.25-0.5R, 18 reached 0.5-1R, **0 reached +1R**.
- The biggest $ losers are the biggest SIZE, not the worst trades: all 20 are -1.0 to -1.1R; the top one (-$878, Dec 24 2025) had an
  11-pt stop, so it carried the most micros. Size follows the stop exactly as designed.
- Stops under 30 pts: 26 trades, +40.4R, +$25,980 (64% of the year's $). London session: 109 of 142 trades, +$34,512.
- Oct 17-Dec 3 slump (10 trades, -$1,382): 5m ATR in the top 15% of the last 60 sessions on 7 of 10, stops 42-68 pts (small size,
  losses only -$130 to -$350), targets 4-7.7R = 250-500 pts away, **0 target hits**; two trades ran +1.7R and +4.07R (Dec 2) and were
  scratched at BE. It is a no-winners stretch, not a big-losers stretch.

## A cause for every loser (pre-registered taxonomy, first match wins; every row in `ledger_12m.csv` column `cause`)

| primary cause | 12-month losers | $ |
|---|---|---|
| into_level (an untaken level inside 1R) | 42 | -10,552 |
| late_entry (> 60 min after the sweep) | 9 | -2,349 |
| plain (went 0.25-1R our way, then stopped) | 5 | -1,363 |
| no_follow (never +0.25R, nothing else explains it) | 4 | -1,101 |
| against_htf (1h and daily trend both against) | 2 | -509 |
| news / chop_low_atr | 1 / 1 | -486 / -641 |
| gave_back / stop_in_noise | 0 / 0 | 0 |

**The honesty check kills these as causes.** A tag is only a cause if losers have it more often than winners. They don't:

| tag | Jan-Jun losers / winners | Jul-Oct 16 | 2021-25 (5m) | Fisher p (Jan-Jun / Jul-Oct / 2021-25) |
|---|---|---|---|---|
| into_level | 76% / 62% | 80% / 65% | 81% / 78% | 0.23 / 0.48 / 0.45 |
| against_htf | 33% / 28% | 30% / 50% | 35% / 38% | 0.63 / 0.33 / 0.46 |
| late_entry | 9% / 23% | 15% / 10% | 23% / 20% | 0.14 / 1.0 / 0.52 |
| chop_low_atr | 9% / 13% | 15% / 10% | 9% / 9% | 0.73 / 1.0 / 0.88 |
| news | 3% / 0% | 0 / 0 | 0.8% / 0.7% | 0.41 / 1.0 / 1.0 |
| stop_in_noise | 0 / 4% | 0 / 5% | 0 / 0.4% | - |

"into_level" tops the list only because a round 100 or VWAP sits inside 1R of almost every LIT entry (stops are 40-60 pts) - winners
too. Medians of 13 numeric features (stop/ATR, room, minutes since sweep, ATR, ADX, RSI, VIX, sweep depth, EMA slopes, MACD, ATR
percentile, stop size) are within noise between losers and winners in every period (`causes.json` "medians").
The 20 biggest losers bar by bar: `big20.md`. Reading them: 10 of 20 never got +0.25R (the sweep did not hold, against us from
the first bars), 2 got +0.3-0.4R, 8 got +0.5 to +0.96R and rolled over just before the 1R BE move; 3 were entered 65-100 min after
the sweep; 1 (May 8 08:23 short) sat within 30 min of a tier-1 release. None was a data or execution error; the stop was 1.4-4.2x
the 5m ATR every time (never inside noise); all 20 lost -1.0 to -1.1R (the $ size is the micros, set by the stop).

## The 14 pre-registered skip rules (Mode A: skipped setup leaves the day free, fixed point; Bonferroni alpha 0.0036)

| id | skip when | setups skipped (all years) | $/month change Jan-Jun / Jul-Oct 16 / Oct 17-Dec 3 / 2021-25 | out-of-sample placebo p | verdict |
|---|---|---|---|---|---|
| S1 | tier-1 news within 30 min | 5 | +80 / 0 / 0 / +13 | no OOS trades | REJECT (no-op out of sample) |
| S2a | against 1h trend | 412 | -2,180 / -2,494 / +392 / +59 | 0.85 | REJECT |
| S2b | against daily trend | 356 | -163 / -3,167 / +395 / +126 | 0.99 | REJECT |
| S2c | against 1h AND daily | 266 | +237 / -2,523 / +63 / +112 | 0.97 | REJECT (in-sample only) |
| S3a | next level < 0.75R | 526 | -1,926 / -656 / +1,535 / -166 | 0.27 | REJECT |
| S3b | next level < 1.5R | 774 | -3,238 / -1,599 / +1,950 / -32 | 0.90 | REJECT |
| S4a | stop < 0.75x 5m ATR | 0 | 0 / 0 / 0 / 0 | - | REJECT (never fires) |
| S4b | stop < 1.25x 5m ATR | 7 | -569 / -1 / 0 / 0 | 0.55 | REJECT |
| S5a | entry > 45 min after sweep | 278 | -3,098 / -186 / +292 / +338 | 0.10 | REJECT |
| S5b | entry > 90 min after sweep | 41 | -1,597 / -11 / 0 / +37 | 0.57 | REJECT |
| S6 | chop (ADX < 18 + low ATR) | 67 | -930 / -523 / 0 / -226 | 0.68 | REJECT |
| S7 | 5m EMA 9/21/50 stacked against | 407 | -4,551 / -2,678 / +442 / -177 | 0.82 | REJECT |
| S8 | 15m MACD histogram against | 543 | -3,992 / -2,803 / +748 / +29 | 0.94 | REJECT |
| S9 | wrong side of 1h EMA50 + EMA200 | 373 | -2,146 / -2,442 / +307 / +64 | 0.90 | REJECT |

Full per-variant trades/week, win %, PF, net, $/month, max DD and 25K/50K eval speed per period: `rules.json`.
Every filter "helps" Oct 17-Dec 3 a little only because LIT lost there - removing any trades helps a losing stretch; it is not evidence.
Why trend / EMA / MACD filters fail: LIT is a reversal entry (a sweep of a high/low, then a change of character). In 2026 its best
trades are the ones taken AGAINST the 1h/daily trend at the turn; a trend filter removes them (S2a cuts Jul-Oct PF 2.88 -> 1.13).

## Prior work this overlaps (TESTED_AND_REJECTED)
News days (2026-12-02 V4-V6, AEGIS news 2026-12-10), context edge L-R1/L-R2 room rules (2026-12-02), dead hours (2026-11-24), order
flow as a LIT filter (2026-11-30 / 12-02 / 12-07), ATLAS small-stop (2026-12-10). Same answer from a different angle: here every rule
was derived from LIT's own losers on live-parity 1m trades with data to Dec 3, and the loser-vs-winner check was done first.

## What this means for the owner
- There is no hidden "reason it loses" left at the entry: LIT wins about 1 in 5 trades big (+5R) and loses about 1 in 3 for -1R.
  The losses are the price of the big winners, and filters built on EMAs, MACD, trend, levels or timing cut the big winners too.
- The places worth money are AFTER entry (the exits lane): 43 of 142 trades reached +1R and were scratched at BE for $0; Dec 2 ran
  +4.07R and paid nothing. Prior BE / partial / trail tests (2026-11-24, 12-01) were rejected, so that needs the exits lane's proof.
- The Oct 17-Dec 3 slump (-$1,382, 10 trades) is small losses and no target hits in a high-volatility stretch; by AEGIS litbase that
  run has about a 4% chance under the 2026 backtest. Keep the AEGIS "LIT is broken" line (next 10 trades below -4.2R) as the trigger.
