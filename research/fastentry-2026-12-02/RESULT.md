# Fast entry (engine/fast_entry.py): what would it have changed? (research-fastentry, 2026-12-02)

Research only. Nothing live, no switch flipped, no sizing/strategy file touched. Fast entry = the minute's first poll fires on
NinjaTrader's first tick instead of the clock's +2 s: same bars, same decisions, the market order leaves up to ~1.8 s sooner.

## Answer
**YES, turn it on (after one Sim day, as already planned) - but it is worth about $10-20 a month at today's sizes, not more.**
Upper bound in a fast-market month (like Nov 6-20): ~$65-100/month. It costs $0 and changes no decision. The real money leaks are
elsewhere: missed trades (PC audit since Oct 19: 3 missed, ~$580 of backtest money) and hand moves (Dec 2 ATLAS funded: -$680).

## Evidence: every real fill the cloud can see (22 micro-entries, 13 fills, Nov 6 - Dec 2)
Ticks = how much worse than the backtest's fill (the backtest already pays 1 tick). + = worse, - = better. 1 tick = $0.50 a micro.

| Source | Fills | Ticks vs backtest per fill | Micro-weighted |
|---|---|---|---|
| Nov 6-20 forensics (research/atlasfill, PC day folders) | ATLAS 4, LIT 1 | +9, +11, +15, +21 / +3 | +11.8 |
| Nov 27-30 (PC status 'at' rows vs the NQ 1m open) | 4 | +3, 0, 0, 0 | +1.5 |
| Dec 1-2 (PC's own fill check 'fq') | 4 | -16.5, -22 (Dec 1), -1, +2 (Dec 2) | -6.8 |
| **All** | **13** | **median +2** | **+2.2 ticks = $1.10 a micro** |

Total cost beyond the backtest over the month: **49 tick-micros = about $25.** Latency (ledger, PC audit): median 4 s (3-5 s).

What the fills say:
- The slip is the price moving in the 3-5 s after the bar close, not our order size. On Nov 6-20 every ATLAS fill ran against us
  (+9 to +21 ticks). Since Nov 27 fills sit at 0-3 ticks, and on Dec 1 the price fell right after the 5m close, so the late long
  filled 4-5 pts BETTER than the plan (fast entry would have paid more that day). The delay is mostly noise with a small bad average.
- Fast entry trims ~1.8 s of the 3-5 s. If the drift is spread evenly over those seconds it removes ~40% of the average slip:
  ~0.9 tick a micro now (~$0.45), ~5 ticks in a Nov-6-20-like month (~$2.60). The bar-close crowd trades in the first second,
  so the real saving is likely at the low end.

## $ per month (today's fleet: 50K 3 micros, 25K #2 1, Rapid 1, ATLAS funded 2; ~25-40 micro-entries a month)
| Case | Saved per micro-entry | $ / month |
|---|---|---|
| Like Nov 27 - Dec 2 (quiet fills) | ~$0.45 | **~$10-20** |
| Pooled month (+2.2 ticks) | ~$0.45-0.55 | ~$12-22 |
| Like Nov 6-20 (fast minutes, +12 ticks) | ~$2.60 | ~$65-100 |

Effect on evals: ~0.4% of a typical ATLAS stop (41 pts = 164 ticks) per trade on average; no pass/fail day changes on the 13 fills.

## Honest limits
13 fills, one month, no tick data in the cloud (LE_TickRec not pulled; the PC day folders stopped coming after Nov 24), so the
"40% of the drift" split is a model, not a measurement. Nothing here can show fast entry is worse in $ on average, only that some
days it would be (Dec 1). Re-measure after 20 fills with it ON: tools/fill_check rows (entry_slip_ticks), PC audit 'la' (latency).

## Files
- recent_fills.json: the Nov 27 - Dec 2 rows (account numbers removed) + the PC's fill checks and audit totals.
- Older fills: research/atlasfill/forensics.json (Nov 6-20).
