# WAVE 1211 lane freq-c: MORE TRADES FROM WHAT WE HAVE (pre-registered 2026-12-11, BEFORE any result below was computed)

PAPER RESEARCH ONLY. Nothing live changes (no live_model*.json, no engine/ edit). Code `freqc.py` (this folder) ->
`results.json`, write-up `RESULT.md`, `summary.json`. Futures data only (data/NQ_*.csv TradingView NQ1!, ends 2026-12-03).

## What was already rejected (docs/TESTED_AND_REJECTED.md) and what is different now
- "Time windows removed" (2026-11-24, research/notime): LIT whole day and ATLAS members at any time LOST money vs today.
  "LIT all-hours / Asia / per-session" (2026-10-18, lit-all-hours.md) rejected. "Monday / 10 / 20-day levels" (lit-gap-audit,
  2026-10-20) gave 0 new trades. "Walk-forward portfolio" (2026-11-24) and "stacking a 2nd entry" (2026-12-02) rejected.
- NEW here: (1) every stream rebuilt on the data to 2026-12-03, so the Oct 17 - Dec 3 slow stretch is scored for the first time
  (all earlier stores end Oct 16); (2) LIT all-hours on TODAY's live settings (live_model.json lit, t_check + be_off; the Oct 18 /
  Nov 24 run used the pre-upgrade base); (3) "LIT at more levels" = every session box counts as swept liquidity (sweep_names
  None) instead of the live sweep set, never scored on the live settings; (4) the WHOLE stack on ONE fresh eval with the
  brief's eval-speed numbers (median trading days to pass, pass/fail within 10 and 30 days, Builder 25K and 50K) and the
  daily-P&L correlation between every stream; (5) order flow (HC / DF) placed next to the stack on the days it exists.

## Streams (each one position at a time inside itself; costs in)
| id | stream | how built |
|---|---|---|
| L0 | LIT live (today) | tools/lit_final.run(live_model.json lit) on every session in the data to 2026-12-03 |
| L1 | LIT all hours | L0 + all_hours=True on candidates(evening=True), entries 18:00-15:30, max 1 a day (the lit_hours_full options) |
| L2 | LIT more levels | L0 + sweep_names=None (all session boxes + PD/PW/PM count as the swept level) |
| A0 | ATLAS today | engine/second.run live cfg, 3 members, replayed month by month 2021-11..2026-12 (5m before 2026, 1m in 2026) |
| A1 | ATLAS any time | the research/notime "any" windows (EMA 00:00-15:55 incl. Mondays, MACD 18:00-15:55, S/R 00:00-15:55) |
| B0 | BLITZ | stored run blitz_2026_backtest (ends 2026-10-16: it is NOT rebuilt; Oct 17 - Dec 3 reported as "no data") |
| OF | order flow HC + DF | engine/of_cont on the 53 cloud tick days (2026-09-27..11-26) only: IN-SAMPLE, flag row, never in a pick |
Costs: LIT engine/costs.py (as stored runs); ATLAS backtest cost AND the measured +4.9 ticks/entry (research/aegis item 4),
both reported; BLITZ stored fills; OF $2.90 a micro trade (of_cont).

## Stacks (one shared account: one position at a time, first in keeps it, ties LIT > ATLAS > BLITZ > OF, ATLAS never opposite
an open LIT, flat by 15:55)
| id | members |
|---|---|
| S0 | L0 + A0 (today's two live strategies) |
| S1 | L0 + A0 + B0 |
| S2 | L1 + A1 + B0 (everything at all hours) |
| S3 | L2 + A0 + B0 (more levels) |
| S4 | S1 + OF (only Sep 28 - Nov 26; flag row) |

## Sizes and evals
Each stream's own stored backtest $ (its native size: LIT size rule, ATLAS $500 member size, BLITZ live eval size). Builder 50K
eval at x1.0, Builder 25K eval at x0.5 (the notime / portfolio convention), so the 25K numbers are a $-scaled copy.
Eval sim (daily level, open losses count): fresh eval started on EVERY session; Builder 25K +$1,500 target, $1,000 EOD trailing
floor locking at +$100, $600 soft day; Builder 50K +$3,000, $2,000, lock +$100, $1,000 soft day. Reported: median trading days
to pass (passes only, and over all starts with unpassed = censored at 30), pass % and fail % within 10 and within 30 trading
days. Also per span: trades/week, win %, PF ($), net $, $/month, max DD $.
Spans: 2021-11..2025 (5m), 2026 Jan-Jun (pick), 2026 Jul 1 - Oct 16 (check), 2026 Oct 17 - Dec 3 (extra forward).

## Verdict rules (fixed now)
A variant (L1, L2, A1, S1, S2, S3) "PASSES" only if vs its base (L1/L2 vs L0, A1 vs A0, S1/S2/S3 vs S0):
1. more trades a week in every span, AND
2. net $ not lower in Jan-Jun AND Jul-Oct AND 2021-25 (LIT variants: Jan-Jun pick, Jul-Oct check, 2021-25 reference must not
   lose more than $50/month vs the base), AND Oct17-Dec3 not lower by more than $500 (short span), AND
3. Builder 25K 30-day fail % not higher by more than 3 points in either 2026 half and pass % not lower, AND
4. the trades the variant ADDS (in the variant, not in the base) have mean $ > 0 with bootstrap p < 0.05 / 6 = 0.0083
   (Bonferroni over the 6 tested variants), pooled over all spans outside Jan-Jun 2026.
Otherwise REJECT (in-sample-only gains are a rejection). S4 / OF is reported, never judged (53 in-sample days).
Correlation: Pearson of daily $ between every pair of streams on all shared sessions, reported per span.
Variants counted: 6 judged + 1 flag = 7. No tuning after the first run; a bug fix is logged in RESULT.md.

## Design fixes (logged before any L2 / stack number was seen)
- 2026-12-11: live_model.json lit already has sweep_names None (every session box, PD/PW/PM, gaps, build-ups count), so the
  first L2 was identical to L0 (641 = 641 trades, checked, no P&L looked at). L2 is now the only levels the engine has left:
  extra box ny8_830 (08:00-08:30) + extra_levels mon / d10 / d20 (Monday high/low, 10/20-day highs/lows). Same rules otherwise.
- L0 parity: L0 up to 2026-10-16 == stored run lit_live trade for trade (631 trades, $ identical).
