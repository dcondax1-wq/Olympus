# s-live-cg1 (wave 4, night 12-23): the LIVE bots under CG-1, next to tonight's 4 passes. Research only.

PREREG 7a4def46 (committed alone, before any run). Gate = CG-1, `cg1()` imported from night-1223-s-gatecheck (1d262ca3), not
re-written. MFFU = night-1223-s-funded corrected sim (697d789b), P0, 4,000 paths, seed 7. $250 risk a trade, costs in.
Live trades = d-risk's replay (LIT 656 trades from live_model.json; ATLAS 1,316 golden fills + twin, d-risk's 10-14..10-25 gap out).

## Plain words
- **Neither live bot passes CG-1.** ATLAS fails ONE rule (ES: -$1,040 on ES 5m). LIT fails TWO (placebo, ES).
- **ATLAS** beats random side (p 0.01) and random time (p 0.005), real daily Sharpe (DSR 0.998), both neighbours make money,
  no month carries it (13%). Only the ES copy loses. On the gate's own logic it is the strongest thing we have that is not proven.
- **LIT** does NOT beat random side (p 0.25) or random time (p 0.07) with the same mechanical exits (stop / target / 15:55).
  With its real exit times (BE, 15-min check) it does (0.01 / 0.01), but that version lets the real price path choose the
  exits, so it is not gated (PREREG). Read: LIT's money comes from its trade management more than from its entry side.
- **Both bots are 2026 animals.** 2021-25 at $250 risk: LIT $47/month (PF 1.05), ATLAS $248/month (PF 1.08), each with a
  ~$9-10k drawdown. 2026: LIT ~$2,000/month, ATLAS ~$1,650-3,500/month. FRESH Oct 17-Dec 22: LIT -$1,603 (14 trades), ATLAS +$4,182.
- **MFFU:** on 2026 days the live bots beat every pass for eval speed and payouts (ATLAS B50 79% pass, funded 25K first payout
  79%). On all days since 2021 they blow most accounts (84-91% blown before payout) because of 2021-25. IBX is the opposite:
  modest but steady in every period (funded 25K first payout 61-63% on both pools).
- **Pairings:** IBX barely moves with either bot (daily correlation 0.04 with ATLAS, 0.01 with LIT). ATLAS + IBX ~ ATLAS alone
  (slightly more payouts from today's $429: 42% -> 49%). LIT + IBX helps LIT on the all-days pool (funded 25K first payout 28% -> 40%,
  blown 69% -> 59%) and from today's $429 (by Jan 31: 29% -> 44% on 2026 days); on 2026 days alone it is about the same (66% -> 65%).
- Nothing here changes anything live. Trading stays off until the owner says so (CLAUDE.md).

## The one table (CG-1 + money; FRESH = Oct 17-Dec 22 for the live bots, Oct 17-Dec 17 for the 4 passes)
| strategy | CG-1 | $/mo 2021-25 / 2026 H1 / Jul-Oct16 / FRESH | max DD (worst period) | trades/wk (21-25 / 2026) | funded 25K 1st payout: from $0 (all / 2026 days) / from $429 by Jan 31 | B50 / B25 eval pass (all / 2026 days) |
|---|---|---|---|---|---|---|
| live LIT | FAIL: placebo, es | $47 / $2,216 / $1,855 / -$728 | $9,282 | 2.38 / 3.09 | 28% / 66% / 12% (29%) | 36% / 65% ; 37% / 68% |
| live ATLAS | FAIL: es | $248 / $3,483 / $1,654 / $1,900 | $10,256 | 5.13 / 4.33 | 24% / 79% / 14% (42%) | 37% / 79% ; 38% / 81% |
| IBX | PASS | $263 / $387 / $95 / $1,904 | $1,453 | 1.67 / 1.74 | 61% / 63% / 15% (27%) | 31% / 39% ; 35% / 55% |
| COMBOA | PASS | $1,109 / $186 / $613 / $790 | $5,447 | 7.12 / 6.69 | 30% / 22% / 26% (18%) | 39% / 36% ; 36% / 33% |
| PBIB | PASS | $95 / $159 / $54 / $640 | $1,990 | 0.97 / 0.86 | 31% / 40% / 5% (8%) | 10% / 4% ; 12% / 20% |
| PBOD | PASS | $149 / $20 / $319 / -$224 | $2,012 | 0.9 / 0.51 | 40% / 30% / 8% (8%) | 16% / 6% ; 16% / 13% |

Max DD = the worst single-period drawdown at $250 risk. "from $429 by Jan 31" = s-funded NOW state (balance $429.18, floor
-$117.04), January's 18 sessions, bootstrapped from all days (2026 days in brackets).

## MFFU detail (all days ; 2026 days). B50 = $500 a trade, B25 / F25 / from-$429 = $250, Rapid 25K = the chain's own risk
| stream | B50 pass / blown before payout | B25 pass / blown | Rapid 25K pass / 1st payout | F25 1st payout / blown / owner $/mo | from $429: 1st payout by Jan 31 / blown | (all days ; 2026 days) |
|---|---|---|---|---|---|---|
| LIT | 36% / 87% ; 65% / 60% | 37% / 84% ; 68% / 54% | 5% / 2% ; 35% / 24% | 28% / 69% / $55 ; 66% / 34% / $245 | 12% / 47% ; 29% / 34% | |
| ATLAS | 37% / 91% ; 79% / 42% | 38% / 90% ; 81% / 37% | 9% / 3% ; 60% / 45% | 24% / 76% / $55 ; 79% / 21% / $367 | 14% / 69% ; 42% / 32% | |
| IBX | 31% / 34% ; 39% / 27% | 35% / 37% ; 55% / 50% | 26% / 13% ; 29% / 17% | 61% / 34% / $103 ; 63% / 36% / $155 | 15% / 17% ; 27% / 26% | |
| COMBOA | 39% / 86% ; 36% / 89% | 36% / 89% ; 33% / 93% | 12% / 4% ; 10% / 2% | 30% / 70% / $73 ; 22% / 78% / $52 | 26% / 72% ; 18% / 82% | |
| PBIB | 10% / 20% ; 4% / 2% | 12% / 25% ; 20% / 32% | 4% / 1% ; 3% / 1% | 31% / 41% / $31 ; 40% / 39% / $47 | 5% / 13% ; 8% / 13% | |
| PBOD | 16% / 34% ; 6% / 27% | 16% / 31% ; 13% / 36% | 12% / 2% ; 5% / 1% | 40% / 45% / $45 ; 30% / 53% / $32 | 8% / 15% ; 8% / 16% | |
| ATLAS+IBX | 37% / 89% ; 77% / 42% | 39% / 89% ; 76% / 43% | 12% / 4% ; 64% / 47% | 28% / 72% / $73 ; 75% / 25% / $364 | 18% / 68% ; 49% / 36% | |
| LIT+IBX | 43% / 83% ; 67% / 57% | 46% / 80% ; 68% / 55% | 15% / 6% ; 50% / 34% | 40% / 59% / $99 ; 65% / 35% / $290 | 23% / 48% ; 44% / 38% | |

Reproduction check: the 4 passes re-run here give exactly s-gate-rescore's numbers (IBX B50 31% / 39%, B25 35% / 55%, F25 61% / 63%;
book A B50 39% / 37%; same seed, same loaders imported from rescore_w4.py).
Daily $ correlation (2021-10 -> 2026-12-17, $250 risk): LIT|ATLAS 0.15, LIT|IBX 0.01, ATLAS|IBX 0.04, the passes with the bots -0.02..0.07.

## CG-1 rule by rule (live bots)
| rule | live LIT | live ATLAS |
|---|---|---|
| periods (net > 0: 21-25, H1, Jul-Oct; all 2026 > 0) | ok: $2,348 / $13,174 / $6,580 / FRESH -$1,603; 2026 $18,151 | ok: $12,517 / $20,713 / $5,868 / FRESH $4,182; 2026 $30,763 |
| placebo side / time <= 0.05 (primary: stop + target + 15:55) | **FAIL** 0.254 / 0.070 | ok 0.010 / 0.005 |
| (sensitivity, live exit times, not gated) | 0.010 / 0.010 | 0.005 / 0.005 |
| DSR (n=1) >= 0.95 | ok 0.992 (annual Sharpe 0.94) | ok 0.998 (1.14) |
| ES net > 0 (ES 5m, 2025-04-14 -> 12-22) | **FAIL** -$5,202 (169 trades; 5m execution, stops x k 0.18) | **FAIL** -$1,040 (421 trades; atlas_es port k 0.28) |
| neighbours 2021-25 (stop range x0.8 / x1.25) | ok $2,674 / $2,559 | ok $13,855 / $17,786 |
| best month <= 40% | ok 20% | ok 13% |

ES by period: LIT 2025 Apr-Dec -$3,666, 2026 H1 -$3,200, Jul-Oct +$2,495, FRESH -$831. ATLAS -$257 / -$2,556 / +$2,177 / -$404.

## Red flags / honest limits
- **ES is a port, not the live bot**: there is no ES 1m file, so LIT runs at 5m execution on ES (live LIT uses 1m); point settings
  are scaled (LIT k 0.18 = ES/NQ ATR, ATLAS k 0.28 = the 2026-11-20 atlas_es port). ES was already rejected for LIT/ATLAS before
  (docs/TESTED_AND_REJECTED "E3 same edge, more markets"). ATLAS's ES fail is small (-$1,040 over 20 months) but it is a fail.
- **ATLAS neighbours** come from the member code (atlas_es route), which at the live stop range gives 2021-25 $18,928 vs the
  golden fills' $12,517 (MD 1m path / one-position differences); both neighbours are positive either way, below the route base.
  LIT's neighbour route at the live setting reproduces the live trades exactly (656 trades, same $ every period).
- The harness placebo cannot do BE / 15-minute check / trailing: its re-sim of the real trades nets LIT $5,185 vs live $20,499,
  ATLAS $18,832 vs $43,280. The test compares like with like (real side vs shuffles on the same simulator).
- MFFU sim rows carry no open loss (MAE) for any of the six (the sim's default), as s-gate-rescore did for the playbook passes.
- Both bots were tuned on 2026 data (LIT picked on 2026 Jan-Jun) and are live-selected; CG-1 calibration assumes a pre-registered
  rule. A 2026-only strength is what selection would also produce. The 2021-25 numbers are the out-of-sample check, and they are thin.

## Files / re-run (~5 min)
- `lit_runs.py nq|es`, `atlas_runs.py <NQ|ES> <k> <out>` -> runs/ (neighbours, ES, route checks).
- `run.py [--paths 4000 --placebo 200]` -> results.json (every number above); `table.py` prints the tables. Log: run_log.txt.
