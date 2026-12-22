# s-volbreak PREREG2: the MFFU-fitting single-session forms (PRE-REGISTRATION, addendum)

Written 2026-12-22 after PREREG (5b53cf56) and its result, at the lead's request, BEFORE any run of these forms. Everything in
PREREG.md applies (data, simulator, costs, $250 sizing, stop-order fill convention, periods, gauntlet, tiers) except what is
below. Nothing changes after a result is seen. The verdict uses the MAIN set only; neighbours are sensitivity.

## The session (MFFU, `research/lit/mffu_rules.json` overnight_weekend)
A position may run from the CME session open (18:00 ET) until 16:10 ET the next day; no weekends. Here: one CME session =
18:00 ET (day D-1) -> flat at 16:05 ET of day D (exit_time = the open of the 16:05 5m bar = the 16:00 bar's close; on a half
day, the last bar of the session). Entries 18:00 -> 15:55 ET. Never held past 16:05 or over a weekend: **fits every MFFU
account** (prop_note).

## Already rejected, not repeated
The RTH-open day versions (Williams open +/- k x prior RTH range flat 15:55: 2026-11-30 factory-1; Crabel NR7 / ID-NR4 / stretch
ORBs from the RTH open: foundry ORB wave 1). The new part here is the FULL CME session: entry orders live from the 18:00 open
through the night and the RTH day, which no earlier test did.

## The 6 rules (main; neighbours = one main parameter one step down / up)

| id | rule (single CME session, flat 16:05 ET) | neighbours |
|---|---|---|
| WVBD | Williams volatility breakout, day form. Range = the prior CME session's full high - low (18:00-17:00). Buy stop at this session's 18:00 open + k x Range, sell stop at open - k x Range, k = 0.5, OCO, active 18:00 -> 15:55, first trigger only. Stop 1 tick beyond the session open. Exit 16:05. | k 0.4 / 0.6 |
| NR7D | Crabel NR7 (RTH daily ranges as in PREREG). Next CME session (18:00 the same evening -> 16:05 next day): OCO buy stop 1 tick above the setup RTH high / sell stop 1 tick below the setup RTH low, active 18:00 -> 15:55. Stop 1 tick beyond the setup's other side. Exit 16:05. | NR6 / NR8 |
| NR4D | as NR7D with NR4. | NR3 / NR5 |
| IDNR4D | as NR7D with an inside day that is also NR4. | inside + NR3 / inside + NR5 |
| KC10D | Keltner 1960 10-day rule signal (PREREG KC10) on the RTH close -> enter at the 18:00 open of the next session, stop 1 tick beyond the signal day's other extreme, exit 16:05 next day (one session; no midline exit). | length 8 / 12 |
| ATRCD | ATR channel signal (PREREG ATRC: EMA20 +/- 2 ATR10) -> same single-session trade as KC10D. | multiplier 1.5 / 2.5 |

Both-sides-in-one-5m-bar = skipped (as PREREG). Size: qty = max(1, floor($250 / planned stop distance $)); planned distance =
|trigger price (or the 18:00 open) - stop|.

Variants: 6 x 3 = **18 new**, on top of PREREG's 18 = **36 for this lane** (DSR uses n_variants = 36). ES runs the 6 mains.
Eval odds (50K / 25K, rolling start, R in $ at $250 sizing, P&L booked on the exit day) are real for these (single session).

Run: `python -X utf8 research/foundry/s-volbreak/run.py --set 2` (`--tf 1m` when the NT 1-minute history is built).
