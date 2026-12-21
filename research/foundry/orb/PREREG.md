# Foundry lane ORB: opening-range and session breakouts (PRE-REGISTRATION)

Lane `day-1221-f-orb`, written 2026-12-21 BEFORE any run. Rules of `research/foundry/WAVE_BRIEF.md` apply. Nothing below
changes after a result is seen. The verdict uses the MAIN set only; neighbours are sensitivity.

## Common rules (every strategy)
- Data: TradingView NQ1! / ES1! 5m in `data/` via `tools/quant/harness.load_bars` (ET, back-adjusted, roll segments).
  ES 5m starts 2025-04-14, so "ES over 2021-25" = ES 2025-04-14..2025-12-31 (the only untouched ES span that exists).
  NQ 1m exists only from 2025-12-28; the 1-minute history (data/nt_hist) is NOT here yet. Same code re-runs on it (`--tf 1m`).
- Periods: `H.PERIODS` (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17).
- Instrument: micros (MNQ $2/pt, MES $5/pt). Costs: $1.90 a round trip per micro + 1 tick slippage on EVERY fill.
- Size: $250 risk a trade, size follows the stop: qty = max(1, floor($250 / (stop distance pts x $/pt))) micros
  (a stop wider than $250 on 1 micro trades 1 micro, over-risk, counted as is).
- Entries:
  * stop-order entry: fills at max(level, bar open) + 1 tick (long; mirror for short). On the FILL bar the protective stop
    counts as hit if that bar's range reaches it (worst case), and a target on the fill bar is NOT counted. This 5m
    ambiguity is exactly what the 1-minute data removes.
  * close-confirmation entry: market at the open of the next bar (+1 tick).
- Exits: protective stop (gap through = bar open), one target where given (stop checked first inside a bar), else flat
  at 15:55 ET (RTH strategies) or the stated time. One position at a time per strategy; one trade a day unless the
  source's rule says otherwise (Dual Thrust: one stop-and-reverse; ACD: A trade then at most one C trade).
- Never held across a roll seam: a trade whose window crosses a seam is closed at the last bar before it.
- Daily inputs (ADR, stretch, NR, Dual Thrust range) use only completed prior RTH days (09:30-16:00 ET).

## The 10 strategies (main parameter set; neighbours = the one main parameter one step down / up)

| id | name | source | status | rules (main) | neighbours |
|---|---|---|---|---|---|
| ZBA5 | 5-minute ORB, first-candle direction | Zarattini & Aziz, "Can Day Trading Really Be Profitable?" SSRN 4416622 (2023) | NEW (scouted 2026-11-30, never run as published) | 09:30-09:35 candle: close > open -> long, close < open -> short, doji -> none. Market entry at 09:35 open. Stop = the candle's other extreme (1 tick beyond). Target 10R, else flat 15:55. | target 5R / 15R |
| FIVE | First 5-minute candle break | common prop-desk teaching ("first 5-minute candle rule") | RE-TEST ON NEW DATA (ORB5 stop-order rejected 2026-11-22 / 12-07 on 5m; the 5m bar cannot tell fill vs stop on the same bar) | Buy stop 1 tick above / sell stop 1 tick below the 09:30-09:35 candle, OCO, active 09:35-11:00. Stop 1 tick beyond the candle's other side. Target 2R, else 15:55. | target 1.5R / 3R |
| CRAB | Crabel stretch ORB | Toby Crabel, "Day Trading with Short Term Price Patterns and Opening Range Breakout" (1990) | RE-TEST ON NEW DATA (Crabel stretch 2026-11-23: best of 16, Holm 0.95; stop-order fills at the open) | stretch = 10-day mean of min(H-O, O-L) of prior RTH days. Buy stop at RTH open + stretch, sell stop at open - stretch, OCO, active 09:30-15:00. Stop 1 tick beyond the open. No target, flat 15:55 (Crabel holds to the close). | lookback 5 / 20 |
| NR7 | Crabel NR7 ORB | Crabel (1990) NR7 day + ORB | RE-TEST ON NEW DATA (NR7 / NR7-ID rejected 2026-11-17 / 11-23 on 5m) | CRAB, only on days after an NR7 day (prior RTH range the smallest of the last 7). | lookback 5 / 20 |
| IDNR4 | Crabel ID/NR4 ORB | Crabel (1990) inside day + NR4 | RE-TEST ON NEW DATA (same) | CRAB, only after a day that is both an inside day (H <= prior H, L >= prior L) and NR4. | lookback 5 / 20 |
| ACDA | Fisher ACD "A" trade | Mark B. Fisher, "The Logical Trader" (2002) | NEW (never run) | OR = 09:30-09:45. A = 0.10 x 30-day mean RTH range. A-up = OR high + A, A-down = OR low - A. "Holds for half the OR time" = a 5m close beyond the level (1m: 8 straight 1m closes) after 09:45 and before 15:00 -> market entry next bar. Stop = B level = 1 tick beyond the OR's other side. No target, flat 15:55. First A of the day only. | A 0.075 / 0.125 |
| ACDC | Fisher ACD "C" trade (failed A) | Fisher (2002) | NEW (never run) | After an A-up was made (same definition, whether traded or not), a 5m close below C-down = OR low - A before 15:00 -> short next bar (mirror for A-down then C-up). Stop 1 tick beyond the OR's other side (OR high for a C-down). No target, flat 15:55. One C a day. | A 0.075 / 0.125 |
| ASIA | Asia range -> London breakout | the widely taught FX "London breakout" (Asian box broken at the London open; e.g. K. Lien, "Day Trading and Swing Trading the Currency Market"); no single canonical author | NEW as written (DAPHNE / idea mill used Asia roots with other rules) | Box = 19:00-03:00 ET high / low of the CME day. Buy stop 1 tick above / sell stop 1 tick below, OCO, active 03:00-07:00 ET. Stop 1 tick beyond the box's other side. Target = 1 x box height from the box edge. Else flat 11:30 ET (London close). | target 0.5 / 1.5 x box |
| LOR | London open range breakout | common prop-desk ORB teaching applied to the London open (first 30 min of 08:00 UK = 03:00 ET) | NEW (London 02:00->09:30 fade / extension tested, not this break) | Range 03:00-03:30 ET. Buy stop 1 tick above / sell stop 1 tick below, OCO, active 03:30-08:00 ET. Stop 1 tick beyond the other side. Target 2R. Else flat 11:30 ET. | range 15 / 60 min |
| DUAL | Dual Thrust (day version) | Michael Chalek's Dual Thrust (1990s; standard in quant-trading texts) | NEW (never run) | Range = max(HH - LC, HC - LL) over the prior 4 RTH days. Buy stop at RTH open + 0.5 x Range, sell stop at open - 0.5 x Range, active 09:30-15:00. Stop-and-reverse: the opposite trigger is the stop; on that stop a reverse trade starts there (stop = the first trigger), max one reverse. Flat 15:55. | K 0.4 / 0.6 |

Variants: 10 strategies x (main + 2 neighbours) = **30 variants on NQ**. ES runs the same 30 (second market, not extra
selection). Count reported to the lead = 30.

## Already rejected, NOT re-run (1-minute data does not change these materially)
- ORB 15 / 30 (5m close / stop order / retest, every stop and target), 47-variant grid, 2026-12-07 (`research/handoff/2026-12-07/orbres/`);
  edge hunt lane A ORB 5/15/30 2026-11-22; EMPIRE ORB15/30 2026-11-30; F1 range-forecast ORB 2026-12-21. A 15-30 min range
  with a stop on its far side is not decided inside one 5m bar.
- Initial Balance breakout / IB extension (narrow / all) / failed-IB fade: 2026-11-22 lane A, 2026-11-23 popular classic,
  OF lane "IB failed extension". 60-min range, 5m closes: 1m changes nothing material.
- Overnight-range break at the NY open (ONX) 2026-11-30; London 02:00->09:30 extension fade 2026-11-17; NQ/ES open divergence.

## Gauntlet (from the brief, unchanged)
Net > 0 and PF >= 1.15 in every period; placebo p < 0.05 random side AND random time (200 draws each; same time of day on a
random day +-20 days); deflated Sharpe >= 0.95 with n_variants = 30; ES net > 0 2025-04..12; both neighbours net > 0
2021-25; no month > 40% of total profit; 2-4 trades / week (else stated as filter / add-on); prop fit: max DD, Builder 50K
($3,000 target, $2,000 EOD trailing, $91.80) and 25K ($1,500, $1,000, $63 / $43) pass odds within 40 sessions from every
start day + median days, open losses approximated by each trade's own stop, and corr with live LIT / ATLAS days.

## Re-run when the 1-minute history lands
`python -X utf8 research/foundry/orb/orb_run.py --tf 1m` (reads data/nt_hist/NQ_1m.csv + ES_1m.csv if present, else
QUANT_DATA). Same rules; the 1m bar removes the fill-bar worst case and makes ACD's hold rule 8 straight 1m closes.
