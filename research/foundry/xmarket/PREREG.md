# PREREG: cross-market and relative value (lane day-1221-f-xmarket, 2026-12-21). Written and committed BEFORE any run.

Paper research only (WAVE_BRIEF.md rules). Nothing here touches engine/, server.py, live_model*.json, sizing or arming.
One parameter set per strategy, taken from the source; two neighbours each (sensitivity only, never selection).

## Data limit (read first)
NQ 5m: 2021-10 -> 2026-12. **ES 5m and ES 1d start 2025-04-14.** VIX / VXN daily 2021-10 -> 2026-12.
So every strategy that needs ES can only fill the "2021-10..2025-12" period with 2025-04-14..2025-12-31 now. Such a strategy is
reported "PARTIAL: 2021-24 not in the data" and **cannot be a SURVIVOR on today's data**. It re-runs unchanged with one command
when the PC's 5-year history lands (data/nt_hist -> data/ES_5m.csv, or QUANT_DATA=<dir> pointing at the merged files):
`python -X utf8 research/foundry/xmarket/run.py all`.
Only S5 and S7 (NQ + VIX/VXN) cover every period today.

## Checked first (mnemosyne + docs/TESTED_AND_REJECTED.md)
| Idea | Found | Here |
|---|---|---|
| NQ/ES lead-lag at the open (laggard follows leader, 09:30-09:55) | REJECTED 2026-11-30 factory nq_es_open_divergence (PF 0.44 / 0.68 / 0.35); 2026-12-07 quant lane "ES vs NQ" A1-A3 (lead-lag) | already rejected, not re-run (same ES data) |
| NQ/ES relative strength at 10:00; RS filter on ATLAS | REJECTED 2026-11-13 E2 (ES 2025-04+), 2026-12-07 lane (RS filter halves ATLAS) | already rejected, not re-run |
| ES/NQ SMT as an ICT trigger (sweep + reclaim) | REJECTED 2026-11-20 newstrat-ict-smt; 2026-12-07 lane C1-C3 | the sweep version belongs to the ICT lane (day-1221-f-ict; no PREREG on origin when this was written). S3 here is the Dow Theory non-confirmation itself, no sweep/reclaim; re-test on new data |
| Pairs NQ-ES (12-07 lane B1-B3, rules not archived) | REJECTED on ES 2025-04+ only | S1/S6 are the GGR published rules; re-test on new data (ES 2021-24) |
| VIX stretch (Connors) on NQ | REJECTED 2026-12-07 vol lane | not re-run; S5 uses the VXN/VIX RATIO (tech-specific fear), new |
| VXN-VIX spread as a LIT/ATLAS filter | REJECTED 2026-12-01 / 2026-12-21 step 4 (filters) | S5 is a standalone trade, not a filter |
| Dual momentum NQ vs ES (Antonacci) | not found | S4, new |
| Market up + VXN up divergence | not found | S7, new |
| Other markets (gold, crude, bonds, Russell, Dow) | lane research/quant/markets (waits for exports) | not repeated |

## Common rules
- Trade 1 micro (MNQ; the ES check trades MES with the roles of NQ and ES swapped). Costs: tools/quant/harness.py ($1.90 RT + 1 tick
  every fill). Intraday trades flat at 15:55 ET. Entry = open of the 5m bar after the signal bar closes (no look-ahead).
- Periods: H.PERIODS. Gauntlet as WAVE_BRIEF.md. Eval: Builder 50K (+$3,000 target, $2,000 EOD trailing, $1,000 soft daily) and
  25K (+$1,500, $1,000 trailing, $600 soft), $250 risk a trade (micros = floor(250 / (stop pts x $2)), min 1), 2,000 bootstrap
  paths of the strategy's own trades in day order (5-day blocks), pass % within 60 sessions and median sessions to pass.
- Daily VIX / VXN are known after the close: a day-D signal trades day D+1.

## The strategies (7 x 3 = 21 variants + 1 control = **22 variants**)
### S1 GGR-INTRA: Gatev, Goetzmann & Rouwenhorst (2006, RFS) pairs rule, intraday
- Normalised prices from the 09:30 RTH open: n_X(t) = close_X(t) / open_X(09:30) - 1; spread s(t) = n_NQ - n_ES at each 5m close.
- sigma = std of s over every 09:35-15:55 5m close of the previous 20 RTH sessions (formation).
- Open at the first 5m close 10:00-15:00 with |s| >= **2.0** sigma (GGR's 2 SD): trade the NQ leg toward the pair
  (s <= -2 sigma: NQ lagging -> long NQ; s >= +2 sigma -> short NQ). One trade a day.
- Exit: the next bar open after the first 5m close where s crosses 0 (GGR: close when prices cross), else 15:55.
- Stop (source has none): 1 tick beyond NQ's RTH extreme so far against the trade. No target (GGR's target is the crossing).
- Neighbours: 1.5 / 2.5 sigma. ES check: trade the ES leg (s >= +2 sigma -> long ES).

### S2 ES-CONFIRM-ORB: Crabel (1990) opening range breakout + intermarket confirmation (Murphy 1991; Dow's confirmation)
- OR = NQ's 09:30-**10:00** high / low (30 min), same for ES.
- Signal: the first NQ 5m close above OR high (below OR low) between the OR end and 12:00 -> long (short) ONLY IF ES's 5m close
  of the same bar is also beyond ES's OR on the same side. If ES does not confirm on that bar, that side is dead for the day.
  One trade a day.
- Stop 1 tick beyond the NQ OR's other side; target = the breakout level + 1 x OR width (measured move); else 15:55.
- Neighbours: OR 15 / 60 min. Control (counted): the same ORB without the ES condition (shows what the filter adds).
- ES check: trade ES with NQ as the confirmer.

### S3 DOW-NONCONF: Dow Theory non-confirmation (Hamilton 1922; Rhea 1932) between NQ and ES at the prior day's extremes
- 09:30-**12:00**: the first 5m bar whose high trades above NQ's prior-day RTH high while ES's high since 09:30 is still below
  ES's prior-day RTH high -> short NQ at the next bar open (non-confirmation = warning). Mirror at the prior-day low -> long.
  No sweep / reclaim requirement (that is the ICT lane's version). One trade a day.
- Stop 1 tick beyond the signal bar's extreme; target 2R; else 15:55.
- Neighbours: window to 11:00 / 13:00. ES check: ES breaks its PDH while NQ does not -> short ES.

### S4 DUAL-MOM: Antonacci (2014) dual momentum (GEM relative + absolute momentum), NQ vs ES
- Last trading day of each month: 12-month (252 trading days) return of NQ and ES (back-adjusted daily closes). Hold the
  stronger long for the next month if its 12-month return > 0, else flat. Entry first RTH open of the month, exit 15:55 on the
  month's last trading day; re-enter at the next open after a roll seam (harness never holds through a roll).
- Stop (source has none): 1 tick below the prior month's low of the held index. No target.
- Neighbours: 9 / 15 months. Monthly holds: ~1 trade a month = a swing / portfolio idea, not a 2-4/week prop strategy (said
  up front). Needs 12 months of ES before the first signal (2026-04 on today's data).

### S5 VXN-VIX-RATIO: tech-specific fear stretch (Whaley 2000 "fear gauge"; Connors & Alvarez 2009 VIX-stretch buy rule applied to the VXN/VIX ratio)
- Day D: R = VXN close / VIX close; z = (R - mean of the last 20 R) / std of the last 20 R (D included).
- z >= **2.0** -> long NQ at D+1 09:30 open (tech fear stretched vs the market's -> NQ rebound). Long only (Connors buys only).
- Stop 1 tick below D's RTH low; target D's RTH high; else 15:55 on D+1.
- Neighbours: z 1.5 / 2.5. ES check: same signal, trade MES (stop / target on ES's day D).

### S6 GGR-DAILY: GGR (2006) open-at-2-sigma / close-at-crossing on the daily NQ/ES ratio (rolling form, Vidyamurthy 2004)
- Day D: x = ln(NQ close / ES close) (RTH closes); z = (x - mean of the last **60** x) / std of the last 60 x.
- z >= +2 -> short NQ at D+1 09:30; z <= -2 -> long NQ. Close at the next 09:30 open after the first daily close where z
  crosses 0, or after 20 sessions. Re-enter after a roll seam. One position at a time.
- Stop 1 tick beyond NQ's 5-session extreme against the trade (at entry). No target (the crossing).
- Neighbours: 1.5 / 2.5 sigma. ES check: trade the ES leg (z >= +2 -> long ES).

### S7 VXN-DIV: market and its fear gauge moving the same way (Connors & Hayward 2004 "How Markets Really Work": VIX up with the market up = weak rally; McMillan's VIX divergence)
- Day D: NQ RTH close > prior RTH close AND VXN close up >= **2.5%** -> short NQ D+1 at 09:30. NQ down AND VXN down >= 2.5% -> long.
- Stop 1 tick beyond D's RTH extreme against the trade (short: D high + 1 tick); target D's other extreme; else 15:55 D+1.
- Neighbours: VXN move >= 0% / 5%. ES check: ES up AND VIX up >= 2.5% -> short ES.

## Count
22 variants (S1-S7 main + 2 neighbours each = 21, + the S2 no-filter control). DSR n = 22 (the lead re-checks with the wave
total). ES checks are the gauntlet's second-market test of the same variants, not new selections. Verdict uses the main set only.
