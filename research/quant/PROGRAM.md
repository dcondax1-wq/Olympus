# The quant program (started 2026-12-20)

Owner 2026-12-20: "Your goal, in addition with ChatGPT, is to become a quant ... Find more than just lit and atlas ... It's not a
goal, it's a job." This page is the job description, the pipeline and the scoreboard. Paper only: research never changes the bots;
a survivor becomes a yes/no card and only the owner's yes changes live (protocol: `.claude/skills/strategy-test/SKILL.md`).

## Where we stand (honest)
- Proven edges: LIT (liquidity-sweep reversal) and ATLAS (London EMA pullback + MACD divergence at a sweep). Both made almost all
  their money in 2026; in 2021-25 conditions an eval passes about 1 time in 4 instead of 9 in 10
  (`research/handoff/2026-12-07/quant/FINAL_REPORT.md`).
- Already tested on NQ since October, all rejected: over 100 ideas (66 in the 12-07 round, 22 famous published strategies, 12
  pro-trader rules, factory and idea-mill batches, regime / order-flow / ML filters). Simple one-market NQ rules are mined out;
  `docs/TESTED_AND_REJECTED.md` is the list. Re-testing them wastes the owner's money.
- So the new ground is: the fresh data window (Oct 17-Dec 17, never used by any fit), event days, markets that do not move with
  the Nasdaq (needs one TradingView export), the money plan, and ChatGPT's sourced ideas.

## Pipeline (every idea, same way)
1. Intake: ChatGPT (Bridge Library "Quant research", `handoff/CHATGPT_QUANT_BRIEF.md`), the owner, the lanes, the finder rounds.
2. Check: `python tools/mnemosyne.py search <words>` + `docs/TESTED_AND_REJECTED.md`; already rejected = stop, say where.
3. Pre-register: the variants in `research/quant/<lane>/PREREG.md`, committed before any run; count every variant.
4. Test: futures data only, costs in ($1.90 / micro round trip + 1 tick every fill), four periods (2021-10..2025-12, 2026 Jan-Jun,
   Jul 1-Oct 16, fresh Oct 17-Dec 17), placebo (random side, random time), deflated Sharpe, eval pass odds and days at the real
   prices (Builder 50K $91.80, 25K $63 / $43).
5. Verdict: survivor = net > 0 and PF >= 1.15 in every period, both placebo p < 0.05, DSR >= 0.95, 2-4 trades/week -> yes/no card.
   Otherwise a dated line in `docs/TESTED_AND_REJECTED.md` + a write-up in `research/writeups/`.
6. Owner yes -> live change protocol (both live_model files, lit_losses, model_versions, test_lit_live, ninjatrader selftest),
   never 01:50-16:00 ET.

## Lanes (cloud helpers, research only)
| Lane (branch) | Question | Started |
|---|---|---|
| day-1220-quant-edge | Does the edge still hold on fresh data? Why 2026? An alarm on the bots' own results that says fast when the edge dies | 12-20 |
| day-1220-quant-events | LIT / ATLAS on CPI, jobs, FOMC days vs normal days (the queued "event test") + up to 4 new event strategies | 12-20 |
| day-1220-quant-markets | Gold, crude, 10-year, euro, Russell, Dow: contract table, importer, harness, pre-registered tests, the export ask | 12-20 |
| day-1220-quant-money | January money plan: Monte Carlo of today's accounts vs +1/+2/+3 evals, 2026 vs 2021-25 conditions, worst case in $ | 12-20 |

## ChatGPT pairing
- ChatGPT FINDS and DOCUMENTS ideas with sources (it does not backtest): the brief lists our data, the rules, everything already
  rejected and the exact answer format, so its ideas arrive testable and new.
- The owner copies a job from the Bridge page (Library, "Quant research": new ideas / other markets / event days) or the brief,
  pastes it into ChatGPT, then pastes ChatGPT's answer to Claude (or ChatGPT saves it as `handoff/inbox/<job id>/IDEAS.md`).
- Claude screens every idea (step 2), runs the new ones through the pipeline and reports: survivors as yes/no cards, the rest as
  rejected lines, each with $.

## Scoreboard
| Date | Ideas in | Already tested | Run | Survivors | Live changes |
|---|---|---|---|---|---|
| 2026-12-20 | 4 lanes started | - | - | - | none |
| 2026-12-20 pm | 4 lanes done | events rechecked on a complete calendar | 8 bot variants + 4 event rules (events), 1 ES trial of 43 pre-registered (markets), 7 money plans (money), alarm designs (edge) | 0 | none |
| 2026-12-20 late | levels lane done | back-adjusted VIX band (lead finding 12-20) | 5 pre-registered variants (LIT/ATLAS true band, true band + 5m) | 0 | none (nightly LIT refresh parity fixed) |
| 2026-12-21 night | quant study (night-1221-quantstudy): data audit, 20 signals x next-day direction / range, 5 new families, 40 bot filters | F1-F5 checked against the rejected list first (GEX gates, ES lead-lag, COT, regime sizing skipped) | 5 strategies + 1 post-hoc + 40 filters | 0 (1 paper lead: F7 VIX1D/VIX overnight long, PF 1.50 / 1.98 / 3.58 / 1.23, p 0.005, 1-2 trades/wk) | none |
| 2026-12-21 night | beyond-NQ (night-1221-beyond): F7 out of market, LIT/ATLAS on ES, 12 structural flows, other-markets runner | TOM / OpEx / quarter / pre-holiday / Sunday-fade skipped on NQ (only on ES) | 17 + 1 post-hoc | 0 (F7 works on ES too: PF 4.76 / 1.68 / 5.71 / 1.24, p 0.005, but same nights as NQ 0.94; turn of month lead PF 1.29-2.55 NQ, DSR 0.68) | none |
| 2026-12-21 | F7 paper track ON (day-1221-f7track): `tools/f7_paper.py` runs in the nightly, ledger `research/quant/f7_paper/ledger.json` from trading day 2026-12-22 (same rules as f7_overnight.py, 1 MNQ + $250-risk $, costs in, no orders) | - | - | - | none |

### What the 12-21 beyond-NQ lane taught
- F7 (VIX1D/VIX overnight long) works unchanged on ES, but ES and NQ nights move 0.94 together: it confirms the signal, it is
  not a second edge. Its use on ES is size: the 2026 stop is ~$277 a MES vs ~$587 a MNQ (F7 fits a $250 budget only on MES).
- ES copies of LIT / ATLAS lose or earn ~$0; NQ+ES on one 50K lowers the pass odds. Turn of month is the only calendar flow with
  life (paper lead with F7: `research/quant/beyond1221/cards/FEAR_CALENDAR_LEAD.md`). New markets: one export list + one runner
  (`research/quant/beyond1221/EXPORTS.md`, `run_markets.py`). `research/quant/beyond1221/RESULT.md`.

### What the 12-21 quant study taught
- Of 20 daily series, only VIX1D / VIX predicts next-day NQ DIRECTION (IC +0.11, all periods +, Holm 0.04), and only overnight
  (17:00 -> 09:30). 13 series predict next-day RANGE (term structure, VVIX, GEX, prior move): sizing info, not direction.
- No signal separates LIT / ATLAS winners from losers in all spans: don't gate the bots on market gauges.
- data/pc_days (order flow) is PC-only: order-flow strategy tests must run on the PC or need those days exported.
  `research/quant/study1221/RESULT.md`.

### What the 12-20 lanes taught (facts for every future test)
- data/NQ_*.csv are additively back-adjusted to the newest contract (data/NQ_rolls.json). Anything that scales with the
  price level (the VIX band = VIX x price, % moves) must use the true level: `tools/quant/true_levels.py`. Fixing it does NOT
  rescue 2021-25 (LIT -$3,373 PF 0.97; ATLAS +$22,876 PF 1.12, DD $12.5k). `research/quant/levels/RESULT.md`.
- LIT's 2026 edge needs the 1-minute bars: on 5-minute bars alone its Jan-Jun drops from +$32,285 to +$5,290. 2021-25 has no 1m
  bars, so "LIT loses in 2021-25" was a test of a 5m bot, not the live one (ATLAS is like for like). `research/quant/edge/RESULT.md`.
- Fresh window Oct 17-Dec 17 (never used to fit): LIT 12 trades, 0 real winners, -$1,490 at $800 risk; ATLAS +$5,231 at $250 a trade.
  Bad luck that deep happens about 1 time in 70 if LIT still trades like 2026. The own-results alarm (`tools/quant/edge_alarm.py`,
  edge_health "own_alarm") needs ~18 more LIT trades to call it. Warning only; pausing LIT in a slump was rejected 12-15.
- What lines up with 2026: daily range in POINTS (265 -> 438) and the overnight share of the day's range (58% -> 68%). Not VIX,
  not 0DTE, not sweep-reversal rates, not costs.
- Money (Jul-Oct-like market): today's 3 accounts make about $1,100 in January, $5,200 Jan-Mar. More evals add nothing (MFFU's
  funded seats are full). Saving the 2 Rapids is worth about +$2,300 Jan-Mar. `research/quant/money/JANUARY.md`.
- Other markets: pipeline built (gold, crude, euro, small caps, Dow; `tools/quant/markets_run.py all`), waiting on the TradingView
  exports (`research/quant/markets/EXPORT_HOWTO.md`). LIT on ES rejected a third time (-$1,056 per MES over 20 months).
