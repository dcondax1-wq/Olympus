---
title: DATA REQUEST - NQ 1-minute history 2021-25 from NinjaTrader, to validate LIT's 1m entry outside 2026
date: 2026-12-10
status: open (for the CHRONOS History Guardian on the PC; nothing fetched yet)
why: research/aegis/litbase/LIT_BASELINE.md - 82% of LIT's 2026 edge comes from 1m entries, and 1m bars exist only from 2025-12-28
rerun: python -X utf8 tools/nt_hist_1m.py all   (convert + 5 checks + both validation runs + the verdict)
---

# NQ 1-minute history 2021-25: the one pull that can validate LIT's 1m edge

**What we need:** CME **NQ** (not MNQ) **1-minute** bars, **ETH** (the whole 23-hour day), **every quarterly contract from
NQ 12-21 to NQ 03-26**, from **2021-10-17 18:00 ET to 2026-01-09**, each contract on its own (raw exchange prices, not the
merged `NQ ##-##` series). About 1,060 trading days x ~1,387 bars = **~1.5 million rows, ~70 MB as csv** (data/NQ_1m.csv is
16 MB for its 333k rows).

**Why:** LIT on 5m bars is break-even over 2021-25 (510 trades, PF 1.00, -$157). With 1m entries 2026 makes +$42,120 vs +$7,740 on
5m. Whether the 1m entry is a real improvement or a 2026 fit can only be seen on 1m history before 2026. Nothing else in the
repo has it (data/NQ_1m.csv and data/ltf/NQJ_1m.csv start 2025-12-28).

## 1. Which contract for which minutes (the TradingView NQ1! roll dates the 5m file was built on)

The research 5m file (data/NQ_5m.csv) is TradingView NQ1!, back-adjusted at the switch times in `data/NQ_rolls.json`. Use exactly
that contract for exactly those minutes, so each 1m window sits on the same contract as its 5m bar. "Use" = the minutes that go into
the research file (bar open >= from, < to). "Download" adds a few days on each side so every roll can be checked on both contracts.

| Contract | NinjaTrader name | Use from (ET) | Use to (ET) | Download from | Download to | Roll gap at the end (pts, method) |
|---|---|---|---|---|---|---|
| NQZ21 | `NQ 12-21` | 2021-10-17 18:00 | 2021-12-13 18:00 | 2021-10-17 | 2021-12-17 | -5.25 (open_jump, +/-4) |
| NQH22 | `NQ 03-22` | 2021-12-13 18:00 | 2022-03-14 18:00 | 2021-12-09 | 2022-03-18 | -2.5 (open_jump, +/-4) |
| NQM22 | `NQ 06-22` | 2022-03-14 18:00 | 2022-06-13 18:00 | 2022-03-10 | 2022-06-17 | +36.5 (open_jump, +/-4) |
| NQU22 | `NQ 09-22` | 2022-06-13 18:00 | 2022-09-12 18:00 | 2022-06-09 | 2022-09-16 | +82.75 (open_jump, +/-4) |
| NQZ22 | `NQ 12-22` | 2022-09-12 18:00 | 2022-12-12 18:00 | 2022-09-08 | 2022-12-16 | +119.0 (open_jump, +/-4) |
| NQH23 | `NQ 03-23` | 2022-12-12 18:00 | 2023-03-13 18:00 | 2022-12-08 | 2023-03-17 | +129.25 (open_jump, +/-4) |
| NQM23 | `NQ 06-23` | 2023-03-13 18:00 | 2023-06-12 18:00 | 2023-03-09 | 2023-06-16 | +180.5 (open_jump, +/-4) |
| NQU23 | `NQ 09-23` | 2023-06-12 18:00 | 2023-09-11 18:00 | 2023-06-08 | 2023-09-15 | +191.0 (open_jump, +/-4) |
| NQZ23 | `NQ 12-23` | 2023-09-11 18:00 | 2023-12-11 18:00 | 2023-09-07 | 2023-12-15 | +209.75 (open_jump, +/-4) |
| NQH24 | `NQ 03-24` | 2023-12-11 18:00 | 2024-03-11 18:00 | 2023-12-07 | 2024-03-15 | +253.75 (open_jump, +/-4) |
| NQM24 | `NQ 06-24` | 2024-03-11 18:00 | 2024-06-16 18:00 | 2024-03-07 | 2024-06-20 | +261.0 (carry_model, +/-14.58) |
| NQU24 | `NQ 09-24` | 2024-06-16 18:00 | 2024-09-16 18:00 | 2024-06-12 | 2024-09-20 | +235.5 (open_jump, +/-4) |
| NQZ24 | `NQ 12-24` | 2024-09-16 18:00 | 2024-12-16 18:00 | 2024-09-12 | 2024-12-20 | +300.5 (open_jump, +/-4) |
| NQH25 | `NQ 03-25` | 2024-12-16 18:00 | 2025-03-17 18:00 | 2024-12-12 | 2025-03-21 | +209.75 (open_jump, +/-4) |
| NQM25 | `NQ 06-25` | 2025-03-17 18:00 | 2025-06-15 18:00 | 2025-03-13 | 2025-06-19 | +220.25 (carry_model, +/-34.23) |
| NQU25 | `NQ 09-25` | 2025-06-15 18:00 | 2025-09-15 18:00 | 2025-06-11 | 2025-09-19 | +237.25 (open_jump, +/-4) |
| NQZ25 | `NQ 12-25` | 2025-09-15 18:00 | 2025-12-15 18:00 | 2025-09-11 | 2025-12-19 | +244.25 (open_jump, +/-4) |
| NQH26 | `NQ 03-26` | 2025-12-15 18:00 | 2025-12-28 18:00 | 2025-12-11 | 2026-01-09 | +215.25 (open_jump, +/-4) |

- NinjaTrader's own rollover dates (Instruments > NQ > Rollovers, about 8 days before expiry) are **not** used: they differ from
  NQ1!'s switch by a few days, and a window on the other contract fails the 1m-vs-5m check (the spread is not constant).
- The 2026 contracts are not needed: 2026 already has TradingView 1m bars. NQ 03-26 runs to 2026-01-09 only for the overlap check.
- Two 2021-25 roll gaps were estimated with a carry model (Jun-24 +/-14.6 pts, Jun-25 +/-34.2 pts). That does not matter for LIT's
  1m fills: `engine/lit.py bars_1m` accepts a 1m window whose four prices differ from its 5m bar by one constant and shifts it
  onto the 5m basis. A bonus: both contracts at each switch minute give the exact gap, so `data/NQ_rolls.json` can be checked.

## 2. How to pull it on the PC (CHRONOS History Guardian)

- **Route:** NinjaScript `BarsRequest` per contract (`Instrument.GetInstrument("NQ 12-21")`, `BarsPeriodType.Minute`, value 1,
  trading hours `CME US Index Futures ETH`, from / to = the Download columns). One contract at a time, outside 01:50-16:00 ET on
  weekdays (never during the session, never while a position or working order is unknown). Manual fallback: Tools > Historical
  Data > Load (Minute, the same contract and dates), then Export.
- **Time stamps:** NinjaTrader stamps a minute bar with its **close** time in its display time zone. Convert exactly as
  `ninjatrader/LE_BarFeed.cs OpenUnix` does: close local -> UTC with `Globals.GeneralOptions.TimeZoneInfo`, then minus 60 s =
  bar **open** in unix seconds UTC. (The Historical Data export text format, `yyyyMMdd HHmmss;open;high;low;close;volume`, is also
  close-stamped and local; check its time zone on the first file, see 4.)
- **BRONZE (raw, never edited):** one file per contract and trading date, as delivered, with the provider's close stamp, the
  computed open stamp, contract, source `nt-<connection>` and a manifest line (sha256, rows, first/last ts, gaps).
- **SILVER -> research file:** `tools/nt_hist_1m.py` (built, 19 tests on a synthetic fixture: `python -X utf8 -m tests.test_nt_hist_1m`)
  -> `data/ltf/NQNT_1m.csv` + `research/aegis/litbase/nt_check.json`.

### The owner's one PC step (about 10 minutes, after 16:00 ET or on a weekend, never during the session)

Only if the History Guardian cannot pull it by itself (BarsRequest). NinjaTrader 8, menus as its Help Guide names them, not
tried here:

1. Control Center > **Tools > Historical Data**. In **Export**: instrument **NQ 12-21**, type **Minute**, from **2021-10-17** to
   **2021-12-17** (the Download columns of the table above), click **Export**. Repeat for each NQ contract in the table (18 rows),
   or select several at once if the window allows it.
2. Put the exported files (`NQ 12-21.Last.txt` ...) into the bot folder's `data\nt_hist\` folder. (If they stay in
   `Documents\NinjaTrader 8\export\`, the converter looks there too.)

That is all. The rest runs without him: `python -X utf8 tools/nt_hist_1m.py all` (the guardian or Claude) converts, checks,
runs LIT on 2021-25 twice (exact and the live 1-pt rule) and prints the verdict; only the small result files go back to the cloud.

### What `tools/nt_hist_1m.py` does

| Step | How |
|---|---|
| Read | every `*.txt` / `*.csv` in `data/nt_hist/` (and NinjaTrader's export folder); the contract from the file name (`NQ 12-21`, `NQ_12-21`, `NQZ21`); NinjaTrader's export (`yyyyMMdd HHmmss;o;h;l;c;v`, close-stamped, local) or the bot's bar layout (open-stamped UTC) |
| Time stamps | export: local -> UTC in the PC's zone, minus 60 s. The zone is found by trying 10 common zones x (close / open stamp) and keeping the one whose minutes rebuild `data/NQ_5m.csv` exactly most often (`--tz` forces one) |
| Clean | `data_audit.sanitize(.., 60)`: duplicates, off-grid, 17:00-18:00 ET and weekend bars, impossible OHLC |
| Rolls | per minute the contract of the Use columns (`data/NQ_rolls.json` switch times), then additive back-adjust like `stitch_tv_chunks.back_adjust` |
| Write | `data/ltf/NQNT_1m.csv` in the NQ_1m.csv layout, ending before 2025-12-28 18:00 ET (so 2026 cannot change) |
| Check 1-5 | overlap vs TradingView 1m; every 5m window rebuilt (exact / 1 tick / 1 pt, per month); LIT sessions on 1m (97% cover, exact and 1 pt); each roll (open jump, both contracts' spread vs the json gap); missing minutes + hygiene |
| Gate | READY (exact run primary when >= 80% of 2021-25 sessions are on 1m, else the 1-pt run) or DATA INSUFFICIENT |
| Verdict | `verdict` / `all`: section 5's rule on `nt_NQNT/` or `nt_NQNT_tol1/` results -> `research/aegis/litbase/nt_verdict.json`; also flags a changed 2026 result |

Checked at real scale on the one overlap that exists: TradingView's own 1m of 2025-12-28 - 2026-01-09, turned back into raw
NQ 03-26 prices and fed in as if from NinjaTrader, comes out identical (12,419 minutes, offset 0.00, 100% equal).

## 3. The research file: format, rolls, checks

- **Layout = data/NQ_1m.csv:** header `time,open,high,low,close,volume`; `time` = bar open, integer unix seconds UTC, on the
  60 s grid; prices in index points (0.25 tick, up to 2 decimals); volume an integer; sorted, one row per minute, no
  17:00-17:59 ET bars, no weekend bars (the `tools/data_audit.py sanitize(.., 60)` rules).
- **Contract per minute:** the Use columns above (`switch_t` from `data/NQ_rolls.json`).
- **Price basis:** back-adjust like `tools/stitch_tv_1m.py` step 4 (additive, bars before each switch get +gap, cumulative,
  anchored to the newest contract), so the file is in the NQ_5m price space like data/NQ_1m.csv. Raw prices would also load
  (constant shift per window), but one basis keeps every tool simple.
- **Ends before 2025-12-28 18:00 ET (unix 1766962800),** the first bar of data/NQ_1m.csv. `engine/data.py load_ltf` lets a later
  source win per 5-minute window, so overlapping rows would replace TradingView's 2026 bars. The overlap (to 2026-01-09) goes
  only into the check report.
- **Checks the converter must print (and save to `research/aegis/litbase/nt_check.json`):**
  1. Overlap 2025-12-28 to 2026-01-09, NT 1m vs TradingView 1m: share of minutes with all four prices equal (after one constant).
  2. Every 5m window 2021-25: share whose five NT minutes rebuild the data/NQ_5m.csv bar exactly (after one constant), within 1
     tick, within 1 pt; per month. The bot's own NinjaTrader feed rebuilt TradingView on ~95% of 5m bars (research/writeups/mnq-vs-nq-feed.md).
  3. Sessions with >= 97% of their minutes in kept windows (`lit.bars_1m` cover rule) = the days LIT can trade on 1m.
  4. At each switch minute: the open jump on the two contracts vs `open_jump` in data/NQ_rolls.json.
  5. Missing minutes per session; duplicated or off-grid stamps (must be 0 after cleaning).
- **Size:** ~70 MB is above GitHub's 50 MB warning: **do not commit it.** Preferred: run the validation on the PC
  (`python -X utf8 tools/aegis_litbase.py --ltf NQNT`, ~1 minute) and send back only `research/aegis/litbase/nt_NQNT*/` +
  `nt_check.json` (< 1 MB) over the existing data pipe (`tools/data_pull.py`). Moving the bars themselves over ntfy (<= 1.85 MB
  per answer, 8 answers a day) would take ~2-3 days of answers, one contract (~1 MB zipped) per answer.

## 4. What NinjaTrader / the provider allows (UNVERIFIED - nothing here was tested)

- **Unverified:** how far back the PC's connection (MFFU via Tradovate) serves **minute** bars for **expired** NQ contracts.
  It is commonly said that NinjaTrader's historical servers keep years of minute data for CME futures, expired contracts
  included, and much less tick data; a Tradovate-routed connection may cap a single request. Not checked.
- **Unverified:** whether NQ (not only MNQ) history comes with the account's data (the PC trades and charts MNQ; an NQ chart for
  `signal_root` was planned, research/writeups/mnq-vs-nq-feed.md).
- **Unverified:** the time zone of the Historical Data **export** text file. The converter must test it on the overlap: try the
  PC's zone, ET and UTC with close-stamp minus 60 s, and keep the one where check 1 is highest; it must be the same before and after
  a DST change.
- **If the provider stops short:** pull newest first (NQ 03-26, 12-25, 09-25, ...) and stop at the first contract that returns
  nothing. Two full years (2024-25, 8 contracts) already give about 370 LIT trades (818 signals at 2026's 45% 1m fill rate). No paid data service (house rule); the
  free fallback is TradingView NQ1! 1m Bar Replay exports (`tools/stitch_tv_1m.py`, ~10 sessions per chunk, ~105 chunks for
  2021-25; how far back the owner's TradingView plan replays 1m is also unverified).

## 5. The verdict rule (fixed now, before any 2021-25 1m data exists)

Run `python -X utf8 tools/aegis_litbase.py --ltf NQNT` (exact rule) and `--ltf NQNT --tol 1.0` (the live loop's 1 pt rebuild
tolerance, `engine/lit_live.py LIVE_TOL_1M`). Check first: 2026 must be unchanged (L1 130 trades, +$42,120; it is with `--tol 1.0`
on today's data).

- **Coverage:** primary = the exact run if >= 80% of 2021-11-08..2025-12-26 sessions trade on 1m, else the `--tol 1.0` run; below
  80% in both = **DATA INSUFFICIENT** (say so, no verdict).
- **VALIDATED (the 1m edge holds on history):** L1 2021-25 PF >= 1.3 **and** the paired L1 - L5 $/month 90% bootstrap range above 0
  on 2021-25 **and** L1 beats L5 in at least 3 of 2022, 2023, 2024, 2025.
- **REJECTED (a 2026 fit):** L1 2021-25 PF < 1.1 **or** the paired L1 - L5 point estimate <= 0.
- Anything else: **MIXED** - report per year, keep PROMISING BUT UNVALIDATED.
- Costs as in the baseline ($1.90 a micro, 1 tick slip), LIT size rule, live_model_lit.json as is. Research only: no live change
  follows from this run without the owner (CLAUDE.md "Strategy changes").

## 6. Machine-readable request

```json
{
 "request": "nq_1m_2021_2025",
 "provider_route": "NinjaTrader 8 BarsRequest on the PC (Tradovate connection), single contracts, never the merged NQ ##-## series",
 "bars": {
  "type": "Minute",
  "value": 1,
  "trading_hours": "CME US Index Futures ETH"
 },
 "output_layout": "time,open,high,low,close,volume (time = bar OPEN, unix seconds UTC)",
 "research_file": "data/ltf/NQNT_1m.csv",
 "research_file_ends_before_utc": 1766962800,
 "overlap_check_until": "2026-01-09",
 "contracts": [
  {"contract": "NQZ21", "nt_name": "NQ 12-21", "use_from_utc": 1634508000, "use_to_utc": 1639436400, "download_from": "2021-10-17", "download_to": "2021-12-17"},
  {"contract": "NQH22", "nt_name": "NQ 03-22", "use_from_utc": 1639436400, "use_to_utc": 1647295200, "download_from": "2021-12-09", "download_to": "2022-03-18"},
  {"contract": "NQM22", "nt_name": "NQ 06-22", "use_from_utc": 1647295200, "use_to_utc": 1655157600, "download_from": "2022-03-10", "download_to": "2022-06-17"},
  {"contract": "NQU22", "nt_name": "NQ 09-22", "use_from_utc": 1655157600, "use_to_utc": 1663020000, "download_from": "2022-06-09", "download_to": "2022-09-16"},
  {"contract": "NQZ22", "nt_name": "NQ 12-22", "use_from_utc": 1663020000, "use_to_utc": 1670886000, "download_from": "2022-09-08", "download_to": "2022-12-16"},
  {"contract": "NQH23", "nt_name": "NQ 03-23", "use_from_utc": 1670886000, "use_to_utc": 1678744800, "download_from": "2022-12-08", "download_to": "2023-03-17"},
  {"contract": "NQM23", "nt_name": "NQ 06-23", "use_from_utc": 1678744800, "use_to_utc": 1686607200, "download_from": "2023-03-09", "download_to": "2023-06-16"},
  {"contract": "NQU23", "nt_name": "NQ 09-23", "use_from_utc": 1686607200, "use_to_utc": 1694469600, "download_from": "2023-06-08", "download_to": "2023-09-15"},
  {"contract": "NQZ23", "nt_name": "NQ 12-23", "use_from_utc": 1694469600, "use_to_utc": 1702335600, "download_from": "2023-09-07", "download_to": "2023-12-15"},
  {"contract": "NQH24", "nt_name": "NQ 03-24", "use_from_utc": 1702335600, "use_to_utc": 1710194400, "download_from": "2023-12-07", "download_to": "2024-03-15"},
  {"contract": "NQM24", "nt_name": "NQ 06-24", "use_from_utc": 1710194400, "use_to_utc": 1718575200, "download_from": "2024-03-07", "download_to": "2024-06-20"},
  {"contract": "NQU24", "nt_name": "NQ 09-24", "use_from_utc": 1718575200, "use_to_utc": 1726524000, "download_from": "2024-06-12", "download_to": "2024-09-20"},
  {"contract": "NQZ24", "nt_name": "NQ 12-24", "use_from_utc": 1726524000, "use_to_utc": 1734390000, "download_from": "2024-09-12", "download_to": "2024-12-20"},
  {"contract": "NQH25", "nt_name": "NQ 03-25", "use_from_utc": 1734390000, "use_to_utc": 1742248800, "download_from": "2024-12-12", "download_to": "2025-03-21"},
  {"contract": "NQM25", "nt_name": "NQ 06-25", "use_from_utc": 1742248800, "use_to_utc": 1750024800, "download_from": "2025-03-13", "download_to": "2025-06-19"},
  {"contract": "NQU25", "nt_name": "NQ 09-25", "use_from_utc": 1750024800, "use_to_utc": 1757973600, "download_from": "2025-06-11", "download_to": "2025-09-19"},
  {"contract": "NQZ25", "nt_name": "NQ 12-25", "use_from_utc": 1757973600, "use_to_utc": 1765839600, "download_from": "2025-09-11", "download_to": "2025-12-19"},
  {"contract": "NQH26", "nt_name": "NQ 03-26", "use_from_utc": 1765839600, "use_to_utc": 1766962800, "download_from": "2025-12-11", "download_to": "2026-01-09"}
 ]
}
```
