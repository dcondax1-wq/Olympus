# Other markets: the owner's export list + the one runner (beyond1221, 2026-12-21)

**Why:** NQ and ES are the same bet (F7's ES nights correlate 0.94 with NQ's; ES-NQ daily moves 0.94). A real second engine has
to come from a market that does not follow the Nasdaq: crude, gold, euro first; Russell / Dow are cheap extras but mostly NQ again.

## Owner: the files (TradingView on the PC, ~10 min, once)
Same clicks for every row: type the symbol > set the time frame > ETH on, Volume on, B-ADJ off (bottom right) > click the chart
and hold the left arrow ~10 s (loads history) > layout menu (top right) > **Export chart data...** > time format **UNIX** > Export.
Then in CMD in the repo: the grab line (copies the newest download into `data/tv_exports/` under the right name).

| # | Market | Symbol | TF | Grab line (run right after each export) | Trade it as |
|---|---|---|---|---|---|
| 1 | Crude | `NYMEX:CL1!` | 5 | `python tools/grab_tv_export.py CL1_5m` | MCL $1/tick, $1.16 RT (re-check) |
| 2 | Crude | `NYMEX:CL1!` | 60 | `python tools/grab_tv_export.py CL1_1h` | |
| 3 | Gold | `COMEX:GC1!` | 5 | `python tools/grab_tv_export.py GC1_5m` | MGC $1/tick, $2.20 RT, cap 3/5 micros |
| 4 | Gold | `COMEX:GC1!` | 60 | `python tools/grab_tv_export.py GC1_1h` | |
| 5 | Euro | `CME:6E1!` | 5 | `python tools/grab_tv_export.py 6E1_5m` | 6E mini ($5.12 RT) |
| 6 | Euro | `CME:6E1!` | 60 | `python tools/grab_tv_export.py 6E1_1h` | |
| 7 | 10-year note | `CBOT:ZN1!` | 5 / 60 | `python tools/grab_tv_export.py ZN1_5m` / `ZN1_1h` | research only (MFFU has no Treasuries) |
| 8 | Russell | `CME_MINI:RTY1!` | 5 / 60 | `python tools/grab_tv_export.py RTY1_5m` / `RTY1_1h` | M2K $1.90 RT |
| 9 | Dow | `CBOT_MINI:YM1!` | 5 / 60 | `python tools/grab_tv_export.py YM1_5m` / `YM1_1h` | MYM $1.90 RT |
Optional: `CL1!` and `GC1!` on `1` (minute) = `CL1_1m`, `GC1_1m` (LIT's entry timing, last ~2 weeks).
More history: export again after scrolling further and grab with a suffix (`GC1_5m_b`, `GC1_5m_c` ...); the importer merges them.
No CMD? Upload the CSVs to a branch `markets-export` on github.com (Add file > Upload files), keep TradingView's names; tell Claude.

**Honest limit:** a TradingView 5m export reaches ~8 weeks, 1h ~2 years. That is enough to check the import, the fresh window and
the daily-level rules (F7-style, turn of month), **not** a full four-period proof of an intraday bot. The full proof needs the
NinjaTrader 1-minute history (docs/OTHER_MARKETS.md, ~10 min a market, crude and gold first), same upload route.

## Claude: the one runner (the moment the files land)
```
python -X utf8 research/quant/beyond1221/run_markets.py
```
It imports everything in `data/tv_exports/` (`tools/quant/import_markets.py`: finds the rolls, back-adjusts, writes
`data/MCL_*`, `data/MGC_*`, `data/6E_*`, `data/ZN_*`, `data/M2K_*`, `data/MYM_*`), then per market runs: LIT port, ATLAS port and
the native rules (`tools/quant/markets_run.py`, pre-registered n = 43), the F7-style overnight long, and turn-of-month; full bar
(four periods, costs, both placebos, DSR), one line per rule, `markets_<DATA>.json`. Today it says "no new-market data yet".
