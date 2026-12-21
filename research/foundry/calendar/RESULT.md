# Foundry lane CALENDAR, EVENTS AND VOLATILITY REGIMES (day-1221-f-calendar) - RESULT

**0 survivors of 5 new tests (20 variants).** Nothing for the owner to decide. Paper research only; nothing live touched.
Rules fixed first: PREREG.md, commit 26323dfc (pushed before any run). Re-run: `python -X utf8 research/foundry/calendar/run.py` (~1 min).

## Plain words
- The famous calendar / fear effects in this family were mostly tested already and failed (14 cited in PREREG section 1:
  pre-FOMC drift, FOMC-cycle weeks, OpEx, pre-holiday, overnight drift, VIX stretch, vol-managed sizing, triple witching, ...).
  Turn of the month and F7 stay where they are: paper-tracked by research/quant/forward/fear_calendar.py.
- The 5 never-tested ones also fail. They are long-only "hold the session" bets, so they mostly earn plain NQ up-drift:
  good in 2026 H1 (NQ rallied), weak or negative in 2021-25 and in Jul-Oct, and no placebo beats random days (best p 0.065).
- Closest: **C4, long the night after a down RTH day** (Kelly-Clark night premium): positive in all 4 NQ periods and all 4 ES
  periods, +$204/month per MNQ, but PF only 1.08 (2021-25) and 1.02 (Jul-Oct), placebo p 0.16 / 0.065, DSR 0.33. It is the
  same overnight up-drift the 12-07 lane rejected (ON_A PF 1.05), slightly concentrated. Not an edge.
- Money reality: NQ's 2026 daily ATR is ~450 points, so a 1-ATR session stop is ~$900 on ONE micro and a 0.5-ATR night stop
  ~$450. At the owner's $250 a trade none of these fits on MNQ (only on MES). Eval numbers below use R x $250 (micro rounding ignored).

## Numbers (1 micro, costs in: $1.90 + 1 tick every fill; P1 2021-10..2025-12 / P2 2026 H1 / P3 Jul1-Oct16 / P4 fresh Oct17-Dec17)
| id | rule (source) | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 | tr/wk | $/mo | max DD | p side / time | DSR (n 20) | ES Apr-Dec 2025 | neighbours P1 net | 25K pass / days (H1) | corr LIT / ATLAS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | announcement-day premium, CPI/PPI/NFP/FOMC (Savor-Wilson 2013) | 1.33 / 0.93 / 1.13 / 0.32 | +9,428 / -466 / +423 / -3,365 | 0.8-0.9 | +97 | 4,595 | 0.34 / 0.18 | 0.12 | +1,329 (PF 1.79) | +6,595 / +9,557 | 0% | -0.05 / 0.00 |
| C2 | VIX >= VIX3M backwardation long (Fassas-Hourvouliades 2019) | 1.01 / 1.32 / - / 1.06 | +243 / +860 / 0 / +401 | 0.0-1.2 | +24 | 5,575 | 0.32 / 0.20 | 0.04 | +58 (1.15) | -1,491 / +408 | no eval finished | -0.01 / -0.02 |
| C3 | variance risk premium top third (Bollerslev-Tauchen-Zhou 2009) | 1.02 / 1.55 / 0.91 / 0.95 | +840 / +7,923 / -594 / -414 | 1.4-2.6 | +125 | 5,796 | 0.24 / 0.17 | 0.11 | -1,671 (0.57) | +3,069 / +663 | 68% / 69 d | 0.01 / -0.04 |
| C4 | night after a down RTH day (Kelly-Clark 2011, Branch-Ma 2012) | 1.08 / 1.65 / 1.02 / 1.50 | +3,757 / +5,823 / +146 / +2,948 | 2.3-3.0 | +204 | 5,737 | 0.16 / 0.065 | 0.33 | +1,934 (1.57) | +554 / +3,045 | 51% / 32 d (50K 100% / 95 d) | 0.00 / -0.03 |
| C5 | Halloween, Nov-Apr long (Bouman-Jacobsen 2002) | 0.95 / 1.20 / - / 0.76 | -5,294 / +3,792 / 0 / -4,466 | 0-3.8 | -96 | 12,320 | 0.64 / 0.39 | 0.01 | -1,872 (0.63) | -4,986 / -8,459 | 16% / 15 d | 0.01 / 0.02 |

Why each failed (gauntlet): C1 loses 2026 H1 and fresh, p > 0.05, 0.8/wk. C2 ~0.3/wk, a single month > 100% of net, p > 0.05.
C3 loses Jul-Oct, fresh and ES. C4 PF < 1.15 in 2021-25 and Jul-Oct, p > 0.05, DSR 0.33. C5 loses 2021-25, fresh and ES; no
Jul-Oct trades by design. Full table + every number: results.md / results.json (wave schema). Trades: trades_C*_NQ/ES.csv.
50K eval: most rolling starts do not finish inside the short 2026 periods at < 1 trade a week ("no eval finished").

## Honest notes
- One implementation fix before the full run (not a rule change): on early-close days (no 16:00 bar) the full-session exit is
  the open of the day's last bar; the quick pass had used the 16:55 default there. Numbers moved by < $100 per rule.
- ES 5m starts 2025-04-14, so the ES "2021-25" check is 2025 Apr-Dec only.
- The PC's 1-minute 2021-25 and order-flow data change nothing here (daily/session holds); the same command re-runs as the
  fresh window grows.
