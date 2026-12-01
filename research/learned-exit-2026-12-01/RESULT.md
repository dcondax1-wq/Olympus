# Learned exit (walk-forward model) for LIT and ATLAS: RESULT

**Verdict: NO. 0 of 4 picks pass. Keep the exits as they are (LIT and all three ATLAS members).**
Pre-registered in `DESIGN.md` (v1 aa79968c8, v2 addendum bddb51c0a, both pushed before their numbers). Code: `learn.py`
(features, numpy GBT depth 3 + logistic, walk-forward), `learn_v2.py`, `lit_run.py`, `atlas_run.py`, `verdict.py`.
Numbers: `lit_results*.json`, `atlas_results*.json`, `verdict.json`, logs. Paper only; nothing live touched.

## How it was tested
- Same live simulators as the targets study. With the hook off and in record mode they equal live on every trade:
  LIT 0 of 638, EMA 0 of 651, S/R 0 of 379, MACD 0 of 2,631 candidates. MACD takes max 1 a day, so exits cannot change
  which trades are taken.
- At each 5m close of an open trade the model sees 12 facts known at that close (open R, best R so far, bars in trade, target
  distance in ATR, EMA20 slope / side, 3-bar momentum, VWAP side, time, ATR regime, session, stop at BE; ATLAS + member).
  Decision rows: LIT 17,382 (635 trades), ATLAS 31,193 (1,347 trades). If it says leave, the trade exits at the next open,
  with market-exit costs.
- Walk-forward by month: each month's model is trained only on trades before that month (first model once 150 trades exist:
  LIT from 2023-03). The threshold is picked on Jan-Jun 2026 only. Checks: Jul-Nov 27 2026 and 2021-25.
- v1 = the brief's label ("is holding worse than leaving now?"), P > 0.50-0.80. v2 (added after v1 failed, pre-registered
  before its numbers) = predict the expected R of holding minus leaving, leave if it is below -0/-0.1/-0.25/-0.5R, plus the v1
  models at 0.85-0.95. 14 options per bot per run. Holm over the 4 picks.

## Results ($ per month at a fixed size: ATLAS $500 a trade, LIT live size; costs in)
| bot / run | pick (Jan-Jun) | Jan-Jun 2026 | Jul-Nov 2026 | 2021-25 | eval | verdict |
|---|---|---:|---:|---:|---|---|
| **LIT live** | - | **$5,456** | **$1,714** | **-$85** | 50K 2-wk pass 42.9 / 33.3% | - |
| LIT v1 (P hold worse) | none beats live | best $1,861 | -$343..$691 | -$121..-$243 | 50K 0-24% | NO |
| LIT v2 | GBT 0.95 | $5,885 | $1,486 | -$22 | 50K net $34,901 / $9,044 (live $34,516 / $9,846), pass 42.9 / 27.3% | NO |
| **ATLAS live (3 members)** | - | **$7,705** | **$3,459** | **-$1,514** | 25K 2-wk pass 57.1 / 40.4% | - |
| ATLAS v1 | none beats live | best $390 | -$869..$410 | about -$2,200 | 25K pass 0.8-2.5% | NO |
| ATLAS v2 | LOGIT 0.95 | $7,971 | $3,033 | -$1,687 | 25K pass 54.6 / 40.4%, fail+stuck 2.5 / 4.0% (live 3.4 / 0.0%) | NO |
Holm p = 1.0 for all 4 picks. Trades per week never change (exits only).
Payout speed (ATLAS funded 25K, v2 pick): paid within 3 months 100% / 43.5% vs live 96.9% / 39.1%, first payout ~22 sessions
(live 21). That is only a small gain, and it comes with a higher fail+stuck rate in Jul-Nov.

## Plain words
- **v1 failed badly.** Most open trades end at the stop or at BE. So "holding is worse" is true for about 75% of moments. The
  model learned to leave almost every trade early (LIT: all 80 Jan-Jun trades changed at P > 0.50). That cut off the few far-target
  winners that make all the money. LIT fell from $5,456 to at most $1,861 a month, and ATLAS from $7,705 to at most $390.
  A model trained on shuffled labels did about as well. So v1 learned the base rate and nothing more.
- **v2 asks the money question, and it comes close but still loses.** At its pick, ATLAS v2 gets most of its exits right: it
  improves 145 of 162 changed trades in 2021-25 and 7 of 9 in Jul-Nov. But the 17 it gets wrong are runners. For example,
  EMA 11-20 left at +0.5R; the live trade went on to +6.7R (-$2,890 at $500). Overall it is +$266 a month in Jan-Jun,
  -$426 in Jul-Nov and -$173 in 2021-25.
  LIT v2 changes only 2 trades in Jul-Nov. One of them is 09-01, left at -0.7R; the live trade won +4.9R (-$1,267).
- The deeper reason: both bots earn their money from rare 5-8R days. They look like losers until late. A model that cuts
  "probable losers" saves small amounts many times, then gives back more on one runner it cut. This is the same lesson as
  the 17 fixed exit rules, now confirmed with a model that learns from 5 years of trades.
- What the models used most: open R, distance to the target, time of day, ATR regime, VWAP side. None of these separated
  runners from failures well enough to beat simply holding.

## Owner trades 11-30 / 12-01
These cannot be simulated. data/NQ1! 5m / 1m bars end 2026-11-27 13:10 ET, and the model needs the 5m bars of the trade.
The fresh-data branch (research-missed-audit) can re-run `lit_run.py` / `atlas_run.py` once the bars are in. No code change
is needed.

## Card for the owner
None. The honest answer to "the bot should learn when to get out": we built a bot that learns from 5 years of its own trades,
tested month by month. It still makes less than holding to the target. Holding to the target remains the best rule we have
found. Re-test this only with a new kind of information, for example order-flow features once POSEIDON has a full year of ticks.
