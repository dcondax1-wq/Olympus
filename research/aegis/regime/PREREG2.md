# AEGIS lane `regime`, round 2: news-day rules (ATLAS members + LIT), ATLAS 09:30-09:35 skip, R01 on 5m-only LIT. PRE-REGISTERED

PAPER RESEARCH ONLY. Nothing live changes. Written and COMMITTED before any number of this round is computed. Rules and
windows come from the coordinator's task (2026-12-10 night, after the Dec 9 FOMC day); no threshold is tuned afterwards.

## Priors (checked first)
- `research/newsday-2026-12-02/` (pre-registered 2c4340c0; docs/TESTED_AND_REJECTED.md 2026-12-02 V1-V6): Tier-1 = CPI / NFP /
  PPI / FOMC. ATLAS V1 release hour (08:25-09:30, FOMC 13:55-15:00): 0 / 1 / 3 trades cut, ~no effect, NO. V3 whole day:
  -$717 / -$603 a month in 2026, 2021-25 DD -$94.7k -> -$73.1k, NO. LIT V4 release hour: 0 cut in 2026; V6 whole day:
  -$946/mo Jan-Jun, 1.7 trades/wk Jul-Nov, NO. Also 11-26 N8 (whole-day skip), news-day playbook 11-26, empire/news 11-30.
  NEW here: CPI / NFP / FOMC only (no PPI), a symmetric +-30 min window, per ATLAS member, data through 2026-12-03, removed $ by year.
- ATLAS 09:30-09:35 skip: logged as an untested idea in `research/findings/LEDGER.md` (12-09 12:35 ET finder round, after the
  Dec 9 09:30 MACD loss); not in docs/TESTED_AND_REJECTED.md. Nearby: 12-04 strategy hunt anatomy (ATLAS entries 05-08 ET
  lead, p .054), V1 above (release hour ends 09:30, so it never touched 09:30-09:35).
- ATLAS history: the 12-02 study already shows live ATLAS 2021-25 PF 0.83, -$1,514/mo, DD -$94,660 at $500 a trade.
- R01: round 1 of this lane (`PREREG.md`, `RESULTS.md`): REJECT on live 1m LIT; open question = 5m entries vs regime.

## Calendar (what exists)
`data/econ_calendar.json` holds only the live look-ahead window (2026-12-02 .. 12-15). Its history source is
`data/news/events.csv` (294 rows, bls.gov / federalreserve.gov via the PC), used here. Listed events only, NOTHING derived
(no first-Friday NFP rule): FOMC rate decision (14:00 ET; rows starting "FOMC rate decision") every meeting 2021-2026;
CPI (08:30) and Non-Farm Payrolls (08:30) only from Sep 2023 (3 + 3 in 2023, then 12 / 11 / 11-12 a year). So 2021-22 and
most of 2023 see FOMC days only: the 2021-25 check under-counts news days (stated in the results).

## Rules
- **A (news day):** no new entries on a CPI / NFP / FOMC date: a trade is removed when its trading day (18:00-17:00 ET
  session date) or the ET calendar date of its entry is a listed event date.
- **B (release window):** no new entries in [release - 30 min, release + 30 min): CPI / NFP 08:00-09:00 ET, FOMC
  13:30-14:30 ET (the 14:00 decision; the 14:30 press conference is not a separate release). Entry = the fill time.
- **C (ATLAS only, opening bar):** no new ATLAS entries with a fill time in [09:30, 09:35) ET.
- Application: ATLAS = pure skip (the member simulators' per-day caps are not re-run; a skipped signal is not replaced;
  conservative). LIT = Mode A (engine `skip_keys`, the day stays free, fixed point) AND Mode B (pure skip), as round 1.

## Trades and money (unchanged live replays, 0 identity mismatches required)
- ATLAS members EMA (ema_lon_vix), MD (macd_sweep), SR (sr_nyreclaim): `research/dol-targets-2026-12-01/atlas_run.py`
  live copies, $500 a trade (q = floor($500 / (stop pts x $2)), 1-40 micros), costs = live ATLAS slippage ticks + $1.90 a
  round trip (`engine/costs.py`); stress +2 ticks. Combined ATLAS = the three members' trades together.
- LIT: as round 1 (LIT size, costs, `lit_edge.eval_path` 50K two-week path).
- Splits: H1 2026-01-01..06-30; H2 2026-07-01..12-03 (data end); 2021-25 (ATLAS from 2021-11-01; LIT 5m-only entries).
- Eval: **50K pass speed** = a fresh MFFU Builder 50K eval on every session (`tools/runlib.eval_speed`, 60-session horizon)
  on the daily $ (ATLAS at $500 a trade; LIT: the two-week eval path for 2026, the LIT-size path for 2021-25): pass / fail %
  within 10 sessions and median sessions to pass. Secondary, ATLAS combined only, if runtime allows: the 25K scorer
  (`tools/atlas.score`, live ATLAS 25K sizing) 2-week pass / fail.
- Reported per unit and split: trades/week, PF, net $, $/month, max DD $, stress net $, 50K pass speed, removed trades
  (count, winners / losers, $) by year 2021 .. 2026. Plus a descriptive per-year table per ATLAS member (base): trades, PF,
  net $, $ per trade for 2021 (Nov-Dec), 2022, 2023, 2024, 2025, 2026 H1, 2026 H2.

## Units and family (Holm over all 14)
LIT x {A, B} (Mode A primary for the p) = 2; ATLAS {EMA, MD, SR, combined} x {A, B, C} = 12.
p = one-sided sign-flip permutation (10,000, seed 7) of the daily $ difference vs base over H2 + 2021-25.

## Pass bar (per unit; LIT judged in Mode A AND Mode B)
1. net $ higher than base in **H1 AND H2**, and stress net $ higher in both;
2. PF not lower than base in H1 and H2;
3. 2021-25 not hurt: net $ >= base and max DD not deeper by more than 10%;
4. frequency: LIT 2-4 trades/week in both 2026 halves; ATLAS combined >= 2 trades/week in both halves (members: no gate);
5. 50K 2-week pass % not lower by more than 2 points and fail % not higher by more than 2 points in both 2026 halves;
6. Holm-adjusted p < 0.05.
CANDIDATE (owner yes needed) = 1-6; KEEP TESTING = 1-5 only; REJECT = any of 1-5 fails. A unit that removes no trade in a
half cannot pass 1 (no improvement) and is reported as "does not fire" -> REJECT.

## Part 3: R01 on 5m-only LIT (descriptive, no new verdict)
Run the live LIT parameters with `"tf": "5m"` (5m entries everywhere, as 2021-25 already is) on all sessions, replay, then
apply R01 exactly as PREREG.md (Mode A and B). Reported: 5m-only base vs 1m base in 2026, and 5m-only base vs R01 per split.
Pre-stated reading: if R01 raises 5m-only net $ in BOTH 2026 halves, its 2021-25 gain is consistent with entry resolution;
if it lowers 2026 5m-only net $ in either half, the 2021-25 gain is more consistent with regime. R01 stays REJECT for the
live 1m LIT either way (round 1).

## Files
`research/aegis/regime/run_round2.py`, `results2.json`, `RESULTS2.md`; a short section added to
`tools/web_public/aegis/data/regime.json` (same contract).
