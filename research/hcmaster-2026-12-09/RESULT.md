# HC master (2026-12-09): why the first-hour continuation wins and loses, and 3 pre-registered fixes

Paper research only. Nothing here trades, sizes, arms, routes or touches live config / control.
Pre-registration: `DESIGN.md` (commit 4bef93a09, written before any check-period run).
Re-run: `python -X utf8 research/hcmaster-2026-12-09/run_anatomy.py` (steps 1-2, `anatomy.json`) and
`python -X utf8 research/hcmaster-2026-12-09/run_test.py` (steps 3-4, `results.json`), ~20 s each.

## Verdict in one line

**Nothing beats the base out of sample. All 3 changes and the combined HC2 fail 2025** (and C3 / HC2 also fail 2026 H2).
HC2 is NOT wired for the PC; HC stays as frozen. 4 lines added to `docs/TESTED_AND_REJECTED.md`.

## The rules (from `engine/of_candidates.py`)

First hour = the twelve 5m bars 09:30-10:25. If price (10:25 close - 09:30 open) and the CVD of those bars point the same way
(HC; HP = price only), buy/sell the 10:30 open that way. Stop 1 tick beyond the first-hour low/high. One target 2R, else out at
the 15:55 close. A bar touching both = stop. 1 MNQ ($2/pt), $2.90 a trade, skip when risk is outside 3..200 points. One a day.

## Step 1: reproduce

| run | sessions | trades | /week | PF | net $ | win % | avg win $ | avg loss $ | median MFE / MAE (R) |
|---|---|---|---|---|---|---|---|---|---|
| HC, 44 real order-flow days (Sep 28-Nov 26 2026) | 44 | 16 | 1.8 | 2.93 | +2,098 | 56 | +354 | -155 | 0.73 / 0.60 |
| HP, same 44 days | 44 | 22 | 2.5 | 3.25 | +3,142 | 59 | +349 | -155 | 1.00 / 0.68 |
| HP, NQ1! 5m bars 2021-10-18..2024 | 828 | 769 | 4.6 | 1.33 | +18,639 | 49 | +197 | -143 | |
| HP, bars 2025 | 257 | 207 | 4.0 | 1.22 | +3,688 | 49 | +202 | -161 | |
| HP, bars 2026 H1 | 127 | 77 | 3.0 | 0.96 | -344 | 43 | +230 | -181 | |
| HP, bars 2026 H2 (to Dec 3) | 112 | 67 | 3.0 | 1.35 | +2,329 | 49 | +272 | -196 | |

The futures bars give exactly the same HP trades (side and exit) as the order-flow summaries on all 44 overlapping days.
The PC's full tick year (263 sessions): HC 96 trades PF 1.22 +$1,973 (given). Note the 200-point risk cap: it skips 7% of
sessions in 2021-24 but **39-40% in 2026** (50 of 127 in H1, 45 of 112 in H2): NQ's first hour is now often wider than 200
points, which is why trades/week fell from 4.6 to 3.

## Step 2: anatomy (HP, 2021-24 pick period only, 769 trades; check periods not looked at)

**Where the money comes from and goes**

| exit | trades | net $ | mean R | median time in trade |
|---|---|---|---|---|
| held to 15:55 | 350 (46%) | +31,077 | +0.40 | 5.5 h |
| 2R target | 126 (16%) | +36,066 | +1.97 | 2.4 h |
| full stop | 293 (38%) | -48,503 | -1.03 | 85 min (44% stopped by 11:30) |

**Winners vs losers**

| | winners look like | losers look like |
|---|---|---|
| path | dip little first (median 0.31R against, 80% under 0.63R); median best 1.35R | 40% never reach +0.25R (the first hour WAS the move, then it turned); 37% were +0.5R first; **15% were +1R first and still hit the full stop** |
| first-hour close | 10:25 close near the extreme (median 0.81 of the range in the trade's way) | further inside (0.75) |
| first-hour range / ATR14 | 0.53 | 0.50 (narrowest third: PF 1.17) |
| overnight range / ATR14 | 0.60 | 0.59 (narrowest third: PF 1.12, vs 1.29-1.56) |
| gap, VIX band, weekday, prior-day / 5-day / 20-day trend, VWAP distance, news days | no usable difference (or already rejected for other rules) | |
| stop / target placement | a tighter stop kills winners (first-hour mid PF 1.17, 10:00 swing PF 1.21); target 1R / 1.5R / 3R / none all PF 1.28-1.33 | |

**Order flow (44 real days, in sample, direction only)**: HP beat HC; the 6 trades the CVD filter threw away made +$1,044
(PF 4.4). Inside HC, CVD that was SLOWING into 10:25 did better (10 trades PF 5.1) than CVD still speeding up (6 trades
PF 0.8), and losers had flow turn against them in the 30 minutes after entry (median -148 vs +77 contracts), but that is
after the entry and on 16 trades: no rule can be built on it.

## Step 3: the 3 pre-registered changes + HC2 (on HP; costs in, 1 MNQ)

Survival rule (DESIGN.md): in EVERY check period PF and mean R above the base and net $ > 0. ok / x = beats the base or not.

| version | period | trades/wk | PF | net $ | $/month | max DD $ | win % | mean R | 50K eval pass % (fail %, median days) | pass % at 1 MNQ |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 2021-24 (pick) | 4.64 | 1.33 | +18,639 | +488 | -1,729 | 49 | +0.112 | 35.5 (57.2, 14) | 51.5 |
| base | 2025 | 4.03 | 1.22 | +3,688 | +311 | -3,042 | 49 | +0.118 | 41.6 (45.6, 16) | 33.4 |
| base | 2026H1 | 3.03 | 0.96 | -344 | -59 | -2,651 | 43 | -0.069 | 11.2 (64.0, 14) | 11.1 |
| base | 2026H2 | 2.99 | 1.35 | +2,329 | +451 | -1,327 | 49 | +0.129 | 33.0 (24.2, 21) | 44.0 |
| C1 BE at +1R | 2021-24 (pick) | 4.64 | 1.39 | +19,549 | +512 | -1,844 | 45 | +0.127 | 41.7 (45.9, 17) | 55.5 |
| C1 BE at +1R | 2025 x | 4.03 | 1.26 | +3,788 | +319 | -3,410 | 43 | +0.103 | 45.3 (42.5, 18) | 37.1 |
| C1 BE at +1R | 2026H1 x | 3.03 | 1.00 | -35 | -6 | -2,660 | 39 | -0.039 | 13.4 (52.2, 16) | 13.7 |
| C1 BE at +1R | 2026H2 ok | 2.99 | 1.44 | +2,595 | +502 | -851 | 43 | +0.150 | 38.0 (14.8, 23) | 49.0 |
| C2 skip quiet overnight | 2021-24 (pick) | 3.11 | 1.45 | +17,303 | +453 | -2,015 | 52 | +0.162 | 46.5 (37.5, 23) | 46.9 |
| C2 skip quiet overnight | 2025 x | 2.70 | 1.19 | +2,228 | +188 | -2,295 | 48 | +0.073 | 31.4 (45.9, 21) | 17.4 |
| C2 skip quiet overnight | 2026H1 ok | 2.48 | 1.02 | +119 | +20 | -2,662 | 44 | -0.048 | 20.8 (59.5, 20) | 12.7 |
| C2 skip quiet overnight | 2026H2 ok | 2.63 | 1.46 | +2,525 | +489 | -1,027 | 51 | +0.160 | 38.8 (23.0, 23) | 48.0 |
| C3 strong 10:25 close | 2021-24 (pick) | 3.18 | 1.36 | +14,787 | +387 | -1,649 | 52 | +0.122 | 37.6 (24.0, 28) | 37.2 |
| C3 strong 10:25 close | 2025 x | 2.51 | 1.12 | +1,373 | +116 | -3,062 | 51 | +0.085 | 35.9 (7.7, 31) | 13.4 |
| C3 strong 10:25 close | 2026H1 ok | 1.81 | 1.35 | +1,382 | +236 | -1,122 | 54 | +0.090 | 25.5 (0.0, 42) | 17.8 |
| C3 strong 10:25 close | 2026H2 x | 1.70 | 1.26 | +1,041 | +201 | -1,939 | 53 | +0.040 | 23.1 (0.0, 28) | 22.1 |
| HC2 (all three) | 2021-24 (pick) | 2.21 | 1.54 | +14,520 | +380 | -1,878 | 53 | +0.191 | 57.1 (2.4, 36) | 34.0 |
| HC2 (all three) | 2025 x | 1.71 | 1.07 | +544 | +46 | -1,873 | 48 | +0.066 | 31.0 (3.1, 41) | 3.3 |
| HC2 (all three) | 2026H1 ok | 1.42 | 1.45 | +1,263 | +215 | -1,122 | 53 | +0.134 | 40.0 (0.0, 55) | 11.0 |
| HC2 (all three) | 2026H2 x | 1.52 | 1.36 | +1,091 | +211 | -1,662 | 47 | +0.065 | 25.1 (0.0, 37) | 22.1 |

Eval = `research/kit/mc.py` Builder 50K ($3,000 target, $2,000 trailing room, $1,000 daily stop), 1,000 paths of 120 sessions in
5-day blocks; "eval pass %" uses the kit's live-style sizing (40% of the room on one trade, <= 40 micros); "at 1 MNQ" = the
frozen HC code's size. The rest of 100% are paths still open after 120 sessions (HC2 trades ~1.5 a week, so most are open).

**Luck tests (2025 + 2026 together)**: base HP random-direction placebo p 0.064, random-day p 0.094, deflated Sharpe 0.23;
HC2 p 0.077 / 0.126, DSR 0.14 (N = 25). Neither passes the kit bar (p < 0.05 both, DSR >= 0.95). Over the whole 2021-26 span
the base's DSR is 0.92 (C1 0.96): the edge is mostly a 2021-24 edge.

**HC2 vs HC on the 44 real order-flow days (direction only, in sample)**: HC2 8 trades, PF 6.5, +$1,643, max DD -$292 vs HC 16
trades, PF 2.9, +$2,098, max DD -$292. Better per trade, fewer dollars, far too few trades to mean anything.

## What it means

- HC makes its money from trend days that drift to the close; its losses are first hours that turn out to be the whole move.
  None of the three things that separated winners from losers in 2021-24 (late give-back, quiet overnights, weak 10:25 close)
  held up in 2025. C1 (breakeven at +1R) came closest: higher PF in all three check periods and +$100-310 net each, but a lower
  mean R in 2025 and still a loss in 2026 H1.
- The base itself is weak out of sample on futures bars (2025 PF 1.22, 2026 H1 0.96, placebo p 0.06-0.09, DSR 0.23), and the
  200-point cap now skips 40% of sessions. PF ~1.2 looks like what this rule really is, not bad luck.
- A next idea (NOT tested here, needs its own pre-registration): a risk cap that scales with price or ATR instead of a fixed 200
  points.

## Step 5: nothing wired

HC2 did not survive, so `engine/of_cont.py` / `engine/of_cont_night.py` / `tests/test_of_cont.py` are unchanged (frozen sha
unchanged) and the PC's nightly test is unchanged. One line per failed change in `docs/TESTED_AND_REJECTED.md` (C1, C2, C3, HC2)
and a row in `research/registry/experiments.jsonl`.

## Could not do

- Order-flow conditions can only be tested on the 44 real days (no `of-store` year in the cloud); the PC year is the only
  full-year judge and it was not re-run here.
- No 1m data check of the fills (5m bars, a bar touching stop and target = stop, as the frozen code).
- News days: the repo calendar has 294 high-impact events, so only 25 HC trades fell on them in 2021-24 (too few).
