# Empire fills: every live fill vs the backtest + limit-then-market entries. Pre-registration (2026-11-30, written BEFORE fills2.py ran)

RESEARCH ONLY. No live file, size, arming or routing change. Branch empire-fills. Builds on research/atlasfill (Nov 26: 5 real fills,
capped marketable limits X2-X5 rejected, fast send X1 = "worth a Sim101 measurement") and tools/atlas_fills.py (F1-F6, Nov 20).

## Part 1: measure every live fill
Sources: research/atlasfill/forensics.json, research/second/atlas_fills_why.json, research/livegap, tools/fill_cost.py / engine/fill_audit
(need data/pc_days, which is NOT in this cloud checkout: only the 5 fills already extracted exist; fills after Nov 20 need a PC pull).
Per lane (LIT / ATLAS), per order type (entry market / stop / target limit; exit fills are not recorded in the ledger = unknown), per time of
day (ET hour), ticks vs model and $ per micro; $ per month = mean $/micro x micros per trade x trades per month (2026 rates).

## Part 2: new entries (the ones not yet tested), ATLAS signals, same calibrated cost model as atlasfill (s = 0.363 of 1st-minute run)
All 2026 1m bars; before 2026 5m bars (same convention as entries.py). Fixed $250 table, 3 spans (2021-25, 2026 H1, 2026 Jul-Oct).
- Y1 limit AT the signal price (the 5m open), rest 1 min, then market at that minute's close.
- Y2 same, rest 2 min.   Y3 same, rest 5 min.
- Y4 limit 4 ticks past the open (a chase cap), rest 2 min, then market.
- Y5 limit 4 ticks past, rest 5 min, then market.
- X0 market today and X1 fast send are the references (from entries.py, same model).
Fill rule: limit fills when price trades 1 tick through it (minute 0: its close only, later minutes: their low/high). Not filled by timeout:
market at the timeout minute's close, cost = adverse move from the open in ticks (min 1). A target hit before the fill = no trade (a missed
winner); a stop/exit hit before the fill = no trade (an avoided loser).
- Entering "on the bar close": ATLAS fires on CLOSED 5m bars, so the close price IS the arrival price; not a separate variant (= X0). Stated, not run.
- fast_entry: cannot be proven on bars (atlasfill X1); scenario only.
Judge: net $ vs X0 in BOTH 2026 halves (and 2021-25 not worse), split into $ saved on filled trades vs $ lost on missed winners.
Winner needs: better in H1 AND Jul-Oct, 2021-25 not worse than X0, 1.5-4.1 trades/wk. Otherwise rejected.
