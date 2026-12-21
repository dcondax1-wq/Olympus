# CHRONOS: the PC's own data as a permanent, verified archive

(Not CRONOS, `docs/CRONOS.md`, the cloud refresh schedule, and not the Chronos app page `tools/web_public/chronos/`, the LIT
trade replay. This CHRONOS is Doc 2's archive layer; HERMES is how its results travel.)

**Goal:** stop the manual TradingView exports. The PC already records NQ / MNQ / ES bars, every trade and the order book. CHRONOS
turns those recordings into one archive that is checked, never silently changed, and rebuilds the research bar files
(`data/NQ_*.csv` format) from them. It is **read-only towards trading**: it reads NinjaTrader's folders, writes only its own
folder, and never places, changes or watches an order.

| Piece | File | What it does |
|---|---|---|
| Nightly archive | `tools/chronos.py` | bronze (as recorded) -> silver (checked) -> manifest per trading day; export; coverage |
| Nightly start | `engine/chronos_hook.py` (called from `engine/ops_checks.py`) | starts `chronos.py run` once a night after 17:20 ET, below-normal priority; `LE_CHRONOS=0` turns it off |
| History Guard | `tools/ninjascript/LE_HistoryGuard.cs` | optional NinjaTrader add-on: fetches missing 1m bars from NinjaTrader's history server |
| Status line | `tools/pc_report.py` key `cv` | days archived / gaps in the 15-minute status post, no git needed |
| Tests | `tests/test_chronos.py` (area `pc`) | fake recorder files, both silver formats, the C# add-on against the NT stub |

## 1. What the PC already records (inventory, 2026-12-10)

All NinjaTrader paths are under `Documents\NinjaTrader 8\`. Python paths are under the repo on the PC.

| Recorder | Writes | Format | Kept |
|---|---|---|---|
| `LE_Feed.cs` (add-on, headless) / `LE_BarFeed.cs` (chart indicator) | `le_feed\<ROOT>_1m.csv`, `_5m.csv`, `<ROOT>_instrument.txt`, `_1m_open.csv`, `accounts.csv`, `le_feed_status.txt` | `time,open,high,low,close,volume`, time = bar OPEN unix s UTC, closed bars | rolling file, 1m ~14 days |
| `LE_TickRec.cs` | `le_ticks\<ROOT>_<ET day>.csv` (NQ, ES, MNQ, MES), `bf_<ROOT>_<day>.csv` (history backfill via BarsRequest Tick 1), `le_ticks\depth\` (top-10) | `t_ms,price,size,bid,ask` | raw 7 days after its day (engine/tickrec), bf deleted right after ingest; stops itself under 10 GB free |
| `LE_DepthRec.cs` | `le_depth\<ROOT>_<ET day>.csv` | `t_ms,bp,bd1..10,bs1..10,ad1..10,as1..10,ba,br,aa,ar,ne,k` (250 ms rows + big-change rows) | until ingested |
| `LE_Bridge.cs` | order bridge (not a recorder) | - | - |
| `engine/tickrec.py` | `data\ticks\<ET day>.parquet` or `.csv.gz` (all roots), `data\depth\<ROOT>_<day>.*` | `t_ns,root,price,size,bid,ask,side` | `engine/tick_retention.py` nightly: days > 3 old cut to NQ/MNQ only (**ES trades are lost after 3 days**), depth days > 60 deleted, 365-400 day cap, emergency at 2.5 GB free |
| `engine/pcbars.py` | `data\nt_bars\<SYM>_<tf>.csv` | bar CSV | 1m 40 days, 5m 120 days; may be back-adjusted at rolls |
| `engine/xmkt.py` | Wall Street pack | - | raw 2 days, bars 800 days, needs 12 GB free |
| `engine/ofbackfill.py`, `ofpack.py`, `ofsum.py`, `ofgitpush.py` | order-flow day summaries -> branch `of-store` | summaries, not raw trades | - |
| Transport | `engine/datapipe.py` (branch `data`, push OFF), `engine/pc_dock.py` (branch `pc-data`, 1m/5m bars per day, push needs the owner's sign-in), `engine/datafeed.py` (ntfy on request), `engine/heartbeat.py`, `tools/pc_report.py` (15-min status post) | | |
| Cloud | `tools/data_pull.py` writes `data/pc_live/NQ_5m.csv` from the PC's signed hourly chart posts; `engine/wsbrain.py` only reads it for display | | |
| Auto-install | `engine/ns_sync.py` copies LE_TickRec, LE_Feed, LE_BarFeed, LE_DepthRec into NinjaTrader (not LE_HistoryGuard, see 4) | | |

**Missing vs the Doc 2 schema** (none of this can be invented after the fact, so CHRONOS records it as missing, never fills it):

- No contract per row: trades and book rows carry only the root. CHRONOS stamps the front contract by the roll rule
  (`contract_src` says so) and flags roll-window days.
- No receive timestamp, monotonic clock or connection epoch; only one millisecond time (NinjaTrader's), so provider time vs
  receipt time cannot be split. No exchange sequence number: `seq` in silver is the order the recorder wrote the line.
- Aggressor side is inferred (quote rule, tick rule as fallback, `side_m` says which), not given by the exchange.
- The book is top-10 snapshots, not the incremental OnMarketDepth log; `-1` (no level) vs a crossed book is ambiguous in the
  raw rows (flagged, not guessed). Depth is **never** rebuilt from bars.
- ES trades older than 3 days and the raw backfill files are deleted by existing jobs; CHRONOS saves them before that (it runs
  every night and the most at-risk days go first).

## 2. The archive (tools/chronos.py)

Folder `data\chronos\` (move it with `data\chronos.json` `{"dir": "D:\\chronos"}`).

| Layer | Path | Rule |
|---|---|---|
| bronze | `bronze/<kind>/<ROOT>/<CONTRACT>/<day>/<source>[.rN].csv.gz` | the recorder's lines byte for byte (header + every line inside the CME session), never rewritten; a changed recording becomes `.r2` |
| silver | `silver/<kind>/<ROOT>/<CONTRACT>/<day>.parquet` (zstd) or `.csv.gz` | checked, de-duplicated, UTC + ET session date, prices in whole ticks, bar open + close time, completion flag, source + revision; written to a temp file, read back, then renamed |
| manifest | `manifest/<day>.json` | every file: sha256, rows, bytes, first / last time, contract, gaps, source, schema version, validation status; what is missing |
| quarantine | `quarantine/<day>/` | rows where two sources disagree by more than 1 tick |
| export | `export/<SYM>_<1m,5m,15m,1h,1d>.csv` + `<SYM>_contracts.json` | same columns and number style as `data/NQ_*.csv`, unadjusted front contract; the cloud importer applies `NQ_rolls.json` |
| coverage | `coverage.json` + `data\chronos_tiny.json` | the day table, and a <= 200 byte line for the status post |

Trading day D = 18:00 ET the evening before -> 17:00 ET (or the early close), DST-aware. A day is archived after its session
ends; bars are re-checked 3 nights (the rolling le_feed file can still fill holes), then settled. A newer History Guard answer
re-opens a settled day. **The PC has no pyarrow**, so silver there is `.csv.gz` (same columns); parquet is used where pyarrow exists.
Commands: `python -X utf8 tools/chronos.py status | run | coverage | storage | estimate | export | verify --day D | guard | prune`.

Day status: **ok** (every stream checked, no hole), **warn** (kept, with holes or flags), **partial** (no 1m bars), **missing**
(nothing recorded), **bad** (failed checks). Estimated numbers are never shown as verified.

## 3. Disk rule (keeps the PC safe)

| Free space on the archive drive | What CHRONOS does |
|---|---|
| 15 GB or more, archive under 40 GB | everything: bars, trades, book |
| 1-15 GB, or archive over 40 GB | **bars only** (~0.1 MB a day; the export keeps working); status `p=2` |
| under 1 GB | no archive or export writes (only its few-KB status files); status `p=1` |
| under 1.5 GB of FREE MEMORY (`min_free_mem_gb`) | **bars only** that night (a book day peaks ~0.6 GB in the archive process; the 4 GB Surface runs NinjaTrader + the bot); status `p=2` |

- 15 GB is above LE_TickRec's 10 GB and the Wall Street pack's 12 GB guards, so CHRONOS can never push a recorder into its stop.
- It never deletes a recorder file, a store file or a silver file. It deletes only its own bronze trade / book copies 14 days
  after their day (the sha256, rows and bytes stay in the manifest). Bars bronze, silver and manifests are kept forever.
- The PC had 1.5 GB free on 2026-12-01, so until space is freed it will archive **bars only**. Trades / book start by
  themselves once the drive has 15 GB free (or after moving the archive to another drive with `data\chronos.json`) and
  1.5 GB of memory is free at the start of the date (on the 4 GB Surface with NinjaTrader open: usually not, so bars only).
- Runs only outside the trading window (never starts a day between 01:30 and 16:10 ET on a weekday), 30-minute budget,
  below-normal priority, one run at a time (stale lock after 3 h), at most 3 tries a night.

## 4. Storage estimate

ESTIMATE, labelled so: `python -X utf8 tools/chronos.py estimate` writes one synthetic day in the recorders' exact line
formats at the **real** NQ trade count (median of the 53 recorded days: 663,616 trades on a weekday, p90 919,195; 97% of trades
are 1 lot) and the book recorder's maximum rate (4 rows/s x 23 h = 331,200 rows), and pushes it through CHRONOS's own writers.
Bytes per row of the raw format are exact; compression of synthetic prices is optimistic, so the plan uses 2x.
After the first nights, `python -X utf8 tools/chronos.py storage` replaces this with numbers measured from the manifests.

| Bytes per row | raw recorder CSV | bronze (gzip) | silver csv.gz (PC) | silver parquet |
|---|---|---|---|---|
| trades | 40.0 | 5.0 | 7.9 | 12.4 |
| book (48 columns) | 135.7 | 18.4 | 21.4 | 21.0 |
| 1m bars | 47.8 | 8.7 | 11.3 | 17.4 |

| Per day (median day) | estimate | plan (2x) |
|---|---|---|
| raw le_ticks NQ (recorder, not CHRONOS) | 26.5 MB (p90 36.8 MB) | |
| raw le_depth NQ at max rate (recorder) | 45 MB | |
| silver trades NQ + ES (ES assumed = NQ) | 10.4 MB | 21 MB |
| silver book NQ | 7.1 MB | 14 MB |
| bars, 3 roots x 1m + 5m, silver + bronze | 0.1 MB | 0.1 MB |
| **silver per trading day** | **17.6 MB** | **35 MB** |
| **per year (252 days)** | **4.4 GB** | **8.9 GB** |
| bronze trades + book, 14-day window | 0.18 GB | 0.36 GB |

So the 40 GB cap holds about 4.5 years of everything at the plan rate; bars alone are ~25 MB a year. For comparison, the
existing tick store measured ~25 MB a day for both roots in parquet (it keeps a text root column), in line with the plan.

## 5. History Guard (one-time owner step, optional)

`tools/ninjascript/LE_HistoryGuard.cs` asks NinjaTrader's own history server (BarsRequest, 1-minute bars) for the NQ and ES days
(MNQ / MES also accepted) that CHRONOS marks missing or holed (`le_chronos\guard_requests.txt`), writes them to `le_chronos\guard\` and CHRONOS
ingests them as source `nt_barsrequest`. It never places orders, never reads accounts, works only outside 01:30-16:10 ET on weekdays,
stops under 10 GB free, and does nothing if `le_chronos\guard_off.txt` exists. It is NOT auto-installed (not in `ns_sync` yet).

Owner step, once, when no trade or working order is open:
1. Copy `tools\ninjascript\LE_HistoryGuard.cs` into `Documents\NinjaTrader 8\bin\Custom\AddOns\`.
2. In NinjaTrader: New > NinjaScript Editor, press **F5** (compile). A green result = done.
3. Proof of life: `Documents\NinjaTrader 8\le_chronos\le_historyguard_status.txt` appears within a minute.
If F5 shows a red error mentioning LE_HistoryGuard: delete the file from `AddOns\` and press F5 again (nothing else changes).

## 6. HERMES: how the results travel

- **Status post (works now, no git):** `cv` in the PC's 15-minute post: `n` days archived, `l` last day, `ok` / `w` / `x`
  ok / warn / missing in the last 30 trading days, `g` days with gaps, `gb` archive size, `p` paused (1) or bars only (2), `e` error.
  It is the first thing dropped when the post is too big (put back last into any room left), and is not sent when older than 3 days.
- **Export files:** `data\chronos\export\` on the PC. They reach the cloud research data only once the PC can push (pc_dock /
  datapipe, after the owner's git sign-in). Checked: the export loads through the real `data/import_futures.py` unchanged.
- **History Guard handoff:** request file `v1 <id>` + `<contract>,<day>` lines; answer = a 1m CSV or a `.none` file.

## 6b. EXPORT ALL (day-1221-exportall)

One click (`tools/bat/EXPORT_ALL.bat`, menu M -> 55, docs/EXPORT_ALL.md) sends all of it to the PRIVATE repo dcondax1-wq/olympus-data:
installs LE_HistoryGuard with a compile proof (and removes it again without one), asks it for the 1-minute history in BULK mode
(`le_chronos\bulk_requests.txt`, tagged, lifts the 400-day / 60-line limits, keeps one-at-a-time, the time window and a 3 GB /
600 MB disk guard), builds order flow per minute and uploads with a manifest. Queued parts run hourly from `engine/export_hook.py`.

## 7. Rollback

Set `LE_CHRONOS=0` (or remove the hook block in `engine/ops_checks.py`); delete `data\chronos\` and `data\chronos_tiny.json` if
wanted. The History Guard: delete `LE_HistoryGuard.cs` from `AddOns\` + F5. No recorder, store or trading file depends on CHRONOS.

## 8. Open items (for the lead)

- Cloud: make `tools/data_pull.py` (or the pc_dock reader) import `export/NQ_*.csv` once pushed, and record the Dec 10 roll
  (NQ 03-27) in `data/NQ_rolls.json` before importing post-roll days (the importer refuses a non-anchor contract).
- A coverage page / `docs/data_catalog.json` entry reading `coverage.json` or the `cv` line.
- After the red team: add LE_HistoryGuard to `engine/ns_sync.py` SPEC so it installs itself (it is still UNVERIFIED on real NinjaTrader:
  BarsRequest time zone and the TradingHours name are compiled against the stub only).
