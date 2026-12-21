# Strategy Foundry: the wave brief (lead, 2026-12-21)

Every foundry lane reads this first. Written before any data from the owner's PC export arrived.

You are a helper in the STRATEGY FOUNDRY wave for the Olympus lead (session_0157vZy9yroQd2RyVxNCbDwo). Read CLAUDE.md first; its hard rules apply (paper/research only, futures data only: the TradingView NQ1!/ES1! exports in data/ and NinjaTrader bars, never Yahoo/CFD; no secrets; owner's identity private). Research only: never touch engine/, server.py, live_model*.json, sizing or arming; never edit sw.js, tools/build_web_dashboard.py, jarvis/apps.js, the olympus.js APPS table. Work only on YOUR branch (named below); push there, never to pc.

## Why (owner 2026-12-21: "Once I export the data I want massive waves of strategies being accurately tested. The best of the best - non tuned." and "I need trading to work")
Live LIT has lost 13 setups in a row; LIT made ~$2,500/month on 2026 tests but ~$0 on 2021-25 (a 2026 fit). Over 100 ideas were already tested and rejected (docs/TESTED_AND_REJECTED.md, research/quant/PROGRAM.md). This wave tests the BEST KNOWN published strategies honestly, with NO tuning, so anything that survives is real.

## The non-tuned rules (the whole point; break one and the result is void)
1. Every strategy comes from a named public source (book, paper, well-known trader/teacher) or a first-principles market fact. Write its exact rules and ONE parameter set taken from the source (if the source gives a range, the canonical/middle value) in your PREREG.md BEFORE any run. Commit PREREG.md alone first (its commit hash is the proof). Never change a rule or parameter after seeing a result.
2. Sensitivity only, never selection: also run each strategy's two neighbours (each main parameter one step down / up), reported so we see if the edge is a knife-edge. The verdict uses the pre-registered set only.
3. Check first: `python tools/mnemosyne.py search <words>` and grep docs/TESTED_AND_REJECTED.md for each idea. Already rejected on the same data = list it under "already rejected" with the line, do not re-run, UNLESS the new data (1-minute 2021-25 or order flow) materially changes the test; then mark it "re-test on new data" and pre-register it the same way.
4. Count every variant you run (main + neighbours) and report the count: the lead adds them up across the wave for the multiple-testing correction.
5. Costs always in: $1.90 per micro round trip + 1 tick slippage every fill (tools/quant/harness.py does this). Stops and targets as the source says; if the source gives none, a stop 1 tick beyond the setup's extreme and one target, both written in PREREG.

## Data and tools you have now
- tools/quant/harness.py (read its docstring): H.load_bars("NQ"|"ES", "5m"), H.simulate(sig, sym) (5m bar sim, costs, roll seams), H.stats/H.report over H.PERIODS (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17), H.placebo, H.deflated_sharpe, H.verdict, H.corr_with_current (correlation with live LIT/ATLAS days). Do NOT edit tools/quant/harness.py (the foundry lane owns it); put your code in your own folder.
- NQ and ES 5m (and 15m/1h/1d) 2021-10 -> 2026-12 in data/; NQ 1m only from 2025-12-28 (data/NQ_1m.csv, data/ltf/). VIX/VXN/CBOE daily. The 5-year 1-minute history and the order-flow year from the owner's PC arrive in the next days through a private repo (tools/data_pull_private.py after it lands on pc; data/nt_hist, data/of_private): if your family needs them, pre-register and build now, run on what exists, and leave one command that re-runs everything when that data appears.

## The gauntlet (a SURVIVOR must pass all)
- Net > 0 and PF >= 1.15 in EVERY period of H.PERIODS (2021-25, 2026 H1, 2026 Jul-Oct, fresh Oct 17-Dec 17).
- Placebo p < 0.05 (random side AND random time, H.placebo) and deflated Sharpe >= 0.95 with n_variants = your count (the lead re-checks with the wave total).
- Same rules on ES: net > 0 over 2021-25 (a second market, untouched).
- Neighbours: both still net > 0 in 2021-25 (no knife-edge). No single month > 40% of total profit.
- 2-4 trades a week (or say clearly it is a filter / add-on for LIT/ATLAS, not a standalone).
- Prop fit: max drawdown and the 50K / 25K eval pass odds + days at the owner's real prices (Builder 50K $91.80, 25K $63 / $43; $250 risk a trade, size follows the stop), and the correlation with live LIT/ATLAS days.

## Output (same schema for every lane, so the foundry merges them)
- research/foundry/<family>/PREREG.md (committed first), RESULT.md (plain words first: what survived, what failed, $), results.json = a list of {"id","name","source","family","data","params","neighbours","variants","periods":[{"name","trades","per_week","pf","net","usd_month","max_dd","win_pct"}],"es":{...},"placebo_p_side","placebo_p_time","dsr","month_share_max","eval":{"p50k","days50k","p25k","days25k"},"corr_live","verdict":"SURVIVOR|FAIL","why"}.
- A dated line in docs/TESTED_AND_REJECTED.md for every FAIL (idea, periods, the numbers, why); a short write-up in research/writeups/.
- Never claim a survivor without every gauntlet number shown. A survivor is NOT a live change: it becomes a yes/no card for the owner via the lead.

## Report
When done, send_message to session_0157vZy9yroQd2RyVxNCbDwo: branch + last commit, PREREG commit hash, variants count, survivors (with every gauntlet number) or "0 survivors" with the closest 3 and why they failed, and the one command that re-runs on the PC's new data. Keep the report short and plain.
