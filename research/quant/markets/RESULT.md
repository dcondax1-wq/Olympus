# New markets (lane day-1220-quant-markets, 2026-12-20): ready for the export; ES dry run = no edge

**Bottom line:** everything is built so the owner's TradingView export runs the same day: contract table, importer (finds
the contract rolls itself), the shared harness for any market, LIT and ATLAS ported, the market-native rules, one command for
all of it. No new-market data exists yet, so **no new-market result exists yet**. The pipeline was run end to end on ES: LIT on
ES loses money (third rejection, expected). Nothing live changes.

## What is ready
| Piece | File | Checked by |
|---|---|---|
| Contract table: MNQ, MES, M2K, MYM, MGC, MCL, M6E (+6E mini), ZN; tick, $/pt, MFFU round trip, cash + Globex hours, flat time, roll months, each with source / "unconfirmed" | `tools/quant/instruments.json` + `.py` | tests |
| Importer for TradingView GC1!, CL1!, ZN1!, 6E1!, RTY1!, YM1! (1m / 5m / 1h): clean, find the rolls, back-adjust (additive, newest contract), write `data/<MGC|MCL|ZN|6E|M2K|MYM>_*.csv`, `_rolls.json`, `_rv_1d.csv`, `data/SEAMS_MARKETS.md` | `tools/quant/import_markets.py` | synthetic gold + crude; **on the real NQ1! / ES1! exports the roll finder gets 20/20 NQ and 6/6 ES switches (rule) and 17/19, 5/6 in blind "detect" mode** |
| Harness for any market (the 12-07 kit, same API) + FRESH window + bots' daily $ from the ledgers | `tools/quant/harness.py` | tests (MES $ to the cent) |
| LIT port (engine/lit.py through engine/lit_markets.use, read-only) + scoring (periods, placebo, DSR, eval, correlation) | `tools/quant/lit_port.py` | ES dry run below; synthetic gold end to end |
| ATLAS port (the 11-20 ES port with the market's tick / $ / k patched in) | `tools/quant/atlas_port.py` | trade-for-trade parity with the stored ES port (187 / 127 / 127) |
| Bonds 08:30 release rule (momentum / fade) | `tools/quant/market_rules.py` | tests |
| One command after the import | `python -X utf8 tools/quant/markets_run.py all` | refuses cleanly with no data |
| Owner's export steps | `research/quant/markets/EXPORT_HOWTO.md` | |
| Pre-registration (43 variants), committed before the first run | `research/quant/markets/PREREG.md` (commit feb3081c) | |

## ES dry run (LIT ported, per 1 MES micro, $1.90 + 1 tick; ES 5m from 2025-04-14)
| Period | Trades/wk | Win % | PF | Net $ | $/month | Max DD $ |
|---|---|---|---|---|---|---|
| 2025 Apr-Dec (the "2021-25" slot) | 2.22 | 48.2 | 0.68 | -749 | -87 | 1,092 |
| 2026 Jan-Jun (pick) | 1.74 | 46.7 | 0.75 | -299 | -50 | 770 |
| 2026 Jul 1-Oct 16 (check) | 2.01 | 51.6 | 1.21 | +171 | +48 | 329 |
| FRESH Oct 17-Dec 17 | 1.02 | 44.4 | 0.48 | -178 | -88 | 260 |
| All (168 trades) | 1.92 | 48.2 | 0.77 | -1,056 | -52 | 1,344 |

- At LIT's own size ($800 risk rule): -$13,053, max drawdown -$22,007 (2026 H1 -$8,320; Jul-Oct +$8,256).
- Placebo p 0.62 (random direction), 0.85 (random day); deflated Sharpe 0.001 (n = 43). Own Builder 50K: 2-week pass 3.3% (H1),
  22% (H2); median 21 / 13.5 sessions. LIT-NQ + LIT-ES on one 50K: H1 2-week pass 46% -> 39%, funded $/month $922 -> $443.
- **Honest caveat:** the ES trades' daily $ correlate only 0.13 with LIT's and 0.05 with ATLAS's (0.11 with both), but that is
  because they trade on different days, not because ES is different: ES and NQ daily price moves correlate **0.94** (2025-04..).
- Verdict: REJECTED (net < 0 in 3 of 4 periods, placebo p far above 0.05). It confirms E3 and the 11-27 lit-mes V3. It was the
  pipeline test, not a candidate.

## What is not done
- Every new-market variant (42): waits for the export. TradingView's 5m export reaches ~8 weeks, so the full proof (2021-25 +
  both 2026 halves) needs the NinjaTrader 1-minute exports already on the owner's list (docs/OTHER_MARKETS.md).
- TradingView's roll day for GC1! / CL1! / ZN1! / 6E1! is unconfirmed: the importer finds it (wide windows, jump + volume step);
  a Sunday-open switch can hide in the weekend gap (2 of 25 NQ/ES misses were that). Check `data/SEAMS_MARKETS.md` after import.
- MCL commission may be above $1.16 since CME's 2026-10-01 fee rise; ZN is not tradable at MFFU (research only).
- `tests/test_quant_markets.py` is not in a `tests/run_area.py` area (shared file: the lead adds it, e.g. to "nq" next to other_markets).
