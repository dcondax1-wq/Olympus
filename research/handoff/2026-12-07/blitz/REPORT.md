BLITZ: sound graduation gate g3 (default), full-history replay says do not graduate, 0-trade days explained

Paper / tracker only: nothing armed, no live file, no order path, no size changed. BLITZ stays hidden + PAPER (Sim101).

VERDICT (research/handoff/2026-12-07/blitz/replay.py -> replay.json, today's rule, 1 micro, costs in):
  2026 Jan-Jun  221 trades 8.6/wk PF 1.74 (+1 tick 1.71, 90% low 1.11) +$939/month  max DD -$1,171
  2026 Jul-Dec3 176 trades 7.9/wk PF 1.36 (+1 tick 1.34, 90% low 0.98) +$557/month  max DD -$1,254
  2021-25 (5m) 1,869 trades 8.7/wk PF 1.05 (+1 tick 1.02, 90% low 0.92) +$58/month max DD -$3,788; 2024 -$104/month
  Fails the proof protocol (2021-25). Fit at 1 micro: 3-month chance to hit a 25K's $1,000 max loss 7% / 44% / 28%;
  a 50K's $2,000 0.1% / 5% / 1.4%: only a 50K fits. Proposal: stop BLITZ as a pillar (owner yes/no).
  Parity: engine/blitz.backtest 397 = tools/scalp_na_lib 397 trades on the 2026 1m bars.

WHY 0 PAPER TRADES: not blocked. Signed status posts: bzl on, Sim101, 0 forward, 0 refused. The rule's day filter skipped
Dec 1/2/3/4 (0.50/0.69/0.47/0.77 < 0.8); the backtest also has 0 trades; last model trade Nov 20.
Fix: bzl now carries pr (today's filter ratio), m (model trades today), age (min since the lane ran), bt (0 = backtest
says no), and the neutral LAB line says "quiet day: rule sits out" / "N model trades missed" / "lane silent N min".

GATE: g1 (40 trades, re-checked every trade) graduates no-edge 21%, the 2021-25 edge 28%; g2 no-edge 14%.
g3 (engine/blitz_grad.verdict_g3): looks only at 80 and 160; edge = day-block bootstrap PF lower bound on R after +1 tick > 1
(alpha 2.5% a look) + PF >= 1.20 + mean >= +0.08R; account = 95% drawdown at 1 micro fits 80% of grad_mll; forward =
backtest (>= 90% of model trades filled, |R diff| <= 0.10, not 2 SE under the 2026 mean); proof protocol (BACKTEST_PROOF,
fails today); slippage <= 2 ticks. A passing edge with any other check failing is held, never graduated.
Replay (500 runs): no edge 1.6%, 2021-25 edge 4.4%, 2026 edge 36% on a 50K (2% on a 25K: drawdown does not fit).
g1 / g2 stay selectable (grad_rule); tools/blitz_ladder.GATE untouched.

Tests: new tests/test_blitz_grad_g3 25/25 (area pc); test_blitz_grad_g2 27/27, test_blitz_lane 84/84,
test_public_lane_label 28/28 (pinned to grad_rule g1 where they test the old rule); smoke 11/11 (after sparse
fixes); run_area pc: its failures (me_hub, tg_pretty, handsfree, gh_publish, ...) are identical on the base commit;
test_no_blitz_public: same 1 pre-existing failure (nq/x-*.js count) as base, not worse.
REPORT.md not written (helper write of report files refused by the harness); this message is the report.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_0157vZy9yroQd2RyVxNCbDwo

