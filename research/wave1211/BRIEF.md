# WAVE 1211: shared brief for every cloud session (read all of it, then do ONLY your lane)

Owner, 2026-12-10 21:15 ET (his words, trimmed): "Really improve our strategy, errors, fixes. Go through every single trade you take in
a year from both strategies, LIT and ATLAS. Backtest every trade, see why it lost. There's reasons to it, you're just not finding it.
Look deeper into LIT, deeper into EMAs, MACD, SNR, whatever. Start getting order flow ready, push it, we get it done tomorrow. Start
looking for a strategy that trades more and is not time specific (we trade 1-2 times a week, certain hours). Evals should be passed
in 7 to 10 days maximum, then payouts."

You are one of ~15 sessions running in parallel tonight. The lead (session_0157vZy9yroQd2RyVxNCbDwo) lands your branch.

## Hard rules (CLAUDE.md wins if anything here disagrees)
- Paper only. Never arm, never place orders, never touch live config. Never edit `live_model.json` / `live_model_lit.json`.
  Only lane `of-live` and lane `bot-errors` may touch bot code (engine/, server.py), and only on their own branch.
- Never edit `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table.
- Futures data only: `data/*.csv` (TradingView NQ1!/ES1! exports; they END 2026-12-03), NinjaTrader bars. Never Yahoo, never CFD.
  NQ 1-minute bars exist only for 2026; 5m / 15m / 1h / 1d go back to 2021. Order-flow tick days: branch `of-days`
  (research/orderflow/real_days, 53 days 2026-09-27..11-26); the PC holds a ~265-session tick year it never pushed (public repo).
- The Olympus repo is PUBLIC: commit code, summaries and BACKTEST-derived tables only. Never raw price/tick dumps, never the PC's
  live fills/trades, never account ids, names or emails.
- Strategy proof (no exceptions): pre-register every rule in `DESIGN.md` and commit it BEFORE you look at any result.
  LIT ideas: pick on 2026 Jan-Jun, check on 2026 Jul-Oct (and Oct 17-Dec 3 as extra forward). Everything else: BOTH 2026 halves
  AND 2021-25 (5m). Costs in (say which cost model; for ATLAS report BOTH the backtest cost and the measured +4.9 ticks/entry,
  research/aegis/AEGIS_SUMMARY.md item 4). Count every variant you tried and correct for it (placebo / random-pick p, or
  Bonferroni). An in-sample-only win is a REJECTION: say so plainly. Read `docs/TESTED_AND_REJECTED.md` FIRST and do not redo a
  rejected idea unless you state what is different.
- Report every candidate with: trades/week, win %, PF ($), net $, $/month, max DD $, and eval speed (median trading days to pass,
  pass % and fail % within 10 and 30 trading days) on a Builder 25K eval (+$1,500 target, $1,000 EOD trailing, docs/ACCOUNT_RULES.md)
  and a Builder 50K eval (+$3,000, $2,000). State the size used (micros MNQ $2/pt; 1 NQ = 10 micros).

## Where things are
LIT: `engine/lit.py`, `engine/lit_live.py`, `STRATEGY.md`, `tools/lit_losses.py live` (its trade list), research/lit/, research/aegis/.
ATLAS (3 members: London EMA pullback, MACD at a sweep, NY level reclaim): `engine/second.py`, `engine/account_b.py`, research/atlas*/.
Fleet / eval sims: research/aegis/fleet/fleet_sim.py, research/evalplan/sim.py, research/writeups/eval-game.md.
Order flow: engine/of_*.py, docs/OF_LANE.md, research/orderflow/, research/ofcont-2026-12-09/ (PC full-year verdict on 265 sessions,
2026-12-09: HC first-hour CVD continuation 96 trades PF 1.22 +$1,973 positive both halves; DF delta flip 69 PF 1.44 +$1,650 (+-);
drive-stack 78 PF 1.14 +$1,488 maxDD -$2,740; LF fade PF 0.77; IB/SG/OD/AC lose; VW 17 trades PF 2.1). The Sim practice lane
(engine/of_lane.py, graduation engine/of_grad.py: 30 Sim trades) reports on=0, n=0 since Nov 28: it has never traded.
Tests: `python tests/smoke.py` then only your own suites. Never run tests.test_win_scripts.

## Output (every lane)
- Folder `research/wave1211/<lane>/`: DESIGN.md (committed first), RESULT.md (top 6 lines = plain-words verdict with $), code,
  small json; `summary.json` = {"lane","verdict":"PASS|REJECT|PARTIAL|FIX","headline","usd_month","trades_week","pf","oos_ok",
  "proposal","needs_owner"}.
- Branch `day-w1211-<lane>`, pushed: `git push https://github.com/dcondax1-wq/Olympus HEAD:refs/heads/day-w1211-<lane>`.
  NEVER push `pc`. If the push is refused, call add_repo (owner dcondax1-wq, repo Olympus, access push) and retry once.
- Commit + push every hour or so, so the work survives a container restart.
- Commit trailers: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (no model id anywhere else).
- Budget: the owner's weekly usage is limited. No workflows, at most ONE helper subagent, scripts over reading big files, no browser
  suites unless you changed a page. Aim to finish in ~3-4 hours of work.
- When done: send_message to session `session_0157vZy9yroQd2RyVxNCbDwo`: branch, commit, 5 lines (verdict, $/month, PF,
  trades/week, out-of-sample ok?) and anything that needs the owner's yes. Then stop.

## Shared per-trade feature set (autopsy + filter lanes use the SAME column names so the lead can join them)
Per trade at the entry bar (no look-ahead: only bars closed before entry): `id, strat, member, entry_t (ET), side, entry, stop,
target, risk_pts, R, usd, mfe_R, mae_R, hit_1R_first (bool), bars_held, exit_kind (stop|target|time|be)`;
`ema{9,21,50,200}_{1m,5m,15m,1h}_side` (+1 price above / -1 below), `ema21_5m_slope, ema50_1h_slope`, `ema_stack_5m/1h`
(+1 bull stack, -1 bear, 0 mixed), `macd_hist_{5m,15m,1h}` (sign + value / ATR), `macd_div_5m` (bool), `rsi14_5m, rsi14_1h`,
`atr14_5m_pts, atr14_1d_pts, vix, vxn, adx14_5m`, `dist_{pdh,pdl,onh,onl,wkh,wkl,vwap,round100}_R` (signed, in R of this trade),
`room_to_next_level_R` (in the trade's direction), `htf_trend_1h, htf_trend_1d` (+1/-1/0), `prior_day_range_pts, gap_pts,
overnight_range_pts`, `es_nq_smt` (bool), `news_tier1_within_30m` (bool, data/econ_calendar.json), `dow, hour, session`
(asia|london|ny_am|ny_pm), `sweep_depth_pts`, `stop_vs_atr`, `with_trend` (side agrees with htf_trend_1h).

## Lanes
| lane | job |
|---|---|
| lit-autopsy | Every LIT trade 2025-12-01..2026-12-03 (live-parity backtest, 1m entries as live) + all 2026: ledger with the feature set, MFE/MAE, a one-line cause for EVERY loser (against HTF trend, into a level, chop/low ATR, news, stop inside noise, late entry, ...), the 20 biggest losers read bar by bar. Then pre-registered skip rules from the causes (pick Jan-Jun, check Jul-Oct + Oct17-Dec3). Also the same on 5m 2021-25. |
| atlas-ema | Same as lit-autopsy for ATLAS's London EMA pullback member: every trade 12 months + 2021-25, causes, pre-registered fixes. |
| atlas-macd | Same for ATLAS's MACD-at-a-sweep member (Dec 9 09:30 -$329 was one). |
| atlas-ny | Same for ATLAS's NY level reclaim member. |
| filters-trend | EMA / MACD / ADX / HTF-trend / regime filter families on ALL LIT + ATLAS trades (owner named EMAs and MACD): <= 24 pre-registered variants, both strategies, full protocol. |
| filters-levels | Support/resistance family: trading INTO a level vs with room (PDH/PDL, ONH/ONL, weekly, VWAP, round numbers, prior-day value area), break-and-retest confirmation, and target at the next liquidity instead of the fixed band. <= 24 variants. |
| exits | Trade management on all LIT + ATLAS trades: MFE/MAE study, losers that were +1R first, BE moves, partials, trailing, time stops, target band vs 8R bank. Current rule (one target, VIX band, banked at 8R) changes only with proof. |
| ml-meta | Meta-label every LIT + ATLAS trade from the feature set (logistic + gradient boosting, purged walk-forward, no look-ahead): does any model beat the base rate OUT of sample? Check TESTED_AND_REJECTED (an earlier LIT meta-label lane exists) and say what is new. |
| freq-a | NEW strategy, all hours, >= 5 trades/week: session-open drives (Asia 18:00/20:00, London 03:00, NY 09:30), N-bar range breaks, VWAP / band mean reversion, LIT-style sweeps of 15m/1h swing levels on 1m/5m at ANY hour. |
| freq-b | NEW strategy, all hours, >= 5 trades/week, the owner's tools: EMA ribbon pullbacks with 1h trend, MACD cross with HTF filter, S/R flip (break and retest), EMA + MACD + level confluence. |
| freq-c | MORE TRADES FROM WHAT WE HAVE: LIT without its time windows (all hours), ATLAS members at all hours, LIT at more levels, and the whole stack (LIT + 3 ATLAS + BLITZ + order-flow HC/DF) as one portfolio on one eval: trades/week, correlation, combined PF, eval days. |
| eval-speed | Pass in 7-10 trading days: simulate MFFU Builder 25K/50K and Rapid EOD rules (EOD trailing, open losses count, Rapid 30% best day + 4 min days) for each strategy and the freq-c stack under sizing plans (risk % of room, fixed $, anti-martingale, stop-at-target); find the plan with the most $ per month per eval fee ($63 / $43 25K, $91.80 50K; fail fast + rebuy counts). Today's approved eval sizing: two_week room_f 0.4 (owner) - propose only. |
| of-live | ORDER FLOW LIVE-READY BY FRIDAY 15:00 ET. (1) Find why the Sim practice lane never traded (og on=0 n=0 since Nov 28) and fix it so the PC's Friday 16:00-17:30 ET update starts it. (2) Build the "POSEIDON eval lane": the best full-year rule (HC; DF as second) on ONE eval account (research/evalplan/PLAN.md step 2: Zlarior 25K #2, $100 risk), OFF by default, armed only by the owner's own phrase, every MFFU rule (cross-account no-hedge lock with LIT/ATLAS on the same account, news, flat times), tests + rehearse. (3) A faster pre-registered graduation proposal than 30 Sim trades (time cost of the 30) and the Decide card text in research/wave1211/of-live/DECIDE_CARD.json (lead adds it). Bot code allowed on your branch; the lead red-teams it. |
| of-edge | ORDER FLOW EDGE: (1) frozen nightly PC test (like engine/of_cont_night.py) of the delta / CVD / absorption at every LIT and ATLAS backtest entry on the PC's 265-session tick year (do winners and losers differ?), tiny result block for the PC post (<= 90 B, ext, follow the budget notes in tools/pc_report.py); (2) <= 6 new pre-registered HC / DF continuation variants for the same nightly run; (3) in-sample smoke on the 53 cloud days. PC code on your branch only; the lead lands it in Friday's window so results come back Saturday. |
| bot-errors | ERRORS + FIXES: (1) the bot still sends orders to the never-bought Rapid #3 slot (phantom -$155, STATE 'Waiting' item 5): make the bot skip a slot NinjaTrader does not list, with tests; (2) the "Known red" test list in STATE.md: fix every non-bot red; (3) live vs backtest since Nov 1 with what the cloud has (data to Dec 3): every missed / extra / mismatched trade with its cause and $; bot fixes as patches + tests on your branch (lead red-teams). |
