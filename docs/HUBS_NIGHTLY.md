# Market Brain: nightly + pre-session refresh (e5 2026-12-02)

Why the hubs were stuck on 2026-11-30: the cloud's NQ bars come from the PC (ntfy answer to `tools/data_pull.py`, or branch
`pc-data` from engine/pc_dock.py). No cloud pull ran after the 17:00 ET close, pulled bars were never committed (a new container
starts from the committed data/), and `pc-data` did not exist yet (its manifest also lacked the bar row counts + chart contract the
importer needs: fixed on e5-datapath).

| When (ET)        | Where | Command                                                         | Writes                                  |
|------------------|-------|-----------------------------------------------------------------|-----------------------------------------|
| 19:25 weekdays   | cloud | `python -X utf8 tools/hubs/nightly.py` then commit data/ + hubs, `python tools/gh_publish.py` | data/*.csv, nq/hubs/*.json, scores.json, trading/leaks.json, research/quant/f7_paper/ledger.json (F7 paper, day-1221) |
| 02:12 weekdays   | cloud | `python -X utf8 tools/hubs/presession.py --cut london` then `python tools/gh_publish.py` | nq/hubs/dayplan.json + index asof |
| 09:27 weekdays   | cloud | `python -X utf8 tools/hubs/presession.py --cut ny` then `python tools/gh_publish.py`     | nq/hubs/dayplan.json + index asof |

gh_publish has no daily maximum (12-30); these are 3. Nothing runs on the trading PC (it already posts the bars).

Why the orderflow hub was stuck on 2026-11-26 (hubs nightly 2026-12-10, redone on night-shipfix): `data/pc_days` is gitignored, so a
fresh container had no order-flow days. nightly.py now runs `tools/of_backfill.py --restore-only` (unpacks branches `of-store` /
`of-days`, no ask to the PC, no push) before the hubs, and each scores.json row carries `detail` from `tools/hubs/score_detail.py`
(per hub: hits, tries, Brier or error vs its baseline).

Data hubs 09 + 10 (day-1219-newhubs, owner 12-19 "Lock in with all of the data ports"): both rebuilt nightly by `tools/hubs/nightly.py`
step 'datahubs' (DATA_HUBS) and the runner's nightly-learning job (research/runner/JOBS.md step 6, committed in step 8). Free public
sources, generic User-Agent, a failed fetch keeps the last good part; `--offline` recomputes the NQ moves from data/ only.

| Hub | Builder | Sources | Writes |
|-----|---------|---------|--------|
| 09 Earnings radar (`renaissance/hubs/earnings.html`) | `tools/hubs/earnings_build.py` | data.sec.gov submissions (8-K item 2.02 after 16:00 ET, 8 CIKs) + data/NQ_1h.csv | nq/hubs/earnings.json |
| 10 Rates & Fed (`renaissance/hubs/rates.html`) | `tools/hubs/rates_build.py` | home.treasury.gov par yield CSV (2 years), federalreserve.gov FOMC calendar + press feed + 2 statements, data/NQ_1h.csv | nq/hubs/rates.json |
