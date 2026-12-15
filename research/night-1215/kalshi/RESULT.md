# Kalshi: the truth tonight, reliability, and the forward checks (night-1215-kalshi, 2026-12-15)

Paper only. Public Kalshi data only (no key, no account, no orders). Nothing live was touched.

## 1. What the Kalshi bot is today

| Piece | Where it runs | Status | Evidence |
|---|---|---|---|
| K8 clock bets (gold DOWN 05:15, gold UP 16:45, silver UP 16:45; $2.50; $55 stops) `engine/kalshi_clock.py` | owner's PC (paper loop via `tools/pc_report.py`) | Implemented, Tested, Deployed; **Unverified since Dec 6** (last PC Kalshi card: 26 bets, 65% won, +$16.62) | STATE.md; no PC Kalshi data reaches the cloud |
| Live switch + phone page `engine/kalshi_live.py`, `engine/kalshi_web.py` | PC, Tailscale only | Implemented, Tested (83/83); **Blocked: never armed** (no API key on the PC, phrase never typed) | docs/KALSHI.md |
| Cloud paper runner `tools/kalshi_cloud.py` | scheduled cloud jobs kalshi-am 04:58 ET + kalshi-pm 15:50 ET (runner session), weekdays | Implemented, Tested (58/58), Deployed, **Operational**: Dec 10-14 every window has a row, every bet settled (0 gaps, health check below) | research/kalshi_cloud/ledger.json; both jobs last fired Dec 14, succeeded |
| NEW: health + incident log `tools/kalshi_health.py` | runs at the end of every cloud `--run` | Implemented, Tested (32/32); deploys when this branch lands | this branch |
| Weekly re-test `engine/kalshi_adapt.py` (may only shrink a leg) | PC, weekends | Implemented, Tested (52/52); Unverified (PC side) | |
| Edge-health feed `tools/kalshi_k8_feed.py` -> `tools/web_public/kalshi/k8.json` | manual only | **Stale: data stops at Nov 20** (no job runs it) | k8.json "through": "2026-11-20" |
| Old crypto bot (Oracle VM, `tools/kalshi_kit/`) | VM | Retired / paused. Real money record: 1,836 bets, -$62.8 (Nov 4 feed); balance was $55.81 | docs/KALSHI_STOP_LIST.md |
| Cloud GitHub workflows (kalshicity etc.) | GitHub Actions | **Blocked**: repo default branch is `main`, so they never ran (owner/repo call, known since 12-10) | STATE.md |

Track record (all paper unless said):

| Record | Bets | Won | Net |
|---|---|---|---|
| Real money, old crypto bot (retired) | 1,836 | - | **-$62.80** |
| Real money, K8 | 0 | - | $0 (never armed) |
| PC paper K8 (Nov 19 - Dec 6) | 26 | 65% | +$16.62 |
| Cloud paper K8 live legs (Dec 10 - 14) | 8 | 75% | +$5.99 |
| Public-tape forward K8 live set (Nov 19 - Dec 14, never seen when the rule was set) | 50 | 64% | **+$26.56** |

## 2. Reliability work (done, tested)

- **Gap detection**: `tools/kalshi_health.py` checks the cloud ledger against the calendar the runner must follow (weekdays, the
  PC's holiday skips). A window with no row = `missed` (high); runner late = `late`; Kalshi silent = `nodata`; a bet open > 1 h
  = `unsettled` (high if Kalshi never gives a result).
- **Incident log**: `research/kalshi_cloud/incidents.json`, append-only, each incident open -> resolved (or reopened), merged across
  sessions (pc's copy is pulled before a run and committed with the ledger). A missed window gets a public-tape estimate of what
  the bet would have won or lost, so a hole has a $ figure.
- **Retries**: every public read in the cloud runner retries 429 / 5xx / network errors twice (0.5 s, 1.5 s; fits the 10-45 s
  entry slot); a 404 is final at once.
- Wired: every `kalshi_cloud.py --run` ends with the health pass (never fails the run). Tests: `tests/test_kalshi_health.py`
  32/32, `tests/test_kalshi_cloud.py` 58/58, kalshi area 929 passed / 3 red that were red before (fastapi missing here,
  restyle-owned pages).
- Tonight's health: **0 incidents** (Dec 10 pm - Dec 14 pm complete).

## 3. Strategy research (pre-registered in PREREG.md, committed before any data was pulled)

Earlier teams (A, B, C, K1-K8, rewards, red teams) already tested the documented event-contract edges, fees in: calibration /
favourite-longshot, fair value from public data (weather, index, econ, Fed), cross-market ladders, time decay, market making,
copying Polymarket. All failed except K8. So tonight checked only rules that were written down earlier, on data that did not
exist then.

| Check | Rule (written earlier, unchanged) | Unseen data | Result | Verdict |
|---|---|---|---|---|
| **F1 K8 clock bets** (the armed set) | gold DOWN 05:15, gold UP 16:45, silver UP 16:45; $2.50; 70c cap; +20 s taker walk of the public tape; exact fee | Nov 19 - Dec 14 (Dec 5-14 never looked at before tonight) | **50 bets, 64% won, +$26.56** (+$0.53 a bet, max drawdown -$7.83). Dec 5-14 alone: 18 bets, 61%, +$7.63. Per leg: gold 16:45 +$23.29, silver 16:45 +$2.19, gold 05:15 +$1.08 | **PASS (still positive), but weaker**: 64% vs 76% in the Oct-Dec check (z about -1.9). Above the 58% kill line |
| K8 price creep (is anyone copying it?) | average price paid per month | Aug - Dec | 51.4c, 51.9c, 51.7c, 51.0c, 52.0c: **no creep**. Won %: Aug 62, Sep 76, Oct 79, Nov 76, Dec 60 | December looks like August, not like a dying edge. Watch |
| **F2 Team A "sell the longshot"** (buy NO at 90-99.5c, 10-30 min before close) | crypto 15-min, BTC/ETH hourly, S&P / Nasdaq hourly; spread <= 4c | Nov 11 - Dec 14 (Team A's data ended Nov 10) | **2,435 bets (39,338 markets scanned), 94.5% won, -1.3% per $1** (95% range -3.0% to +0.1%); with Kalshi's real fee rounding -2.1% at $1 bets, -1.4% at $10 bets. By family: 15-min crypto -0.9%, hourly crypto +0.8% (range spans 0), S&P/Nasdaq hourly **-4.7%** (range -9.1% to -1.0%). Team A had +0.7% | **FAIL** |
| **F3 Team C gas NO at 95-99c, 3 h out** | daily AAA gas | Nov 10 - Dec 14 | 17 bets, 17 won, +2.3% per $1; +$3.33 a month at $10 bets (Team C: 159 of 159) | **WATCH** (17 bets proves nothing: one loss at 98c costs ~50 wins) |

Same-code check: re-scoring the K8 Oct 5 - Dec 4 half with tonight's code gives +$132.72 on 131 bets, exactly the K8-cond study's
number, so the forward numbers come from the same rules.

## 4. What it means in $

| Idea | $ a month at a realistic size | Real money? |
|---|---|---|
| K8 clock bets, $2.50 a bet ($55 bankroll) | about **+$29 a month** on the forward record (it was +$64 in Oct-Dec); 3 bets a weekday | Ready but never armed: the owner's key + phrase on the PC. Nothing changed tonight |
| K8 at $10 a bet | about +$115 a month IF fills hold (the 45 s tape usually fills $10; not proven above that) | Needs a bigger bankroll rule; owner decision |
| Sell the longshot (F2) | **loses**: about -$14 per $1,000 staked at $10 bets (-$21 at $1 bets) | No. Dropped from the watch list |
| Gas NO 95-99c (F3) | about +$3 a month at $10 | No: too small and unproven. Stays watch |

Fixes found and their owners:
1. `tools/web_public/kalshi/k8.json` (the Kalshi page's edge-health card) stops at Nov 20. Nothing runs `tools/kalshi_k8_feed.py`.
   Lead: add `python research/kalshi_k8_day/fetch.py && python tools/kalshi_k8_feed.py` to the runner's weekly job (I did not
   touch the restyle team's folder).
2. PC paper record not seen since Dec 6 (the PC card); the cloud ledger is now the reliable paper record.

## Files

`PREREG.md` (rules, committed first), `f1_fetch.py` + `f1_score.py` + `f1_months.py` (K8), `harvest.py` + `kpub.py` (polite public
harvest, batch candles, 429 backoff), `score_f23.py` (F2/F3), `*_result.json`. Rerun: `python research/night-1215/kalshi/f1_fetch.py
&& python research/night-1215/kalshi/f1_score.py`; `python research/night-1215/kalshi/harvest.py f2 && python
research/night-1215/kalshi/score_f23.py f2`.

---
Landing note (lead, 2026-12-15 03:30 ET): the public-tape snapshots (research/night-1215/kalshi/data/, 7.5 MB) stay on branch
night-1215-kalshi (sha 3e5aef5b) to keep pc small; fetch that branch to re-score F1-F3.
