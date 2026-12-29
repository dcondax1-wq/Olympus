# Independent check of the book lane (branch night-1228-book, 31bb1bcc): plan, written before any run

Read so far: only its REPORT.md and PREREG.md (rules in words, and its headline numbers). Not opened: its code, results.json, trade files. They stay closed until my trades are saved.
Simulator: new code from the raw `data/NQ_5m.csv` (and `NQ_1m.csv` for 2026), full cash sessions of 78 bars, to Dec 22 2026. 1 MNQ, $1.90, entry 4 ticks worse, stop 2, 15:55 exit 1, target must trade 1 tick through and fills at the target. Worst fills 8 / 4 / 1.

## My main reading, and the other reading where the words leave room (each is run)
| Words | Main | Other |
|---|---|---|
| "yesterday's cash close" | last 09:30-16:00 price of the previous session, half days included | previous full session |
| "last 20 days" / "last 14 cash sessions" | full sessions only | half days counted |
| "not a Fed / CPI / jobs day" (REPORT) against "no high-impact news day" (PREREG) | Fed rate decision, CPI, jobs report | every row marked high in data/news/events.csv |
| first close outside the range in the gap's direction | a close out the other side first does not cancel it | it cancels the day |
| "2 times that distance" / "2 times the risk" | measured from the open of the entry bar | from the fill, 4 ticks worse |
| price equal to the open at 10:00 | no trade | - |
| same bar | HARSH = stop checked from the entry bar on, stop before target | FRIENDLY = target first when both sit in one bar; and, apart, no stop inside the entry bar |
One account: a signal against an open position is skipped; same-side signals add up. Noise area = `tools/div_search.py` as noise27 runs it (already rebuilt to the dollar tonight), not recoded.

## Attacks (all reported)
1. Stops, gaps and averages are in points, not %: confirm, and rerun gap and averages with each day's traded price; trades on roll days and the day after a half day apart; missing bars.
2. Harsh / friendly / entry bar / 1-minute truth for 2026. One bar late. 8 / 4 fills. Without the 10 best trades. Every year.
3. Side flipped by a coin at the same times; random time and side the same day; the whole trade list moved 1 to 20 sessions later (sanity: before costs it must land near $0, else the simulator leaks).
4. One step each side of every setting. ES. Overlapping opposite sides, and MFFU's hedging rule.
5. Fresh Builder 50K: pass and first payout within a year, my own simulation, 2021-25 and 2025-26 days, beside the same trades with their average removed.

## Verdict words, fixed now
Per rule, main reading, middle fills:
- HOLDS: my $ within 10% of theirs in 2021-25 and in 2026, and > 0 in 2021-25, 2026 Jan-Jun, 2026 Jul-Dec, at worst fills, one bar late and without its 10 best trades (all years), and coin-flip p < 0.05 over all.
- WEAKER: my $ agree or the gap is explained, 2021-25 and 2026 both > 0, but at least one of the other marks fails.
- BROKEN: a bug or a reading changes the sign of 2021-25 or 2026, or the rule loses in either.
The book gets the same words. "Good enough for an account" is a separate line and needs HOLDS plus a pass chance clearly above the no-edge twin in both pools.
