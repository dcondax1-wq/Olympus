# Night 1217 edge tests: PRE-REGISTERED before any run (written 2026-12-16 22:30 ET)

Owner (12-16): "test the ideas you haven't tested ... look deeper than we are ... figure it out tonight."
Paper research only: nothing here trades, sizes, arms or touches live_model*.json / the live engine. A rule that passes is a
"candidate for the owner's yes", nothing more.

## What was already tested (not re-run)
Almost the whole Auction Market Theory list in the brief is already measured and rejected here (inventory: INVENTORY.md, and
research/day-1215-amt/PLAYBOOK.md): IB break / fade / failed extension / extension, all four open types (drive, test drive,
rejection reverse, auction / gap rules), 80% rule (4x), VA edge fades / failed auction, naked + prior-day POC, single prints,
poor-high/low MAGNET, overnight inventory, balance breakout + look-above-and-fail, value migration, day-type routing, LVN/HVN,
OHLCV absorption / exhaustion twins (12 setups x 8 gates), ES/NQ SMT + lead-lag + ratio pairs, VIX / VXN / GEX / DIX / VVIX gates,
intraday momentum (Gao), overnight drift, pre-FOMC drift, news-day playbooks, month-end / TOM, weekdays, holidays, OpEx.

Every one of those AMT tests used a VOLUME profile approximated from 5m bars. Nothing here was built on a real TPO (time)
profile, and two Market Profile ideas were never used as a trade condition:
- **Excess** (a tail of 2+ single TPO prints at the day's extreme = a finished auction): PLAYBOOK row 12 "not a setup: a stop
  anchor only".
- **Profile shape** (P / b: short covering / long liquidation): 0 hits in docs/TESTED_AND_REJECTED.md.
Also never measured as a lever: the **NQ mini cost** (MFFU $4.68 a mini round trip = $0.468 a micro-equivalent vs $1.90 a micro).

## Data and mechanics (all rules)
- `data/NQ_5m.csv` (TradingView NQ1! continuous, 2021-10-18 .. 2026-12-16), times -> America/New_York.
- RTH session = bars 09:30 .. 15:55 (bar i opens 09:30 + 5i min); needs bar 0 at 09:30 and >= 70 bars (half days drop out).
  Prior session = the previous valid session within 4 calendar days.
- **TPO profile** (exact from 5m bars: a 30-min period's traded prices = [its lowest low, its highest high]): 13 periods
  A = 09:30-10:00 ... M = 15:30-16:00. Row size r = ADR14 / 40 rounded to 0.25 (min 1.0). Row k = [base + k r, base + (k+1) r),
  base = floor(session low / r) r. A row's TPO count = number of periods whose range meets it.
  TPO POC = the row with most TPOs (tie: nearest the range middle). ADR14 = mean RTH range of the prior 14 sessions (needs >= 10).
- **Excess high**: the top row and the row below it have count 1 (tail >= 2 single-print rows) AND the session high was not made
  in period M. Tail bottom TB = lower edge of the lowest row of that run of count-1 rows from the top.
  **Poor high**: the top row has count >= 2 AND the high was not made in period M. Mirror for the low (TB = upper edge).
- Signal on a bar's CLOSE -> entry at the NEXT bar's OPEN (market rules). Limit rules fill only on a trade-through by 1 tick.
  Stop fills at the stop (or at the bar's open if it opens through it); target needs a trade-through; stop and target in one bar =
  stop; a limit fill bar that also reaches the stop = stopped. Flat at the 15:55 bar's close. One trade per rule per day.
  Skip if risk < 4 or > 120 points.
- **Costs**: MNQ $2.90 a micro round trip ($1.90 MFFU commission + 1 tick slippage each side) on EVERY trade (also limit fills:
  conservative). Mini variant: $1.468 per micro-equivalent ($4.68 / 10 + the same 1 tick each side), only when a position is >= 10
  micro-equivalents (the rest in micros at $2.90).
- Money: per micro, and at a fixed $400 risk a trade (micros = floor(400 / (risk pts x 2 + 2.90)), >= 1).

## The rules (d = +1 long / -1 short; every rule mirrored for the low side)
1. **EXF - excess holds (candidate).** Prior high is EXCESS. Skip if today's 09:30 open >= TB. Bars 0..29 (fills by 12:00): short
   LIMIT at TB, stop 1 tick above the prior high, target 2R. Mirror: buy limit at the excess low's TB. First fill of the day only.
2. **POF - poor-extreme fade (CONTROL for 1).** Same mechanics at prior high - 2r when the prior high is POOR (entry 2 rows inside,
   stop 1 tick beyond the poor extreme). Dalton predicts this is worse than EXF.
3. **PRB - poor extreme breaks (candidate).** Prior high is POOR; skip if today's open > prior high. Bars 0..29: the first bar that
   CLOSES above the prior high + 1 tick -> long at the next open, stop 1 tick below that bar's low, target 2R. Mirror for a poor low.
4. **EXB - excess extreme breaks (CONTROL for 3).** Same as 3 when the prior extreme is EXCESS. Predicted worse than PRB.
5. **SHAPE - P / b next-day continuation (candidate).** Prior TPO profile is P-shaped: POC in the top 40% of the range AND <= 20% of
   all TPOs in the bottom 40% of the range (b: mirrored). Today's 09:30 open must be inside the prior RTH range. Enter with the shape
   (P -> long) at the 10:00 bar's open; stop 1 tick beyond the 09:30-10:00 range on the far side; target 2R.
6. **PORT - portfolio (derived, not a free choice).** Every candidate rule (1, 3, 5) with net > 0 and PF >= 1.10 per micro in 2026
   Jan-Jun (the pick half). One position at a time (first signal wins). Checked on Jul-Oct and 2021-25.

## Spans
2021-25 = 2021-10-18 .. 2025-12-31; **2026 H1 = Jan 1 .. Jun 30 (pick)**; **2026 H2 = Jul 1 .. Oct 31 (check)**; Nov 1 .. Dec 16
reported as an extra recent span.

## Report per rule (both cost levels)
trades, trades/week, win %, PF, net $, $/month, max DD $ (per micro and at $400 risk); MFFU Builder eval sim (25K: +$1,500 /
$1,000 EOD trailing, floor locks at +$100; 50K: +$3,000 / $2,000), risk 0.4 x room a trade, a start on every session of the span,
pass % / fail % within 10 and 30 sessions, median sessions to pass; overlap with LIT + ATLAS trade days.

## Multiple testing and the bar (frozen)
Placebo: the same signals with coin-flip directions (stop / target mirrored at the same distances), 1,000 seeds; p = share of seeds
with total per-micro net (all spans) >= the rule's. Holm over the 3 candidates (EXF, PRB, SHAPE).
**SURVIVOR** only if: net > 0 AND PF >= 1.15 per micro in EACH of 2021-25, 2026 H1, 2026 H2 (Jul-Oct); >= 10 trades in each 2026
half; Holm p < 0.05; 2-4 trades/week alone or inside PORT. Controls are reported, never picked. Anything else = REJECTED.
No rule or parameter is changed after the first run; any later idea gets its own written addendum first.

## Diagnostic (not a strategy): the predictability map + cost wall
"Look deeper": instead of one more named setup, measure how much directional predictability NQ intraday actually has, and
compare it with the cost of a trade. NQ 5m RTH sessions, all spans:
- decision times T = 09:45, 10:00, 10:30, 11:00, 12:00, 13:00, 14:00, 15:00; lookback = 09:30 open -> T and T-30min -> T;
  forward = T -> T+30min and T -> 15:55 (close of the 15:55 bar). Per span: correlation and the mean forward move (pts) in the
  lookback's direction for the 30% biggest lookbacks (|move| / ADR14).
- also overnight (prior 16:00 close -> 09:30 open) -> RTH (09:30 -> 15:55), prior RTH -> overnight.
- cost wall: the gross edge (R per trade) a rule needs just to pay costs, for 5 / 10 / 20 / 40-pt stops, micros vs minis.
A cell is a LEAD (not a pass) only if its signed mean beats the cost (1.45 pts) with the same sign in all three spans; leads go to
a future pre-registration, never straight to a card.

## Other markets
No CL / GC / RTY / YM / 6E / ZN futures bars are in the repo (checked: data/, data/tv_exports, data/ltf, data/clean). Network check
from this container: cmegroup.com and stooq.com refuse; EIA has free NYMEX crude settlements (daily close only: no intraday, no
prop-legal day trades). Plan: make the one-command tool run tonight's rules + the day-1215 AMT battery on any market the owner
exports from NinjaTrader (docs/OTHER_MARKETS.md hands-only steps), with that market's tick, $ per point, costs and session.

## Research helper candidates (night-1217-edge-research, CANDIDATES.md from ~01:30 ET)
Each testable candidate gets a written addendum here (rule, spans, bar) BEFORE its run.

---
## ADDENDUM A (written 2026-12-16 22:50 ET, after batch 1, BEFORE these runs): two Dalton next-day setups never tested here
Same data, mechanics, costs, spans, report and bar as above (market entry at the next bar's open, stop / target / flat rules,
risk 4-120 pts). Holm over these 2 (their own family).
- **SPIKE - Dalton's spike rules.** Prior session: H_pre / L_pre = high / low of its bars before 15:00 (bars 0..65). Up-spike =
  the final hour (bars 66..77) made a high >= H_pre + 0.15 x ADR14 AND the session closed above H_pre (spike base = H_pre, spike
  top = the session high). Down-spike mirrored. Today, on bar 0's close: up-spike and c[0] > spike top ("accepted") -> long at bar
  1's open, stop 1 tick below min(bar 0 low, spike top); up-spike and c[0] < spike base ("rejected") -> short at bar 1's open, stop
  1 tick above max(bar 0 high, spike base); c[0] inside the spike -> no trade. Down-spike mirrored. Target 2R.
- **NEX - neutral-extreme day continuation.** Prior session: IB = bars 0..11 (09:30-10:30); NEUTRAL = after the IB it traded
  above the IB high AND below the IB low; close (bar 77) in the top 15% of the session range -> d = +1, bottom 15% -> d = -1.
  Today: enter d at the 10:00 bar's open, stop 1 tick beyond the 09:30-10:00 range on the far side, target 2R (SHAPE's mechanics).

## ADDENDUM B (written 2026-12-16 22:50 ET, BEFORE these runs): research helper candidates our data can test
From research/edge_1217/CANDIDATES.md v1 (branch night-1217-edge-research, commit 77d0e01e). The others (C01-C03, C05, C07,
C09, C10) need other-market or tick exports: needs-data.
- **C08 - drift before 10:00 ET releases (Kurov et al. 2019).** Calendar derived by rule (no feed): ISM Manufacturing = 1st
  business day of the month, ISM Services = 3rd business day, Conference Board Consumer Confidence = last Tuesday, UMich
  preliminary = 2nd Friday (home-sales dates vary: left out). Business day = a day with an NQ RTH session in the file.
  ATR5 = median 5m bar range (RTH) of the prior 20 sessions. Signal d = price at 10:00:00 - price at 09:40:00.
  (1) **Hit test, all spans (5m):** d = close(09:55 bar) - close(09:35 bar); release move m = close(10:00 bar) - close(09:55 bar)
      (10:00 -> 10:05). Helper's kill test: hit rate sign(d) = sign(m) < 55% in 2021-25 on |d| >= 0.5 x ATR5 -> killed.
  (2) **Trade, 2026 only (1m bars):** d = close(09:57 bar) - close(09:39 bar); if |d| >= k x ATR5 enter d at the 09:58 bar's open,
      stop 1 tick beyond the 09:40-09:58 extreme on the far side, exit at the close of the 10:04 bar (10:05) or the 10:14 bar
      (10:15). Cost $1.90 + 1 tick entry + 3 ticks exit (news) = $3.90 a micro. Variants k 0.5 / 1.0 x exit 10:05 / 10:15 = 4,
      Holm 4. Bar: net > 0 and PF >= 1.15 in both 2026 halves with the 5m hit test passing in 2021-25.
- **C06 (NQ/ES part) - noise-area momentum basket.** The repo's NQ rule `na_vm125_1000_n99_fixed` (tools/div_search.py, $500
  risk, its own costs) run unchanged on ES (MES $5/pt, $1.90 + 1 tick a fill) over the ES file's span (2025-04-14 ..). Helper's
  kill test: daily P&L correlation NQ vs ES > 0.6 = no diversification -> killed. Also reported: the 50/50 basket (each at
  $250) vs NQ alone ($500): net, max DD, worst day.

---
## ADDENDUM C (written 2026-12-16 23:00 ET, BEFORE these runs): the inventory's remaining NQ gaps (INVENTORY_TESTS.md "NOT YET TESTED")
Same NQ 5m data, spans, costs ($2.90 a micro), $400-risk and eval reports as above. Survivor bar unchanged.
- **DIXL / DIXS - DIX as a direction signal** (flagged as a lead in the 12-04 470-hypothesis scan, never confirmed; only ever
  used as a LIT / ATLAS context filter). DIX(D) from data/GEX_1d.csv is known after D's close. If DIX(D) is in the top 20% of its
  trailing 252 values -> long NQ at the next session's 09:30 open, out at the 15:55 bar's close (DIXL); bottom 20% -> short (DIXS).
  Catastrophic stop 1.0 x ADR14 from the entry. Placebo: 1,000 random sets of the same number of sessions in the same spans, same
  side; p = share with total net >= the rule's. Holm 2.
- **OPENLOC - where the 09:30 open sits vs yesterday's TPO value area (70% of TPOs, CBOT two-rows-at-a-time) and range**
  (Dalton / mypivots open-location tables): above prior high / above VAH (in range) / inside VA / below VAL (in range) / below
  prior low. TABLE ONLY (diagnostic): per span n, % closing above the open, mean close - open (pts, t), % closing inside prior
  value. A cell is a LEAD only if |mean| > 1.45 pts with the same sign in all three spans and t >= 2 in 2021-25; no trade.
- **IND - five indicator families never tested here** (literature defaults; Williams %R = an unsmoothed stochastic, so not separate):
  STOCH (14,3,3: %K crosses %D from below 20 -> long, from above 80 -> short), CCI (20: crosses up through -100 -> long, down
  through +100 -> short), SUPERTREND (10, 3: flip -> trade the new side), ICHIMOKU (9/26/52: Tenkan crosses Kijun with the close
  beyond the whole cloud), HEIKIN-ASHI (first HA candle of the new color with no wick on the trade's adverse side after >= 2 of the
  other color). Indicators on the continuous 5m series; signal on a bar close 09:45-15:00 ET, entry at the next open, one position
  at a time, stop 1.5 x ATR14 (5m) from the entry, target 2R, flat 15:55. Coin-flip placebo, Holm 5. Bar as above (2-4 trades a
  week alone).

---
## ADDENDUM D (written 2026-12-16 23:20 ET, BEFORE these runs): helper CANDIDATES v2.1 (commit cdcc7479 / 6e5d962e) testable now
Rules as the helper wrote them, made codeable here (choices below are mine, fixed before the run). NQ 5m (ES 5m where named), same
execution / costs / spans / survivor bar as above ($2.90 a micro NQ, $4.40 a MES = $1.90 + 1 tick a side). One trade a day a variant.
Note: C11 overlaps the day-1215 BALGO / BALFAIL rules (3-day balance, rejected); C11's 2-day balance, 30-minute acceptance and
2 x W / opposite-end targets are the new parts.
- **C11 multi-day balance break (ShadowTrader).** Value area = 70% of the session's VOLUME profile from 5m bars (amt.py's profile).
  Balance N = 2: the prior 2 sessions' value areas overlap by >= 50% of the smaller one (N = 3: also the 2nd and 3rd prior). Bracket
  = those N sessions' RTH high BH / low BL, W = BH - BL. 30-minute periods end at 10:00, 10:30, ... (bars 5, 11, 17, ...).
  GO: two consecutive period closes above BH (below BL), the 2nd one by 14:00 -> enter that way at the next bar's open; stop 1 tick
  beyond the nearer (to the entry) of BH - 0.25W (BL + 0.25W) and the two periods' extreme; target BH + 2W (BL - 2W); else 15:55.
  FAIL: a period trades above BH (below BL) and closes back inside, by 14:00, before any GO -> enter the other way at the next bar's
  open; stop 1 tick beyond today's extreme so far; target the opposite bracket end (BL / BH); else 15:55.
  Variants: N2-go, N2-fail, N3-go, N3-fail, N2-go-gated (only on OD / OTD / OAOR-accepted opens, C20), N2-fail-gated (only on OAIR
  opens). Holm 6.
- **C20 open types (codeable, at 10:00 = minute 30)**: R = median RTH range of the prior 20 sessions, tol = 0.05R, drive = 0.20R,
  O = 09:30 open, up / dn = the first 30 minutes' high - O / O - low, c30 = the 09:55 bar's close. OD = the adverse side <= tol,
  the drive side >= drive, c30 at least halfway out. OTD = adverse side > tol, made BEFORE the drive side's extreme, drive side >=
  drive, c30 at least halfway out. Otherwise OA: OAIR = O inside the prior RTH range, OAOR = outside; OAOR-accepted = c30 still
  outside on the open's side. (ORR and the rest = not gated in.) Gate also tested on a 10:00 drive (the gate is only known at
  10:00, so it cannot gate the 09:45 drive without look-ahead): **DRV30** = 09:30 -> 10:00 move >= 0.15 x ADR14 -> enter at 10:00
  that way, stop 0.6 x ADR14, out 15:55 (risk window off: wide stops); **DRV30-gated** = the same on OD / OTD / OAOR-accepted days
  only. Holm 2. (DRV30 itself is the known Drive-T family: reported for the gate's effect only.)
- **C23 conditional gap-and-go (ShadowTrader).** RTH opens outside the prior RTH range; no trade back to the prior RTH close by T
  minutes (T 30 = bars 0..5, T 60 = bars 0..11) -> enter with the gap at T (bar 6 / 12 open); stop = the prior close, capped at
  0.6 x ADR14 from the entry; no target; out 15:55. Skip gaps (|open - prior close| / ADR14) above the 90th percentile of the
  2021-24 qualifying days. Variants T30 / T60 x NQ / ES (ES spans: 2025-04-14 .. 2025-12-31 in place of 2021-25). Holm 4.
- **Addendum D clarification (23:25 ET, still before any run):** risk window. C11 keeps the main design's 4-120 pt window (its stops
  come from the bracket). C23 and DRV30 have their own stop caps (0.6 x ADR14, often > 120 pts in 2026), so they run WITHOUT the
  window (primary); C23 with the 4-120 window is reported as a side line only.

---
## ADDENDUM E (written 2026-12-16 23:25 ET, BEFORE this run): a regime switch on tonight's regime-flipping rules
Tonight's pattern: rules flip sign between 2021-25 and 2026 (C23 gap-and-go -$9,104 / +$1,532 / +$1,017 a micro). The repo
tested an equity-curve gate on LIT / ATLAS only (2026-12-08 V1, rejected). Question: does "trade a rule only while its own
recent signals made money" turn a regime-flipper into something that passes? Fixed choices (no tuning):
- Switch: every signal is computed (shadow); the rule TAKES a signal only if the sum of its previous 40 signals' per-micro net
  (taken or not) is > 0. The first 40 signals of the history are shadow only.
- Rules: every rule tonight with >= 150 signals in all (NQ): EXF, EXB (control), DIXL, DIXS, STOCH, CCI, SUPERTREND, ICHIMOKU,
  HEIKIN, C23 T30-NQ, C23 T60-NQ, DRV30, DRV30-gated, C02v1 a / b (the helper's drive port on NQ 5m). Same costs, spans, bar
  (net > 0 and PF >= 1.15 per micro in each span, >= 10 trades in each 2026 half, 2-4 a week), coin-flip placebo on the taken
  trades, Holm over the rules.
