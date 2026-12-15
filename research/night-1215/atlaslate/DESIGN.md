# ATLAS late-entry problem: pre-registration (night-1215 lane atlaslate, written 2026-12-15 BEFORE any variant was run)

PAPER RESEARCH ONLY. No engine, live_model*.json, second_model.json or live config is touched; branch day-latefix is read, never merged.
Code `research/night-1215/atlaslate/late.py` -> `results.json`; write-up `RESULT.md`.

## The problem (evidence before the run)
- engine/account_b.py MAX_AGE_S = 45: a 5m open first checked > 45 s after it is never probed (hold "late").
- PC report 12-14 (LEDGER 18:30 ET): 12 ATLAS 5m opens held late in one day, **always 62 s** = the 60 s poll misses the new
  5m bar by a few seconds. So the lateness is a pipeline phase bug, not random noise; the headline age is **+62 s**.
- Already rejected (not redone): ATLAS "+60 s entry for EVERY signal" (F3, atlas-fills-2026-11-20) and limits at the open.
  This study is different: only signals the bot SAW late, where the alternative is skipping them.

## Population
Every live ATLAS member signal (EMA, MACD, S/R; tools/atlas_fills.units() = the live code path, never opposite LIT) Jan 2 -
Oct 16 2026, plus the fresh replay Oct 19 - Dec 11 (research/second/atlas_more_fresh.json, same members), one position, max
2 a day (atlas_fills.to_T). Splits: **2026 H1 (Jan-Jun)** and **2026 H2 (Jul-Dec 11)**. 2021-25 has only 5m bars: a +45..+120 s
price cannot be read there (untestable, said so); only E3's all-signal number is shown for it.

## Prices (1m bars, data/NQ_1m.csv, 2026 only)
- Intended entry = the 5m open o (the model's signal price). Structural stop S and target T unchanged in every variant.
- Price at +a s: a multiple of 60 = that minute's open; inside a minute = open + frac x (close - open) (central);
  **stress** = the minute's adverse extreme (the high for a long), shown for the worst case.
- A signal whose model trade already closed at or before +a s (exit_t <= entry_t + a: stop or target hit first) = expired.
- Costs: on-time market entry **12 ticks** past the open (calibrated, 3 real ATLAS fills 9 / 11 / 15); late market entry
  **price-now + 2 ticks** (spread + 1; the bar-close rush is over by +45 s); stop / market exits 2 ticks, target 0;
  $1.90 a micro round trip. Sensitivity: on-time 6 ticks, late +4 ticks.
- Size (funded 25K, live switch funded_room_pct 0.4): risk $ = 0.4 x room, micros = floor(risk $ / (risk pts x $2)), 1..20;
  2 losses in a row -> 1 micro (streak_shrink 2). Fixed view: $301 a trade (= 0.4 x today's $752 room).

## Variants (5 counted; age model: each signal is on time or late at age a)
- **E1 today**: age <= 45 s -> market, sized from the model's risk; age > 45 s -> skipped.
- **E2 day-latefix** (70945726 + dd12db0d): age <= 75 s probed; late -> market at price-now + slip; held if price-now is past
  the stop or the target; sized from max(open risk, price-now risk). Shown also unresized (70945726 alone) as a reference row.
- **E3 repaired pipeline**: every signal on time (the backtest timing at the calibrated 12 ticks).
- **E4 late with adverse-price protection**: age 45..120 s; limit L = min(2 pts, 0.10 x (o - S stop distance)); executable =
  price-now + 1 tick; if executable is more than L past o -> the signal expires (no chasing, no waiting for a pullback).
  Else a marketable limit at o +/- L: fill = min(price-now + 2 ticks, o + L); size from the ACTUAL fill's stop distance;
  remaining reward-to-risk (T - fill) / (fill - S) recalculated and must be >= 1.0, else expire. Age > 120 s -> skipped.
- (E2u reference: E2 without dd12db0d's resize / hold; not eligible.)

Ages run: 50, 62 (headline), 75, 90, 120 s. Late share p: 100% (the pure late-signal effect) and 25% (a mixed day; the PC's
real share is not in the cloud; 12 late opens on 12-14 is the only count).

## Report (per variant, per split)
trades/week, PF, net $, $/month (21 sessions), max DD $, worst trade $ (central + stress), funded 25K MC from today ($635,
room $752, EOD trailing floor to +$100, $600 day stop, max 2 entries a day): P(blow-up in 60 sessions), median sessions to the
$1,350 first payout; Builder 25K eval MC (+$1,500 target, $1,000 trailing, $600 day): pass / fail % in 60 sessions, median days.
Worst-case $ on the funded 25K: largest single stop-out at today's size, P(one trade > $600 day limit), P(> $752 room).

## Pick rule (fixed now)
A late variant (E2 / E4) can be recommended only if, at age 62 s, in BOTH 2026 halves: net $ > E1 (it recovers money), PF of
the recovered late trades >= 1.3, and its worst single stop-out at today's size <= $600 (the day limit) in central AND stress
pricing. If both pass, the higher H2 $/month wins; tie -> E4 (bounded loss). E3 is not a trading variant but the yardstick: if a
late variant recovers < 50% of E3's late-signal money, the recommendation says fix the pipeline instead. None passes -> keep E1.
