# Event days lane (day-1220-quant-events) - PRE-REGISTRATION (written and committed before any result is seen)

Paper research only. No engine / live_model / server file is touched. Owner idea 10: LIT on CPI / Fed / earnings days vs normal days.

## Data and calendar
- NQ 5m (data/NQ_5m.csv, MNQ rows after 2026-10-16, data/SEAMS.md). Costs: $1.90 per micro round trip + 1 tick on every fill.
- Calendar = `tools/quant/event_calendar.py` -> research/quant/events/calendar_verified.csv. events.csv has CPI / NFP / PPI only
  from 2023-10; the 2021-11 .. 2023-09 dates were rebuilt from the BLS schedules and EVERY date was checked on the bars (release
  5m bar >= 1.5x the median of the same bar on other weekdays +-30 days). Rebuilt: 68 of 69 pass, PPI 2021-11-09 (x 1.11) dropped.
  FOMC 2026-03-18 (x 1.44) is the official date and stays. Megacap earnings reaction days (NVDA MSFT AAPL AMZN AVGO META GOOGL
  TSLA, SEC 8-K times) exist only from 2023-12: reported as their own row, NOT part of "event day" in the variants.
  Retail sales, FOMC minutes, PCE, GDP, ISM: only a handful of 2026 rows in events.csv -> not studied.
- Event day E = a verified CPI, NFP, PPI or FOMC decision day. Release time 08:30 ET (CPI / NFP / PPI), 14:00 ET (FOMC).

## Bot trades (read-only replays)
- LIT: research/runs/lit_live.json (exact live-loop replay 2021-11 .. 2026-10-14) + tools/refresh_backtests.py fresh trades to
  2026-12-18 (copied to research/quant/events/replays/; parity note: the re-run gave 632 vs 631 stored trades -> the stored file
  is used up to its end, the refresh only after it).
- ATLAS: research/runs/atlas_base.json (to 2026-10-13) + the refresh (parity OK).
- Periods: P1 2021-10..2025-12, P2 2026 Jan-Jun, P3 2026 Jul 1 - Oct 16, P4 FRESH 2026 Oct 17 - Dec 17.

## Part 1: event-day table (descriptive, not a variant)
Per bot, per period, per kind (CPI, NFP, PPI, FOMC, any event, earnings day, normal day): trades, win %, avg R, $ per trade
($ = R x $250 fixed risk so both bots and all periods compare; the run's own $ also shown).

## Part 1 variants (4 per bot, 8 runs, the lead's list; no others)
- V1 skip every event day (no entries on E).
- V2 no entries from release -15 min to release +15 min on E.
- V3 half size on E (R x 0.5; micro rounding ignored).
- V4 on E, only entries after the release bar closes (08:35 / 14:05); earlier entries that day dropped.
Honest limit: variants filter the replayed trade list; the engine is not re-run, so a setup that would have fired later after a
skipped one is not added. Prior answers: V1 rejected 12-02 (V3) and 12-10 (AEGIS A), V2 rejected 12-02 (V1/V4) / 12-10 (B),
V4 = lit-more-money 11-19 "only setups after the release" rejected. NEW here: the complete 2021-23 CPI/NFP/PPI calendar (the
11-26 news playbook left "ATLAS skip news days" as a paper lead to re-test once those dates exist), PPI included, the fresh window.
Rule (strategy-test skill): LIT must beat the live model on 2026 Jan-Jun (pick) AND Jul 1-Oct 16 (check); ATLAS on both 2026
halves AND 2021-25; fresh window reported as a stress test. Measured on $/month at $250 risk and on the 50K eval below.

## Part 2: pure event strategies (4, none in the rejected list; DSR counted with n = 12 = all runs in this lane)
Already rejected, NOT re-run: 08:30 spike fade back into the overnight range = the "sweep-and-reverse" (news playbook N3, 11-26)
+ fade a failed first move (E2, 11-30); FOMC 14:00-14:30 range break (N5) / FOMC second move (E4) / FOMC drift (E3) / FOMC fade
(N6) cover the FOMC 15-minute breakout; first-move hold (N4) and spike fade cover the NFP first-hour fade; first-5m / 15m breaks
(N1 / N2); pre-FOMC drift, OpEx, turn of month, holiday weeks.
All 1 MNQ, flat 15:55 ET, ATR = daily ATR14 of the RTH bars known at the prior close.
- S1 Event-day afternoon continuation (CPI / NFP / PPI days): m = close of the 11:55 bar - close of the 08:25 bar. If
  |m| >= 0.5 ATR, enter with sign(m) at 12:00, stop 0.35 ATR, no target, out 15:55.
- S2 Intraday momentum on event days (Gao-Han-Li-Zhou 2018 JFE: stronger on macro news days), all E days: r = close of the
  09:55 bar - prior RTH close (15:55 bar close). Enter sign(r) at 15:30, stop 0.25 ATR, out 15:55.
- S3 Overnight-range break holds (CPI / NFP days; news playbook fact: CPI 74% stay outside): overnight range = 18:00 .. 08:25 bar.
  At 09:30, if the 09:25 bar closed above the overnight high -> long, below the low -> short; stop 1 tick beyond the broken
  level (back inside = wrong); skip if the stop is > 1.0 ATR; target 2R; out 15:55.
- S4 Megacap earnings reaction day opening drive (2023-12 on): d = close of the 09:55 bar - 09:30 open; if |d| >= 0.15 ATR go
  with it at 10:00, stop 0.6 ATR, out 15:55 (the Drive-T defaults, conditioned on earnings days).
Survivor = net > 0 and PF >= 1.15 in every period with trades, placebo p (random direction and random time) < 0.05, DSR >= 0.95.
Each S is also tested as an ADD-ON to LIT + ATLAS on one Builder 50K eval (rolling start every trading day, target +$3,000,
EOD trailing $2,000, $1,000 soft day loss, risk a trade = min(0.4 x room, $800), R from the replays): pass %, median days.
