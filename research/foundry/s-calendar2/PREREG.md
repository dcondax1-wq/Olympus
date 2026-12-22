# Foundry wave 2 lane s-calendar2 (night-1222-s-calendar2): calendar effects NOT done before - PRE-REGISTRATION

Written and committed ALONE before any run (its commit hash is the proof). research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md apply
(wave 2 wins: no trade-count rule, any hold time, STRONG / WATCH / FAIL tiers). Paper research only; no engine / live_model /
sizing / server / arming file is touched. Nothing below changes after a result is seen.

## 1. The family the lead named is ALREADY TESTED on this data: not re-run (cited, not counted)
Checked 2026-12-22: docs/TESTED_AND_REJECTED.md, `tools/mnemosyne.py search`, research/foundry/calendar/PREREG.md (wave 1),
research/handoff/2026-12-07/quant/calendar.md, research/writeups/public-strategies-2026-11-17.md. The wave-2 change "any hold time"
does not reopen them: their published multi-day / overnight versions were ALSO already run (rows marked *).

| Idea the lead listed | Already tested where | Result |
|---|---|---|
| Turn of the month (Lakonishok & Smidt 1988) | 12-07 calendar A1 * (hold d-1..d+3 close-to-close); public-strategies 11-17 * (as published + day version); edge hunt C 11-22 (174 variants); beyond1221 S4/A1 | rejected: 2021, 2022, 2025 lose; p .30 / .15; paper-tracked by research/quant/forward/fear_calendar.py |
| Pre-holiday (Ariel 1990; L&S 1988) | 12-07 calendar B1 (RTH) + B2 * (hold d-2..d-1 close-to-close); beyond1221 S6 (ES) | rejected: P4 loses, p .15-.23 |
| Overnight drift close -> open (Cliff-Cooper-Gulen 2008; Kelly & Clark 2011) | public-strategies 11-17 * (16:00 -> 09:30); 12-07 meanrev ON_A/ON_B; wave-1 C4 (after a down day); edgescan E1 * European-open drift (Boyarchenko-Larsen-Whelan 2023) | rejected |
| Pre-FOMC drift (Lucca & Moench 2015) | study1221 F3 * (14:00 day before -> 13:55 decision day, the paper's window); public-strategies 11-17 *; empire/news E3 | rejected: PF 0.87 / 0.68 in 2026, DSR 0.83 |
| OPEX week (Stivers & Sun 2013) | 12-07 calendar C1 / C2 * (week holds); edge hunt C; beyond1221 S1-S5 | rejected |
| Also covered: FOMC-cycle even weeks, day of week, Halloween (wave-1 C5), month-end pension flow, quarter turn, triple witching, macro-day premium (wave-1 C1), DST/holiday sit-outs | see wave-1 PREREG section 1 | rejected |

Considered and NOT run (cannot pass by design, said now): Santa Claus rally (Hirsch, Stock Trader's Almanac; 7 days a year, no trade in
2026 Jul-Oct or the fresh window) and the daylight-saving Monday (Kamstra, Kramer & Levi 2000 AER; 2 days a year).

## 2. New tests (not in TESTED_AND_REJECTED.md / mnemosyne / wave 1; "mid-month" was named in 12-07 but never run)
Common to all: 1 micro through tools/quant/harness.py `simulate` ($1.90 a round trip + 1 tick every fill, roll seams respected),
then scaled to $250 risk a trade (trade $ = R x $250, R = 1-micro $ / 1-micro risk at the stop). "Session of day D" = enter at the
18:00 ET Globex open that starts trading day D, flat at the 16:00 bar open (15:55 close): the MFFU-legal form of a close-to-close
day (fits every MFFU account: no hold past 16:10, no weekend). The sources measure close-to-close daily returns and give no stop;
a calendar hold has no setup extreme, so the wave-1 calendar convention is used, fixed now: stop 1.0 x ATR14 (RTH true range,
known at the prior close), no target, one position at a time. Trading days = the NQ day table (H.day_table).

| id | Source | Rule (pre-registered set) | Neighbours (sensitivity only) |
|---|---|---|---|
| K1 Monthly effect (first half of the month) | Ariel 1987, J. Financial Economics, "A monthly effect in stock returns": the first half = last trading day of the prior month + the first 9 trading days (-1..+9) | LONG the session of every trading day -1..+9 of each month (10 sessions a month) | window -1..+8 / -1..+10 |
| K2 Dash for cash (month-end liquidity sale) | Etula, Rinne, Suominen & Vaittinen 2020, RFS 33(1), "Dash for cash": institutions needing month-end cash sell on the last day that settles by the month's last day T, i.e. T-(s+1) for settlement s (T-4 under T+3); low returns that day | SHORT the session of trading day T-3 while US equities settle T+2 (to 2024-05-24) and T-2 under T+1 (from 2024-05-28); T = the month's last trading day | one day earlier / one day later (T-4 / T-2 under T+2; T-3 / T-1 under T+1) |
| K3 Lunar cycle (new-moon window) | Dichev & Janes 2003, J. Investing, "Lunar cycle effects in stock returns"; Yuan, Zheng & Zhu 2006 JEF: returns in the 15 days around a new moon (new moon -7 .. +7 calendar days) are about double the full-moon window | LONG the session of every trading day whose date (ET) is within 7 calendar days of a new moon (new-moon instants from Meeus, Astronomical Algorithms ch. 49, main periodic terms; accurate to minutes) | window +-6 / +-8 days |

Variant count: 3 rules x 3 (main + 2 neighbours) on NQ = 9, + the 3 main rules on ES = **12 variants**. DSR uses n = 12.

## 3. Verdict (pre-registered set only; foundry re-checks)
- STRONG: net > 0 and PF >= 1.15 in every H.PERIODS period (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17);
  H.placebo direction AND time p < 0.05 (200 each); deflated Sharpe >= 0.95 (n = 12); ES same rules net > 0 over 2021-25
  (ES 5m starts 2025-04-14: 2025 Apr-Dec only, said plainly); both neighbours net > 0 in 2021-25; no calendar month > 40% of net.
- WATCH: net > 0 in every period, PF >= 1.10 over 2021-25 and over 2026 combined, raw placebo p < 0.10 (side or time), both
  neighbours net > 0 in 2021-25.
- else FAIL -> dated line in docs/TESTED_AND_REJECTED.md.
- Shown for every rule: trades/week, PF, net $, $/month at $250 risk, max DD $, Builder 50K (+$3,000, $2,000 EOD trailing, $1,000 soft
  day loss) and Builder 25K (+$1,500, $1,000, $600) eval pass % and median days (tools/quant/events_study.eval_sim, start every day),
  owner prices 50K $91.80 / 25K $63 / $43 / Rapid 25K $97.20, correlation with live LIT / ATLAS days, prop_note.

## 4. Output and re-run
research/foundry/s-calendar2/run.py -> results.json (wave schema), RESULT.md, trades_<id>_<sym>.csv.
Re-run on new data (daily holds: the PC's 1m / order-flow pull changes nothing, the fresh window grows):
`python -X utf8 research/foundry/s-calendar2/run.py`

## 5. ADDENDUM A (2026-12-22, written after the K1-K3 run, BEFORE any run of the rules below; committed alone)
Lead note 12-22 (from research/lit/mffu_rules.json 'overnight_weekend'): MFFU allows a hold from the 18:00 ET open through the night
to 16:10 ET the next day (one CME session), no weekend. So the named family is re-cut into single MFFU sessions. Not chosen from any
K1-K3 result (those are different rules); the K rules stay as pre-registered.
- Overnight drift 18:00 -> 09:30 unconditional: NOT re-run, already tested in exactly that form twice (12-07 meanrev ON_A long
  18:00 -> 09:30: PF 0.99 / 1.11 / 1.34 / 0.94, p 0.16 / 0.47; edge hunt C 11-22 "Globex overnight long 18:00-09:25": loses 2026 H2).
- Multi-session reference forms are already on file (12-07 calendar A1 TOM close d-1..d+3, B2 pre-holiday d-2..d-1); not re-run.
- Pre-FOMC (F3 is already 14:00 -> 13:55 inside one session) and OPEX week (week holds): already done, not re-run.

New single-session forms (same conventions as section 2: session = 18:00 ET open -> 16:00 bar open, stop 1.0 x ATR14, no target,
1 micro sim scaled to $250 risk, costs in; fits every MFFU account). NYSE trading days = the NQ day table minus these NYSE holidays
(fixed list): 2021-11-25, 2021-12-24; 2022-01-17, 02-21, 04-15, 05-30, 06-20, 07-04, 09-05, 11-24, 12-26; 2023-01-02, 01-16, 02-20,
04-07, 05-29, 06-19, 07-04, 09-04, 11-23, 12-25; 2024-01-01, 01-15, 02-19, 03-29, 05-27, 06-19, 07-04, 09-02, 11-28, 12-25;
2025-01-01, 01-09, 01-20, 02-17, 04-18, 05-26, 06-19, 07-04, 09-01, 11-27, 12-25; 2026-01-01, 01-19, 02-16, 04-03, 05-25, 06-19,
07-03, 09-07, 11-26, 12-25.

| id | Source | Rule | Neighbours |
|---|---|---|---|
| T1 Turn of the month, one session at a time | Lakonishok & Smidt 1988 RFS (days -1..+3) | LONG the session of each NYSE trading day -1 .. +3 around each month turn (-1 = last trading day of the month), each its own trade, flat 15:55 | window -1..+2 / -1..+4 |
| T2 Pre-holiday, one session | Ariel 1990 JF; Lakonishok & Smidt 1988 | LONG the session of the last NYSE trading day before each NYSE holiday above | stop 0.75 / 1.25 ATR |

Variants: T1, T2 x 3 on NQ + 2 on ES = 8; lane total now **20**. DSR for T1, T2 AND re-reported K1-K3 uses n = 20 (stricter).
Same STRONG / WATCH / FAIL tests as section 3.
