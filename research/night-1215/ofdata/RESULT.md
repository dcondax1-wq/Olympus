# Order-flow DATA workaround (night-1215-ofdata, 2026-12-14/15). Paper research only; nothing here trades.

## In one paragraph
The cloud now holds **110 real order-flow days (was 53)**: the PC answered an order-flow ask at 22:30 ET tonight with 56 new
days (2026-07-23..09-25) and I saved them before ntfy deleted them (3 h). They are kept on this branch as a 4 MB store. A new
**1-minute order-flow file** (`NQ_of1m`) is built on the PC and sent over the same ask/answer channel, **OFF until the lead commits
`data/of1m.on`**. The **DOM recorder already existed** (LE_DepthRec + depthrec, OFF); it now has a **150 MB/day size cap**. A
**calibrated delta proxy** for history is fitted on 72 clean real days: per 5 min it tracks real delta at **r 0.71** (held-out),
per 30 min **r 0.53**, per whole session only **r 0.13**. So 2021-25 order-flow tests can use bar-level flow with a known error,
but not session-level "cumulative delta" ideas.

## What data exists now (full table: INVENTORY.md)
| what | days | where | what's missing |
|---|---|---|---|
| 5m footprint summaries (bars with buy/sell + volume at every price) | **110** (92 weekdays), 07-23..12-11 | `research/night-1215/ofdata/store/` (OFP2 months) | ~216 more days on the PC (12/2025..07/2026 + 12-03..12-10) |
| 1-minute order flow | 0 | built on the PC once switched on | switch + 1-2 nights |
| order book (DOM) | 0 | recorder OFF on the PC | the owner's one F5 (below); forward only |
| PC full-year tests | of_cands / of_cont ran (all FAIL, `ods`); ofhunt `ofh` not reported yet | status post | PC update |

Restore the 110 days into any cloud session (no `of-store` branch needed):
`git fetch origin night-1215-ofdata && git archive FETCH_HEAD research/night-1215/ofdata/store | tar x && mkdir -p data/of_store && cp research/night-1215/ofdata/store/* data/of_store/ && python -c "from tools import of_backfill as B; print(B.restore())"`

## What arrives when
| path | when | how much |
|---|---|---|
| 5m summaries, "of" ask (existing) | every night the cloud asks (`python tools/data_pull.py --of`), PC answers 16:00-01:50 ET, 3-4 pages | ~55-65 days a night, newest first: the rest of the year in ~4 nights |
| **NEW `--of-harvest`** | any time within 3 h of a PC answer | keeps every order-flow page on the topic (any session's ask) -> data/pc_days + data/of_store. This was the leak: pages nobody collected were lost |
| 1-minute files ("of1m" ask) | after `data/of1m.on` lands and the PC updates: first night builds (~600 s per autopilot kick, newest first), then `--of1m` asks get up to 4 pages (~26 KB a day in OFP2, a month ~0.5 MB) | the PC's tick year in ~2 nights |
| DOM | from the first evening after the F5, forward only | ~10 MB/day stored on the PC, 5m depth summary rides in the "of" pages |

## Flags
| flag | default | does | turn on |
|---|---|---|---|
| `data/of1m.on` (file) or `LE_OF1M=1` | OFF | PC builds `NQ_of1m.csv.gz` per tick day in the nightly autopilot (only outside 02:00-16:05 ET weekdays, budget-bound, never raises) AND answers "of1m" asks (one a night, inside DAILY_CAP - 2) | lead: `touch data/of1m.on`, commit to pc. Off: delete it or `LE_OF1M=0` |
| `le_depth\daycap_mb.txt` | 150 | LE_DepthRec stops a day's raw file at this size; status line `day_cap=1` | written by `depthrec enable` (cfg `day_cap_mb`, 5..2000) |
| DOM recorder | OFF | records the top 10 levels every 250 ms + big changes + flow | owner, once, after 16:00 ET when flat: `python -X utf8 -m engine.wsbrain setup`, then NinjaTrader NinjaScript Editor F5 |

## The delta proxy (research/night-1215/ofdata/delta_proxy.py, proxy_results.json)
Truth = real aggressor delta per 5m bar. 72 days where TradingView NQ1! volume IS the PC's volume (r 1.00); 38 days after the
2026-10-17 seam are left out of the fit because data/NQ_*.csv carries MNQ volume there (data/SEAMS.md). Fit on the first 36 days,
check on the last 36. Numbers = held-out r.

| proxy (from 5m TradingView bars = what 2021-25 has) | 5m RTH | 5m all hours | 30m RTH | session (RTH day total) |
|---|---|---|---|---|
| tick rule V x sign(c-o) | 0.61 | 0.59 | 0.45 | 0.07 |
| CLV | 0.61 | 0.58 | 0.45 | -0.02 |
| BVC (100 bars) | 0.66 | 0.64 | 0.52 | 0.15 |
| price change in points (dp) | **0.73** | 0.67 | 0.53 | 0.11 |
| **blend** (3.80 x dp + 0.22 x z*sqrt(V) + 0.02 x BVC) | 0.71 | **0.70** | **0.54** | 0.13 |
- Sign right on 91% of RTH 5m bars where real delta is >= 5% of volume (85% all hours). Error: residual sd = 0.71 of real delta's sd
  per 5m, 0.85 per 30m, ~1.0 per session (= the proxy says nothing about a day's net delta).
- 1m bars summed to 5m (2026 only): the same (0.72 / 0.71 / 0.53). Ceiling check: the proxy built from the REAL bars' own OHLCV
  scores the same, so the limit is the method, not TradingView's data.
- After the MNQ seam, dp alone still gives r 0.62 (38 days); volume-based proxies need a 4-5x rescale there.
- Per MINUTE: not measurable yet (no 1m truth in the cloud); the script runs it by itself once NQ_of1m files are present.
- Use: `python -X utf8 research/night-1215/ofdata/delta_proxy.py --emit data/NQ_5m.csv --emit-out <scratch>/NQ_5m_dproxy.csv`
  -> per bar `dproxy` (contracts) + `err_sd` (the known error, for a noise-robustness run).
What it means for ofnew: bar-level "this bar was bought / sold" reads are usable on 2021-25 with ~half the variance explained; any rule
built on session cumulative delta, delta divergence over hours or absorption (big volume, no move) cannot be tested on history,
because the proxy is mostly the price move itself (the 2026-11-30 verify lane found the same).

## Tests (all offline)
| test | result |
|---|---|
| `tests.test_of1m` (new, area pc): 1m table exact on hand-made ticks, switch, RTH guard, newest first, PC->fake ntfy->cloud pages, tamper refused, foreign files refused, one ask a night, "of" ask not held back, imports nothing that trades, proxy + emit | 47/47 |
| `tests.test_datafeed` | 42/42 |
| `tests.test_of_backfill` | 46/46 |
| `tests.test_wsbrain` (C# compiled with mono: LE_DepthRec + LE_TickRec in one assembly, driver 26 checks incl. 5 new day-cap checks) | 79/79 |
| `tests.test_tickrec` | 19/20: the 1 failure (ofgitpush / depthrec / xmkt import tickrec) is PRE-EXISTING, same without this branch |
| `tests/smoke.py` | 10/11: test_atlas_deep d. (ATLAS last_bullet 0.8 sizer) fails the same without this branch |
| `tests.test_selfheal` | 14/14 (it caught a bare os.replace in of1m.extract: now fsutil.replace) |
| `tests.test_lit_live --quick` / `python -m engine.ninjatrader --selftest` | OK / OK |
| `run_area.py pc` (win_scripts skipped) | every failing suite fails the same on the base commit 14da3897 (checked: ops, pc_selftest, board, deadman, update_from_zip, trade_watch_atlas, no_flash, obsidian_brain, alert_audit, tickrec) or needs packages this container lacks (fastapi, pyarrow: the "0 ok / 0 bad" ones). No new failure from this branch |
| `run_area.py oracle` | 6/8; strategy_health (89/93) and prometheus_nightly (24/26) fail the same on the base commit |

## What is left
1. Lead: commit `data/of1m.on` to pc (turns on the 1m build + answers); add runner jobs: `python -X utf8 tools/data_pull.py --of`
   (one ask a night, ~20:30 ET) and `python -X utf8 tools/data_pull.py --of-harvest` at ~22:45 and ~01:15 ET (and `--of1m` once on).
2. Lead: move the store to branch `of-store` if wanted (`cp research/night-1215/ofdata/store/* data/of_store/ && python tools/of_backfill.py --push`)
   and drop `research/night-1215/ofdata/store/` from pc (4 MB) - or keep it here, restore works from either.
3. Owner (hands-only, one time): the DOM F5 above. Nothing else changes for him.

## Landed on pc (lead, 2026-12-15 ~04:30 ET)
Code only: datafeed "of1m" asks, engine/of1m (OFF), data_pull --of1m / --of-harvest, the DOM day budget (LE_DepthRec.cs, compiles
with mcs against the stubs + LE_TickRec.cs), tests. The 4 MB store (store/*.ofp) stays on night-1215-ofdata only: real feed data is
never committed to pc. Red-team fix: of1m's budget now subtracts the time build_summaries already used in the same kick (both were
measured from the kick's start, so the pair could run 10 min past the 01:40 ET stop line). Checks: of1m 47/47, wsbrain 79/79,
datafeed 42/42, datafeed_sign 8/8, of_new 38/38, tickrec 19/20 (same red as base), test_lit_live --quick OK, NT selftest pass,
smoke 11/11. Next: switch data/of1m.on after the PC applies this code once cleanly (16:00-17:30 ET).
