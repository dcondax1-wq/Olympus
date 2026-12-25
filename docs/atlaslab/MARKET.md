# ATLAS Research, the market side (`atlaslab/market/`)

`python -m atlaslab.market` rebuilds everything below in about 13 seconds. numpy + pandas only, no network, no keys.
All files sit in `tools/web_public/atlaslab/data/`. Every file has `v`, `at` (ET), and where it makes sense `kind` and `source`.

## Rules
- A row is one CME trading day with an open NYSE: 18:00 ET the evening before to 17:00 ET. Exchange holidays have no row.
- `knownAt` is the ET time on the session day. `"00:00"` = known before the session opens the evening before. Plain text comparison works
  (`knownAt <= "10:00"`). `role`: `context` may be used as a condition, `outcome` is what happened, `label` is only for display (`px_open`).
- `null` = unknown or not enough bars. Leave out `half_day == 1` for clean statistics. The newest row may be unfinished: its outcomes are `null`.
- ATR = mean true range of the 14 sessions before. Percentages use the real contract price (roll gaps taken out).
- Volume facts restart after 2026-10-16 (NQ volume before, MNQ after). NQ against ES facts start Apr 2025. PPI days start Oct 2023.
- 2026-07 onward is the protected holdout. No test here uses it; live gauges, look-alikes and plain descriptions do read it and say so.

## Files
| File | Shape |
|---|---|
| `sessions.json` | `{cols:[ids], rows:[[...]]}`, date first, oldest first |
| `features.json` | `{features:[{id,label,unit,knownAt,group,role,how}]}`, same order as `cols` without the date |
| `regimes.json` | `{k, verdict, selection:[{k,heldout,se}], states:[{id,name,line,n,share,range_pct,range_pts,vxn,up,trend_day,avg_run,median_run,longest_run,next:[odds],by_year,ideas:[{id,name,n,usd_per_mnq,ci_pts,p_vs_rest,p_adjusted,holds}]}], transitions:[[...]], drivers:[{what,share}], changes, current:{after,state,name,odds,familiarity,unfamiliar,odd_days_20,line}, timeline:[[date,state,odds,familiarity]]}` |
| `similar.json` | `{k, rule, models:{"00:00","09:30","10:00": {features:[{id,label,w,med,scale}], ref:[51 values]}}, distance (the formula, so the page can redo it), checks:{stage:{learned,equal,random,line}}, queries:[{date,stage,when,best,warning?,path,band:{p10,p50,p90},days:[{date,score,ret_atr,ret_pts,rng_atr,path}],stats,probs,facts}], byDate:{date:[[date,score] x10]}}` (byDate = judged at 10:00). `path` = ATR from the 09:30 open, one value per 5 minutes, first 0 |
| `unknown.json` | `{headline, counts, rules, legend, questions:[{id,q,answer,status,n,tests,facts,table,note}], anomalies:[{text,feature,outcome,kind,known,corr,p,q,n,check:{...},with_it,without,status,why,same_story}], concepts:[{name,rule,n,usd_per_mnq,ci_pts,win,pf,p,p_adjusted,verdict,by_year,no_best5_usd,double_cost_usd,before}], drift:[{name,now,usual,rank,odd}]}` |
| `briefing.json` | `{session, opens, cash_open, headline, lines:[{id,label,text,kind,source,at}], forecast, season, events, last_price, missing, gaps, facts, note}` |
| `datacenter.json` | `{sessions, sources:[{id,name,file,rows,from,to,behind,ok,origin,checks:[{name,ok,bad,text}]}], checks, seams, holidays, contract, not_connected:[{name,needs}], importer}` |

## How look-ahead is ruled out
`tests/test_atlas_market.py` (11 tests, about 10 s) scrambles every NQ bar, ES bar and daily value from the decision time on, for 6 sessions (rolls, clock
changes, the biggest days) at every `knownAt` in the dictionary, and requires each earlier fact to stay the same to the digit. The market environment of a day
is checked against a run that never saw later days; look-alikes against a table whose later columns were wrecked. The anomaly miner is run on
block-shuffled outcomes, where it must find next to nothing.

## What it found (2026-12-25)
- 2,231 fact and outcome pairs on 2021-10 to 2024-12: 29 held again on 2025-01 to 2026-06. None of the 970 about direction did. All 29 have a known
  explanation (volatility clusters, falls move more than rises, far gaps fill less).
- The closest twin days at 10:00 went the same way 52% of the time (95% range 49 to 55%, 855 pairs). The size of the day did carry over.
- 15 of 21 classic ideas show no edge after costs in their plainest form. "Buy Mondays" and "last hour follows the morning" beat a coin flip after the count;
  both were rejected in this repo in November 2026 with real stops, so they are leads only. Fading the 30-minute breakout lost $27 a trade on 1 MNQ.
- Market environments: 5 states. They separate the size of the day and not its direction.

## Limits
- The bars stop at 2026-12-23 15:11 ET, so Dec 23 is unfinished and Dec 24 is missing. The briefing for Mon Dec 28 says so.
- CPI and jobs days before Oct 2023 were typed from memory of the BLS schedule and checked on the 08:30 bar (10x and 7x the hour before).
- One plain variant per classic idea, no stops, no intrabar path: a "no edge" here is about that plain form.
- Look-alike weights and scales were learned on sessions before 2025, so for older dates they are not a fair forecast test; the published checks use 2025-01 to 2026-06.
