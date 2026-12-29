# EXPORT ALL: one click, all the PC's market data to the cloud (day-1221-exportall)

Owner 2026-12-21: "Give me one click that will do everything, export all the data for you to understand orderflow; all of the data."

**The click:** `tools\bat\EXPORT_ALL.bat` (TRADE HOME > M > **55**). Safe to press at any time, even while the bot trades: it never
places / changes / cancels an order, never arms, never touches NinjaTrader's incoming (ATI) folder, never restarts the bot.

## What it does, step by step

| # | Step | When it runs | Notes |
|---|---|---|---|
| 1 | GitHub sign-in | the click | Git Credential Manager's window opens the FIRST time only (browser or device code, as `dcondax1-wq`). The token stays in Windows' credential store; the export asks git for it each run and keeps it in memory only. If GitHub refuses that sign-in, the PC's saved "Olympus PC" token (tools/bat/GITHUB_TOKEN.bat) is tried next, also in the hourly run. |
| 2 | Private data repo `dcondax1-wq/olympus-data` | the click | Created PRIVATE if missing. Before EVERY upload GitHub is asked again: private + the owner's. Public / someone else's = nothing is uploaded. |
| 3 | History add-on (LE_HistoryGuard) into NinjaTrader | outside 01:50-16:00 ET weekdays (any time weekends), flat, NinjaTrader open | NinjaTrader compiles it by itself; proof = its status line with this build id within 10 min. No proof = the file is REMOVED again (or the older copy put back) and LE_TickRec / LE_Feed / LE_DepthRec are checked fresh again. |
| 4 | 1-minute history request | same | DATA_REQUEST.md: 18 NQ contracts (NQ 12-21 .. NQ 03-26, 2021-10-17 .. 2026-01-09) + the same ES contracts = 272 pieces of <= 14 days, NQ newest first. The add-on asks NinjaTrader's server one piece at a time, outside 02:00-16:05 ET. About 1-2 hours. |
| 4b | Gold and crude oil, 1-minute | after step 4 is complete | GC (Feb Apr Jun Aug Dec) and CL (every month), 2021-10 to about two weeks ago, about 435 more pieces = about 1 h 50 min at best. Six test pieces first: no bars = "not in your data plan", and the rest is not asked. Never an error; NQ / ES are done without it. **Off until `research/markets1229/pc_addon/gold_oil.patch` is landed** (the add-on takes only NQ / ES today). Landing it makes the PC put the new add-on into NinjaTrader by itself (step 3). |
| 5 | Order flow per minute | outside the window, flat | Every day the PC recorded (data/ticks, le_ticks, CHRONOS silver; book from data/depth, le_ticks\depth, le_depth), every root: m1 / fp1 / bk1 (below) + the existing 5m / 1m day summaries. |
| 6 | Bar files | the click | CHRONOS export, data/nt_bars, le_feed 1m / 5m, data/xmkt (never accounts.csv). |
| 7 | Raw NQ trades | outside the window, >= 8 GB free | newest days first, 400 MB cap (the summaries carry the order flow; raw trades are a bonus for exact sequencing). |
| 8 | Upload | outside the window, flat | gzip, each file < 45 MB, commits of <= 90 MB; a cut upload continues from what the repo holds. |
| 9 | Verdict | after the NQ history is in | `tools/nt_hist_1m.py all` on the PC; the one-line verdict goes to the phone. |

Anything that cannot run now is **queued**: the PC's 5-minute ops task (`engine/export_hook.py`) starts one hidden run per hour,
16:00-01:50 ET on weekdays and all weekend, only after the owner's click, until everything is in; then once a day after 17:30 ET
for the new day. Off: `LE_EXPORT_ALL=0`. The phone shows it in the PC's status post as `ex`: `s` stage, `p` %, `q` queued,
`e` the first error, `v` the verdict.

## What lands in the private repo (estimates, before the first real run)

| Folder | What | Size |
|---|---|---|
| `hist/NQ`, `hist/ES` | 1-minute bars per contract (time = bar open, unix s UTC), `hist/report.json` = bars per contract, honestly (0 = NinjaTrader's server had none) | ~40 MB |
| `ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_m1.csv.gz` | per minute: o h l c, vol, buy / sell / unknown volume (aggressor by bid / ask, tick rule fallback), d = delta, trades n / nb / ns, vwap, largest trade, big trades b1b/b1s (count) v1b/v1s (volume) at NQ 10 / ES 25 / MNQ 50 / MES 100 lots, blocks b2* at 50 / 100 / 200 / 500 | ~40 KB a day |
| `..._fp1.csv.gz` | footprint: per minute and price tick k (price = k x 0.25): a = bought at the ask, b = sold at the bid, u = no side, n trades | ~250 KB a day |
| `..._bk1.csv.gz` | book per minute (top-10 snapshots): bid5 / ask5, imb (5 levels), imb1 (top of book), ofi (Cont-Kukanov-Stoikov), pulls / stacks, biggest level, spread | ~60 KB a day |
| `pc_days/<day>/of/` | the PC's existing 5m bars + footprint + depth5m + NQ_of1m | ~60 KB a day |
| `ticks/NQ/<YYYY-MM>/<day>.csv.gz` | raw NQ trades (t_ns, root, price, size, bid, ask, side) | <= 400 MB |
| `bars/`, `verdict/` | bar files; nt_hist_1m output (paths scrubbed) | < 30 MB |

Expected total ~0.5-0.6 GB (cap 1.5 GB). Depth is never exported raw (45 MB a day): bk1 carries it per minute.

## Cloud side

```
add_repo owner=dcondax1-wq repo=olympus-data          (attach once per session)
python -X utf8 tools/data_pull_private.py              clone, check every file's sha256 / bytes against manifest.json, install, report
python -X utf8 tools/nt_hist_1m.py all                 the 1-minute validation (reads data/nt_hist/)
```
Lands in gitignored folders: `data/nt_hist/`, `data/nt_hist_es/`, `data/ticks/` (only days not held), `data/pc_days/`,
`data/of_private/` (loaders `load_m1 / load_fp1 / load_bk1 / days` in tools/data_pull_private.py).

## If something fails (the window says which, with one thing to do)

- **Sign-in**: the message lists what was tried (GCM sign-in, token file) and the one fix: no token saved = run tools/bat/EXPORT_ALL.bat
  again at the PC and finish the GitHub window as dcondax1-wq; token refused = renew the Olympus PC token at
  github.com/settings/personal-access-tokens and save it with tools/bat/GITHUB_TOKEN.bat.
- **Token works, data repo hidden (404) / refused (403)**: the Olympus PC token lacks access to olympus-data: add it at
  github.com/settings/personal-access-tokens (Repository access + Contents: Read and write).
- **Add-on did not compile** (NinjaTrader may not compile by itself): it was removed again, nothing else changed. Click again in the
  evening; when asked, press F5 in NinjaTrader (New > NinjaScript Editor). Or the manual export: DATA_REQUEST.md section 2
  (Tools > Historical Data > Export, files into `data\nt_hist\`); the click then uploads them.
- **Under 3 GB free**: tools/bat/MAKE_ROOM.bat (menu M) first.
- **"the data repo is PUBLIC"**: make it private on GitHub (Settings > Danger zone > Change visibility), click again.

Tests: `python -X utf8 -m tests.test_export_all` (area pc; stub NinjaTrader, fake git remote, fake GitHub API, mono for the C# driver).
