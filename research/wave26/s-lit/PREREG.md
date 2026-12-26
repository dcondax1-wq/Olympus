# s-lit PREREG (committed before any number of this lane was computed)

Question (owner's wave, row s-lit): LIT lost live and paper. When does it work? Is there ONE simple condition, known before the
trade, that keeps 80% of the profit and drops the bad weeks?
Research only: engine/, live_model*.json untouched, no orders, trading stays OFF.

## Already known (read first, not repeated)
s-litfilters (leave-one-out, market-study rules: 0 pass), s-litfresh (no data fault; London 50% more volatile; volatility pause fails),
regime sizing 11-17, 20 daily signals 12-21, 16 sit-out rules 12-23, 14 skip rules 12-11, trend / level filters 12-11, own-equity gates 12-08 /
12-15 / 12-17. All judged "better than live in both halves". New here: (a) the owner's softer question, keep 80% and lose the bad weeks;
(b) one chance test for the WHOLE family instead of rule by rule; (c) a follow-through meter built from every raw LIT setup, not the
few trades; (d) the same execution in every year; (e) all 2026 trades rebuilt by separate code; (f) how much a sample this size can prove at all.

## Base and periods
Live LIT replay exactly as research/foundry/s-litfilters/run.py (live_model.json lit; $1.90 a micro round trip, 1 tick entry, 2 ticks on a stop
/ market exit). H1 2026-01-01..06-30 | H2 07-01..10-16 | FRESH 10-17..last bar | REF 2021-11-08..2025-12-31.
1-minute bars exist for 2026 only, so REF runs on 5m execution. The regime map is therefore also shown on 5m execution everywhere.
FRESH and REF have been looked at by earlier lanes (their totals are known): nothing here is a truly untouched period.

## Part A: map (descriptive, no pass / fail)
Trades, win %, mean R, $ by: session (02-05, 05-08, 08-09:30, 09:30-15:30), stop size (points; and in 5m ATR), direction, weekday, VXN tercile,
prior-20-day range tercile, prior-day type, and how concentrated the profit is (share of net from the best 5 / 10 / 15 trades).

## Part B: the one-condition scan (fixed list, every one reported)
"Tercile" = against the feature's own values on the prior 252 trading days (min 120), so nothing looks ahead. T = skip top third, B = skip bottom third.
Day features use prior days only (d1-d6) or bars closed before 02:00 (d7).
- d1 VXN prior close T, B | d2 5-day / 20-day mean full-day range T, B | d3 20-day mean range % of price T, B
- d4 prior day efficiency abs(close-open)/range T, B | d5 setup with / against the prior day's direction (skip with, skip against)
- d6 setup with / against the 20-day trend (skip with, skip against) | d7 overnight range 18:00-02:00 / its 20-day mean T, B
- d8 weekday: skip Mon, Tue, Wed, Thu, Fri
- d9 follow-through meter: share of the last 40 finished raw setups (all candidates in the live window, any filter, 5m bars) that reached +1R before the stop
  (stop 1 tick past the sweep, to 15:55): T, B | d10 the same on the last 20 setups passing depth + displacement + inducement: T, B
- s1 keep only 02-05 | only 02-08 | only 05-08 | skip 02-03 | s2 stop / 5m ATR T, B | s3 stop / 20-day mean range T, B
- s4 planned target in R T, B | s5 only the day's first valid setup | s6 skip when no major level swept (major = Asia, London, prior day / week / month)
- s7 longs only, shorts only
Terciles of s2-s4 use the prior 252 candidates that pass the live filters (min 120). A missing feature = the trade is taken.
Each is applied through the engine's skip_keys (the day stays free, as live).

**YES** needs all of: (1) keeps >= 80% of live net in H1 and in H2; (2) the summed loss of losing weeks is cut by >= 1/3 in H1 and in H2;
(3) the FRESH loss is cut by >= 1/3; (4) REF net above live. **CLOSE** = (1) and (2) only.
**Family chance test:** rotate the skip pattern of all conditions together along the trade list inside each period (random offset per period, 5,000 draws,
trade-level removal). p = share of draws in which at least one condition passes the same test. A YES with p >= 0.05 is luck.
Also reported: the LIT adoption rule (net and PF above live in H1 and H2).

## Part C: what a sample this size can prove
Rotation draws give, for a skip-a-third rule, the spread of kept profit by pure chance; and the kept profit an ideal rule would need. Block bootstrap (weeks) of
$/month per period and pooled.

## Part D: live against backtest
(1) Every 2026 trade rebuilt from the 1m bars by separate code (no engine call for fill, stop, breakeven, 15-minute cut, target): entry, exit kind, points.
(2) Bot trades already in research/discretion/d-review/trades_labeled.csv matched to the replay: ticks and R only, no account dollars.
(3) Stress: entry 1 and 2 minutes late; +1 and +2 more ticks on entry and non-target exits.

## Part E: prop view
50K eval from every start day (builder_50k: +$3,000 / $2,000 trailing at the close, live base sizing) and first payout ($1,350 needs a funded 25K;
50K: $2,600, floor -$2,000 to +$100), live against the closest condition: pass %, fail %, median days.

Variants: 41 in part B, 4 in D3. Any idea after the first run goes in an addendum and is labelled post hoc.

## Addendum A (after the first run; everything below is POST HOC and can only weaken or explain, never produce a YES)
First run: 0 of 37 conditions pass (the list above holds 37, not the 41 I wrote). Follow-ups, fixed before running:
- A1 closest rule = d2_T (skip when the last 5 days' range is in the top third against the last 20 days'): the only one near on both halves. 8 neighbours:
  cut-offs 60 / 75 / 80%; short window 3 / 10 days; long window 10 / 40 days; half size instead of a skip. Its own chance value: 5,000 rotations of its skip pattern,
  p = share that keep >= as much in the worse half AND cut >= as much bad-week loss in the worse half. Evals for it.
- A2 half size for every rule (from the same runs, by arithmetic on the trade list).
- A3 how good must a filter be: flag losers with chance a and winners with chance b, 2,000 draws; share that pass (1) + (2).
- A4 trades needed to tell a mean of +0.2 / +0.3 / +0.5R from zero (one-sided 5%, 80% power) at LIT's own spread.
- A5 replay trades after Oct 16 the bot did not take (R only).

## Addendum B (written before running): does LIT beat a random entry at all, and in which periods?
For every replay trade: the same clock minute, the same side, the same exits (stop to breakeven at +1R, 15-minute cut on 1m, target at the same R multiple, flat 15:55),
but on another random day of the same period; stop distance scaled by the 5m ATR at that minute. 5,000 draws of a full trade list; statistic = mean R after costs.
1m bars for 2026 (H1, H2, FRESH), 5m bars for each year 2021-25 and for 2026 (same execution). Second placebo: the opposite side at the real time.
p = share of draws at or above the real mean R. LIT "beats random" in a period when p < 0.05. 3 periods on 1m + 6 years on 5m = 9 looks (Holm shown).
Self-check: the exit code must give the real trades' own R on their real days.

## Addendum C (written before running): how much of 2026 is tuning?
LIT's settings were chosen on 2026, so a p-value on 2026 flatters it. 450 random settings of the SAME idea (seed 29; window, displacement, depth, inducement, 1m confirmation
minutes, wait, breakeven, bank, minimum target, stop cap, Monday rule, 15-minute cut), all scored with the same costs. Reported: share that make money in H1 / H2 / FRESH / REF,
the middle setting's $/month and mean R, where live ranks, rank correlation of mean R from H1 to H2 and to FRESH, and what the best tenth on H1 did afterwards against the rest.
Descriptive: no setting from here is a candidate, whatever it made.

## Addendum D (written before running): attack on my own tuning claim
Addendum C picked by dollars; rank correlation in R was 0.40, so the claim could depend on the yardstick or on the poor values in the grid. Two repeats, same report:
D1 the same 450 settings, best tenth picked by Jan-Jun mean R. D2 a NEAR family: 300 settings (seed 30) that differ from live in 1 to 3 of the 12 settings only.
If picking on Jan-Jun makes money in Jul-Oct in D1 or D2, the report's claim is softened accordingly.
