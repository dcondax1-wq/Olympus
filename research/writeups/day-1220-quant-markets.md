---
title: New markets (gold, crude, euro, Russell, Dow, 10-year) - built and waiting for the export; ES dry run = no edge
family: quant
date: 2026-12-20
status: ready (tools) / rejected (ES dry run) - research only, nothing live touched
summary: The whole chain for a second, non-Nasdaq market is built and tested; it needs one TradingView export (10 min) for recent weeks and the NinjaTrader 1-minute exports for the full proof. LIT run through it on ES loses -$1,056 per micro (-$13k at LIT size): no edge, as twice before.
---

## For the owner (one minute)
NQ and ES are one bet, so the only real diversifier left is a market that does not follow the Nasdaq: crude oil, gold or the
euro. We had no data for them. Now everything is ready: you export the files, upload them to GitHub, and the cloud imports them,
runs the 43 pre-registered tests and sends a short table. Nothing changes on your accounts.

| What | Result |
|---|---|
| Ready to run on the export | contract table, importer (finds the contract rolls itself), harness, LIT + ATLAS ported, crude oil-report / gold-open / bond-release rules, one command |
| Roll finder check on real data | 20 of 20 NQ and 6 of 6 ES contract switches found |
| ES dry run (LIT on ES, 1 MES) | -$1,056 over 20 months (PF 0.77); at LIT size -$13,053; lucky-or-not test p 0.62: **no edge** |
| Your job | `research/quant/markets/EXPORT_HOWTO.md`: 10 TradingView files, ~10 min; then the NinjaTrader exports already on your list |

## How
- Plan first: `research/quant/markets/PREREG.md` (43 variants, committed before any run). Checked MNEMOSYNE and the rejected list:
  LIT on ES and ATLAS on ES were already rejected; crude / gold rules were pre-registered on 12-17 but never run (no data).
- Contract table `tools/quant/instruments.json`: MFFU round trips from the 2026-08-24 instrument list (MGC $2.20, MCL $1.16, M6E
  $1.44, index micros $1.90); anything not checked on an official page says "unconfirmed".
- Importer `tools/quant/import_markets.py`: TradingView continuous files are front-month unadjusted, so each roll is a price jump
  at an 18:00 open. It finds that session in each roll window (jump in units of a normal open gap + volume step), back-adjusts
  additively to the newest contract and lists every seam in `data/SEAMS_MARKETS.md`.
- Harness `tools/quant/harness.py`: the 12-07 kit for any market, plus the FRESH window (Oct 17 - Dec 17).
- ES dry run `tools/quant/lit_port.py ES` -> `research/quant/markets/es_dryrun.json`; table in `research/quant/markets/RESULT.md`.

## Honest limits
- TradingView's export holds ~11-15k bars: 5-minute = ~8 weeks, 1-hour = ~2 years. That checks the import and the fresh window
  but cannot prove a strategy; the NinjaTrader 1-minute exports (2021 to now) can.
- TradingView's roll day for these markets is not documented: found from the data, with its uncertainty written down.
- Russell and Dow are cheap to add but ~0.7 correlated with NQ: low value. ZN cannot be traded at MFFU.
