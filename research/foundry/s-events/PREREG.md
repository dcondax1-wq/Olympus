# Foundry wave 3 lane S-EVENTS (night-1223-s-events): scheduled-event timing - PRE-REGISTRATION

Written and committed ALONE before any run (its commit hash is the proof). research/foundry/WAVE_BRIEF.md and WAVE2_BRIEF.md
apply in full (non-tuned, neighbours for sensitivity only, costs in, STRONG / WATCH / FAIL, $ in every row, prop_note).
Paper research only: no engine / live_model / server / sizing file is touched. Nothing below changes after a result is seen.

## 1. Already tested on the same data: NOT re-run (checked docs/TESTED_AND_REJECTED.md, research/foundry/calendar,
## research/foundry/s-calendar2, leaderboard.json on 2026-12-23)
| Idea in this lane's brief | Where it was already rejected |
|---|---|
| 08:30 first-5m range breakout, CPI / NFP / PPI | news playbook 11-26 (PF 0.67 / 1.32 / 0.33) |
| 08:30 first-15m range breakout, CPI / NFP / PPI | news playbook 11-26 (1.49 / 0.20 / 1.71); 2026 dates unchanged, so a re-run on the complete 12-20 calendar cannot pass 2026 H1 |
| Fade of the initial 08:30 spike (incl. after 30 / 60 min), NFP first-hour fade, sweep-and-reverse | news playbook 11-26 N3 / N4, empire/news E2 (11-30), quant/events 12-20 |
| FOMC 14:00 first move hold, FOMC fade, 14:30 presser break, FOMC 15-min breakout, FOMC second move, drift after 14:30 | news playbook 11-26 N5, empire/news E3 / E4 (11-30), quant/events 12-20 |
| Pre-FOMC drift (Lucca & Moench 2015) | quant study1221 F3, calendar lane |
| Macro announcement-day premium, long the event session (Savor & Wilson 2013) | foundry calendar C1 (12-21) |
| Drift into 10:00 releases (ISM etc.) | edge_1217 C08 (12-17) |
| Event vs no-event day as a filter for live ATLAS / LIT (skip day, skip hour, half size, only after release) | newsday 12-02 V1-V6, AEGIS 12-10, quant/events V1-V4 (12-20), news playbook 11-26 |
| Afternoon continuation / Gao momentum on event days / overnight-range break at 09:30 | quant/events S1-S3 (12-20) |

Derived without a run (0 variants): "ATLAS ONLY on event days" = live minus quant/events V1 (12-20), $/month at $250 a trade
2021-25 / 2026 H1 / Jul 1-Oct 16 / fresh: +$104 / +$251 / +$588 / -$512 -> FAIL (loses in the fresh window). Reported as such.

JOLTS (10:00): no historical release dates in the repo (events.csv has 1 date) and bls.gov refuses this container (HTTP 403),
so JOLTS is NOT tested (stated, not guessed). Retail sales dates: the official Census list
(census.gov/retail/marts/www/MARTSreleasedates.xlsx, revised 2026-10-19), saved as `retail_sales_dates.csv` in this folder.

## 2. New tests (pre-registered set + 2 neighbours each = 12 NQ variants; ES runs the main set only)
Common to all: 1 micro (MNQ / MES) through tools/quant/harness.py `simulate` (5m bars, roll seams respected), $1.90 a round
trip. **Wider slippage on event days (stated):** E1, E2, E4 trade on release days, so every fill pays **2 ticks** (harness
default is 1); E3 trades the day after, so 1 tick. No entry is ever inside the first 15 minutes after a release (the first
possible fill is 15 minutes after it). Flat at the 16:00 bar open (= 15:55 bar close; MFFU closes at 16:10 ET, no overnight).
One trade per day per rule. $ shown at $250 risk a trade (size follows the stop; R from the 1-micro trade).
ATR = 14-day ATR of the RTH day table known at the prior close (same as calendar / s-calendar2 lanes).
"Range break" entry: the first 5m bar (from the range end until the cutoff) whose CLOSE is beyond the range high (long) or
low (short); market entry at the next bar open. Stop 1 tick beyond the OPPOSITE side of the range (the setup extreme), one
target at 2R (WAVE_BRIEF rule 5: the source gives none). Range of zero width -> no trade.

Event sets (CPI / NFP / PPI = research/quant/events/calendar_verified.csv use=True, read only; FOMC = data/news/events.csv):
- RS-only = Census retail-sales release dates that are NOT a CPI / NFP / PPI / FOMC date (the overlap days are the already
  rejected Tier-1 test).
- ISM = ISM Manufacturing (1st business day of the month) and ISM Services (3rd business day), the ISM schedule rule (same
  as C08), excluding CPI / NFP / PPI / FOMC dates; business day = weekday with an NQ 09:30 bar.

| id | Source | Rule (pre-registered set) | Neighbours (sensitivity only) |
|---|---|---|---|
| E1 Retail-sales 08:30 15-min range break | Andersen, Bollerslev, Diebold & Vega 2003 (AER, "Micro effects of macro announcements": prices jump to the news and keep its direction); Crabel opening-range break | RS-only days. Range = 08:30-08:45 (bars 08:30, 08:35, 08:40). Break bars 08:45 .. 10:55 (cutoff 11:00). Stop opposite side + 1 tick, target 2R. | range 10 min / 20 min |
| E2 ISM 10:00 15-min range break | Andersen et al. 2003 (ISM / NAPM among the most market-moving releases) | ISM days. Range = 10:00-10:15. Break bars 10:15 .. 11:55 (cutoff 12:00). Stop opposite side + 1 tick, target 2R. | range 10 min / 20 min |
| E3 Day-after-FOMC drift | Neuhierl & Weber 2018/2021 ("Monetary momentum": stocks drift for days in the direction of the FOMC surprise); surprise proxy = the market's own reaction | Direction = sign(15:55 bar close on the FOMC decision day - 14:00 bar open). Enter the next trading day 09:30 open in that direction, flat 16:00. Stop 1.0 x ATR, no target. Zero move -> no trade. | stop 0.75 / 1.25 ATR |
| E4 Release-hour range break at the open | Andersen & Bollerslev 1998 (J. Finance, announcement effects dominate the day's volatility and set its levels); Crabel opening range | CPI / NFP / PPI / RS days (any of them). Range = 08:30-09:30 (bars 08:30 .. 09:25). Break bars 09:30 .. 10:55 (cutoff 11:00). Stop opposite side + 1 tick, target 2R. | target 1.5R / 2.5R |

Variant count for the deflated Sharpe: **12** (4 main + 8 neighbours).

## 3. Gauntlet and output (unchanged from the briefs)
Periods = H.PERIODS (2021-10..2025-12, 2026 H1, 2026 Jul 1-Oct 16, fresh Oct 17-Dec 17). STRONG = all periods net > 0 and
PF >= 1.15, placebo side AND time p < 0.05 (H.placebo, 200 each, same slippage), DSR >= 0.95 at 12 variants, ES net > 0 over
its 2021-25 part (ES 5m starts 2025-04-14), both neighbours net > 0 in 2021-25, no month > 40% of profit. WATCH = net > 0 every
period, PF >= 1.10 over 2021-25 and over 2026, raw placebo p < 0.10 (side or time), both neighbours net > 0. Else FAIL.
Per row: trades / week, PF, net $, $/month, max DD $ (at $250 risk), win %, 50K / 25K eval pass odds + days
(tools/quant/events_study.eval_sim, as the calendar lanes), correlation with live LIT / ATLAS days, prop_note (all four are
intraday, flat by 16:00: fit every MFFU account; MFFU news-trading rule from docs/ACCOUNT_RULES.md quoted in RESULT.md).
Re-run (also on the PC's 1-minute history when it lands): `python -X utf8 research/foundry/s-events/run.py`.
