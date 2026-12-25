# PREREG d-leadlag: ES against MNQ, who moves first (written and committed before any data was opened, Fri 2026-12-25)

Read first: `research/foundry/s-leadlag` (4 rules, 14 variants, all FAIL; 5m RTH lag-1 regression ES<->NQ: nothing, |t| < 1.1),
MNEMOSYNE 2026-11-30 and 2026-12-07 A/B/C (ES-vs-NQ rules, all rejected). None of those is re-run here.

## Part 1: one real day, every order (ESZ6 and MNQZ6, Mon 2026-11-09). DESCRIPTION ONLY, it cannot prove an edge
- Book rebuilt order by order in C++. State is read only after the last record of an exchange event (`flags & 128`). Time = `ts_event`.
- Main window RTH 09:30-16:00 ET. Slices: 09:30-10:00, 10:00-11:30, 11:30-14:00, 14:00-15:30, 15:30-16:00; night 18:00-09:30 separately.
- Q0 clock: do both files share one clock? (a) capture delay `ts_recv - ts_event` by minute in each file: floor, median, drift, negatives;
  (b) the fastest reaction in each direction (ES move -> next MNQ trade / quote, and back): a clock offset d would shorten one floor and
  lengthen the other by d; (c) repeat the lag result on `ts_recv`. If they disagree by more than the lag found, the lag is "not resolved".
- Q1 lag curve: Hayashi-Yoshida cross-correlation of mid-price changes, lags -5 s .. +5 s (dense near 0), peak lag, lead/lag ratio
  (sum of squared correlation at positive over negative lags). Error bars: bootstrap over 5-minute blocks.
- Q2 event study: trigger = the leader's mid moves >= k ticks within 100 ms (k = 1, 2, 4 for ES; for MNQ the k with the same size in
  basis points), first crossing, 1 s without a new trigger on that side. Path of the other market from -1 s to +60 s; share of the
  60 s response already done at 0, 100 us, 1 ms, 10 ms, 100 ms, 1 s, 5 s. Both directions.
- Q3 what is left after costs: after an ES trigger, trade 1 MNQ in the same direction at the ask / bid actually shown at trigger + delay
  (1 ms, 100 ms, 1 s, 5 s), out at the bid / ask after 1 s, 5 s, 60 s, less $1.90. k = 2 and 4: **24 cells, all reported**.
  Second line: with 1 extra tick each fill (the repo's cost).
- Q4 the gap: MNQ move still owed = beta x ES move - MNQ move over the last 1 s / 5 s; regress the MNQ mid change over the next 100 ms,
  1 s, 5 s, 60 s on it (2 x 4 = **8 cells**); beta and slope fitted on the odd 30-minute blocks, R2 and $ judged on the even ones.
- Limit known before the run: MNQ is the micro. NQ itself (not in the file) may move before MNQ, so "ES before MNQ" is an upper bound
  on "ES before NQ".

## Part 2: bars, 2025-04..2026-12. The only part that could point to a rule
No ES 1-minute file exists. New here (not in s-leadlag): the first minutes after an ES 5m close read on NQ **1m** bars, big moves only,
open / close windows, and the night. Regressions with Newey-West errors; one parameter set each, no neighbours:
- B1 (3 tests): e = rNQ - beta x rES of the 5m bar that just closed (beta = previous 20 sessions, RTH). Does -e forecast NQ over the next
  1, 2, 5 minutes (NQ 1m, 2026)? From the open of the next 1m bar.
- B2 (6 tests): only bars where the leader's 5m return is >= 3 x its usual size for that time of day (previous 20 sessions RMS):
  next 5m bar of the follower in the leader's direction; ES->NQ and NQ->ES; 09:30-10:30, 10:30-15:00, 15:00-16:00 ET.
- B3 (2 tests): night 18:00-09:30 ET, lag-1 cross regression with own lag, ES->NQ and NQ->ES.
- Each: b, t, raw p per period (2025, 2026H1, 2026 Jul1-Oct16, Oct17-Dec23) and all; $ per micro per trade before and after $1.90 + 1 tick
  a fill. "Worth a rule" = same sign in every period, p <= 0.05 / 11 overall, and net > 0 after costs. Otherwise: no.
- 11 tests. If one passes it goes to a separate CG-1 prereg, not straight to a claim.

Total money / forecast cells: 24 + 8 + 11 = **43**. Nothing raw or per-second / per-minute from the sample is committed.
