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

F2_PLACEHOLDER

## 4. What it means in $

MONEY_PLACEHOLDER

## Files

`PREREG.md` (rules, committed first), `f1_fetch.py` + `f1_score.py` + `f1_months.py` (K8), `harvest.py` + `kpub.py` (polite public
harvest, batch candles, 429 backoff), `score_f23.py` (F2/F3), `*_result.json`. Rerun: `python research/night-1215/kalshi/f1_fetch.py
&& python research/night-1215/kalshi/f1_score.py`; `python research/night-1215/kalshi/harvest.py f2 && python
research/night-1215/kalshi/score_f23.py f2`.
