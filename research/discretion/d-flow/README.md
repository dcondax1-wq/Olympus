# Discretion lane d-flow (night-1223): how pros read order flow, 12 new rules waiting for the PC's ticks

Research only. Trading is OFF. Nothing here touches engine/, live_model*.json, server.py or the bot.

| file | what |
|---|---|
| SOURCES.md | How Axia, Jigsaw / Peter Davies, FuturesTrader71, Valtos, Dalton and the footprint vendors read flow, plus the papers with real evidence (Chordia-Roll-Subrahmanyam, Cont-Kukanov-Stoikov, Easley-López de Prado-O'Hara, Llorente-Michaely-Saar-Wang, Gao-Han-Li-Zhou, Hasbrouck ...) |
| PREREG.md | 12 exact rules D01-D12, committed BEFORE any run (commit e43cfa82) |
| dflow.py / run.py | The code. Reuses the foundry order-flow lab's simulator, costs, placebos and gauntlet, so D01-D12 are graded exactly like S01-S11 |
| test_dflow.py | Every rule fires on a planted pattern, in the right direction; the loader reads the real file layout (13 checks pass) |
| RESULT_SYNTH.md | Synthetic run: code test only, the numbers mean nothing |
| RESULT_PROXY.md | Volume-only PROXY on data/NQ_1m.csv: NOT order flow, never a verdict |
| research/foundry/d-flow/ | Puts the 12 on the foundry's "waiting for their data" list (now 23) |

**The one command when the data lands:** `python -X utf8 tools/data_pull_private.py && python -X utf8 research/discretion/d-flow/run.py`
(also run by `tools/foundry/run.py --rerun`, from research/foundry/d-flow/RERUN.txt).

## The file format assumed (from research/foundry/orderflow/of_lab.py + PREREG; same as the 11 rules already waiting)
`data/of_private/ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_m1.csv.gz` and `_fp1.csv.gz`, ROOT = NQ (ES for D12).
m1 columns used: t (minute open, unix UTC), o h l c, d (buy − sell), vol, buy, sell, n (trade count), vwap, v1b v1s (≥ 10-lot trades).
fp1 columns used: t, k (price = k × 0.25), a (bought at ask), b (sold at bid). No book (bk1) needed.

## Proxy readout (data/NQ_1m.csv, 247 RTH days 2025-12-29..2026-12-22; $250 risk a trade, costs in)
Delta here is built from the 1-minute price move (bulk volume classification), so "flow" = price. 3 of 12 can't be proxied at all.

| rule | trades/wk | PF | net $ | best / worst stretch | proxy says |
|---|---|---|---|---|---|
| D01 OIR 30-min imbalance | 2.2 | 1.18 | +2,127 | all from FRESH (+$3,410); 2026 H1 −$976 | fail (one period carries it) |
| D03 VPIN informed flow | 3.5 | 1.04 | +984 | Jul-Oct +$2,488; FRESH −$1,662 | fail (flat) |
| D05 intraday momentum + flow | 3.7 | 0.73 | −6,468 | 1st half +$1,937; 2nd half −$8,405 | fail |
| D06 metaorder persistence | 4.4 | 1.26 | +6,809 | H1 +$5,859; FRESH −$1,032; placebo side p 0.045, time p 0.055 | fail, the only lead (a price-persistence shape) |
| D07 balanced shock fades | 0 | - | 0 | never fires: on BVC a big move is always one-sided (mechanical) | can't judge |
| D08 one-sided shock continues | 1.3 | 0.86 | −1,032 | | fail |
| D09 migrating POC pullback | 0.6 | 0.57 | −1,815 | | fail |
| D10 trade-intensity burst (volume) | 3.2 | 0.82 | −1,755 | | fail |
| D11 P/b profile bar | 1.9 | 0.88 | −1,646 | | fail |
| D02 impact residual, D04 big vs small lots, D12 ES leads NQ | - | - | - | need real ticks / big-lot split / ES 1m | n/a |

Plain reading: the price-only shape of these ideas does not make money on its own over the last year, except D06 (buy after
15 of 20 minutes were up and the half-hour is up), which still fails the fresh stretch and the random-entry test. The real
question, whether REAL buyer/seller flow adds what price can't, only the PC's tick export can answer.
