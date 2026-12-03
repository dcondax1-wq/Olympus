# Liquidity draws: which pools get taken, and when (2026-12-03): RESULT

Research only. Paper. Nothing live changed. Owner ask: "learning the market, how it moves, draws on liquidity".
Data: NQ futures 5m bars `data/NQ_5m.csv` (TradingView NQ1! / NinjaTrader, back-adjusted) 2021-10 to 2026-12-02, VIX_1d. No Yahoo.
Code: `study.py` (the study), `filters.py` (LIT / ATLAS filter test), `tools/liquidity_draws.py` (shared level code + the live
product), `tests/test_liquidity_draws.py` (22/22, incl. no look-ahead). Output for the dashboard: `tools/web_public/nq/liquidity_draws.json`.

## What was measured
13 pools every day: prior day high/low, prior week high/low, prior settle (16:00 close), Asia high/low (20:00-00:00), London
high/low (02:00-05:00), overnight high/low (18:00-09:30), nearest untaken equal highs / equal lows (two 5m swings within 0.1 ATR).
At 8 times of day (02:00, 03:30, 05:00, 09:30, 10:30, 12:00, 13:30, 15:00 ET) every pool still untaken is a case; the answer is
"traded through by 16:00 ET?" (1 tick through; the settle only needs a touch). A weekly level already run earlier in the week,
or a level the market opened beyond, counts as taken. 56,815 cases on 1,261 days.
Rules were written in `study.py` before the results: the odds table is distance (in average daily ranges, ADR = mean 18:00-17:00
range of the last 14 days) x time of day, **fit on 2026 Jan-Jun only**, checked on Jul-Oct 2026, 2021-25 and Nov 2026. A factor
(pool type, side taken first, VIX band, ADR regime) counts only if Holm p < 0.05 in 2021-25 AND same sign with p < 0.05 in Jul-Oct
AND same sign in Jan-Jun.

## The answer in one line
**Where price goes by the close is almost all distance and clock.** Odds fit on Jan-Jun 2026 alone still score AUC 0.92 on
Jul-Oct, 0.90 on 2021-25 and 0.89 on unseen Nov 2026 (Brier 0.103 vs 0.166 base rate on Jul-Oct). Pool type mostly adds nothing,
with one clear exception: **prior-WEEK highs and lows are walls-ish: they get taken far less often than their distance says.**

## Odds a pool gets taken by 16:00 ET (fit 2021-10 .. 2026-10, n per cell 55-1,400)
ADR right now (14 days to 2026-12-02) is about 950 NQ points, so 0.1 ADR = about 95 points; in calm 2026 months it was 300-400.

| Distance from price (ADR) | 02:00 | 09:30 | 10:30 | 12:00 | 13:30 | 15:00 |
|---|---|---|---|---|---|---|
| under 0.05 | 94% | 96% | 89% | 95% | 84% | 74% |
| 0.10-0.15 | 83% | 79% | 76% | 63% | 60% | 36% |
| 0.20-0.30 | 67% | 60% | 51% | 41% | 26% | 11% |
| 0.30-0.40 | 56% | 47% | 34% | 22% | 17% | 6% |
| 0.50-0.75 | 28% | 27% | 16% | 8% | 4% | 1% |
| 0.75-1.0 | 16% | 15% | 6% | 3% | 1% | 0% |
| over 1.0 | 1-9% | 1-5% | 0-3% | 0-1% | 0-1% | 0% |

- **The first RTH hour does the work:** of the pools still open at 09:30 that get taken, 64% go in 09:30-10:30, 14% in the next
  hour, then 5-7% an hour. A pool 0.3 ADR away is a coin flip at 09:30 but only 22% by 12:00.
- At 09:30 (2021-25 / Jan-Jun / Jul-Oct, pools still untaken): overnight high taken by the close 64% / 62% / 44% (N 1,027 / 123 / 86),
  overnight low 60% / 53% / 56%, equal highs 63% / 72% / 53%, equal lows 65% / 63% / 56%, London high 55% / 59% / 51%,
  prior day high 28% / 34% / 13%, prior day low 25% / 15% / 14%, prior week high 10% / 6% / 5%, prior week low 6% / 5% / 8%.
- Calibration: when the table says 50-60% the pool goes 55% (2021-25) / 50% (Jul-Oct); 80-90% -> 84% / 86%. Jul-Oct and Nov 2026
  took fewer mid-distance pools than the table says (40-50% says -> 29-31% happened): the recent market is a bit less "magnetic".

## Factors beyond distance (observed / expected from the Jan-Jun distance table)
| Factor | Jan-Jun 2026 | Jul-Oct 2026 | 2021-25 (Holm p) | Nov 2026 | Counts? |
|---|---|---|---|---|---|
| Prior week high | 0.50 (549) | 0.35 (464) | 0.69 (4,874; 3e-19) | 0.00 (144) | **YES: taken half as often** |
| Prior week low | 0.76 (631) | 0.66 (404) | 0.78 (5,695; 4e-6) | 1.52 (108) | YES (weaker; Nov opposite) |
| High-ADR regime | 0.99 | 0.84 | 0.98 (0.025) | 0.82 | yes, tiny (it is really "recent years": ADR median 329 pts) |
| Prior day high | 1.15 | 0.57 | 0.91 (5e-5) | 0.32 | no (flips Jan-Jun) |
| Equal highs | 1.11 | 0.91 | 1.04 (0.002) | 0.77 | no (flips Jul-Oct) |
| Equal lows / Asia / London / overnight H/L | 0.88-1.12 | | 0.99-1.03 (n.s.) | | no |
| Opposite side taken first | 0.98 | 0.77 | 1.03 | 0.75 | no (flips) |
| VIX band (<15 / 15-20 / 20-25 / 25+) | 0.96-1.07 | 0.84-1.19 | 0.95-1.04 | 0.70-0.88 | no |

The live odds apply the three that counted as logit shifts (weekly high -0.53, weekly low -0.09, high ADR -0.07).
This agrees with the 2026-12-02 liquidity hub (levels are not magnets beyond distance) and refines one point: the equal-highs
"get run" result there does not hold on Jul-Oct here.

## LIT / ATLAS filter ideas (proof protocol, picked on Jan-Jun 2026, costs in, research only)
Trades: `research/anatomy/trades_lit.json` / `trades_atlas.json` (live rules, through 2026-10-14). 3 pre-registered filters x 2 bots,
permutation p vs random skips of the same count, Holm over 6. Eval pass speed not simulated (no filter got that far).
| Filter | Bot | trades/wk H1 / JulOct / 21-25 | PF | $/month H1 / JulOct / 2021-25 | max DD H1 / JulOct | Holm | Verdict |
|---|---|---|---|---|---|---|---|
| none (today) | LIT | 3.11 / 2.67 / 2.33 | 4.98 / 2.91 / 1.01 | $5,728 / $2,873 / $25 | -$2,196 / -$1,396 | | |
| F1 skip when the pool against is likelier | LIT | 1.94 / 1.73 / 1.61 | 3.98 / 3.73 / 0.89 | $2,826 / $2,445 / -$151 | -$1,923 / -$1,847 | 1.0 | NO |
| F2 skip a long with an untaken weekly high before target | LIT | 3.03 / 2.53 / 2.24 | 5.11 / 3.48 / 1.02 | $5,764 / $3,122 / $31 | -$2,196 / -$1,231 | 1.0 | NO (better all 3 but 2 trades skipped H1) |
| F3 = F2 both ways | LIT | 2.99 / 2.47 / 2.20 | 5.11 / 3.57 / 1.01 | $5,764 / $3,152 / $23 | | 1.0 | NO |
| none (today) | ATLAS | 4.36 / 3.40 / 5.13 | 3.02 / 2.73 / 1.09 | $4,349 / $2,383 / $300 | -$1,533 / -$1,224 | | |
| F1 | ATLAS | 2.80 / 1.93 / 3.45 | 3.69 / 1.83 / 1.07 | $3,548 / $729 / $157 | -$1,034 / -$1,354 | 0.67 | NO |
| F2 | ATLAS | 4.16 / 3.33 / 4.88 | 3.12 / 2.73 / 1.09 | $4,381 / $2,383 / $274 | -$1,533 / -$1,224 | 1.0 | NO |

**Verdict: no edge for a filter.** Trading with the likelier draw (F1) cuts half of LIT's money: LIT's winners are reversals AWAY
from the nearest pool, which is the point of the strategy. The weekly-wall idea (F2) is the right sign everywhere for LIT (+$36 /
+$249 / +$6 a month) but skips 2 trades in Jan-Jun and 19 in five years: too rare to prove. WATCH only; nothing to change.

## What it is good for
Live odds (`tools/liquidity_draws.py`, red team 2026-12-03): between checkpoints the odds are interpolated in time (after
15:00 toward 0 at 16:00). Reading the last checkpoint's row as-is over-stated them on 51,693 off-checkpoint cases (10:00:
33.8% said vs 29.6% happened; 15:50: 5.1% vs 2.1%; all: 23.7% vs 21.3%); interpolated says 21.2% overall with a lower Brier at
every time tested. When the newest bar is over 30 min old during the session the odds are paused (`stale: true`). A high-side
pool exactly at price now counts as above and untaken (was marked taken; 10 of 107,676 level-checkpoints in the study, table
not refit for that).
Context on the dashboard: which pools are still open, which side was taken, and honest odds that each gets reached by the close.
Rule of thumb for the owner: a pool more than 0.5 ADR away after 10:30 is unlikely (under 16%); a prior-week high/low is about half
as likely as its distance suggests.

Run: `python -X utf8 research/liquidity-draws-2026-12-03/study.py --rebuild` (12 s), `python -X utf8 research/liquidity-draws-2026-12-03/filters.py`,
`python tools/liquidity_draws.py --print`.
