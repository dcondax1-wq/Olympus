# Order-flow data: what exists and where (night-1215-ofdata, 2026-12-14 22:45 ET)

| where | what | size | how the cloud reads it |
|---|---|---|---|
| PC `data/ticks/` (LE_TickRec) | every NQ trade with bid/ask, ~a year | GBs, never leaves the PC | - |
| PC `logs/datapipe/days/<day>/of/` (engine/ofsum, built nightly by tickrec.autopilot) | 5m bars with aggressor buy/sell + footprint per 5m bar per tick (`NQ_bars5m`, `NQ_fp5m`, `NQ_meta`) | **326 summary days, 258-267 RTH sessions** (status post `ods.sd` / `ods.s`, 12-14) | "of" ask over ntfy (`tools/data_pull.py --latest --of`), 3-4 pages a night, newest first |
| branch `of-days` (public) | the first 53 summary days 2026-09-27..11-26 | 7.6 MB gz | `tools/of_backfill.py` seed() |
| **this branch** `research/night-1215/ofdata/store/` (OFP2 months, same layout as the planned branch `of-store`) | **110 summary days 2026-07-23..12-11 (92 weekdays)**: of-days 53 + **56 new days 07-23..09-25 harvested tonight** (the PC answered ask 6c270e3235 at 22:30 ET with 3 pages) + 12-11 | 4.1 MB | copy to `data/of_store/` and run `python -c "from tools import of_backfill as B; print(B.restore())"` (works with no of-store branch) |
| branch `of-store` | does not exist: the git road (engine/ofgitpush) needs the owner's one-time GitHub sign-in; the ntfy "bf" last-call road sent 0 pages (the 250 messages/day are used by status posts) | - | - |
| December days 12-03..12-10 | were pulled by an earlier container, never committed: lost in the cloud (still on the PC) | - | come back with the next "of" asks |
| 1-minute order flow | **nowhere** (ofsum writes 5m only) | - | new: `NQ_of1m.csv.gz`, see RESULT.md |
| order book (DOM) | **0 days anywhere** (`ods`/`ofh` dp = 0). Recorder LE_DepthRec.cs + engine/depthrec.py exist, OFF; needs `python -X utf8 -m engine.wsbrain setup` + NinjaScript F5 on the PC | - | `NQ_depth5m.csv.gz` rides with the "of" pages once recorded |
| PC full-year OF tests | of_cands / of_cont ran on the PC year (status `ods`: s 258-267, all F); of_edge and the ofhunt pack (`ofh`) have not reported yet (no `ofh` key in the 12-14 22:36 ET post: the PC had not updated to the ofhunt code yet) | - | `tools.board.fetch_lite()["ofh"]`, full numbers only on the PC `logs/orderflow/ofhunt_result.json` |
| `tools/feed_archive.py` | the PC's status posts (12 h on ntfy) archived into day files: where ofh / ods history lives | ~50 KB/day | `--dir`, private only |
| data topic `olympus-nq-data-fe51b8cfeb111559` | PC answers (zip attachments live 3 h, messages 12 h) | - | `tools/data_pull.py --feed-status` |

The blocker in one line: the summaries exist on the PC for the whole year; only ~1/3 has reached the cloud because each
answer page lives 3 hours on ntfy and nothing stored the pages after a pull. Every page harvested is now kept on a branch.
