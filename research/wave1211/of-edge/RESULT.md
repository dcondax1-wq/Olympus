# of-edge RESULT (wave1211, 2026-12-10/11): PC test BUILT + TESTED; verdict comes from the PC on Saturday
Verdict: PARTIAL. The full-year order-flow test is ready for Friday's PC window; no money claim yet (the year is only on the PC).
In-sample smoke (53 cloud days, 19 LIT/ATLAS entries): entries where the Globex-session CVD was WITH the trade lost (-0.70R, -$361 per micro, 5 trades)
vs AGAINST it won (+2.20R, +$3,262, 14 trades) - fits LIT/ATLAS being reversal trades, but 19 trades is noise until the PC's ~300 entries answer.
Best continuation variant in-sample: HO (HC + overnight flow agrees) 7 trades PF 3.07 +$877 per micro (+$432/month) - also noise-sized.
Nothing changes live. Next: the lead lands branch day-w1211-of-edge in Friday's 16:00-17:30 ET window; the PC's "ofe" line answers Saturday.

Paper research only. Pre-registered in `DESIGN.md` (commit 3cf1f1061, with the frozen ledger) BEFORE any feature was computed.

## What was built (PC side, branch `day-w1211-of-edge`)

| file | what |
|---|---|
| `research/wave1211/of-edge/entries.json` | frozen ledger: 324 LIT (140) + ATLAS (184: EMA 87, MD 48, SR 49) backtest entries 2025-11-01..2026-10-16 (no prices; sha256 frozen) |
| `engine/of_edge.py` | pure, sha256-frozen: 6 order-flow features at each entry (D1, D6, GS, AB, LL, EF) + 6 HC/DF variants (HS, HT, HO, H2, DH, HE) + frozen verdicts |
| `engine/of_edge_night.py` | the PC runner: tick autopilot only, outside 09:25-16:10 ET, <= 150 s a kick / 360 s a night, cached per day file, own `logs/orderflow/ofedge_{result,tiny,state,cache}.json`, `LE_OFEDGE=0` off, never raises |
| `engine/tickrec.py` | one try/except hook right after of_cont (same budget rule: ends 15 min before 02:00 ET) |
| `tools/pc_report.py` | ext block `ofe` (<= 90 B) read as plain JSON; new `EXT_TAIL` puts it after EVERY other ext block (it can never push out hd/bf/glog/bx/upd; when cut it rides the rotating part); its progress "p" is not news (no extra ntfy posts) |
| `tests/test_of_edge.py` | 35/35, in area `pc` (no look-ahead, frozen shas, CRLF, resume after a timed-out kick, cached == direct, tiny <= 90 B, safety imports) |

Reading the PC line (Saturday): `"ofe":{"n":<oos entries>,"e":"D1,D6,GS,AB,LL,EF","v":"HS,HT,HO,H2,DH,HE"}`; `e` = mean R of YES minus NO in
hundredths of R, `*` = LEAD (Holm p < 0.05, same sign in both halves and in LIT and ATLAS); `v` = P/F/W + out-of-sample trades + "/" + PF x 100.

## In-sample smoke (53 cloud days 2026-09-27..11-26, 44 RTH sessions) - NOT A VERDICT

Per micro MNQ ($2/pt), $2.90 a trade, 1 NQ = 10x. Variants: 2R target (HE: 15:55 close).

| rule | trades | /week | PF | net $ | $/month | max DD | win | mean R |
|---|---|---|---|---|---|---|---|---|
| HC base (frozen of_candidates) | 16 | 1.82 | 2.93 | +2,098 | +1,033 | -292 | 56% | +0.39 |
| HS HC + breadth >= 8/12 | 3 | 0.34 | 5.55 | +769 | +379 | -169 | 67% | +0.51 |
| HT HC tight stop | 17 | 1.93 | 1.27 | +327 | +161 | -338 | 35% | -0.06 |
| HO HC + overnight flow | 7 | 0.80 | 3.07 | +877 | +432 | -292 | 71% | +0.48 |
| H2 second hour | 6 | 0.68 | 0.56 | -253 | -125 | -383 | 33% | -0.28 |
| DF base | 11 | 1.25 | 2.08 | +681 | +335 | -392 | 55% | +0.61 |
| DH DF with first-hour flow | 0 | 0 | - | 0 | 0 | 0 | - | - |
| HE HC no target | 16 | 1.82 | 2.18 | +1,280 | +630 | -326 | 56% | +0.16 |

Order flow at the 19 ledger entries inside the window (LIT 10, ATLAS 9; R = backtest points / risk):

| feature | YES n, mean R, $ | NO n, mean R, $ | diff R | p (Holm) |
|---|---|---|---|---|
| D1 last bar delta with trade | 14, +0.79, +$1,267 | 5, +3.26, +$1,633 | -2.47 | 0.027 (0.135) |
| D6 last 30 min delta with trade | 11, +1.34, +$1,528 | 8, +1.57, +$1,372 | -0.23 | 0.82 (1.0) |
| GS Globex CVD with trade | 5, -0.70, -$361 | 14, +2.20, +$3,262 | -2.89 | 0.006 (0.036) |
| AB absorption | 4, +2.01, +$644 | 15, +1.28, +$2,257 | +0.73 | 0.54 (1.0) |
| LL large lots with trade | 4, -0.03, +$72 | 15, +1.83, +$2,829 | -1.85 | 0.13 (0.54) |
| EF heavy volume into entry | 8, +1.28, +$1,316 | 11, +1.55, +$1,585 | -0.27 | 0.80 (1.0) |

Plain words: on these 19 trades, flow WITH the trade at entry was worse, not better (LIT and ATLAS are fade/reversal entries:
the winners came when the session's aggressors were still on the other side). GS would pass Holm here, but 5 vs 14 trades on days
that were already used to find every earlier order-flow lead = no evidence. The PC's ~300 out-of-sample entries decide.

## Eval speed / money

No candidate yet, so no eval-speed run (Builder 25K / 50K): that runs only if the PC shows a LEAD or a PASS. A LEAD would be a
skip rule for LIT/ATLAS (forward test first); a PASS variant would be a paper lead for the quant bar (Holm / placebo / DSR).

## Limits (honest)

- The ledger ends 2026-10-16 (the stored research backtests); Oct 17-Dec 3 entries are not in it. ~265 PC sessions overlap ~11 months of entries.
- No 2021-25 check is possible for order flow (no tick data before the PC's year); halves are 2026 Jan-Jun vs Jul-Oct.
- R is the backtest's gross points / risk; $ per micro uses $2.90 a trade (of_candidates cost). ATLAS's measured +4.9 ticks/entry is
  not applied (it shifts both YES and NO sides alike; it matters only for a money claim, which this is not).
- `tests.test_module_map` has 2 reds on base already (argus, chronos_hook, depthstream, halfday_guard, listener_guard untagged), not from this lane.
