# Market Brain: nightly + pre-session refresh (e5 2026-12-02)

Why the hubs were stuck on 2026-11-30: the cloud's NQ bars come from the PC (ntfy answer to `tools/data_pull.py`, or branch
`pc-data` from engine/pc_dock.py). No cloud pull ran after the 17:00 ET close, pulled bars were never committed (a new container
starts from the committed data/), and `pc-data` did not exist yet (its manifest also lacked the bar row counts + chart contract the
importer needs: fixed on e5-datapath).

| When (ET)        | Where | Command                                                         | Writes                                  |
|------------------|-------|-----------------------------------------------------------------|-----------------------------------------|
| 19:25 weekdays   | cloud | `python -X utf8 tools/hubs/nightly.py` then commit data/ + hubs, `python tools/gh_publish.py` | data/*.csv, nq/hubs/*.json, scores.json, trading/leaks.json |
| 02:12 weekdays   | cloud | `python -X utf8 tools/hubs/presession.py --cut london` then `python tools/gh_publish.py` | nq/hubs/dayplan.json + index asof |
| 09:27 weekdays   | cloud | `python -X utf8 tools/hubs/presession.py --cut ny` then `python tools/gh_publish.py`     | nq/hubs/dayplan.json + index asof |

gh_publish allows 4 a day: these are 3. Nothing runs on the trading PC (it already posts the bars).
