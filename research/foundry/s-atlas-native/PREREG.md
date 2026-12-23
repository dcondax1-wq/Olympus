# s-atlas-native (wave 5, 12-23): each ATLAS member managed the way its practitioners trade it. PRE-REGISTERED, no run yet.

Research only. engine/, server.py, live_model*.json, second_model.json, config/ are read only. Nothing armed, no orders.

## Question
ATLAS runs three members (EMA trend pullback, MACD divergence at a sweep, S/R sweep-and-reclaim) with one house template
(stop beyond the sweep, VIX-band or 2R target, BE at 1R for EMA, 15-minute check for MACD and S/R, flat 15:55, $ risk sizing).
Does each member do better with the management its own practitioners use? **Entries are unchanged; only exits / sizing differ.**

## Entries (fixed)
The member route at the live setting, `research/foundry/s-live-cg1/runs/atlas_NQ_1.0.json` (EMA 656, SR 383, MD 400 trades,
2021-10 -> 2026-12-22; entry time, side, fill price, stop, template target). Same route = the stop x0.8 / x1.25 neighbour files
and the ES port (`atlas_ES_1.0.json`, MES $5/pt). Book = all members, one position at a time (s-live-cg1 `one_position`), applied
AFTER the re-sim, for template and native alike. Reference: the golden live ATLAS fills (s-live-cg1 `periods`).

## Simulator (one for every arm; template arm is the like-for-like baseline)
- Bars: MD walks 1m bars where data/NQ_1m.csv has them (2026), else 5m; EMA and S/R walk 5m (as the live member code).
- Indicators from closed 5m bars only (ATR14 Wilder, EMA21/22/26 of 5m close, MACD 12/26/9, 15m EMA21/50); trailing / indicator
  exits are decided at a 5m close and fill at the next bar open - 1 tick. Stop and target in the same bar = stop first.
- Costs: $1.90 per micro round trip; +1 tick on stop / BE / trail / signal / time / flat exits; targets fill at the limit.
- Size: micros = max(1, floor($250 / (stop pts x $2))) (live rule: size follows the stop). Partials split the position in two
  equal halves (fractional micros allowed in the $ math; noted as a limit).
- Template arm re-implements second_md.sim_one / second_sr._walk / second_ema rules. Replication check: template book vs the
  s-live-cg1 route check (2021-25 $18,928 / H1 $21,326 / Jul-Oct $4,884 / fresh $5,000). Report the gap, do not tune.

## Native arms (sources in RESULT.md; rules fixed here)
| member | A (native) | B (one variant) |
|---|---|---|
| EMA pullback (Raschke Holy Grail, LeBeau chandelier, Grimes partials) | half at the pre-pullback high (max high of the 24 closed 5m bars before entry; floor 1R); runner: chandelier = highest high since entry - 3 x ATR14(5m) (never loosens), stop to entry + 1.25 pts (template BE offset) after the half fills; runner out on a 15m close with 15m EMA21 < EMA50 (trend gone); no fixed target; flat 15:55 | no partial, no target, no BE: all out on the first 5m close below the 5m EMA21 (above for shorts) (Raschke EMA trail); flat 15:55 |
| MACD divergence (Elder value zone / channel, Appel) | half at the 5m EMA26 (value; floor 1R); rest at the channel EMA22 +/- 2.5 x ATR22(5m) (level from the last closed 5m bar; floor = the half's level); runner stop to entry + 1.25 after the half; 15-minute check kept; flat 15:55 | one exit: first 5m close where the MACD histogram is back through zero against the trade (momentum gone); 15-minute check kept; no target; flat 15:55 |
| S/R reclaim (Dalton failed auction, Grimes failure test) | range = the session's high/low from 18:00 ET to the entry bar; half at its midpoint (floor 1R), rest at its opposite extreme (if <= the half's level: all at the half); runner stop to entry + 1.25 after the half; 15-minute check kept; flat 15:55 | no partial: all at the opposite extreme of that range (floor 1.5R), no BE, 15-minute check kept; flat 15:55 |

Sizing stays fixed-fractional on the structural stop in every arm (Tharp / Elder 2%: the practitioner consensus = today's rule).
Sit-out rules are NOT re-tested (d-skip 12-23 ran 16 of them, 0 pass). Not re-tested as-is (TESTED_AND_REJECTED): 1R scalp,
profit locks, a plain 2nd target, trend filters, regime sizing. The arms above differ: structure-based partial + runner / momentum
or indicator exits, never a fixed-R lock.

Books: NATIVE-A (all A), NATIVE-B (all B), and BEST-MIX = per member the arm with the higher 2026 H1 net (picked on H1 only,
checked on Jul-Oct, 2021-25, fresh). Max 2 arms per member + 3 books.

## Verdict rules
1. CG-1 (`research/foundry/s-gatecheck/rescore.py` cg1(), imported, not re-written): periods, placebo side + time (own simulator,
   200 shuffles each, seed 7: side = random side, same stop / target pts; time = random 5m bar open of the same day inside the
   member's window (EMA 03:00-09:25, MD 02:00-04:55 + 09:30-10:55, SR 09:30-11:55), same stop / template target pts, the arm's
   management), DSR n=1 on daily $, ES (ES port entries, arm management, MES), neighbours (stop x0.8 / x1.25 entries, arm
   management, 2021-25 net > 0), best month <= 40%.
2. CLAUDE.md live rule: arm better than the TEMPLATE arm (same entries, same sim) in net $ in 2026 H1 AND Jul 1-Oct 16 AND 2021-25.
   Fresh Oct 17-Dec 22 shown, not judged alone.
3. MFFU: research/foundry/s-prop/mffu_sim.py, run_chain on B50 ($500/trade), B25 / R25 ($250), funded 25K from $0;
   eval pass %, median days, first payout %, blown before payout, all days and 2026 days, 2,000 paths, seed 7.
Anything passing 2 (all 3 periods) = a yes/no card proposal in RESULT.md, never a live change. Fails -> dated lines in
docs/TESTED_AND_REJECTED.md.
