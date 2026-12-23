# Foundry wave 4 lane s-london (night-1223-s-london): the London-session family - PRE-REGISTRATION

Written and committed ALONE before any run (its commit hash is the proof). research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md apply
(no trade-count rule, STRONG / WATCH / FAIL, $ in every row, prop_note). Paper research only: no engine / live_model / server /
sizing / arming file is touched. Nothing below changes after a result is seen. Neighbours are for sensitivity only.

## 1. Already tested on this data: NOT re-run (cited, not counted)
Checked 2026-12-23: docs/TESTED_AND_REJECTED.md, research/foundry/{orb,ict}/PREREG.md, night-1223-s-overnight PREREG + RESULT.
The PC's 1-minute 2021-25 history is not here (1m = 2026 only), so no "re-test on new data" applies.

| Idea | Where | Result |
|---|---|---|
| Asia box 19:00-03:00 stop-entry break 03-07, target 1x box, flat 11:30 (the FX "London breakout", Lien cited) | foundry ORB 54fe96c06 | PF 0.96 / 0.81 / 1.07 / 1.20. REJECTED |
| London open range 03:00-03:30 break either side, 2R, flat 11:30 (neighbours 15 / 60 min) | foundry ORB | -$10.8k 2021-25. REJECTED |
| London killzone reversal (Asia H/L raid 02-05 + MSS); Power of Three / AMD; CISD; NY AM reversal of the London H/L | foundry ICT 7bd18bf6 | REJECTED (AMD closest, DSR 0.50) |
| London 02:00 -> 09:30 extension FADED at the NY open | new-strategy hunt 11-17 | loses Jul-Oct. REJECTED |
| O1 London continuation (London move >= 0.25 ATR -> with it at 09:30, stop beyond the London extreme, flat 15:55) | s-overnight 2dd69549 | net > 0 all 4 periods, PF 1.06 2021-25, placebo 0.33 / 0.29. FAIL |
| Popular ICT London breakout / Asia sweep / Judas | popular ICT 11-23, ICT lab 11-25 | REJECTED |

## 2. New tests (each new element named; nothing above is repeated unchanged)
Common: NQ 5m through tools/quant/harness.py `simulate` (1 micro, $1.90 round trip + 1 tick every fill, roll seams respected),
scaled to $250 risk a trade (trade $ = R x $250; size follows the stop). One trade a day per rule, Mon-Fri trading days.
Definitions (all known before the entry): ATR = ATR14 of the RTH daily true range known at the prior close (same as s-overnight).
Asia box = bars 19:00 (D-1) .. 02:55 ET high / low (same box as the ORB lane). London = bars 03:00 .. 09:25 ET of day D;
London move M = 09:25 close - 03:00 open; London high LH / low LL / mid LM = (LH+LL)/2. Every trade is closed the same CME day.
Stop entries: the harness has market / limit only, so a stop entry fills at the open of the bar AFTER the first bar that trades
through the trigger (5 minutes late, a cost against the rule, said now).

| id | Source | Rule (pre-registered set) | New vs the earlier tests | Neighbours (sensitivity only) |
|---|---|---|---|---|
| L1 Asia break held to the NY open | Kathy Lien, "Day Trading and Swing Trading the Currency Market" (2008): the Asian range is broken at the London open and London sets the day's direction | First 5m bar in 03:00-04:55 that CLOSES above the Asia box high (below the low) -> LONG (SHORT) at the next bar's open. Stop 1 tick beyond the box's other side. No target; flat at the 09:30 bar open (the NY open) | close-confirmed (not a stop entry), held to the NY open, no 1x-box target | flat at 08:30 / 10:30 |
| L2 London trend, NY-open pullback | Lien (London sets direction, NY joins it) + Linda Raschke & Larry Connors, "Street Smarts" (1995) "Holy Grail" / first-pullback entry: enter a trend on the first retracement, not the breakout | abs(M) >= 0.25 ATR (O1's threshold, unchanged). Up London: buy LIMIT at LH - 0.5 x (LH - LL) (the 50% retracement), valid 09:30-11:00 bars; skip the day if the 09:25 close is already below that level. Down London mirrored. Stop 1 tick beyond LL (long) / LH (short). No target; flat 15:55 | pullback limit entry instead of O1's market entry at 09:30 | retracement 0.382 / 0.618 |
| L3 London extreme as the NY target | ICT "draw on liquidity" (2022 Mentorship: price seeks the session high / low that holds resting orders) + Lien (New York tests London's extremes) | abs(M) >= 0.25 ATR. Up London and the 09:25 close at least 0.10 ATR below LH -> LONG at the 09:30 open, TARGET = LH, stop 1 tick below LL. Down London mirrored (target LL). Flat 15:55 if neither | London H/L as the target with London's direction (O7 used the overnight extremes and the nearer side) | room 0.05 / 0.20 ATR |
| L5 Raschke first hour at 03:00 | Linda Raschke ("Street Smarts" 1995 and her first-hour rule: trade the break of the first hour's range in the direction the first hour closed) applied to the London open | First hour = 03:00-03:55 bars. Close(03:55) > open(03:00) -> buy stop 1 tick above the first-hour high, active 04:00-09:25; close < open -> sell stop 1 tick below the low. Stop 1 tick beyond the first hour's other side. No target; flat at the 11:30 bar open (London close) | only the side of the first-hour close (ORB LOR broke either side with a 2R target) | first window 30 / 90 min |
| L1E / L2E / L3E / L5E ES-confirmed | Intermarket confirmation (John Murphy, "Intermarket Analysis" 2004: a move confirmed by the related index is more reliable) | The same rule, taken only when ES 5m agrees: L1E ES has also closed beyond its OWN Asia box on the same side (and not the other) at or before NQ's signal bar; L2E / L3E ES London move has the same sign with abs >= 0.25 x ES ATR; L5E ES first hour closed the same direction | separate rows | same neighbours as the base rule |
| O1E O1 + ES confirmation | s-overnight O1 rules exactly (Lien 2008) + Murphy's confirmation | O1 unchanged (abs(M) >= 0.25 ATR -> with it at the 09:30 open, stop 1 tick beyond the London extreme, flat 15:55), only when ES's London move has the same sign with abs >= 0.25 x ES ATR | the ES filter is the only change | threshold 0.15 / 0.35 ATR (both markets) |

ES data limit, said now: ES 5m starts 2025-04-14, so every E row (and every "same rule on ES" check) covers 2025-04-28 on
(after 14 days of ATR warm-up): the "2021-25" period of an E row is 2025 Apr-Dec only. An E row can be labelled at most WATCH
by this lane, because its long period is 8 months, not 4 years.
Same rules on ES (gauntlet): each main rule run on ES 5m (for E rows, confirmation = NQ), judged on 2025 Apr-Dec.

Variant count: 9 rules x 3 (main + 2 neighbours) on NQ = 27, + 9 main on ES = **36 variants**. DSR uses n = 36.

## 3. Verdict (pre-registered set only; the foundry re-checks)
- STRONG: net > 0 and PF >= 1.15 in every H.PERIODS period (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17);
  H.placebo direction AND time p < 0.05 (200 each); deflated Sharpe >= 0.95 (n = 36); ES same rules net > 0 2025 Apr-Dec;
  both neighbours net > 0 in 2021-25; no calendar month > 40% of net.
- WATCH: net > 0 in every period, PF >= 1.10 over 2021-25 and over 2026 combined, raw placebo p < 0.10 (side or time), both
  neighbours net > 0 in 2021-25.
- else FAIL -> dated line in docs/TESTED_AND_REJECTED.md.
- Shown for every rule: trades/week, PF, net $, $/month at $250 risk, max DD $, Builder 50K / 25K eval pass % and median days
  (tools/quant/events_study.eval_sim), owner prices 50K $91.80 / 25K $63 / $43 / Rapid 25K $97.20, correlation with live LIT /
  ATLAS days, prop_note (all trades close the same CME day before 16:00 ET: fits every MFFU account; L1 / L5 hold through 08:30
  ET data, inside the Rapid-funded news ban window).

## 4. Output and re-run
research/foundry/s-london/run.py -> results.json (wave schema), results.md, RESULT.md, trades_<id>_<sym>.csv.
Re-run: `python -X utf8 research/foundry/s-london/run.py` (when longer ES history or 1m 2021-25 lands, the same command uses it).
