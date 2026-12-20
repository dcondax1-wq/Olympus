# Do the bots trade worse on CPI / Fed / jobs / earnings days? (owner idea 10, 2026-12-20, research only)

**Answer: no change. Nothing passed. No yes/no card.** Details: `research/quant/events/RESULT.md`.

What was done
- Built a complete list of CPI, jobs (NFP), PPI and Fed (FOMC) days from late 2021 to Dec 2026. The old file was missing CPI / jobs /
  PPI before Oct 2023; 69 dates were added from the official schedules and each one was checked against the NQ chart (the 08:30
  candle must be clearly bigger than normal). 68 checked out; 1 was dropped. Big-tech earnings days exist only from Dec 2023.
- Looked at every LIT and ATLAS backtest trade on those days vs normal days, in four windows: 2021-25, 2026 Jan-Jun, Jul-Oct, and
  the brand-new window Oct 17 - Dec 17.
- Tried 4 rule changes per bot (skip event days, skip 30 minutes around the release, half size, trade only after the release
  candle) and 4 new event-day strategies. All written down before running.

What we found (money at $250 risk a trade)
- LIT does a little worse on event days in most windows, but it is not proven (could be luck), and in Jan-Jun 2026 event days still
  made +$117 a trade. Skipping them would have cost about $295 a month in Jan-Jun. Half size costs $148 a month there.
- ATLAS: no pattern. Skipping event days would have cost $250 a month in Jan-Jun and $590 a month in Jul-Oct.
- The 4 event strategies: 3 lose; the best (afternoon follow-through on CPI / jobs / PPI days) made a little in every window but
  trades about once a month and could easily be luck. Adding it does not speed up an eval.

Worth knowing (not about events)
- LIT's replay over the new window Oct 17 - Dec 17 had no real winners: 12 trades, 7 full stops, about -$1,650. ATLAS made about
  +$5,200 in the same window. Only 3 of LIT's 12 were on event days, so events are not the reason.

Nothing changes on the live bots.
