# s-live-cg1: pre-registration (wave 4, night 12-23, BACKLOG_W4 row 25). Written and committed BEFORE any number of the live bots under CG-1 was computed.

Research only. Nothing in engine/, live_model*.json, second_model.json, server.py is edited; nothing armed, no orders.
Goal: score the LIVE bots (LIT = Zlarior, ATLAS) under the same calibrated gate CG-1 and the same MFFU sim as tonight's 4 CG-1
passes (s-gate-rescore RESULT.md: s-combo book A, s-ibext, PB IB_EXT 12-14, PB OPEN_DRIVE_A flat VIX), on one table.

## Gate
CG-1 exactly as research/foundry/s-gatecheck/GATE_PREREG.md (commit 0a82588d). `cg1()` is imported from
night-1223-s-gatecheck `research/foundry/s-gatecheck/rescore.py` (ref 1d262ca3, extracted with git archive, as
s-gate-rescore/rescore_w4.py does). Not re-written. Inputs are built in the foundry results.json shape cg1 reads (periods,
placebo_p_side / placebo_p_time, dsr_detail, es.net_all, neighbours[].net_2021_25, month_share_max); no adapter needed.

## Trades (fixed now)
- **LIT**: research/discretion/d-risk/trades.csv.gz rows bot = lit (live_model.json "lit" re-run by d-risk regen.py, 656 trades,
  2021-10-19 -> 2026-12-21; `usd` = $ per micro, costs in). Signals for the placebo (stop / target prices) = d-risk regen_lit.json
  (same run, joined on entry_t).
- **ATLAS**: d-risk trades.csv.gz rows bot = atlas (golden fills tools/atlas_fills.units + the twin after 10-26), with d-risk's own
  ATLAS_GAP 2026-10-14..10-25 dropped exactly as d-risk run.py does. Placebo signals = d-risk regen_atlas.json (engine twin,
  one-position rule applied), joined on entry_t.
- **$**: $250 risk a trade: micros q = max(1, floor(250 / (stop pts x $2))), $ = usd per micro x q (size follows the stop).
- **Periods**: 2021-10..2025-12, 2026 H1, 2026 Jul 1-Oct 16, FRESH Oct 17-Dec 22 (as the brief; the 4 passes used Oct 17-Dec 17:
  the Dec 17 cut is also shown). CG-1 period rule: first three net > 0 and all 2026 net > 0.

## The six CG-1 inputs, how each is measured (fixed now)
1. Periods: from the trades above.
2. Placebo: tools/quant/harness.placebo, 200 shuffles, seed 7, modes "direction" (random side) and "time" (same time of day, random
   day +-20). Signal = time = live entry_t, side = live dir, stop = live stop price, target = live target price (none if the trade
   had none), flat 15:55 ET (eod_mod 955 = LIT flat_mod and the members' flat). PRIMARY (gated) = stop + target + 15:55 flat only:
   the same mechanical exit for the real side and every shuffle (no live exit timing, which would leak the real path into the
   shuffles' exits). SENSITIVITY (shown, not gated): also exit at the live exit time (exit_time). The harness re-simulates the real
   trades too; its net is shown next to the live net (it cannot do BE / 15-minute check / trailing, so it will differ).
3. Sharpe: daily $ at $250 risk on every s-prop calendar session 2021-10-18 -> 2026-12-22 (zero days included), harness
   deflated_sharpe(n = 1) -> dsr_detail (sr_daily, T, skew, kurt) -> cg1's exact DSR(n=1) >= 0.95.
4. ES: the bot on ES 5m bars (data/ES_5m.csv, 2025-04-14 -> 2026-12-22), MES $5 / pt, $1.90 a micro, $250 risk; es.net_all = net
   over all of it.
   - LIT: engine/lit_markets.py route (tools/other_markets.run_market, as LIT on other markets is run), with an ES spec made here
     (tick 0.25, $5 / pt, comm 1.90, VIX band, HMUZ), k = other_markets.k_ratio (ES / NQ median 5m ATR, 2026 H1), variant "main".
     There is no ES 1m file, so tf is forced to 5m (as other_markets does): this is LIT's rules at 5m execution, not the 1m live path.
   - ATLAS: tools/atlas_es.py members() logic (the 2026-11-20 ES port, k = 0.28, BE offset 0.75), copied here only to extend the
     span end to 2026-12-22 and to take a stop-range k; one-position rule across members (as livegap.atlas_twin).
   - If a bot cannot be run on ES, es = missing = CG-1 ES fail.
5. Neighbours (main parameter = the stop range: the risk-defining setting; one down / one up, the repo's own pre-registered
   neighbour pair for LIT on other markets, engine/lit_markets.variants "stop08" / "stop125"):
   - LIT: min_stop / max_stop 8 / 80 pts x 0.8 (6.4 / 64) and x 1.25 (10 / 100), every other live param unchanged (tools/lit_final.run).
   - ATLAS: every member's stop range x 0.8 and x 1.25 (EMA / MD 6-80, SR key max 80, SR outcome range 6-120), via the atlas_es
     member code on NQ, nothing else changed, one-position rule.
   - Rule: both neighbours net > 0 over 2021-10..2025-12 at $250 risk.
6. Month: best calendar month net / total net over 2021-10 -> 2026-12-22 <= 40%.

## MFFU (night-1223-s-funded corrected sim, ref 697d789b, exactly as s-gate-rescore/rescore_w4.mffu_odds)
P0 plain policy, 4,000 block-bootstrap paths, seed 7, pools "all days" and "2026 days". Accounts: Builder 50K (B50, $500 a trade),
Builder 25K (B25, $250), Rapid 25K (R25, the chain's own risk), funded Builder 25K from $0 (F25), and funded 25K from TODAY's
state (s-funded NOW: balance $429.18, floor -$117.04, peak $882.96, best day $676.10; January's 18 sessions, funded.now_cell logic).
Rows = r (usd per micro / (stop x $2)), stop pts, exit minute; MAE: none stored in d-risk -> the sim's own default (as the
playbook passes). Run for LIT, ATLAS AND re-run for the 4 passes (same loaders as rescore_w4: playbook_rows, ibext_rows,
combo_rows) so R25 and the NOW column exist for all six. The 4 passes' CG-1 verdicts are read from s-gate-rescore/rescore.json
(not re-scored).

## Pairings (pre-registered, exactly two)
- **ATLAS + IBX** and **LIT + IBX** on the same account: the two trade lists merged into one stream (each trade at the account's
  risk, the sim's sizing), through the same MFFU accounts/paths. Reported: daily $ correlation (at $250, all days with either
  trading, zeros filled), payout odds, blow-up-before-payout odds, owner $/month, next to each bot alone.
- No other pairing is run.

## What will be reported
One table: strategy | CG-1 pass/fail + failing rules | $/month per period | max DD | trades/week | funded first-payout odds
(F25 from $0 and from today's $429) | B50 / B25 pass odds; plus the pairing lines. Variants counted here: 2 bots x (main + 2
neighbours + ES) = 8 runs, 2 pairings. Any fail is reported as a fail; a live bot failing CG-1 is "not proven by this gate",
not an instruction to change anything live (CLAUDE.md proof rules apply to any live change).
